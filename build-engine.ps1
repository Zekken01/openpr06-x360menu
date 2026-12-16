<#
Builds openPR06 with the Xbox 360 menu's engine patches and installs it.

  .\build-engine.ps1                       clone, patch, build, install into the default openPR06
  .\build-engine.ps1 -Install D:\openPR06  ... into that folder
  .\build-engine.ps1 -NoInstall            build only (engine\openPR06\builddir)

Needs Git, Python 3.9+ and Visual Studio 2022 or newer with "Desktop
development with C++". Meson and Ninja are installed with pip on first run.
The first build downloads openPR06's dependencies and takes a while.
#>
param(
	[string]$Install = (Join-Path $env:LOCALAPPDATA 'Programs\openPR06'),
	[switch]$NoInstall,
	[string]$Source = 'https://github.com/themuffinator/openPR06.git'
)
# Native tools write to stderr; their exit codes are checked instead.
$ErrorActionPreference = 'Continue'
$root = $PSScriptRoot
$base = '26e63b188c8c2d96d51963b13a4cb67c73f00d41'
$src = Join-Path $root 'engine\openPR06'
$files = 'openPR06-client_x64.exe', 'openPR06-ded_x64.exe', 'openPR06-updater_x64.exe',
	'renderer-gl_x64.dll', 'renderer-vk_x64.dll', 'basepr\game_x64.dll'

function Fail($msg) { Write-Host "ERROR: $msg" -ForegroundColor Red; exit 1 }
function Step($msg) { Write-Host "==> $msg" -ForegroundColor Cyan }

# --- tools ---
Step 'Tools'
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Fail 'Git was not found. Install it from https://git-scm.com/ and run this again.' }
$py = $null
foreach ($cand in @(@('py', '-3'), @('python'), @('python3'))) {
	if (-not (Get-Command $cand[0] -ErrorAction SilentlyContinue)) { continue }
	$args0 = @($cand | Select-Object -Skip 1)
	$ver = & $cand[0] @args0 -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
	if ($LASTEXITCODE -eq 0 -and $ver -and [version]$ver -ge [version]'3.9') {
		$py = & $cand[0] @args0 -c "import sys; print(sys.executable)"
		break
	}
}
if (-not $py) { Fail 'Python 3.9 or newer was not found. Install it from https://www.python.org/downloads/ (tick "Add python.exe to PATH").' }
& $py -c "import mesonbuild" 2>$null
if ($LASTEXITCODE -ne 0) {
	Write-Host '    installing meson with pip'
	& $py -m pip install --user --quiet meson
	if ($LASTEXITCODE -ne 0) { Fail 'pip could not install meson.' }
}
if (-not (Get-Command ninja -ErrorAction SilentlyContinue)) {
	& $py -c "import ninja" 2>$null
	if ($LASTEXITCODE -ne 0) {
		Write-Host '    installing ninja with pip'
		& $py -m pip install --user --quiet ninja
		if ($LASTEXITCODE -ne 0) { Fail 'pip could not install ninja.' }
	}
	$env:PATH = (& $py -c "import ninja; print(ninja.BIN_DIR)") + ';' + $env:PATH
}
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs = if (Test-Path $vswhere) {
	& $vswhere -latest -prerelease -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
}
$vcvars = if ($vs) { Join-Path $vs 'VC\Auxiliary\Build\vcvars64.bat' }
if (-not $vcvars -or -not (Test-Path $vcvars)) {
	Fail 'Visual Studio with "Desktop development with C++" was not found. Install it from https://visualstudio.microsoft.com/ (Community is free).'
}
Write-Host "    python $py"
Write-Host "    vs     $vs"

# --- source ---
Step 'openPR06 source'
if (-not (Test-Path (Join-Path $src '.git'))) {
	git clone --quiet $Source $src
	if ($LASTEXITCODE -ne 0) { Fail "Could not clone $Source." }
}
if (Test-Path (Join-Path $src ".git\rebase-apply")) { git -C $src am --abort 2>$null | Out-Null }
git -C $src cat-file -e "$base^{commit}" 2>$null
if ($LASTEXITCODE -ne 0) {
	git -C $src fetch --quiet origin
	if ($LASTEXITCODE -ne 0) { Fail 'Could not fetch openPR06.' }
}
git -C $src checkout --quiet --force -B x360-menu-ui $base
if ($LASTEXITCODE -ne 0) { Fail "Could not check out openPR06 $base." }
git -C $src -c user.name=x360menu -c user.email=x360menu@localhost am --quiet --keep-cr (Get-ChildItem (Join-Path $root 'engine\patches\*.patch') | Sort-Object Name | ForEach-Object FullName)
if ($LASTEXITCODE -ne 0) { git -C $src am --abort 2>$null | Out-Null; Fail 'The engine patches did not apply.' }
Write-Host "    $src (openPR06 $($base.Substring(0, 9)) + $((Get-ChildItem (Join-Path $root 'engine\patches\*.patch')).Count) patches)"

# --- build ---
Step 'Building openPR06 (the first build takes a while)'
$bat = Join-Path $root 'build\build-engine.cmd'
New-Item -ItemType Directory -Force (Split-Path $bat) | Out-Null
@"
@echo off
call "$vcvars" >nul || exit /b 1
cd /d "$src"
if not exist builddir\build.ninja (
  "$py" -m mesonbuild.mesonmain setup builddir -Dbuildtype=debugoptimized -Dwrap_mode=forcefallback -Dbuild_games=true -Db_vscrt=static_from_buildtype -Dversion_base_override=0.16.0 || exit /b 1
)
"$py" -m mesonbuild.mesonmain compile -C builddir || exit /b 1
"@ | Set-Content -Encoding ASCII $bat
cmd /c "`"$bat`""
if ($LASTEXITCODE -ne 0) { Fail 'The engine build failed (see above).' }
$out = Join-Path $src 'builddir'
foreach ($f in $files) { if (-not (Test-Path (Join-Path $out $f))) { Fail "The build made no $f." } }
Write-Host "    $out"

# --- install ---
if ($NoInstall) { Step 'Done (not installed)'; exit 0 }
Step 'Installing'
if (-not (Test-Path (Join-Path $Install 'basepr'))) {
	Fail "No openPR06 install at '$Install'. Pass its folder: .\build-engine.ps1 -Install <folder with basepr>"
}
if (Get-Process openPR06* -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$Install*" }) {
	Fail 'openPR06 is running. Close it and run this again.'
}
$backup = Join-Path $Install ('backup-before-x360menu-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
foreach ($f in $files) {
	$dst = Join-Path $Install $f
	if (Test-Path $dst) {
		New-Item -ItemType Directory -Force (Split-Path (Join-Path $backup $f)) | Out-Null
		Copy-Item $dst (Join-Path $backup $f)
	}
	Copy-Item (Join-Path $out $f) $dst -Force
}
Write-Host "    $Install (old files in $backup)"
Step 'Done. Now run build.bat to build the mod.'
