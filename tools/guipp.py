"""Resolve the Venom (Xbox 360) .gui preprocessor directives.

#localise LANG_X ... [#else ...] (#unlocalise | #endif)
    kept only when LANG_X is the target language.
#venom_demo N ... [#else ...] (#venom_demoend | #endif)
    kept only when N matches the demo flag (0 = retail).
Stock directives (#if/#ifdef/#ifndef/#else/#endif/#define) pass through.
"""
import re

_dir = re.compile(r'^\s*#\s*(\w+)\b\s*(.*)$')


def preprocess(text, lang='LANG_ENGLISH', demo=False):
    out = []
    stack = []  # entries: ['std'] or ['venom', active]

    def emitting():
        return all(f[1] for f in stack if f[0] == 'venom')

    for line in text.splitlines(keepends=True):
        m = _dir.match(line)
        if m:
            d, arg = m.group(1).lower(), m.group(2).strip()
            arg = arg.split('//')[0].strip()
            if d == 'localise':
                stack.append(['venom', arg == lang])
                continue
            if d == 'venom_demo':
                want = int(arg or '0') != 0
                stack.append(['venom', want == demo])
                continue
            if d in ('unlocalise', 'venom_demoend'):
                assert stack and stack[-1][0] == 'venom', line
                stack.pop()
                continue
            if d in ('if', 'ifdef', 'ifndef'):
                stack.append(['std'])
            elif d == 'else':
                if stack and stack[-1][0] == 'venom':
                    stack[-1][1] = not stack[-1][1]
                    continue
            elif d == 'endif':
                if stack and stack[-1][0] == 'venom':
                    stack.pop()
                    continue
                if stack:
                    stack.pop()
        if emitting():
            out.append(line)
    assert not [f for f in stack if f[0] == 'venom'], 'unterminated venom block'
    return ''.join(out)
