"""PC additions to the Xbox 360 main menu (guis/mainmenu.gui, from widemenu.gui).

EXIT GAME (bottom left) and MODS (bottom right): bars under the talon, reached
down from EXTRAS. Their labels copy every animation the 360 gives EXTRAS (the
only label that exists on the main menu alone), and their bars show while the
labels do. EXIT GAME asks through the pause menu's quit box, with its own
question, and Yes quits the game out of a level. MODS opens a box like the quit
box that steps through Prey and the installed mods and loads one.
"""
import re

EXIT_GAME_TEXT = '#str_239900'
EXIT_CONFIRM_TEXT = '#str_239901'
MODS_TEXT = '#str_239902'
LOAD_TEXT = '#str_239903'
BACK_TEXT = '#str_239904'
# the controller pages' name for _impulse25, which throws a crawler grenade here;
# the 360 called it FREE LOOK (the engine reads this id)
GRENADE_TEXT = '#str_239905'
# names for openPR06's own controller bindings on the controller pages
# (the engine reads these ids)
SPRINT_TEXT = '#str_239906'
CENTER_VIEW_TEXT = '#str_239907'
WEAPON_WHEEL_TEXT = '#str_239908'
STRINGS = {EXIT_GAME_TEXT: 'EXIT GAME', EXIT_CONFIRM_TEXT: 'Exit Prey and return to the desktop?',
           MODS_TEXT: 'MODS', LOAD_TEXT: 'LOAD', BACK_TEXT: 'BACK', GRENADE_TEXT: 'GRENADE',
           SPRINT_TEXT: 'SPRINT', CENTER_VIEW_TEXT: 'CENTER VIEW', WEAPON_WHEEL_TEXT: 'WEAPON WHEEL'}

# The labels' window, MainMenu, sits at 113,32 on the 853x480 canvas; these are
# in its units. A label sits 19,12 into its bar, as the talon's do.
EXTRA_ITEMS = (
    # name, bar, label text, bar position, middle width
    ('ExitGame', 'MenuBar6', EXIT_GAME_TEXT, (-89, 398), 140),
    ('Mods', 'MenuBar7', MODS_TEXT, (555, 398), 80),
)

FADE_RE = re.compile(r'(transition|set)\s+"Extras::forecolor"\s+("[^"]*"|\w+)(?:\s+("[^"]*"|\w+)\s+("[^"]*"|\w+))?')


def bar_fade(line, defines):
    """The bar's matcolor lines for a line that sets or fades EXTRAS's colour."""
    m = FADE_RE.search(line)
    if not m:
        return []

    def alpha(value):
        value = defines.get(value, value).strip('"').replace(',', ' ').split()
        return value[3]
    indent = line[:len(line) - len(line.lstrip())]
    out = []
    for part in [bar + piece for _n, bar, _t, _p, _w in EXTRA_ITEMS for piece in 'LMR']:
        rgb = '1 1 1'
        if m.group(1) == 'set':
            out.append('%sset "%s::matcolor" "%s %s";' % (indent, part, rgb, alpha(m.group(2))))
        else:
            out.append('%stransition "%s::matcolor" "%s %s" "%s %s" %s;' % (
                indent, part, rgb, alpha(m.group(2)), rgb, alpha(m.group(3)), m.group(4)))
    return out


def block(text, name, start=0):
    """(begin, end) of `windowDef name { ... }`, end past the closing brace."""
    m = re.compile(r'(?:windowDef|choiceDef|sliderDef|editDef|listDef)\s+%s\s*\n' % re.escape(name)).search(text, start)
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


def bar_window(text, bar, pos, middle):
    """Bar 5's windows as bar `bar` at `pos`, `middle` units between its caps."""
    a, b = block(text, 'MenuBar5')
    win = text[a:b].replace('MenuBar5', bar)
    win = replace_once(win, 'rect\t211,362,550,40', 'rect\t%d,%d,550,40' % pos)
    mid, right = '40,0,%d,40' % middle, '%d,0,40,40' % (40 + middle)
    for part, rect in ((bar + 'M', mid), (bar + 'R', right), (bar + 'MH', mid), (bar + 'RH', right)):
        pa, pb = block(win, part)
        win = win[:pa] + re.sub(r'rect\t[^\n]*', 'rect\t' + rect, win[pa:pb], count=1) + win[pb:]
    for part in 'LMR':
        pa, pb = block(win, bar + part)
        win = win[:pa] + replace_once(win[pa:pb], 'matcolor\t1,1,1,1', 'matcolor\t1,1,1,0') + win[pb:]
    return win


