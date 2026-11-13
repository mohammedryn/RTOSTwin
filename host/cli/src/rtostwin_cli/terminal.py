"""Local terminal workspace for explicit RTOSTwin commands.

The presentation extras are optional. Importing this module performs no terminal
initialization, project inspection, network access, or filesystem writes.
"""
from contextlib import ExitStack, contextmanager, redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import subprocess
import unicodedata


COMMANDS = {
    '/help': 'Show commands and shortcuts',
    '/project': 'Select an application directory',
    '/scan': 'Inspect the selected project locally',
    '/integrate': 'Guided integration; preview before explicit apply',
    '/manual': 'Manual integration; choose every setting explicitly',
    '/configure': 'Create a standalone hardware configuration',
    '/status': 'Show integration transaction status',
    '/undo': 'Restore unchanged integration files after confirmation',
    '/build': 'Verify an explicitly selected application build',
    '/capture': 'Capture a stream with explicit source and output',
    '/report': 'Read an existing capture offline',
    '/exit': 'Leave the workspace',
}
# Strip complete escape sequences first, then every remaining control byte.
_ESCAPES = re.compile(r'\x1b(?:\][^\x07\x1b]*(?:\x07|\x1b\\)|[PX^_][\s\S]*?\x1b\\|\[[0-?]*[ -/]*[@-~]|[@-_])')
_CONTROLS = re.compile(r'[\x00-\x08\x0b-\x1f\x7f-\x9f]')


def safe_text(value, *, single_line=False):
    """Make untrusted paths and backend output safe to print in a terminal."""
    text = _CONTROLS.sub('', _ESCAPES.sub('', str(value)))
    return text.replace('\n', ' ').replace('\t', ' ') if single_line else text


def _cells(text):
    return sum(0 if unicodedata.combining(c) else
               2 if unicodedata.east_asian_width(c) in ('W', 'F') else 1 for c in text)


def _fit(text, width, *, ascii_only=False):
    if width <= 0:
        return ''
    text = safe_text(text, single_line=True)
    if ascii_only:
        text = text.encode('ascii', 'replace').decode('ascii')
    if _cells(text) <= width:
        return text + ' ' * (width - _cells(text))
    suffix = '...' if width >= 4 else '.'
    result = ''
    for char in text:
        if _cells(result + char) > width - len(suffix):
            break
        result += char
    return result + suffix + ' ' * max(0, width - _cells(result + suffix))


def render_welcome(project: Path | None = None, width=88, plain=False, *, color=False, logo_geometry=None) -> str:
    """Compact text header; images have a reserved, genuinely graphical slot."""
    from .config import SDK_VERSION
    width = max(4, int(width))
    labels = (f'RTOSTwin  v{SDK_VERSION}', 'Embedded runtime diagnostics',
              str(project if project is not None else Path.cwd()))
    columns, rows = logo_geometry or (0, 3)
    if width < columns + 28:
        columns, rows = 0, 3
    lines = []
    for index in range(max(3, rows)):
        label = labels[index] if index < 3 else ''
        left = ' ' * (columns + 4) if columns else '  '
        right = _fit(label, max(1, width-len(left)), ascii_only=plain).rstrip()
        value = left + right
        if color and not plain and 'NO_COLOR' not in os.environ:
            try:
                from rich.console import Console
                from rich.text import Text
            except ImportError:
                pass
            else:
                target = io.StringIO();line = Text(left)
                if index == 0 and '  ' in right:
                    name, version = right.split('  ', 1)
                    line.append(name + ' ', 'bold #d6d6d0');line.append(version, '#808080')
                else:
                    line.append(right, '#808080')
                Console(file=target, width=width, force_terminal=True, color_system='truecolor', highlight=False).print(line, soft_wrap=True)
                value = target.getvalue().rstrip('\n')
        lines.append(value)
    return '\n'.join(lines)


def split_command(line):
    """Tokenize quotes without interpreting backslashes in Windows paths."""
    if any(ord(c) < 32 and c != '\t' or 127 <= ord(c) <= 159 for c in line):
        raise ValueError('Command contains terminal control characters')
    parts, token, quote, started = [], [], None, False
    for char in line.strip():
        if quote:
            if char == quote:
                quote = None
            else:
                token.append(char)
        elif char in ('"', "'"):
            quote, started = char, True
        elif char.isspace():
            if started:
                parts.append(''.join(token))
                token, started = [], False
        else:
            token.append(char)
            started = True
    if quote:
        raise ValueError('Unclosed quote; quote paths containing spaces')
    if started:
        parts.append(''.join(token))
    return parts


