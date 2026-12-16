"""Build the x360menu mod content from an Xbox 360 Prey dump.

usage: python -I x360_extract.py <preyxbox dir> <mod out dir> <openPR06 install dir>

<preyxbox dir> holds default.xex and Base/Paks/*.BPak*. Nothing from the
dump is committed; this script regenerates the mod's content each time.
The install's string tables decide which 360 strings the mod adds: only ids
the PC game lacks, so key names and HUD text keep their PC wording.
"""
import os
import re
import subprocess
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpak  # noqa: E402
import gbg  # noqa: E402
import guipp  # noqa: E402
import ppm
import menu_patches  # noqa: E402

GUIS = ['mainmenu.gui', 'mpmain.gui', 'msg.gui', 'netmenu.gui', 'scoreboard.gui',
        'venom_map/loading.gui', 'venom_map/wloading.gui',
        'venom_map/restart.gui', 'venom_map/wrestart.gui']
GUI_FRAGMENT_DIRS = ['guis/mainmenu/']
TEXTURE_PREFIXES = ['guis/assets/hawk', 'guis/assets/loading', 'guis/assets/menu',
                    'guis/assets/help', 'fonts/english/menu', 'fonts/english/quinta']
MATERIAL_FILES = ['materials/hawk.mtr']
SOUND_SHADERS = ['sound/hawk4.sndshd']
SOUND_PREFIXES = ['sound/guis/hawk4/']
STRINGS = 'strings/english001.lang'
MOD_JSON = '''{
  "name": "Xbox 360 Menu",
  "version": "0.1.0",
  "releaseDate": "2026-12-15",
  "website": "https://github.com/themuffinator/openPR06",
  "author": "local build",
  "requiredopenPR06Version": "0.16.0"
}
'''
WIDE_LAYOUTS = {'mainmenu.gui': 'widemenu.gui', 'venom_map/loading.gui': 'venom_map/wloading.gui',
                'venom_map/restart.gui': 'venom_map/wrestart.gui'}
MODEL_RE = re.compile(r'model\s+"([^"]+\.ase)"', re.I)


class Dump:
    def __init__(self, root):
        self.files = {}
        self.paks = {}
        paks = os.path.join(root, 'Base', 'Paks')
        for r, _, fs in os.walk(paks):
            for f in sorted(fs):
                if '.bpak' not in f.lower():
                    continue
                p = os.path.join(r, f)
                d, dirsize, n, h, _, ents = bpak.parse(p)
                self.paks[p] = d
                for name, size, off, _flag in ents:
                    rel = name.split(':\\', 1)[-1].replace('\\', '/')
                    if rel.lower().startswith('base/'):
                        rel = rel[5:]
                    # first occurrence wins; duplicates across level paks are copies
                    self.files.setdefault(rel.lower(), (rel, p, dirsize + off, size))

    def names(self, prefix):
        prefix = prefix.lower()
        return [k for k in self.files if k.startswith(prefix)]

    def read(self, key):
        rel, p, off, size = self.files[key.lower()]
        return self.paks[p][off:off + size]

    def realname(self, key):
        return self.files[key.lower()][0]


# The 360 bitmap fonts take their own names, so openPR06's TrueType faces for
# fonts/menu and fonts/quinta (r_useTrueTypeFonts) do not stand in for them.
FONT_RENAMES = {'fonts/english/menu/': 'fonts/english/x360menu/',
                'fonts/english/quinta/': 'fonts/english/x360quinta/'}
GUI_FONT_RENAMES = {'"fonts/menu"': '"fonts/x360menu"', '"fonts/quinta"': '"fonts/x360quinta"'}


def font_dir(rel):
    for a, b in FONT_RENAMES.items():
        if rel.startswith(a):
            return b + rel[len(a):]
    return rel


def gui_text(text):
    text = guipp.preprocess(text, lang='LANG_ENGLISH', demo=False)
    for a, b in GUI_FONT_RENAMES.items():
        text = re.sub(re.escape(a), b, text, flags=re.I)
    return text


def write(out, rel, data):
    path = os.path.join(out, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)


def convert_textures(dump, out):
    n = 0
    for key in sorted(dump.files):
        if not key.startswith('gbg/') or not key.endswith('.gbg'):
            continue
        rel = key[4:-4]
        if not any(rel.startswith(p) for p in TEXTURE_PREFIXES):
            continue
        img, _info = gbg.load_bytes(dump.read(key))
        path = os.path.join(out, font_dir(rel) + '.tga')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        img.save(path, compression=None)
        n += 1
    return n