def item_window(extras, name, bar, label, up, left, right, action):
    """EXTRAS's label window as item `name`."""
    win = extras.replace('Extras', name).replace('MenuBar5H', bar + 'H')
    win = replace_once(win, 'OPTION5RECT', 'OPTION%sRECT' % name.upper())
    win = replace_once(win, '"#str_16055"', '"%s"' % label)
    win = replace_once(win, 'setFocus "Options";', 'setFocus "%s";' % up)
    win = re.sub(r'\n\t*onNamedEvent "connection\w+" \{[^}]*\}', '', win)
    win = re.sub(r'onAction \{[^}]*\}', 'onAction {\n' + ''.join('\t\t\t\t\t\t%s\n' % c for c in action) + '\t\t\t\t\t}', win, count=1)
    side = ''
    for key, target in (('onPadLeft', left), ('onPadRight', right)):
        if target:
            side += ('\t\t\t\t\t%s {\n\t\t\t\t\t\tset "cmd" "play Venom_MenUp";\n'
                     '\t\t\t\t\t\tsetFocus "%s";\n\t\t\t\t\t}\n\n' % (key, target))
    return replace_once(win, '\t\t\t\t\tonPadUp {', side + '\t\t\t\t\tonPadUp {')


def mods_box(text):
    """The quit box as the MODS box: the mod's name, version and author, and
    LOAD and BACK; up and down step through the mods."""
    a, b = block(text, 'QuitConfirmBox')
    box = text[a:b].replace('QuitConfirm', 'ModsConfirm')
    pa, pb = block(box, 'ModsConfirmMessage')
    msg = box[pa:pb]
    lines = []
    for suffix, rect, scale, var in (('Name', '40,12,400,24', '.6', 'venom_modName'),
                                     ('Detail', '40,36,400,20', '.45', 'venom_modDetail'),
                                     ('Pos', '40,54,400,20', '.45', 'venom_modPos')):
        win = msg.replace('ModsConfirmMessage', 'ModsConfirm' + suffix)
        win = re.sub(r'rect\t+[^\n]*', 'rect\t\t' + rect, win, count=1)
        win = replace_once(win, '"#str_16066"', '"gui::%s"' % var)
        win = re.sub(r'textscale\t+[^\n]*', 'textscale\t' + scale, win, count=1)
        lines.append(win)
    box = box[:pa] + '\n'.join(lines) + box[pb:]
    box = replace_once(box, '"#str_16052"', '"%s"' % LOAD_TEXT)
    box = replace_once(box, '"#str_16053"', '"%s"' % BACK_TEXT)
    step = ('\t\t\t\t\t\tonPadUp {\n\t\t\t\t\t\t\tset "cmd" "play Venom_MenUp";\n\t\t\t\t\t\t\tset "cmd" "venom_modsStep -1";\n\t\t\t\t\t\t}\n'
            '\t\t\t\t\t\tonPadDown {\n\t\t\t\t\t\t\tset "cmd" "play Venom_MenUp";\n\t\t\t\t\t\t\tset "cmd" "venom_modsStep 1";\n\t\t\t\t\t\t}\n')
    pa, pb = block(box, 'ModsConfirmYes')
    yes = replace_once(box[pa:pb], 'setFocus "nullWindow";\n\t\t\t\t\t\t\tresetTime "QuitGame" "0";',
                       'set "cmd" "play Venom_Sel";\n\t\t\t\t\t\t\tset "cmd" "venom_modsLoad";')
    yes = replace_once(yes, '\t\t\t\t\t\tonAction {', step + '\t\t\t\t\t\tonAction {')
    box = box[:pa] + yes + box[pb:]
    pa, pb = block(box, 'ModsConfirmNo')
    no = replace_once(box[pa:pb], 'SetFocus "QuitGame";', 'set "cmd" "play Venom_Back";\n\t\t\t\t\t\t\tsetFocus "Mods";')
    no = replace_once(no, '\t\t\t\t\t\tonAction {', step + '\t\t\t\t\t\tonAction {')
    box = box[:pa] + no + box[pb:]
    # The running mod needs no reload: LOAD just closes the box.
    box = box.rstrip('}').rstrip() + ('\n\t\t\t\tonNamedEvent venom_ModsClose {\n'
                                      '\t\t\t\t\tset "ModsConfirmBox::visible" "0";\n'
                                      '\t\t\t\t\tsetFocus "Mods";\n\t\t\t\t}\n\t\t\t}')
    return text[:b] + '\n' + box + text[b:]


