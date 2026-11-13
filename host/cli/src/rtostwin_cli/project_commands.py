"""Command orchestration for project discovery and reversible integration."""
import json
from pathlib import Path
import re
import sys

from .discovery import discover_project, DiscoveryError, _Scan, MAX_FILES
from .integration import (IntegrationOptions, IntegrationError, F401_RESOURCES,
                          cmake_code, plan_integration, verify_build)
from .integration_transaction import (IntegrationError as TransactionError, apply_plan,
                                      preview_plan, integration_status, undo_integration)


def add_project_commands(commands):
    scan = commands.add_parser('scan', help='Inspect an existing application locally without changing files')
    scan.add_argument('--project', type=Path, default=Path('.'))
    scan.add_argument('--environment', help='Selected PlatformIO build environment')
    scan.add_argument('--build-dir', type=Path, help='Configured application build directory with compile_commands.json')
    scan.add_argument('--json', action='store_true')
    integrate = commands.add_parser('integrate', help='Preview or apply reversible SDK integration to an application')
    integrate.add_argument('--project', type=Path, required=True)
    integrate.add_argument('--environment')
    integrate.add_argument('--build-dir', type=Path)
    mode = integrate.add_mutually_exclusive_group()
    mode.add_argument('--interactive', action='store_true', help='Import known settings and ask about missing choices')
    mode.add_argument('--manual', action='store_true', help='Use explicit settings; ask all fields in a terminal')
    action = integrate.add_mutually_exclusive_group()
    action.add_argument('--apply', action='store_true', help='Apply the displayed exact transaction')
    action.add_argument('--status', action='store_true')
    action.add_argument('--undo', action='store_true', help='Restore exact originals only if integrated files are unchanged')
    integrate.add_argument('--yes', action='store_true', help='Apply/undo without the interactive confirmation')
    integrate.add_argument('--json', action='store_true')
    integrate.add_argument('--save-plan', type=Path, help='Write a new reviewable plan file without overwriting')
    integrate.add_argument('--from-plan', type=Path, help='Apply a previously saved hash-bound plan')
    integrate.add_argument('--sdk-source', type=Path, help='RTOSTwin SDK repository (not the application directory)')
    integrate.add_argument('--target', help='Existing CMake executable target')
    integrate.add_argument('--entry-file', help='Application-relative C/C++ source containing startup and service loop')
    integrate.add_argument('--init-after', help='Existing unconditional startup call in the initialization function')
    integrate.add_argument('--init-function', help='Existing initialization function (default: main when present)')
    integrate.add_argument('--service-function', help='Existing task/main function with a bounded-work forever loop')
    integrate.add_argument('--backend', choices=('application','f401-uart'))
    integrate.add_argument('--clock-frequency-hz', type=int)
    integrate.add_argument('--time-callback')
    integrate.add_argument('--lock-callback')
    integrate.add_argument('--unlock-callback')
    integrate.add_argument('--tx-callback')
    integrate.add_argument('--guard-symbol', help='Existing volatile uint64_t independent millisecond count')
    integrate.add_argument('--guard-function', help='Existing uint64_t independent millisecond clock function')
    integrate.add_argument('--core-hz', type=int)
    integrate.add_argument('--uart-hz', type=int)
    integrate.add_argument('--grant-resource', action='append', default=[])
    integrate.add_argument('--baud', type=int, default=921600)
    integrate.add_argument('--heartbeat', action='store_true', help='Explicitly record a service heartbeat event (0x8000) each call')
    integrate.add_argument('--poll-budget', type=int, help='Maximum records processed per service (default: 16 scheduler, 4 application)')
    integrate.add_argument('--record-capacity', type=int, help='Recorder slots (default: 64 scheduler, 16 application)')
    integrate.add_argument('--frame-bytes', type=int, help='Transfer frame capacity (default: 512 scheduler, 128 application)')
    integrate.add_argument('--cpu')
    integrate.add_argument('--float-abi', choices=('soft','softfp','hard'))
    integrate.add_argument('--fpu')
    integrate.add_argument('--observe', choices=('application','scheduler'))
    integrate.add_argument('--freertos-config', help='Application-relative FreeRTOSConfig.h')
    integrate.add_argument('--kernel-root', type=Path)
    integrate.add_argument('--port-dir', type=Path)
    integrate.add_argument('--kernel-target')
    integrate.add_argument('--grant-trace-fields', action='store_true')
    integrate.add_argument('--isr-callback')
    integrate.add_argument('--verify-build', action='store_true', help='Run the selected existing application build after apply')


