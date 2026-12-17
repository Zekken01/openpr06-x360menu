# Xbox 360 Menu for openPR06

A mod for [openPR06](https://github.com/themuffinator/openPR06) that brings
back the menus from Prey on Xbox 360: the Press Start screen, the hawk-eye
intro, the talon main menu, and every screen behind it.

- **Single player:** new game (Normal or Cherokee), level select, seven save
  slots plus the autosave, the pause menu, the game-over screen.
- **Options:** controller layouts, sensitivity, aim assist, vibration,
  brightness, audio.
- **Extras:** the two concept-art galleries and the credits.
- **System Link:** LAN games: join list, create match, player settings.
- **Xbox Live:** openPR06's internet play: Quick Match, Custom Match,
  Create Match.
- **In-match multiplayer menu:** the 360's pause menu with its player list
  (kills and deaths, both teams in Team DM), Y to change team, the options
  pages, and Quit Game.
- **Loading screens** with the 360's level art and tips.
- **For PC:** EXIT GAME and a MODS box on the main menu, mouse support, any
  screen shape (16:9 with black bars on wider screens).

The scoreboard (Tab), chat and HUD stay openPR06's. Deaths are counted from
the moment you join, so a late joiner sees other players' deaths since then.

![Main menu](docs/screenshots/main-menu.jpg)

| | |
| --- | --- |
| ![Press Start](docs/screenshots/title.jpg) | ![Single player](docs/screenshots/single-player.jpg) |
| ![Level select](docs/screenshots/level-select.jpg) | ![Game over](docs/screenshots/game-over.jpg) |
| ![Create match](docs/screenshots/create-match.jpg) | ![Xbox Live](docs/screenshots/xbox-live.jpg) |
| ![Concept art](docs/screenshots/concept-art.jpg) | ![Credits](docs/screenshots/credits.jpg) |

## Install

You need openPR06 installed. The mod has two parts, and needs both:

1. **The engine**, openPR06 with this mod's changes. Stock openPR06 can't
   show the 360 menus.
2. **The mod** itself.

### Build it yourself (Windows)

You need:

- [Git](https://git-scm.com/)
- [Python](https://www.python.org/downloads/) 3.9 or newer (tick *Add
  python.exe to PATH*)
- [Visual Studio](https://visualstudio.microsoft.com/) 2022 or newer
  (Community is free) with **Desktop development with C++**

Then, in this folder:

1. Double-click **`build-engine.bat`**. It downloads openPR06, applies the
   patches, builds it and installs it. The first run takes a while. Your old
   files are kept in a `backup-before-x360menu-…` folder in the install.
2. Double-click **`build.bat`**. It builds the mod and installs it.
3. Start openPR06, open **Mods** and load **Xbox 360 Menu**.

Both scripts install into `%LOCALAPPDATA%\Programs\openPR06`. For another
folder, run them from a terminal:

```
build-engine.bat -Install "D:\Games\openPR06"
build.bat -Install "D:\Games\openPR06"
```

`-NoInstall` builds without installing. Python's Pillow, Meson and Ninja are
installed with pip on first run; so is `imageio-ffmpeg` if there's no ffmpeg
on PATH (it decodes the 360's sounds).

To start straight into the mod:

```
openPR06-client_x64.exe +set fs_game x360menu
```

## Settings

| Cvar | Default | What it does |
| --- | --- | --- |
| `ui_venomPillarbox` | `1` | Black bars outside the 360's 16:9 area. `0` shows the backdrop there. |
| `ui_venomTextShiftY` | `-26.5` | Moves menu text up or down on its bars. |
| `ui_venomIconScale` | `1.5` | Size of the controller button icons in text. |
| `ui_venomListRowScale` | `1.35` | Row height in the server lists. |
| `g_autoCenterView` | `0` | The 360's Auto-Center: the view eases back to level as you walk. |
| `g_viewBob` | `1` | The 360's Head Bob. |

## What's in this repo

| Folder | Holds |
| --- | --- |
| `x360src/` | The Xbox 360 files the menu uses (GUIs, textures, fonts, sounds, strings, models), as they are in the 360 game. Only those, about 38 MB. |
| `engine/patches/` | The engine changes, as patches on openPR06 `26e63b188c8c2d96d51963b13a4cb67c73f00d41`. |
| `tools/` | The converter that builds the mod from `x360src`. Menu changes for PC live in `tools/menu_patches.py`. |
| `tests/` | Scripted menu tests. |

The built mod is `x360menu/mod.json` plus one `pak000.pk4`. It's a pk4
because pure multiplayer servers refuse loose files.

## Development

**Changing the menus:** edit `tools/menu_patches.py`, not the built GUIs,
then run `build.bat`.

**Changing the engine:** work in `engine/openPR06` (made by
`build-engine.bat`, on branch `x360-menu-ui`), commit, then refresh the
patches:

```
git -C engine/openPR06 format-patch 26e63b188c..x360-menu-ui -o engine/patches
```

**Adding 360 files:** when the mod starts using another file from the 360
game, add it to `x360src` from an Xbox 360 Prey dump (the folder with
`Base\Paks\*.BPak*`):

```
python tools/x360_extract.py <dump folder> build/x360menu <openPR06 folder> --save-sources x360src
```

**Tests:** `tests/run.ps1 -Cfg <name>` plays `tests/<name>.cfg` (scripted
key presses) in a built engine and writes a screenshot sheet to
`tests/out/<name>.png`. Set the paths at the top of `run.ps1` first.

## Credits

Prey (2006) by Human Head Studios; the Xbox 360 version by Venom Games. The
360 menu art, sounds and text are theirs and their publishers'. openPR06 by
DarkMatter Productions. This port by Zekken01.