def no_secret_level_list(text):
    """The 360's hidden developer LEVEL SELECT, an invisible label above the
    talon, faded in when the mouse hovered it; it stays hidden."""
    a, b = block(text, 'SecretLevelList')
    win = replace_once(text[a:b], '\t\t\t\t\tvisible\t1\n', '\t\t\t\t\tvisible\t0\n')
    return text[:a] + win + text[b:]


def return_from_game(text):
    """Back from a game the 360 menu ran IntroAnim2, which leaves the eye
    without its fur and the screen dark; it plays the opening after Press
    Start instead, ending on the main menu as it first appears."""
    return replace_once(text, '\t\t\tresetTime "Anim_MenuMusic" "0";\n\t\t\tresetTime "IntroAnim2" "0";',
                        '\t\t\tresetTime "Anim_MenuMusic" "0";\n\t\t\tresetTime "IntroAnim" "0";')


# The 360's option rows whose cvars openPR06 names otherwise: window, then
# (old line, new line) pairs within it.
SENSITIVITY = ';'.join('%g' % (v * 175) for v in (0.3, 0.45, 0.6, 0.75, 0.9, 1.05, 1.2, 1.35, 1.5))
PC_SETTINGS = {
    'VibrationOpt': [('cvar\t\t\t"ui_padVibration"', 'cvar\t\t\t"in_joystickRumble"')],
    # openPR06's smart switch, its default, for On
    'AutoWeaponSwitchOpt': [('values\t\t\t"0;1"', 'values\t\t\t"0;2"')],
    'AutocentreOpt': [('cvar\t\t\t"ui_autoCentre"', 'cvar\t\t\t"g_autoCenterView"')],
    # openPR06's standard strength for On
    'AimAssistOpt': [('cvar\t\t\t"ui_aimAssist"', 'cvar\t\t\t"in_aimAssist"'),
                     ('values\t\t\t"0;1"', 'values\t\t\t"0;2"')],
    'InvertAimOpt': [('cvar\t\t\t"ven_AxisLookPitchInvert"', 'cvar\t\t\t"in_joystickInvertLook"'),
                     ('values\t\t\t"1;0"', 'values\t\t\t"0;1"')],
    'ZoomOpt': [('cvar\t\t\t"pm_viewbob"', 'cvar\t\t\t"g_viewBob"')],
    # the 360's look speed scale, at 175 degrees a second for 1.0: its 3 and 5
    # are openPR06's stick speeds without and with always-run
    'XSenseOpt': [('cvar\t\t\t"in_yawspeed"', 'cvar\t\t\t"in_joystickYawSpeed"'),
                  ('values\t\t\t"0.3;0.45;0.6;0.75;0.9;1.05;1.2;1.35;1.5"', 'values\t\t\t"%s"' % SENSITIVITY)],
    'YSenseOpt': [('cvar\t\t\t"in_pitchspeed"', 'cvar\t\t\t"in_joystickPitchSpeed"'),
                  ('values\t\t\t"0.3;0.45;0.6;0.75;0.9;1.05;1.2;1.35;1.5"', 'values\t\t\t"%s"' % SENSITIVITY)],
    # openPR06's dialogue volume is a 0-1 scale
    'VolumeLimiter3': [('cvar    "s_Speechvolume_dB"', 'cvar    "s_dialogueVolume"'),
                       ('low\t\t\t-64', 'low\t\t\t0'), ('high\t\t-4', 'high\t\t1'),
                       ('step\t\t2', 'step\t\t0.0625')],
}


CONFIG_NUMBER_DROP = 24