def _has(args, flag):
    return any(arg == flag or arg.startswith(flag + '=') for arg in args)


def command_arguments(line, project=None):
    """Translate an action to existing CLI syntax, without executing it."""
    parts = split_command(line)
    if not parts or parts[0] not in COMMANDS:
        raise ValueError('Unknown command. Type /help to see available commands.')
    command, args = parts[0], parts[1:]
    if command in ('/help', '/exit', '/project', '/build'):
        raise ValueError('Use the workspace handler for ' + command)
    if command in ('/scan', '/integrate', '/manual', '/status', '/undo'):
        if not _has(args, '--project'):
            if project is None:
                raise ValueError('Select a project first: /project PATH')
            args = ['--project', str(project)] + args
        if command == '/scan':
            return ['scan'] + args
        if command == '/status':
            return ['integrate'] + args + ['--status']
        if command == '/undo':
            return ['integrate'] + args + ['--undo']
        if command == '/manual':
            if _has(args, '--interactive'):
                raise ValueError('/manual uses manual questions; /integrate uses guided discovery')
            return ['integrate'] + args + ([] if _has(args, '--manual') else ['--manual'])
        modes = ('--interactive', '--manual', '--from-plan', '--status', '--undo', '--help', '-h')
        if not any(_has(args, mode) for mode in modes):
            args += ['--interactive']
        return ['integrate'] + args
    if command == '/configure':
        if any(_has(args, mode) for mode in ('--interactive', '--answers')):
            raise ValueError('/configure uses explicit manual questions; choose its output with --output PATH')
        if not _has(args, '--output'):
            if project is None:
                raise ValueError('Select a project first, or supply --output PATH')
            args += ['--output', str(Path(project) / 'rtostwin.toml')]
        return ['configure'] + ([] if _has(args, '--manual') else ['--manual']) + args
    return [command[1:]] + args


def _printable(text, output):
    text = safe_text(text)
    encoding = getattr(output, 'encoding', None)
    if encoding:
        text = text.encode(encoding, 'backslashreplace').decode(encoding)
    return text


class _SafeOutput:
    """Backend prints never interpret terminal controls or Rich markup."""
    def __init__(self, output, activity=None):
        self.output = output
        self.activity = activity

    def write(self, text):
        value = _printable(text, self.output)
        if self.activity:
            self.activity.write(value)
        else:
            self.output.write(value)
        return len(text)

    def flush(self):
        self.output.flush()

    def isatty(self):
        return False


@contextmanager
def _reading_with_activity(activity):
    """Resume motion after builtin input without changing backend prompts."""
    original = sys.stdin
    class Input:
        def __getattr__(self, name):
            return getattr(original, name)

        def readline(self, *args):
            value = original.readline(*args)
            if activity:
                activity.resume()
            return value
    sys.stdin = Input()
    try:
        yield
    finally:
        sys.stdin = original