def convert_sounds(dump, out, ffmpeg):
    n = 0
    for prefix in SOUND_PREFIXES:
        for key in dump.names(prefix):
            if not key.endswith('.xma'):
                continue
            src = os.path.join(out, '_tmp.xma')
            write(out, '_tmp.xma', dump.read(key))
            dst = os.path.join(out, key[:-4] + '.wav')
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            subprocess.run([ffmpeg, '-hide_banner', '-loglevel', 'error', '-y', '-i', src,
                            '-c:a', 'pcm_s16le', dst], check=True)
            os.remove(src)
            n += 1
    for key in SOUND_SHADERS:
        write(out, key, dump.read(key))
    return n


STRING_RE = re.compile(r'^\s*"(#str_\d+)"\s*"((?:[^"\\]|\\.)*)"', re.M)
# The 360 strings name pad buttons with 0xA3 and the registerButton index.
PAD_GLYPH_TEXT = ['A', 'B', 'X', 'Y', 'LT', 'RT', 'LB', 'RB', 'LS', 'RS']


def pc_string_ids(install):
    ids = set()
    for sub in ('base', 'basepr'):
        d = os.path.join(install, sub)
        for f in sorted(os.listdir(d)):
            if not f.lower().endswith('.pk4'):
                continue
            with zipfile.ZipFile(os.path.join(d, f)) as z:
                for n in z.namelist():
                    if n.lower().startswith('strings/english') and n.lower().endswith('.lang'):
                        ids.update(m.group(1) for m in STRING_RE.finditer(z.read(n).decode('latin1')))
    return ids


def x360_strings(text, skip):
    out = ['// Xbox 360 menu strings the PC game lacks (generated by x360_extract.py)', '{']
    for m in STRING_RE.finditer(text):
        sid, val = m.group(1), m.group(2)
        if sid in skip:
            continue
        val = re.sub('\xa3([0-9])', lambda g: '[' + PAD_GLYPH_TEXT[int(g.group(1))] + ']', val)
        out.append('\t"%s"\t"%s"' % (sid, val))
    for sid, val in menu_patches.STRINGS.items():
        out.append('\t"%s"\t"%s"' % (sid, val))
    out.append('}')
    return '\n'.join(out) + '\n'


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    dump = Dump(sys.argv[1])
    out = sys.argv[2]
    ffmpeg = os.environ.get('FFMPEG', 'ffmpeg')

    print('textures', convert_textures(dump, out))
    print('sounds', convert_sounds(dump, out, ffmpeg))
    for key in MATERIAL_FILES:
        write(out, key, dump.read(key))
    for key in dump.names('fonts/english/menu/') + dump.names('fonts/english/quinta/'):
        if key.endswith('.dat'):
            write(out, font_dir(key), dump.read(key))

    strings = x360_strings(dump.read(STRINGS).decode('latin1'), pc_string_ids(sys.argv[3]))
    write(out, 'strings/english_x360menu.lang', strings.encode('latin1'))

    models = set()
    for g in GUIS:
        key = 'guis/' + g
        # The 360 loaded the 16:9 layouts (widemenu, w*.gui) on a widescreen
        # set, as every PC display now is.
        src = WIDE_LAYOUTS.get(g, g)
        text = dump.read('guis/' + src).decode('latin1')
        models.update(m.group(1).lower() for m in MODEL_RE.finditer(text))
        write(out, key, menu_patches.patch_gui(g, gui_text(text)).encode('latin1'))
    for d in GUI_FRAGMENT_DIRS:
        for key in dump.names(d):
            text = dump.read(key).decode('latin1')
            write(out, dump.realname(key).lower(), gui_text(text).encode('latin1'))
    for m in sorted(models):
        key = 'ppm/' + m[:-4] + '_ase.ppm'
        if key not in dump.files:
            print('missing model', m)
            continue
        write(out, m, ppm.to_ase(*ppm.parse(dump.read(key))).encode('latin1'))
    print('models', len(models))
    write(out, 'mod.json', MOD_JSON.encode())
    tests = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests')
    for f in sorted(os.listdir(tests)) if os.path.isdir(tests) else []:
        if f.endswith('.cfg'):
            with open(os.path.join(tests, f), 'rb') as src:
                write(out, 'x360test_' + f, src.read())
    print('done')


if __name__ == '__main__':
    main()