def config_numbers_unclipped(text):
    """The controller pages' big faint layout number stood above the panel,
    which cut its top off: it moves down onto it, and draws unclipped."""
    for name in ('ButtonConfigNumber', 'ThumbsticksConfigNumber'):
        a, b = block(text, name)
        win, n = re.subn(r'\n([ \t]*)visible\t1\n', lambda m: '\n%svisible\t1\n%snoclip\t1\n' % (m.group(1), m.group(1)),
                        text[a:b], count=1)
        if n != 1:
            raise ValueError('no visible line in %s' % name)
        win = replace_once(win, 'rect\t639,136,104,152', 'rect\t639,%d,104,152' % (136 + CONFIG_NUMBER_DROP))
        text = text[:a] + win + text[b:]
    return text


def pc_settings(text, optional=()):
    """The options the 360 kept in its own cvars write openPR06's."""
    for name, edits in PC_SETTINGS.items():
        if name in optional and not re.search(r'\b\w+Def\s+%s\s*(\{|\n)' % name, text):
            continue
        a, b = block(text, name)
        win = text[a:b]
        for old, new in edits:
            win = replace_once(win, old, new)
        text = text[:a] + win + text[b:]
    return text


def boxes_on_top(text):
    """The quit and MODS boxes move to the end of Menus, their parent, so they
    draw over the main menu's labels, which come after them."""
    moved = []
    for name in ('QuitConfirmBox', 'ModsConfirmBox'):
        a, b = block(text, name)
        moved.append(text[a:b])
        text = text[:a] + text[b:]
    a, b = block(text, 'Menus')
    end = text.rindex('}', a, b)
    return text[:end] + '\n'.join(moved) + '\n\t\t' + text[end:]


def exit_game(text):
    # The labels' rects.
    rects = ''.join('\n#define OPTION%sRECT\t%d,%d,500,24' % (name.upper(), pos[0] + 19, pos[1] + 12)
                    for name, _bar, _t, pos, _w in EXTRA_ITEMS)
    text = replace_once(text, '#define OPTION5RECT\t227,347,500,24', '#define OPTION5RECT\t227,347,500,24' + rects)

    # Every animation of EXTRAS, outside its own window, plays on the new
    # labels too, and fades their bars with it.
    defines = dict(re.findall(r'#define\s+(\w+)\s+("[^"]*")', text))
    a, b = block(text, 'Extras')

    def follow(chunk):
        out = []
        for line in chunk.split('\n'):
            out.append(line)
            if '"Extras::' in line:
                for name, _bar, _t, _p, _w in EXTRA_ITEMS:
                    out.append(line.replace('"Extras::', '"%s::' % name))
                out.extend(bar_fade(line, defines))
        return '\n'.join(out)
    text = follow(text[:a]) + text[a:b] + follow(text[b:])

    # EXTRAS leads down to them; left and right move between them.
    a, b = block(text, 'Extras')
    extras = text[a:b]
    extras2 = replace_once(extras, '\t\t\t\t\tonPadUp {', '\t\t\t\t\tonPadDown {\n\t\t\t\t\t\tset "cmd" "play Venom_MenUp";\n'
                           '\t\t\t\t\t\tsetFocus "ExitGame";\n\t\t\t\t\t}\n\n\t\t\t\t\tonPadUp {')
    exit_win = item_window(extras, 'ExitGame', 'MenuBar6', EXIT_GAME_TEXT, 'Extras', None, 'Mods', (
        'set "cmd" "play Venom_Sel";', 'setFocus "NullWindow";', 'set "QuitConfirmMessage::visible" "0";',
        'set "ExitConfirmMessage::visible" "1";', 'set "QuitConfirmBox::visible" "1";', 'setFocus "QuitConfirmNo";'))
    mods_win = item_window(extras, 'Mods', 'MenuBar7', MODS_TEXT, 'Extras', 'ExitGame', None, (
        'set "cmd" "play Venom_Sel";', 'set "cmd" "venom_modsInit";', 'set "ModsConfirmBox::visible" "1";',
        'setFocus "ModsConfirmYes";'))
    # Their bars stand in the labels' window, before the labels, so they draw
    # under them, with no talon hook.
    bars = ''.join(bar_window(text, bar, pos, w) + '\n' for _n, bar, _t, pos, w in EXTRA_ITEMS)
    text = text[:a] + extras2 + '\n' + bars + exit_win + '\n' + mods_win + text[b:]

    # The bottom corners lie outside the labels' window, which clipped them.
    text = replace_once(text, '\t\t\twindowDef MainMenu\n\t\t\t{\n\t\t\t\trect\t113,32,633,448\n',
                        '\t\t\twindowDef MainMenu\n\t\t\t{\n\t\t\t\trect\t113,32,633,448\n\t\t\t\tnoclip\t1\n')

    text = mods_box(text)
    text = no_secret_level_list(text)
    text = boxes_on_top(text)
    text = return_from_game(text)
    text = pc_settings(text)
    text = config_numbers_unclipped(text)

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