class Workspace:
    """Session project context and slash-command dispatch, with no shell escape."""
    def __init__(self, project=None, *, output=None, color=False, plain=True):
        self.project = Path(project).expanduser().resolve() if project is not None else None
        self.output = output if output is not None else sys.stdout
        self.color = color
        self.plain = plain
        self.last_status = 'ready'
        self.exiting = False
        self._activity = None

    def say(self, text=''):
        value = _printable(text, self.output) + '\n'
        if self._activity:
            self._activity.write(value)
        else:
            self.output.write(value)

    def action(self, title):
        self.say('\n' + ('> ' if self.plain else '● ') + title)

    def footer(self):
        project = str(self.project) if self.project is not None else 'no project'
        return safe_text(project, single_line=True) + ' · ' + self.last_status + ' · /help'

    def help(self):
        self.action('Commands')
        for name, summary in COMMANDS.items():
            self.say('  ' + name.ljust(13) + summary)
        self.say('\n  /integrate previews; --apply reviews and confirms the changes.')
        self.say('  Tab completes · ↑↓ history · Ctrl+C cancel · Ctrl+D exit')

    def _build(self, args):
        if self.project is None:
            raise ValueError('Select a project first: /project PATH')
        if not args or args[0].startswith('-'):
            raise ValueError('Choose an existing application build: /build PATH [--target NAME]')
        target = None
        if len(args) > 1:
            if len(args) != 3 or args[1] != '--target':
                raise ValueError('Usage: /build PATH [--target NAME]')
            target = args[2]
        from .integration import verify_build
        self.action('Build verification')
        report = verify_build(self.project, Path(args[0]), target=target)
        self.say(json.dumps(report, indent=2))
        self.say('Build verification only; runtime telemetry remains unverified.')
        return 0 if report['build_verified'] else 1

    def dispatch(self, line):
        from .terminal_activity import Activity
        labels = {'/scan':'Scanning project', '/integrate':'Preparing integration',
                  '/manual':'Preparing integration', '/configure':'Configuring',
                  '/status':'Checking integration', '/undo':'Restoring project',
                  '/build':'Building firmware', '/capture':'Capturing stream',
                  '/report':'Analyzing capture'}
        try:
            parts = split_command(line)
        except ValueError:
            return self._dispatch(line)
        if not parts or parts[0] not in labels:
            return self._dispatch(line)
        with Activity(self.output, labels[parts[0]], enabled=not self.plain,
                      color=self.color) as activity:
            self._activity = activity
            try:
                return self._dispatch(line)
            finally:
                self._activity = None

    def _dispatch(self, line):
        """Run one command. Invalid input is recoverable and never a traceback."""
        try:
            parts = split_command(line)
            if not parts:
                return 0
            command, args = parts[0], parts[1:]
            if command == '/exit':
                if args:
                    raise ValueError('Usage: /exit')
                self.exiting = True
                return 0
            if command == '/help':
                self.help()
                return 0
            if command == '/project':
                if len(args) != 1:
                    raise ValueError('Usage: /project PATH (quote paths containing spaces)')
                candidate = Path(args[0]).expanduser().resolve()
                if not candidate.is_dir():
                    raise ValueError('Project directory does not exist: ' + str(candidate))
                self.project = candidate
                self.last_status = 'project selected'
                self.action('Project selected')
                self.say(str(candidate))
                self.say('Run /scan to inspect it, or /integrate for guided integration.')
                return 0
            if command == '/build':
                code = self._build(args)
            else:
                argv = command_arguments(line, self.project)
                self.action(COMMANDS[command])
                from .cli import main
                with redirect_stdout(_SafeOutput(self.output, self._activity)), redirect_stderr(_SafeOutput(self.output, self._activity)), _reading_with_activity(self._activity):
                    code = main(argv)
            code = int(code or 0)
            self.last_status = 'complete' if code == 0 else 'cancelled' if code == 130 else 'needs attention'
            if code:
                self.say('  ' + ('Cancelled.' if code == 130 else 'Command needs attention.'))
            return code
        except SystemExit as error:
            code = error.code if isinstance(error.code, int) else 2
            self.last_status = 'ready' if code == 0 else 'needs attention'
            return code
        except (KeyboardInterrupt, EOFError):
            self.last_status = 'cancelled'
            self.say('\nCancelled. Use /status to inspect an interrupted integration.')
            return 130
        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as error:
            self.last_status = 'needs attention'
            self.say('  ' + str(error))
            return 2


def make_completer():
    """Create optional slash/path completion without initializing a terminal."""
    from prompt_toolkit.completion import Completer, Completion, PathCompleter
    from prompt_toolkit.document import Document

    class CommandCompleter(Completer):
        def get_completions(self, document, complete_event):
            text = document.text_before_cursor
            if not any(char.isspace() for char in text):
                for command, summary in COMMANDS.items():
                    if command.startswith(text):
                        yield Completion(command, start_position=-len(text), display_meta=summary)
                return
            # Isolate the current argument. Backslashes are always literal.
            quote, start = None, 0
            for index, char in enumerate(text):
                if quote:
                    if char == quote:
                        quote = None
                elif char in ('"', "'"):
                    quote = char
                elif char.isspace():
                    start = index + 1
            fragment = text[start:]
            quoted = fragment.startswith(('"', "'"))
            if quoted:
                fragment = fragment[1:]
            for completion in PathCompleter(expanduser=True).get_completions(Document(fragment), complete_event):
                if safe_text(completion.text, single_line=True) != completion.text:
                    continue
                value, position = completion.text, completion.start_position
                if not quoted and any(c.isspace() for c in fragment + value):
                    value, position = '"' + fragment + value + '"', -len(fragment)
                yield Completion(value, start_position=position,
                                 display=safe_text(completion.display_text, single_line=True))
    return CommandCompleter()


