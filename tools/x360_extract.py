"""Build the x360menu mod content from an Xbox 360 Prey dump.

usage: python -I x360_extract.py <source> <mod out dir> <openPR06 install dir> [--save-sources <dir>]

<source> is either an Xbox 360 Prey dump (its Base/Paks/*.BPak*) or the
repository's x360src folder: the dump's files that the menu uses, as they are
in the paks. --save-sources copies every dump file this run reads into <dir>,
which is how x360src is made. The mod's content is generated, never edited.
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

# In-game multiplayer takes the 360's menu (mpmain). The scoreboard, chat
# line, HUD and connecting screen stay the PC's: the 360's scoreboard is the
# retail one, which lists eight players a team where openPR06's lists all.
GUIS = ['mainmenu.gui', 'msg.gui', 'mpmain.gui',
        'venom_map/loading.gui', 'venom_map/wloading.gui',
        'venom_map/restart.gui', 'venom_map/wrestart.gui']
GUI_FRAGMENT_DIRS = ['guis/mainmenu/']
TEXTURE_PREFIXES = ['guis/assets/hawk', 'guis/assets/loading', 'guis/assets/menu',
                    'guis/assets/help', 'fonts/english/menu', 'fonts/english/quinta']
# Textures the engine names at run time, so no GUI spells them out.
DYNAMIC_TEXTURES = ['guis/assets/hawk4/concept/', 'guis/assets/hawk4/levelshots/',
                    'guis/assets/hawk4/loading/', 'guis/assets/menu/players/', 'fonts/']
MATERIAL_FILES = ['materials/hawk.mtr']
SOUND_SHADERS = ['sound/hawk4.sndshd']
SOUND_PREFIXES = ['sound/guis/hawk4/']
STRINGS = 'strings/english001.lang'
LOADING_TIPS = 'guis/venom_map/loading.txt'
MOD_JSON = '''{
  "name": "Xbox 360 Menu",
  "version": "0.1.0",
  "releaseDate": "2026-12-16",
  "website": "https://github.com/Zekken01/openpr06-x360menu",
  "author": "Zekken01",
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
        self.used = set()
        paks = os.path.join(root, 'Base', 'Paks')
        if not os.path.isdir(paks):
            # an extracted source folder: its files keep their pak paths
            for r, _, fs in os.walk(root):
                for f in sorted(fs):
                    p = os.path.join(r, f)
                    rel = os.path.relpath(p, root).replace('\\', '/')
                    self.files[rel.lower()] = (rel, p, None, None)
            return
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
        self.used.add(key.lower())
        if off is None:
            with open(p, 'rb') as f:
                return f.read()
        return self.paks[p][off:off + size]

    def save_used(self, dest):
        for key in sorted(self.used):
            write(dest, self.realname(key), self.read(key))
        return len(self.used)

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


def convert_textures(dump, out, used_text):
    """Every texture the menu's GUIs, materials and sound shaders name (by
    file name, so a material's own path counts), and those under
    DYNAMIC_TEXTURES."""
    n = 0
    for key in sorted(dump.files):
        if not key.startswith('gbg/') or not key.endswith('.gbg'):
            continue
        rel = key[4:-4]
        if not any(rel.startswith(p) for p in TEXTURE_PREFIXES):
            continue
        if not any(rel.startswith(p) for p in DYNAMIC_TEXTURES) and rel.rsplit('/', 1)[-1] not in used_text:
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
        # the engine draws ^ixaN with the 360's art for registerButton N
        val = re.sub('\xa3([0-9])', lambda g: '^ixa' + g.group(1), val)
        out.append('\t"%s"\t"%s"' % (sid, val))
    for sid, val in menu_patches.STRINGS.items():
        out.append('\t"%s"\t"%s"' % (sid, val))
    out.append('}')
    return '\n'.join(out) + '\n'


def pack_pk4(out):
    """Everything the mod reads goes in one pak000.pk4 and leaves the folder.
    A pure server lists a pk4 (a client in pure mode refuses loose files, so
    the menus failed to load after joining one); the same build's pk4 has the
    same checksum on the server and the client: its entries are sorted and
    dated alike."""
    names = []
    for root, _dirs, files in os.walk(out):
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), out).replace('\\', '/')
            if rel != 'pak000.pk4':
                names.append(rel)
    names.sort()
    with zipfile.ZipFile(os.path.join(out, 'pak000.pk4'), 'w', zipfile.ZIP_DEFLATED) as z:
        for rel in names:
            info = zipfile.ZipInfo(rel, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(os.path.join(out, rel), 'rb') as f:
                z.writestr(info, f.read())
    for rel in names:
        os.remove(os.path.join(out, rel))
    for root, dirs, _files in os.walk(out, topdown=False):
        for d in dirs:
            path = os.path.join(root, d)
            if not os.listdir(path):
                os.rmdir(path)
    return len(names)


def main():
    save = None
    if len(sys.argv) == 6 and sys.argv[4] == '--save-sources':
        save = sys.argv[5]
        del sys.argv[4:]
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    dump = Dump(sys.argv[1])
    out = sys.argv[2]
    ffmpeg = os.environ.get('FFMPEG', 'ffmpeg')

    used_text = []
    print('sounds', convert_sounds(dump, out, ffmpeg))
    for key in MATERIAL_FILES:
        text = menu_patches.patch_material(key, dump.read(key).decode('latin1'))
        used_text.append(text)
        write(out, key, text.encode('latin1'))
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
        text = menu_patches.patch_gui(g, gui_text(text))
        used_text.append(text)
        write(out, key, text.encode('latin1'))
    for d in GUI_FRAGMENT_DIRS:
        for key in dump.names(d):
            text = gui_text(dump.read(key).decode('latin1'))
            used_text.append(text)
            write(out, dump.realname(key).lower(), text.encode('latin1'))
    # The loading screen's tips (sections with their info graphics).
    tips = dump.read(LOADING_TIPS)
    used_text.append(tips.decode('latin1'))
    write(out, LOADING_TIPS, tips)
    print('textures', convert_textures(dump, out, '\n'.join(used_text).lower()))
    for m in sorted(models):
        key = 'ppm/' + m[:-4] + '_ase.ppm'
        if key not in dump.files:
            print('missing model', m)
            continue
        write(out, m, ppm.to_ase(*ppm.parse(dump.read(key))).encode('latin1'))
    print('models', len(models))
    print('pc levelshots', menu_patches.pc_levelshots(sys.argv[3], out))
    print('pk4', pack_pk4(out))
    write(out, 'mod.json', MOD_JSON.encode())
    tests = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests')
    for f in sorted(os.listdir(tests)) if os.path.isdir(tests) else []:
        if f.endswith('.cfg'):
            with open(os.path.join(tests, f), 'rb') as src:
                write(out, 'x360test_' + f, src.read())
    if save:
        print('sources', dump.save_used(save))
    print('done')


if __name__ == '__main__':
    main()