# The 360's multiplayer shots whose frame (a white rim with a grey edge and
# a soft shadow, drawn into each picture) is lifted for the PC-only maps.
FRAMED_SHOTS = ('dmescherload', 'dmescher2load', 'dmroadhouseload', 'dmsalvagewalkload',
                'dmshuttle1load', 'dmsphereload', 'dmwallwalk2load')


def levelshot_frame(shots):
    """The frame the 360 drew into its level shots: its colour (the median of
    the framed shots) and how much of it covers each pixel. The frame's inner
    edge is blended into each picture, so a pixel counts as frame by how
    closely the shots agree, not only when they agree exactly."""
    import os
    from PIL import Image, ImageDraw, ImageFilter
    imgs = [Image.open(os.path.join(shots, n + '.tga')).convert('RGBA') for n in FRAMED_SHOTS]
    w, h = imgs[0].size
    # Only a band along the edge: well inside it, shots that happen to agree
    # (black corners) are picture, not frame. The top rim is opaque, so the
    # canvas border counts as edge too.
    edge = imgs[0].getchannel('A').point(lambda a: 255 if a < 255 else 0)
    ImageDraw.Draw(edge).rectangle((0, 0, w - 1, h - 1), outline=255, width=6)
    band = edge.filter(ImageFilter.MaxFilter(5)).load()
    data = [im.load() for im in imgs]
    colour = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    weight = Image.new('L', (w, h), 0)
    cout, wout = colour.load(), weight.load()
    mid = len(data) // 2
    for y in range(h):
        for x in range(w):
            if not band[x, y]:
                continue
            px = [d[x, y] for d in data]
            cout[x, y] = tuple(sorted(p[c] for p in px)[mid] for c in range(4))
            spread = max(max(p[c] for p in px) - min(p[c] for p in px) for c in range(3))
            wout[x, y] = max(0, min(255, (48 - spread) * 255 // 36))
    return colour, weight


def pc_levelshots(install, out):
    """A 360-style shot (256x256, its corners rounded by the 360 shots' own
    alpha) for every PC multiplayer map thumbnail the 360 has no shot of, so
    every map shows in the create screen's rounded frame."""
    import glob
    import io
    import os
    import zipfile
    from PIL import Image, ImageChops
    shots = os.path.join(out, 'guis', 'assets', 'hawk4', 'levelshots')
    mask = Image.open(os.path.join(shots, 'dmsalvagewalkload.tga')).convert('RGBA').getchannel('A')
    frame = levelshot_frame(shots)
    made = 0
    for pk in sorted(glob.glob(os.path.join(install, '*', '*.pk4'))):
        try:
            z = zipfile.ZipFile(pk)
        except zipfile.BadZipFile:
            continue
        for name in z.namelist():
            low = name.lower()
            if not low.startswith('guis/assets/loading/thumbs/') or not low.endswith('.tga'):
                continue
            base = os.path.splitext(os.path.basename(low))[0]
            dest = os.path.join(shots, base + 'load.tga')
            if os.path.exists(dest):
                continue
            img = Image.open(io.BytesIO(z.read(name))).convert('RGBA').resize(mask.size, Image.LANCZOS)
            img.putalpha(ImageChops.multiply(img.getchannel('A'), mask))
            img = Image.composite(frame[0], img, frame[1])
            img.save(dest, compression=None)
            made += 1
    return made


def patch_material(name, text):
    return text


def restart_quit_box(text):
    """The Game Over screen's quit box covers RESTART LEVEL and LOAD LAST SAVE
    but for the gap between YES and NO, where LAST showed through its glass:
    the two labels hide while it is up."""
    a, b = block(text, 'QuitGame')
    win = replace_once(text[a:b], '\t\t\t\tset "QuitConfirmBox::visible" "1";\n',
                       '\t\t\t\tset "QuitConfirmBox::visible" "1";\n'
                       '\t\t\t\tset "RestartLevel::visible" "0";\n\t\t\t\tset "LoadGame::visible" "0";\n')
    text = text[:a] + win + text[b:]
    a, b = block(text, 'QuitConfirmNo')
    win = replace_once(text[a:b], '\t\t\t\t\tset "QuitConfirmBox::visible" "0";\n',
                       '\t\t\t\t\tset "QuitConfirmBox::visible" "0";\n'
                       '\t\t\t\t\tset "RestartLevel::visible" "1";\n\t\t\t\t\tset "LoadGame::visible" "1";\n')
    return text[:a] + win + text[b:]


def no_marketplace(text):
    """Extras' MARKETPLACE (the 360's downloadable content) has nothing to
    open on PC: it stays grey, as the 360 showed it without a storage device,
    and up and down step over it. Choosing it showed an Xbox Live box whose
    OK gave the focus to the main menu, still hidden behind Extras."""
    text, n = re.subn(r'if \("gui::storageLocked" == 2\) \{(\s*transition "DownloadableContent::)',
                      r'if ("gui::marketplace" == 1) {\1', text)
    assert n >= 5, n
    a, b = block(text, 'ConceptArt')
    win = replace_once(text[a:b], 'setFocus "DownloadableContent";', 'setFocus "Credits";')
    text = text[:a] + win + text[b:]
    a, b = block(text, 'Credits')
    win = replace_once(text[a:b], 'setFocus "DownloadableContent";', 'setFocus "ConceptArt";')
    text = text[:a] + win + text[b:]
    # The credits closed only on A; B (Esc) closes them too.
    a, b = block(text, 'CreditsFocus')
    win = replace_once(text[a:b], '\t\t\t\tonAction {\n\t\t\t\t\tresetTime\t"AnimCreditsOut" "0";\n\t\t\t\t}\n',
                       '\t\t\t\tonAction {\n\t\t\t\t\tresetTime\t"AnimCreditsOut" "0";\n\t\t\t\t}\n'
                       '\t\t\t\tonPadCancel {\n\t\t\t\t\tset "cmd" "play Venom_Back";\n\t\t\t\t\tresetTime\t"AnimCreditsOut" "0";\n\t\t\t\t}\n')
    return text[:a] + win + text[b:]


def live_pc(text):
    """XBOX LIVE opens openPR06's internet play. RANKED MATCH and STATISTICS
    (Xbox Live's rankings and leaderboards) have nothing on PC: they stay
    grey and up and down step over them."""
    def grey(m):
        return m.group(0).replace('"1 1 1 1"', '".5 .5 .5 1"')
    text, n = re.subn(r'(?:transition|set) "(?:RankedMatch|Statistics)::forecolor"[^\n]*', grey, text)
    assert n >= 20, n
    # No gamer cards on PC: the join list's X prompt never shows.
    for name in ('HostGamercardGraphic', 'HostGamercardText'):
        a, b = block(text, name)
        win = replace_once(text[a:b], '\tvisible\t1\n', '\tvisible\t0\n')
        text = text[:a] + win + text[b:]
    a, b = block(text, 'StandardMatch')
    win = replace_once(text[a:b], 'setFocus "RankedMatch";', 'setFocus "LiveSettings";')
    text = text[:a] + win + text[b:]
    a, b = block(text, 'LiveSettings')
    win = replace_once(text[a:b], 'setFocus "Statistics";', 'setFocus "StandardMatch";')
    return text[:a] + win + text[b:]


def mp_menu(text):
    """The in-match menu: its options write openPR06's cvars as the main
    menu's do, and its player list heads with the PC's "Name", not
    GAMERTAG."""
    text = pc_settings(text, optional=('AutocentreOpt',))
    text = config_numbers_unclipped(text)
    return replace_once(text, '"#str_16011"', '"#str_20128"')


def patch_gui(name, text):
    patches = {'mainmenu.gui': lambda t: live_pc(no_marketplace(exit_game(t))), 'venom_map/wrestart.gui': restart_quit_box,
               'mpmain.gui': mp_menu}
    if name in patches:
        nl = '\r\n' in text
        text = patches[name](text.replace('\r\n', '\n'))
        if nl:
            text = text.replace('\n', '\r\n')
    return text

