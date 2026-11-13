"""Conservative C entry/service edits, preserving original file bytes elsewhere.

This is deliberately not a C compiler. Conditional function bodies, macros and
ambiguous anchors are rejected; the caller can choose a supported source site.
"""
import re


class SourceEditError(ValueError):
    pass


def masked_source(text):
    pattern = r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\''
    return re.sub(pattern, lambda m: ''.join('\n' if c == '\n' else ' ' for c in m[0]), text)


def _closing(code, start):
    depth = 1
    for pos in range(start + 1, len(code)):
        depth += (code[pos] == '{') - (code[pos] == '}')
        if depth == 0:
            return pos
    raise SourceEditError('Unbalanced function body')


def _conditional_definition(code, position):
    depth = 0
    for directive in re.finditer(r'(?m)^[ \t]*#[ \t]*(if|ifdef|ifndef|else|elif|endif)\b', code[:position]):
        kind = directive[1]
        if kind in ('if', 'ifdef', 'ifndef'):
            depth += 1
        elif kind == 'endif':
            depth -= 1
        if depth < 0 or (kind in ('else', 'elif') and depth == 0):
            raise SourceEditError('Unbalanced preprocessor condition before function anchor')
    return depth != 0


def _unconditional_statement(code, begin, position):
    """A conservative boundary check, rather than a C control-flow parser."""
    prefix = code[begin + 1:position].rstrip()
    if prefix.count('{') != prefix.count('}') or (prefix and prefix[-1] not in ';}'):
        raise SourceEditError('Anchor must be an unconditional top-level statement; conditional, loop and label sites require manual integration')


def function_body(text, name):
    if not re.fullmatch(r'[A-Za-z_]\w*', name):
        raise SourceEditError('Function anchor must be a C identifier')
    code = masked_source(text)
    matches = list(re.finditer(r'\b' + re.escape(name) + r'\s*\([^;{}]*\)\s*\{', code))
    if len(matches) != 1:
        raise SourceEditError(f'Need one unique definition of {name}; found {len(matches)}')
    if _conditional_definition(code, matches[0].start()):
        raise SourceEditError(f'Conditional definition of {name} requires an explicitly supported integration site')
    start = matches[0].end() - 1
    end = _closing(code, start)
    if re.search(r'^\s*#\s*(if|ifdef|ifndef|else|elif|endif)\b', code[start:end], re.M):
        raise SourceEditError(f'Conditional body in {name} requires an explicit supported integration site')
    return code, start, end


def instrument_source(data, *, init_after, service_function, init_function='main'):
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError as error:
        raise SourceEditError('Entry source must be UTF-8') from error
    # C removes these before tokenizing comments/strings. Refuse this uncommon
    # entry-source form rather than analyzing a different program than C does.
    if re.search(r'\\\r?\n', text):
        raise SourceEditError('Line-spliced entry source requires manual integration')
    code = masked_source(text)
    if re.search(r'\brtostwin_(?:init|start|poll|integration_init|integration_service)\s*\(', code):
        raise SourceEditError('Existing RTOSTwin integration found; inspect it instead of adding a second instance')
    if not re.fullmatch(r'[A-Za-z_]\w*', init_after):
        raise SourceEditError('Startup call anchor must be a C identifier')
    code, begin, end = function_body(text, init_function)
    calls = list(re.finditer(r'\b' + re.escape(init_after) + r'\s*\(', code[begin:end]))
    if len(calls) != 1:
        raise SourceEditError(f'Need one unique startup call {init_after} in {init_function}; found {len(calls)}')
    call = begin + calls[0].start()
    line_start = text.rfind('\n', 0, call) + 1
    line_end = text.find('\n', call)
    if line_end < 0:
        raise SourceEditError('Startup anchor needs its own complete source line')
    statement = code[line_start:line_end].strip()
    # A wrapper/macro may omit its argument entirely (for example a disabled
    # assertion), and short-circuit/ternary expressions can skip startup.
    direct_call = r'(?:\(\s*void\s*\)\s*)?' + re.escape(init_after) + r'\s*\([^;{}]*\)\s*;'
    if not re.fullmatch(direct_call, statement):
        raise SourceEditError('Startup anchor must be an unconditional call statement on its own line')
    _unconditional_statement(code, begin, line_start)
    prefix = re.match(r'[ \t]*', text[line_start:])[0]
    newline = '\r\n' if '\r\n' in text else '\n'
    edits = [(line_end + 1, prefix + '(void)rtostwin_integration_init();' + newline)]
    code, begin, end = function_body(text, service_function)
    loops = []
    depth = 0
    for match in re.finditer(r'\b(?:while\s*\(\s*(?:1|true)\s*\)|for\s*\(\s*;\s*;\s*\))\s*\{', code[begin + 1:end]):
        pos = begin + 1 + match.start()
        preceding = code[begin + 1:pos]
        depth = preceding.count('{') - preceding.count('}')
        if depth == 0:
            _unconditional_statement(code, begin, pos)
            loops.append(begin + 1 + match.end())
    if len(loops) != 1:
        raise SourceEditError(f'Need one unique top-level forever loop in {service_function}; found {len(loops)}')
    pos = loops[0]
    if code[pos:text.find('\n', pos) if '\n' in text[pos:] else end].strip():
        raise SourceEditError('Service loop opening brace must end its line')
    loop_line = text.rfind('\n', 0, pos) + 1
    indent = re.match(r'[ \t]*', text[loop_line:])[0] + '    '
    insertion = text.find('\n', pos) + 1
    edits.append((insertion, indent + 'rtostwin_integration_service();' + newline))
    for pos, content in sorted(edits, reverse=True):
        text = text[:pos] + content + text[pos:]
    text = '#include "rtostwin_integration.h"' + newline + text
    return text.encode('utf-8')
