"""PC additions to the Xbox 360 main menu (guis/mainmenu.gui, from widemenu.gui).

EXIT GAME: a sixth bar under EXTRAS. Its label copies every animation the 360
gives EXTRAS (the only label that exists on the main menu alone), and its bar
shows while the label does. It asks through the pause menu's quit box, with
its own question, and Yes quits the game out of a level.
"""
import re

EXIT_GAME_TEXT = '#str_239900'
EXIT_CONFIRM_TEXT = '#str_239901'
STRINGS = {EXIT_GAME_TEXT: 'EXIT GAME', EXIT_CONFIRM_TEXT: 'Exit Prey and return to the desktop?'}

# Bar 5 is at 211,362 in MenuBars (110,5); the labels' MainMenu is at 113,32.
BAR6_POS = (257, 367)
OPTION6RECT = '276,379,500,24'


def block(text, name, start=0):
    """(begin, end) of `windowDef name { ... }`, end past the closing brace."""
    m = re.compile(r'windowDef\s+%s\s*\n' % re.escape(name)).search(text, start)
    if not m:
        raise KeyError(name)
    i = text.index('{', m.end() - 1)
    depth = 0
    for j in range(i, len(text)):
        c = text[j]
        if c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                line_start = text.rfind('\n', 0, m.start()) + 1
                return line_start, j + 1
    raise ValueError('unbalanced ' + name)


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('expected one %r, found %d' % (old, text.count(old)))
    return text.replace(old, new)


def exit_game(text):
    # The label's rect.
    text = replace_once(text, '#define OPTION5RECT\t227,347,500,24',
                        '#define OPTION5RECT\t227,347,500,24\n#define OPTION6RECT\t' + OPTION6RECT)

    # Every animation of EXTRAS, outside its own window, plays on EXIT GAME too.
    a, b = block(text, 'Extras')
    lines = text[:a].split('\n')
    out = []
    for line in lines:
        out.append(line)
        if '"Extras::' in line:
            out.append(line.replace('"Extras::', '"ExitGame::'))
    head = '\n'.join(out)
    tail_lines = []
    for line in text[b:].split('\n'):
        tail_lines.append(line)
        if '"Extras::' in line:
            tail_lines.append(line.replace('"Extras::', '"ExitGame::'))
    extras = text[a:b]
    text = head + extras + '\n'.join(tail_lines)

    # EXTRAS leads down to it.
    a, b = block(text, 'Extras')
    extras = text[a:b]
    extras2 = replace_once(extras, '\t\t\t\t\tonPadUp {', '\t\t\t\t\tonPadDown {\n\t\t\t\t\t\tset "cmd" "play Venom_MenUp";\n'
                           '\t\t\t\t\t\tsetFocus "ExitGame";\n\t\t\t\t\t}\n\n\t\t\t\t\tonPadUp {')
    exit_win = extras.replace('Extras', 'ExitGame').replace('MenuBar5H', 'MenuBar6H')
    exit_win = replace_once(exit_win, 'OPTION5RECT', 'OPTION6RECT')
    exit_win = replace_once(exit_win, '"#str_16055"', '"%s"' % EXIT_GAME_TEXT)
    exit_win = replace_once(exit_win, 'setFocus "Options";', 'setFocus "Extras";')
    exit_win = re.sub(r'\n\t*onNamedEvent "connection\w+" \{[^}]*\}', '', exit_win)
    exit_win = re.sub(r'onAction \{[^}]*\}', 'onAction {\n'
                      '\t\t\t\t\t\tset "cmd" "play Venom_Sel";\n'
                      '\t\t\t\t\t\tsetFocus "NullWindow";\n'
                      '\t\t\t\t\t\tset "QuitConfirmMessage::visible" "0";\n'
                      '\t\t\t\t\t\tset "ExitConfirmMessage::visible" "1";\n'
                      '\t\t\t\t\t\tset "QuitConfirmBox::visible" "1";\n'
                      '\t\t\t\t\t\tsetFocus "QuitConfirmNo";\n'
                      '\t\t\t\t\t}', exit_win, count=1)
    text = text[:a] + extras2 + '\n' + exit_win + text[b:]

    # Its bar: bar 5's, a row lower, showing while the labels do. It stands
    # in the labels' window, before EXIT GAME's, so it draws under it and can
    # read EXTRAS's alpha (a window defined later would be a forward reference,
    # whose vector component the parser drops).
    a, b = block(text, 'MenuBar5')
    bar = text[a:b].replace('MenuBar5', 'MenuBar6')
    bar = replace_once(bar, 'rect\t211,362,550,40', 'rect\t%d,%d,550,40' % BAR6_POS)
    alpha = '("Extras::forecolor"[3])'
    bar = bar.replace('visible\t1', 'visible\t("Extras::forecolor"[3] > 0.02)', 1)
    for part in ('MenuBar6L', 'MenuBar6M', 'MenuBar6R'):
        pa, pb = block(bar, part)
        piece = re.sub(r'matcolor\t1,1,1,1', 'matcolor\t1,1,1,' + alpha, bar[pa:pb], count=1)
        bar = bar[:pa] + piece + bar[pb:]
    a, b = block(text, 'ExitGame')
    text = text[:a] + bar + '\n' + text[a:]

    # The quit box asks its question; Yes quits out of a level, No returns to
    # whichever item opened it.
    a, b = block(text, 'QuitConfirmMessage')
    msg = text[a:b]
    exit_msg = msg.replace('QuitConfirmMessage', 'ExitConfirmMessage').replace('"#str_16066"', '"%s"' % EXIT_CONFIRM_TEXT)
    exit_msg = exit_msg.replace('visible\t\t1', 'visible\t\t0', 1)
    text = text[:b] + '\n' + exit_msg + text[b:]

    a, b = block(text, 'QuitConfirmYes')
    yes = replace_once(text[a:b], 'setFocus "nullWindow";\n\t\t\t\t\t\t\tresetTime "QuitGame" "0";',
                       'if ("gui::ingame" == 0) {\n\t\t\t\t\t\t\t\tset "cmd" "quit";\n\t\t\t\t\t\t\t} else {\n'
                       '\t\t\t\t\t\t\t\tsetFocus "nullWindow";\n\t\t\t\t\t\t\t\tresetTime "QuitGame" "0";\n\t\t\t\t\t\t\t}')
    text = text[:a] + yes + text[b:]
    a, b = block(text, 'QuitConfirmNo')
    no = replace_once(text[a:b], 'SetFocus "QuitGame";',
                      'if ("gui::ingame" == 0) {\n\t\t\t\t\t\t\t\tsetFocus "ExitGame";\n\t\t\t\t\t\t\t} else {\n'
                      '\t\t\t\t\t\t\t\tsetFocus "QuitGame";\n\t\t\t\t\t\t\t}')
    text = text[:a] + no + text[b:]

    a, b = block(text, 'QuitGame')
    quit_item = replace_once(text[a:b], 'set "QuitConfirmBox::visible" "1";',
                             'set "QuitConfirmMessage::visible" "1";\n\t\t\t\t\t\tset "ExitConfirmMessage::visible" "0";\n'
                             '\t\t\t\t\t\tset "QuitConfirmBox::visible" "1";')
    return text[:a] + quit_item + text[b:]


def patch_gui(name, text):
    if name == 'mainmenu.gui':
        nl = '\r\n' in text
        text = exit_game(text.replace('\r\n', '\n'))
        if nl:
            text = text.replace('\n', '\r\n')
    return text
