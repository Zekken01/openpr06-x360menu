<#
Builds the Xbox 360 menu mod from x360src and installs it into openPR06.

  .\build.ps1                       build, then install into the default openPR06
  .\build.ps1 -Install D:\openPR06  build, then install into that folder
  .\build.ps1 -NoInstall            build only (mod\x360menu)

Needs Python 3.9+ (python.org or the Microsoft Store). Pillow and, when no
ffmpeg is found, imageio-ffmpeg (a pip package that brings its own ffmpeg)
are installed with pip on first run.
#>
param(
	[string]$Install = (Join-Path $env:LOCALAPPDATA 'Programs\openPR06'),
	[switch]$NoInstall
)
# Native tools write to stderr; their exit codes are checked instead.
$ErrorActionPreference = 'Continue'
$root = $PSScriptRoot

function Fail($msg) { Write-Host "ERROR: $msg" -ForegroundColor Red; exit 1 }
function Step($msg) { Write-Host "==> $msg" -ForegroundColor Cyan }

# --- Python ---
Step 'Python'
$py = $null
foreach ($cand in @(@('py', '-3'), @('python'), @('python3'))) {
	$exe = Get-Command $cand[0] -ErrorAction SilentlyContinue
	if (-not $exe) { continue }
	$args0 = @($cand | Select-Object -Skip 1)
	$ver = & $cand[0] @args0 -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
	if ($LASTEXITCODE -eq 0 -and $ver -and [version]$ver -ge [version]'3.9') {
		$py = & $cand[0] @args0 -c "import sys; print(sys.executable)"
		break
	}
}
if (-not $py) { Fail 'Python 3.9 or newer was not found. Install it from https://www.python.org/downloads/ (tick "Add python.exe to PATH") and run this again.' }
Write-Host "    $py"

function Need-Module($module, $package) {
	& $py -c "import $module" 2>$null
	if ($LASTEXITCODE -ne 0) {
		Write-Host "    installing $package with pip"
		& $py -m pip install --user --quiet $package
		if ($LASTEXITCODE -ne 0) { Fail "pip could not install $package." }
	}
}
Need-Module 'PIL' 'Pillow'

# --- ffmpeg (decodes the 360's XMA sounds) ---
Step 'ffmpeg'
$ffmpeg = $env:FFMPEG
if (-not $ffmpeg) {
	$cmd = Get-Command ffmpeg -ErrorAction SilentlyContinue
	if ($cmd) { $ffmpeg = $cmd.Source }
}
if (-not $ffmpeg) {
	Need-Module 'imageio_ffmpeg' 'imageio-ffmpeg'
	$ffmpeg = & $py -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"
}
if (-not $ffmpeg -or -not (Test-Path $ffmpeg)) { Fail 'ffmpeg was not found. Install it (winget install Gyan.FFmpeg) or set FFMPEG to ffmpeg.exe.' }
Write-Host "    $ffmpeg"

# --- openPR06 install (supplies the PC strings and map thumbnails) ---
Step 'openPR06'
if (-not (Test-Path (Join-Path $Install 'basepr'))) {
	Fail "No openPR06 install at '$Install'. Pass its folder: .\build.ps1 -Install <folder with basepr>"
}
Write-Host "    $Install"

# --- build ---
Step 'Building the mod'
$out = Join-Path $root 'mod\x360menu'
$stage = Join-Path $root 'build\x360menu'
if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
$env:FFMPEG = $ffmpeg
& $py (Join-Path $root 'tools\x360_extract.py') (Join-Path $root 'x360src') $stage $Install
if ($LASTEXITCODE -ne 0) { Fail 'The build failed (see above).' }
New-Item -ItemType Directory -Force $out | Out-Null
robocopy $stage $out /MIR /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { Fail "Could not copy the mod to $out." }
Write-Host "    $out"

# --- install ---
if ($NoInstall) { Step 'Done (not installed)'; exit 0 }
Step 'Installing'
$dest = Join-Path $Install 'x360menu'
$item = Get-Item $dest -ErrorAction SilentlyContinue
if ($item -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
	Write-Host "    $dest is a link; it already shows the new build"
} else {
	New-Item -ItemType Directory -Force $dest | Out-Null
	robocopy $out $dest /MIR /NFL /NDL /NJH /NJS /NP | Out-Null
	if ($LASTEXITCODE -ge 8) { Fail "Could not copy the mod to $dest." }
	Write-Host "    $dest"
}
Step 'Done. Start openPR06 and pick "Xbox 360 Menu" under Mods.'
Write-Host '    The mod needs the patched engine: run build-engine.bat once if you have not.'