def summarize_discovery(report):
    lines = [f'Application: {report["project_root"]}', f'Build: {report["build_system"]}']
    if report.get('environments'):
        lines.append('Environments: ' + ', '.join(report['environments']))
    for label in ('device','cpu','float_abi','fpu','rtos_kind','rtos_version'):
        fact = report['facts'].get(label, {})
        lines.append(f'  {label}: {fact.get("value") or "unknown"} [{fact.get("status", "unknown")}]')
    lines += ['Warning: ' + s for s in report.get('warnings', [])]
    lines += ['Needs attention: ' + s for s in report.get('blockers', [])]
    return '\n'.join(lines)


def _ask(label, default=None, *, input_fn=input, choices=()):
    while True:
        suffix = ' [' + str(default) + ']' if default is not None else ''
        if choices:
            suffix += ' (' + '/'.join(choices) + ')'
        value = input_fn(label + suffix + ': ').strip() or default
        if value is None or value == '':
            print('A value is needed for this integration.')
            continue
        if choices and value not in choices:
            print('Choose ' + ', '.join(choices))
            continue
        return value


def _fact(report, name):
    value = report.get('facts', {}).get(name, {})
    return value.get('value') if value.get('status') == 'confirmed' else None


def _candidates(root, report, *, reader=None):
    from .source_edits import masked_source
    reader = reader or _Scan(root)
    if Path(report.get('project_root', root)).resolve() != reader.root:
        raise IntegrationError('Discovery report belongs to a different application')
    cmake = reader.path('CMakeLists.txt', exists=False)
    targets = []
    if cmake.is_file():
        text = cmake_code(reader.read(cmake))
        # Only literal, unconditional top-level declarations are imported. A
        # compiler/configure invocation is required to resolve CMake expressions.
        scopes = []
        for command in re.finditer(r'(?m)^\s*([A-Za-z_]\w*)\s*\(', text):
            name = command[1].lower()
            if name in ('if', 'foreach', 'while', 'function', 'macro', 'block'):
                scopes.append(name)
            elif name.startswith('end') and scopes:
                if name[3:] == scopes[-1]:
                    scopes.pop()
            elif name == 'add_executable' and not scopes:
                target = re.match(r'\s*([A-Za-z_][\w.-]*)(?=\s|\))', text[command.end():])
                if target:
                    targets.append(target[1])
    entries = []
    names = report.get('sources', []) or report.get('candidate_sources', [])
    if not isinstance(names, list) or len(names) > MAX_FILES:
        raise IntegrationError('Discovery source candidates exceed the bounded input contract')
    # Reuse the chosen build/environment's report; never perform a second scan.
    for name in names:
        path = reader.path(name)
        code = masked_source(reader.read(path))
        if re.search(r'\bmain\s*\([^;{}]*\)\s*\{', code):
            entries.append(path.relative_to(reader.root).as_posix())
    return list(dict.fromkeys(targets)), list(dict.fromkeys(entries))