def _enhanced_prompt(workspace, *, welcome=False, graphics=None, input_obj=None, pending=()):
    """Editing/history and an optional owned PNG placement, never text pixels."""
    try:
        from prompt_toolkit import PromptSession
        from prompt_toolkit.history import InMemoryHistory
        from prompt_toolkit.filters import Always, Condition
        from prompt_toolkit.output import ColorDepth
        from prompt_toolkit.output.defaults import create_output
        from prompt_toolkit.styles import Style
        from prompt_toolkit.formatted_text import ANSI, to_formatted_text
        from prompt_toolkit.mouse_events import MouseEventType
        from prompt_toolkit.application import get_app
        from prompt_toolkit.layout import HSplit, Window, ConditionalContainer
        from prompt_toolkit.layout.controls import FormattedTextControl
    except ImportError:
        return None
    from .terminal_graphics import LogoMotion
    motion = bool(graphics and not workspace.plain and 'NO_COLOR' not in os.environ
                  and os.environ.get('RTOSTWIN_NO_ANIMATION') != '1'
                  and os.environ.get('RTOSTWIN_NO_MOUSE') != '1'
                  and os.environ.get('TERM') != 'dumb')
    mascot = LogoMotion(graphics.columns if graphics else 0, graphics.rows if graphics else 0, enabled=motion)
    styles = {'prompt':'#d6d6d0', 'rule':'#777777', 'placeholder':'#808080',
              'bottom-toolbar':'noreverse bg:default #808080',
              'bottom-toolbar.text':'noreverse bg:default #808080',
              'completion-menu.completion':'bg:#262626 #d6d6d0',
              'completion-menu.completion.current':'bg:#444444 #ffffff'}
    if not workspace.color:
        styles = {'bottom-toolbar':'noreverse','bottom-toolbar.text':'noreverse'}
    session = PromptSession(history=InMemoryHistory(), completer=make_completer(),
                            complete_while_typing=False, style=Style.from_dict(styles),
                            show_frame=False, reserve_space_for_menu=3, mouse_support=motion,
                            color_depth=ColorDepth.TRUE_COLOR if workspace.color else ColorDepth.DEPTH_1_BIT,
                            input=input_obj, output=create_output(stdout=workspace.output))
    session.app.layout.current_window.dont_extend_height = Always()
    first=True;animation=None;image_failed=False
    def visible_image():
        size=shutil.get_terminal_size((88,24))
        return bool(graphics and not image_failed and size.columns-1>=graphics.columns+28
                    and size.lines>=max(3,graphics.rows)+6)
    async def animate(app):
        import asyncio
        while mascot.moving:
            app.invalidate();await asyncio.sleep(.02)
        app.invalidate()
    def react(x,y):
        nonlocal animation
        if mascot.point(x,y):
            app=get_app();app.invalidate()
            if mascot.moving and (animation is None or animation.done()):
                animation=app.create_background_task(animate(app))
    def mouse(event):
        if event.event_type!=MouseEventType.MOUSE_MOVE:return NotImplemented
        react(event.position.x-2 if visible_image() else -1,event.position.y-1)
        return None
    def header():
        size=shutil.get_terminal_size((88,24));width=max(4,size.columns-1)
        slot=(graphics.columns,graphics.rows) if visible_image() else None
        text=render_welcome(workspace.project,width=width,plain=workspace.plain,
                            color=workspace.color,logo_geometry=slot)
        fragments=[('','\n',mouse)]
        fragments.extend((style,value,mouse) for style,value,*_ in to_formatted_text(ANSI(text)))
        fragments.append(('','\n',mouse))
        if first:
            height=max(3,graphics.rows) if slot else 3
            fragments.append(('',(' '*width+'\n')*max(0,min(size.lines,200)-height-6),mouse))
        return fragments
    control=FormattedTextControl(header)
    window=Window(control,dont_extend_height=True)
    show=Condition(lambda:welcome and not session.app.is_done)
    session.app.layout.container=HSplit([ConditionalContainer(window,filter=show),session.app.layout.container])
    last_size=None
    def prepare(app):
        nonlocal last_size
        if not graphics:return
        size=app.output.get_size()
        # xterm may free displayed data when a full screen clear/resize erases
        # its tiles. Invalidate the owned cache before that repaint, not during
        # ordinary animation frames. The renderer is pinned by the CLI extra.
        if app.renderer._last_screen is None or (last_size is not None and size!=last_size):
            graphics.clear(app.output)
        last_size=size
    session.app.before_render += prepare
    def paint(app):
        nonlocal image_failed
        if not graphics:return
        try:
            if not show() or not visible_image() or not window.render_info:
                graphics.clear(app.output);return
            info=window.render_info
            # The pinned renderer supplies layout offsets; rows_above_layout
            # converts them to visible terminal coordinates, including scroll.
            top=app.renderer.rows_above_layout+info._y_offset+1
            # Ctrl+L and screen redraws can erase terminal placements even when
            # their coordinates are unchanged. Re-place cached data, not PNGs.
            graphics.paint(app.output,top,info._x_offset+2,mascot.index(),force=True)
        except (OSError,ValueError):
            image_failed=True;workspace.last_status='image logo unavailable';app.invalidate()
    session.app.after_render += paint
    for other in session.app.layout.find_all_controls():
        if other is control:continue
        original=other.mouse_handler
        def leave(event,original=original):
            if event.event_type==MouseEventType.MOUSE_MOVE:react(-1,-1)
            return original(event)
        other.mouse_handler=leave
    queued=list(pending)
    def read(_prompt):
        nonlocal first
        rule='-' if workspace.plain else '─';prefix='> ' if workspace.plain else '❯ '
        def message():
            width=max(4,shutil.get_terminal_size((88,24)).columns-1)
            return [('class:rule',rule*width+'\n'),('class:prompt',prefix)]
        def toolbar():
            width=max(4,shutil.get_terminal_size((88,24)).columns-1)
            return [('class:rule',rule*width+'\n'),('class:bottom-toolbar.text',_fit('  '+workspace.footer(),width,ascii_only=workspace.plain))]
        def typeahead():
            if queued:
                session.app.key_processor.feed_multiple(queued);queued.clear()
                session.app.key_processor.process_keys()
        try:
            return session.prompt(message,bottom_toolbar=toolbar,pre_run=typeahead,
                placeholder=[('class:placeholder','Try /scan or /integrate' if workspace.project else 'Select a project with /project PATH')])
        finally:
            first=False;mascot.reset()
            if graphics:graphics.clear(session.app.output)
    return read


