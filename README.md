# openPR06 Xbox 360 menu

A mod for [openPR06](https://github.com/themuffinator/openPR06) that brings
back the Xbox 360 Prey front end: the Press Start title, the hawk-eye intro
and zooms, the talon main menu, single player (difficulty, level select,
save slots, pause menu), options, extras (concept art galleries, credits),
System Link multiplayer (join list, create match, player settings), the
loading screens with their tips, the game-over screen, plus
EXIT GAME and MODS for the PC.

The menu needs engine support that stock openPR06 lacks (Venom pad focus,
the 360 GUI commands, 16:9 canvas inheritance), so it is two parts:

| Part | Where |
| --- | --- |
| The 360 files the menu uses (GUIs, textures, fonts, sounds, strings, models), as they are in the 360 paks | `x360src/` |
| Engine changes, as a patch series on openPR06 | `engine/patches/` |
| Tools that build the mod from `x360src` | `tools/` |
| Scripted menu tests | `tests/` |

## Build

1. Engine. The patches apply to openPR06 commit
   `26e63b188c8c2d96d51963b13a4cb67c73f00d41`:

   ```
   git clone https://github.com/themuffinator/openPR06
   cd openPR06
   git checkout -b x360-menu-ui 26e63b188c8c2d96d51963b13a4cb67c73f00d41
   git am ../openpr06-x360menu/engine/patches/*.patch
   ```

   Then build openPR06 as usual (meson) and install it over your openPR06.

2. Mod. Build it (needs Python 3 with Pillow, and ffmpeg on PATH or in
   `FFMPEG` for the 360's XMA sounds):

   ```
   python -I tools/x360_extract.py x360src mod/x360menu <openPR06 install dir>
   ```

   The install supplies the PC string ids and map thumbnails. The mod is
   `mod.json` and one `pak000.pk4` (a pure multiplayer server accepts a pk4,
   not loose files). Copy (or link) `mod/x360menu` into the openPR06 install
   folder,
   beside `base` and `basepr`, and pick it in the Mods menu or start with:

   ```
   openPR06-client_x64.exe +set fs_game x360menu
   ```

## Updating x360src

`mod/x360menu` is generated and not committed; edit `tools/menu_patches.py`,
not the GUIs. When the mod starts using another 360 file, refresh
`x360src` from an Xbox 360 Prey dump (`Base/Paks/*.BPak*`):

```
python -I tools/x360_extract.py <preyxbox dir> mod/x360menu <openPR06 install dir> --save-sources x360src
```

## Tests

`tests/run.ps1 -Cfg <name>` runs a scripted key sequence from
`tests/<name>.cfg` against the engine build and writes a screenshot sheet
to `tests/out/<name>.png`. Edit the paths at the top of `run.ps1` for your
machine.

The 360 assets are from Prey (2006) for Xbox 360 and remain the property of
their owners.