def _anchor_suggestions(text, init_function):
    """Return only sites accepted by the actual source editor, without writing.

    A startup suggestion must also be a top-level complete call before the
    function's first forever loop. This does not establish peripheral ownership;
    resources and timing still require explicit choices.
    """
    from .source_edits import function_body, instrument_source, SourceEditError
    try:
        code, begin, end = function_body(text, init_function)
    except SourceEditError:
        return [], []
    definitions = list(dict.fromkeys(re.findall(r'\b([A-Za-z_]\w*)\s*\([^;{}]*\)\s*\{', code)))
    if len(definitions) > 64:
        raise IntegrationError('Entry source has too many function candidates for bounded anchor suggestions')
    loop_pattern = r'\b(?:while\s*\(\s*(?:1|true)\s*\)|for\s*\(\s*;\s*;\s*\))\s*\{'
    services = []
    for name in definitions:
        if name in ('if', 'for', 'while', 'switch'):
            continue
        try:
            masked, start, stop = function_body(text, name)
        except SourceEditError:
            continue
        loops = []
        for loop in re.finditer(loop_pattern, masked[start + 1:stop]):
            position = start + 1 + loop.start()
            prefix = masked[start + 1:position]
            if prefix.count('{') == prefix.count('}'):
                loops.append(position)
        if len(loops) == 1:
            services.append(name)
    if not services:
        return [], []
    calls = []
    first_loop = re.search(loop_pattern, code[begin + 1:end])
    before = begin + 1 + first_loop.start() if first_loop else end
    for call in re.finditer(r'\b([A-Za-z_]\w*)\s*\(', code[begin + 1:before]):
        name = call[1]
        if name in ('if', 'for', 'while', 'switch', 'sizeof', 'assert'):
            continue
        position = begin + 1 + call.start()
        prefix = code[begin + 1:position]
        if prefix.count('{') != prefix.count('}'):
            continue
        line_start = code.rfind('\n', 0, position) + 1
        preceding = code[begin + 1:line_start].rstrip()
        if preceding and preceding[-1] not in ';}':
            continue
        if name not in calls:
            calls.append(name)
    if len(calls) > 128:
        raise IntegrationError('Entry source has too many startup call candidates for bounded suggestions')
    valid_pairs = []
    checks = 0
    for call in calls:
        for service in services:
            checks += 1
            if checks > 256:
                raise IntegrationError('Too many startup/service combinations; supply explicit anchors')
            try:
                instrument_source(text.encode('utf-8'), init_after=call,
                                  service_function=service, init_function=init_function)
            except SourceEditError:
                continue
            valid_pairs.append((call, service))
            # Startup and service validation are independent. Once one service
            # validates a call, validate remaining services once below.
            break
    if not valid_pairs:
        return [], []
    valid_calls = [pair[0] for pair in valid_pairs]
    valid_services = []
    for service in services:
        try:
            instrument_source(text.encode('utf-8'), init_after=valid_calls[0],
                              service_function=service, init_function=init_function)
        except SourceEditError:
            continue
        valid_services.append(service)
    return valid_calls, valid_services