def run_workspace(project: Path | None = None, *, input_fn=None, output=None) -> int:
    """Open a local session; injected streams use deterministic plain output."""
    output = output if output is not None else sys.stdout
    tty = bool(getattr(output, 'isatty', lambda: False)() and sys.stdin.isatty())
    injected = input_fn is not None
    if not tty and not injected:
        print('RTOSTwin workspace requires a terminal. Use rtostwin --help for commands.', file=output)
        return 2
    encoding = getattr(output, 'encoding', None) or 'ascii'
    try:
        '✳❯'.encode(encoding)
        unicode_ok = True
    except (LookupError, UnicodeError):
        unicode_ok = False
    plain = injected or not unicode_ok or os.environ.get('TERM') == 'dumb'
    color = tty and not injected and not plain and 'NO_COLOR' not in os.environ
    workspace = Workspace(project, output=output, color=color, plain=plain)
    with ExitStack() as resources:
        size = shutil.get_terminal_size((88, 24))
        width = max(4, size.columns - 1) if tty else 88
        terminal_input = None
        graphics = None
        pending = ()
        if not injected and not plain:
            try:
                from prompt_toolkit.input.defaults import create_input
                from prompt_toolkit.output.defaults import create_output
            except ImportError:
                pass
            else:
                terminal_input = create_input(stdin=sys.stdin)
                resources.callback(terminal_input.close)
                host = os.environ.get('TERM_PROGRAM', '')
                requested = os.environ.get('RTOSTWIN_GRAPHICS', 'auto').lower()
                if color and requested != 'off' and (host in ('vscode', 'kitty') or requested == 'kitty'):
                    from .terminal_graphics import ImageLogo, probe_terminal
                    result = probe_terminal(terminal_input, create_output(stdout=output))
                    pending = result.pending
                    if result.supported:
                        graphics = ImageLogo(columns=result.columns, rows=result.rows,
                                             overwrite_placements=host == 'vscode')
        reader = input_fn or (None if plain else _enhanced_prompt(
            workspace, welcome=True, graphics=graphics, input_obj=terminal_input, pending=pending))
        if input_fn is not None or reader is None:
            # No mouse-capable renderer: retain a static, printable header.
            print('\n' + render_welcome(workspace.project, width=width, plain=plain, color=color), file=output)
        if reader is None:
            def reader(prompt):
                print(prompt, file=output, end='', flush=True)
                line = sys.stdin.readline()
                if not line:
                    raise EOFError
                return line.rstrip('\r\n')
        while not workspace.exiting:
            try:
                line = reader('\nrtostwin > ')
            except KeyboardInterrupt:
                workspace.say('\nCancelled. Ready for another command.')
                continue
            except EOFError:
                break
            workspace.dispatch(line)
    workspace.say('\nWorkspace closed.')
    return 0
