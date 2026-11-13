"""Local terminal workspace for explicit RTOSTwin commands.

The presentation extras are optional. Importing this module performs no terminal
initialization, project inspection, network access, or filesystem writes.
"""
from contextlib import redirect_stderr, redirect_stdout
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


def render_welcome(project: Path | None = None, width=88, plain=False, *, color=False) -> str:
    """Return a bounded welcome panel; plain mode is ASCII without escapes."""
    width = max(4, int(width))
    inner = width - 4
    edge, horizontal = ('|', '-') if plain else ('│', '─')
    top_left, top_right, bottom_left, bottom_right = ('+', '+', '+', '+') if plain else ('╭', '╮', '╰', '╯')
    lines = [top_left + horizontal * (width - 2) + top_right]
    roles = ['border']
    def row(text='', role='body'):
        lines.append(edge + ' ' + _fit(text, inner, ascii_only=plain) + ' ' + edge)
        roles.append(role)
    if width < 30:
        row('RTOSTwin', 'brand')
        if width >= 18:
            row('/help to begin', 'muted')
    else:
        row('RTOSTwin  /  Embedded observability', 'brand')
        row()
        if width >= 66:
            row('  ▰▰  ▰▰     Your firmware. Your evidence.' if not plain else
                '  >>  >>     Your firmware. Your evidence.', 'accent')
            row('  ▰▰  ▰▰     A local workspace for integration and telemetry' if not plain else
                '  >>  >>     A local workspace for integration and telemetry', 'muted')
            row()
        row('Guided   /integrate   Discover settings; review exact changes', 'accent')
        row('Manual   /manual      Choose hardware settings explicitly', 'accent')
        row()
        row('Start with /project PATH, then /scan.  /help for commands.', 'body')
        row('Project  ' + (str(project) if project is not None else 'not selected'), 'muted')
        row('Local tools  /  preview first  /  runtime unverified', 'muted')
    lines.append(bottom_left + horizontal * (width - 2) + bottom_right)
    roles.append('border')
    if color and not plain and 'NO_COLOR' not in os.environ:
        try:
            from rich.console import Console
            from rich.text import Text
        except ImportError:
            pass
        else:
            target = io.StringIO()
            console = Console(file=target, width=width, force_terminal=True,
                              color_system='truecolor', highlight=False)
            styles = {'border': '#4b596b on #11151c', 'brand': 'bold #ff897a on #11151c',
                      'accent': '#77d5df on #11151c', 'muted': '#9daaba on #11151c',
                      'body': '#dce4ee on #11151c'}
            for line, role in zip(lines, roles):
                console.print(Text(line, style=styles[role]), soft_wrap=True)
            return target.getvalue().rstrip('\n')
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
    def __init__(self, output):
        self.output = output

    def write(self, text):
        self.output.write(_printable(text, self.output))
        return len(text)

    def flush(self):
        self.output.flush()

    def isatty(self):
        return False


class Workspace:
    """Session project context and slash-command dispatch, with no shell escape."""
    def __init__(self, project=None, *, output=None, color=False, plain=True):
        self.project = Path(project).expanduser().resolve() if project is not None else None
        self.output = output if output is not None else sys.stdout
        self.color = color
        self.plain = plain
        self.last_status = 'ready'
        self.exiting = False

    def say(self, text=''):
        print(_printable(text, self.output), file=self.output)

    def action(self, title):
        self.say('\n' + ('> ' if self.plain else '◆ ') + title)

    def footer(self):
        project = str(self.project) if self.project is not None else 'no project'
        return safe_text(project, single_line=True) + '  |  ' + self.last_status + '  |  /help'

    def help(self):
        self.action('Commands')
        for name, summary in COMMANDS.items():
            self.say('  ' + name.ljust(13) + summary)
        self.say('\n  /project "C:\\My Firmware"   /scan --environment release')
        self.say('  /integrate previews. Add --apply to review and confirm changes.')
        self.say('  /manual previews application integration with every setting chosen explicitly.')
        self.say('  /configure --output PATH creates a standalone hardware configuration.')
        self.say('  /build PATH [--target NAME] verifies an existing CMake build.')
        self.say('  /capture --port PORT --output NEW_DIR   /report --input CAPTURE')
        self.say('  Tab completes commands/paths; arrows recall session history.')
        self.say('  Ctrl+C cancels a prompt; Ctrl+D exits. Build success is not runtime proof.')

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
                with redirect_stdout(_SafeOutput(self.output)), redirect_stderr(_SafeOutput(self.output)):
                    code = main(argv)
            code = int(code or 0)
            self.last_status = 'complete' if code == 0 else 'cancelled' if code == 130 else 'needs attention'
            self.say('  ' + ('Done.' if code == 0 else 'Cancelled.' if code == 130 else 'Command needs attention.'))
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


def _enhanced_prompt(workspace):
    """Return an optional editing prompt; history lives only in this session."""
    try:
        from prompt_toolkit import PromptSession
        from prompt_toolkit.history import InMemoryHistory
        from prompt_toolkit.output import ColorDepth
        from prompt_toolkit.output.defaults import create_output
        from prompt_toolkit.styles import Style
    except ImportError:
        return None

    styles = {'prompt': '#77d5df', 'frame': '#4b596b', 'frame.border': '#4b596b',
              'bottom-toolbar': 'bg:#11151c #9daaba',
              'completion-menu.completion': 'bg:#202a36 #dce4ee',
              'completion-menu.completion.current': 'bg:#77d5df #11151c'}
    if not workspace.color:
        styles = {}
    session = PromptSession(history=InMemoryHistory(), completer=make_completer(),
                            complete_while_typing=False, style=Style.from_dict(styles),
                            show_frame=not workspace.plain,
                            color_depth=ColorDepth.TRUE_COLOR if workspace.color else ColorDepth.DEPTH_1_BIT,
                            output=create_output(stdout=workspace.output))
    def read(_prompt):
        width = max(4, min(shutil.get_terminal_size((88, 24)).columns, 120))
        rule = '-' if workspace.plain else '─'
        prefix = '> ' if workspace.plain else '❯ '
        message = [('class:prompt', prefix)]
        if workspace.plain:
            message.insert(0, ('class:frame', rule * (width - 1) + '\n'))
        return session.prompt(message,
                              bottom_toolbar=lambda: _fit(workspace.footer(), width - 1,
                                                          ascii_only=workspace.plain))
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
        '╭─❯'.encode(encoding)
        unicode_ok = True
    except (LookupError, UnicodeError):
        unicode_ok = False
    plain = injected or not unicode_ok or os.environ.get('TERM') == 'dumb'
    color = tty and not injected and not plain and 'NO_COLOR' not in os.environ
    workspace = Workspace(project, output=output, color=color, plain=plain)
    width = max(4, min(shutil.get_terminal_size((88, 24)).columns, 120)) if tty else 88
    # This is already safe, trusted, rendered text; preserve its optional color.
    print(render_welcome(workspace.project, width=width, plain=plain, color=color), file=output)
    reader = input_fn or (None if plain else _enhanced_prompt(workspace))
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