def collect_integration_options(args, report, *, input_fn=input):
    reader = _Scan(Path(args.project))
    root = reader.root
    sdk_default = Path(__file__).resolve().parents[4]
    if not (sdk_default / 'sdk/include/rtostwin/rtostwin.h').is_file():
        sdk_default = None
    interactive = bool(args.interactive or args.manual)
    if interactive and args.json:
        raise IntegrationError('--json cannot be combined with --interactive or --manual; supply explicit flags')
    if interactive and not sys.stdin.isatty() and input_fn is input:
        raise IntegrationError('Interactive mode requires a terminal; supply explicit flags or a saved plan')
    def value(name, label, default=None, choices=(), required=True):
        supplied = getattr(args, name, None)
        if supplied is not None:
            if interactive:
                print(f'Using {label}: {supplied}')
            return supplied
        if interactive and (args.manual or default is None):
            return _ask(label, default, input_fn=input_fn, choices=choices)
        if default is None and required:
            raise IntegrationError(f'{label} is unresolved; use --{name.replace("_", "-")} or --interactive')
        if interactive:
            print(f'Using {label}: {default if default != "" else "none"}')
        return default
    targets, entries = _candidates(root, report, reader=reader)
    sdk = value('sdk_source', 'RTOSTwin SDK source directory', sdk_default)
    target = value('target', 'Application executable target', targets[0] if len(targets)==1 else None)
    entry = value('entry_file', 'Source containing startup and service', entries[0] if len(entries)==1 else None)
    entry_text = reader.read(reader.path(entry))
    init_function = value('init_function', 'Existing initialization function', 'main')
    startup_calls, service_functions = _anchor_suggestions(entry_text, init_function)
    if interactive and len(startup_calls) > 1:
        print('Available startup calls: ' + ', '.join(startup_calls))
    if interactive and len(service_functions) > 1:
        print('Available service functions: ' + ', '.join(service_functions))
    backend = value('backend', 'Telemetry binding', None, ('application','f401-uart'))
    cpu = value('cpu', 'CPU from the application build', _fact(report,'cpu'))
    abi = value('float_abi', 'Floating-point ABI from the application build', _fact(report,'float_abi'))
    fpu = (getattr(args, 'fpu', None) or '') if abi == 'soft' else value('fpu', 'FPU from the application build', _fact(report,'fpu'))
    init_after = value('init_after', 'Initialize telemetry after this existing startup call',
                       startup_calls[0] if len(startup_calls) == 1 else None, tuple(startup_calls))
    service = value('service_function', 'Existing main/task function to service telemetry',
                    service_functions[0] if len(service_functions) == 1 else None, tuple(service_functions))
    common = dict(sdk_source=Path(sdk),target=target,entry_file=entry,init_after=init_after,
                  service_function=service,init_function=init_function,backend=backend,
                  cpu=cpu,float_abi=abi,fpu=fpu or '',heartbeat=args.heartbeat,poll_budget=args.poll_budget,baud=args.baud,
                  record_capacity=args.record_capacity,frame_bytes=args.frame_bytes)
    observe_default = None if interactive and _fact(report, 'rtos_kind') == 'freertos' else 'application'
    observe = value('observe', 'Telemetry observation scope', observe_default, ('application', 'scheduler'))
    common['observe'] = observe
    if observe == 'scheduler':
        common.update(observe='scheduler',freertos_config=value('freertos_config','Application FreeRTOSConfig.h path'),
                      kernel_root=Path(value('kernel_root','FreeRTOS kernel source directory')),
                      port_dir=Path(value('port_dir','Actual FreeRTOS port directory')),
                      kernel_target=value('kernel_target','Existing FreeRTOS CMake target'),
                      grant_trace_fields=args.grant_trace_fields)
        if interactive and not args.grant_trace_fields:
            common['grant_trace_fields']=_ask('Reserve the kernel task/queue trace-number fields for RTOSTwin?', 'no',input_fn=input_fn,choices=('yes','no'))=='yes'
        if backend!='f401-uart':
            common['isr_callback']=value('isr_callback','Existing ISR-context predicate callback')
    if backend == 'f401-uart':
        common.update(core_hz=int(value('core_hz','Verified system core frequency (Hz)')),
                      uart_hz=int(value('uart_hz','Verified USART2 APB1 frequency (Hz)')))
        if args.guard_function:
            common['guard_function']=args.guard_function
        else:
            common['guard_symbol']=value('guard_symbol','Existing independent uint64_t millisecond symbol')
        grants = tuple(args.grant_resource)
        if interactive and not set(F401_RESOURCES)<=set(grants):
            print('This binding exclusively uses: ' + ', '.join(F401_RESOURCES))
            if _ask('Are these resources available for telemetry?', 'no', input_fn=input_fn, choices=('yes','no'))!='yes':
                raise IntegrationError('Resources were not granted; choose an application-owned connection instead')
            grants = F401_RESOURCES
        common['resource_grants']=grants
    else:
        common.update(clock_frequency_hz=int(value('clock_frequency_hz','Timestamp ticks per second')),
                      time_callback=value('time_callback','Existing timestamp callback'),
                      lock_callback=value('lock_callback','Saved-mask lock callback'),
                      unlock_callback=value('unlock_callback','Saved-mask unlock callback'),
                      tx_callback=value('tx_callback','Nonblocking whole-frame transmit callback'))
    return IntegrationOptions(**common)


def _preflight_build(args):
    """Validate selected build metadata before any integration transaction."""
    if not args.build_dir:
        raise IntegrationError('--verify-build requires --build-dir before integration can be applied')
    reader = _Scan(Path(args.project))
    directory = reader.local_path(args.build_dir)
    if not directory.is_dir():
        raise IntegrationError('--build-dir must name an existing configured application build directory')
    cache = reader.local_path('CMakeCache.txt', directory)
    reader.metadata.add(cache)
    content = reader.read(cache)
    homes = re.findall(r'^CMAKE_HOME_DIRECTORY:INTERNAL=(.*)$', content, re.M)
    if len(homes) != 1 or reader.local_path(homes[0].strip(), directory).resolve() != reader.root:
        raise IntegrationError('Selected build directory belongs to a different application')
    # Discovery interprets relative build paths from the project root. Keep the
    # later build invocation on that exact validated directory as well.
    args.build_dir = directory


