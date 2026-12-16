param([string]$Cfg = "boot", [int]$Timeout = 180, [string[]]$Extra = @())
$exe = "F:\fuck around\openpr06-x360\builddir\openPR06-client_x64.exe"
$start = Get-Date
$p = Start-Process -FilePath $exe -WorkingDirectory "F:\fuck around\openpr06-x360\builddir" -ArgumentList (@('+set fs_basepath "C:\Users\zekken\AppData\Local\Programs\openPR06"','+set fs_game x360menu','+set r_fullscreen 0','+set logFile 2','+set fs_savepath "F:\fuck around\openpr06-x360menu\testsave"',"+exec x360test_$Cfg.cfg") + $Extra) -PassThru
$p.WaitForExit($Timeout * 1000) | Out-Null
if (!$p.HasExited) { $p.Kill(); "TIMEOUT" }
$shots = Get-ChildItem "F:\fuck around\openpr06-x360menu\testsave\x360menu\screenshots" -Filter "x360menu_*.png" | ? LastWriteTime -gt $start | Sort LastWriteTime
python -I "F:\fuck around\openpr06-x360menu\tests\sheet.py" "F:\fuck around\openpr06-x360menu\tests\out\$Cfg.png" @($shots | % FullName)