def run_project_command(args):
    try:
        if args.command == 'scan':
            report = discover_project(args.project, environment=args.environment, build_dir=args.build_dir)
            print(json.dumps(report, indent=2) if args.json else summarize_discovery(report))
            return 0
        if args.json and (args.interactive or args.manual):
            raise IntegrationError('--json cannot be combined with --interactive or --manual; supply explicit flags')
        if args.json and (args.apply or args.undo) and not args.yes:
            raise IntegrationError('--json with --apply or --undo requires --yes so confirmation cannot contaminate JSON output')
        if args.verify_build:
            _preflight_build(args)
        if args.status:
            result = integration_status(args.project)
        elif args.undo:
            if not args.yes:
                if not sys.stdin.isatty() or input('Restore the unchanged files owned by this integration? [y/N] ').lower()!='y':
                    raise IntegrationError('Undo not applied; use --yes for an explicit noninteractive undo')
            result = undo_integration(args.project)
        else:
            if args.from_plan:
                reader = _Scan(Path(args.project))
                saved = reader.local_path(args.from_plan, Path.cwd())
                limit = 48 * 1024 * 1024
                if saved.stat().st_size > limit:
                    raise IntegrationError('Plan file exceeds size limit')
                with saved.open('rb') as stream:
                    data = stream.read(limit + 1)
                if len(data) > limit:
                    raise IntegrationError('Plan file exceeds size limit')
                try:
                    plan = json.loads(data)
                except RecursionError as error:
                    raise IntegrationError('Saved plan exceeds JSON nesting limit') from error
                if not isinstance(plan, dict):
                    raise IntegrationError('Saved plan must be a JSON object')
                if not isinstance(plan.get('project_root'), str):
                    raise IntegrationError('Saved plan must name its application project_root')
                if Path(plan['project_root']).resolve()!=args.project.resolve():
                    raise IntegrationError('Saved plan belongs to a different project')
            else:
                report = discover_project(args.project,environment=args.environment,build_dir=args.build_dir)
                if not args.json:
                    print(summarize_discovery(report))
                if report['build_system']!='cmake':
                    raise IntegrationError('Automatic source integration currently requires a CMake application. This project can be scanned; its build-system recipe is not implemented yet.')
                plan = plan_integration(args.project, collect_integration_options(args,report))
            if args.verify_build:
                metadata = plan.get('metadata')
                if (not isinstance(metadata, dict) or not isinstance(metadata.get('target'), str) or
                        not re.fullmatch(r'[A-Za-z_][\w.-]*', metadata['target'])):
                    raise IntegrationError('--verify-build requires a saved integration plan with a literal application target')
            if args.save_plan:
                with args.save_plan.open('x',encoding='utf-8') as stream:
                    json.dump(plan,stream,indent=2)
            if not args.apply:
                print(json.dumps(plan,indent=2) if args.json else preview_plan(plan))
                if not args.json:
                    print('Preview only. Use --apply to integrate; --save-plan PATH preserves this exact transaction.')
                return 0
            if not args.json:
                print(preview_plan(plan))
            if not args.yes:
                if not sys.stdin.isatty() or input('Apply these exact changes? [y/N] ').lower()!='y':
                    raise IntegrationError('Changes not applied; use --yes with --apply for explicit noninteractive application')
            result = apply_plan(plan)
            if args.verify_build:
                result['verification'] = verify_build(args.project,args.build_dir,target=plan['metadata']['target'])
        print(json.dumps(result,indent=2) if args.json else json.dumps(result,indent=2))
        if result.get('verification',{}).get('build_verified') is False:
            return 1
        return 0
    except (IntegrationError,TransactionError,DiscoveryError,ValueError,OSError,KeyboardInterrupt) as error:
        if isinstance(error,KeyboardInterrupt):
            print('\nCancelled; inspect integration status before retrying.',file=sys.stderr)
            return 130
        print('rtostwin: ' + str(error),file=sys.stderr)
        return 1
