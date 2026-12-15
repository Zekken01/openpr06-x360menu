@echo off
call "C:\Program Files\Microsoft Visual Studio\18\Insiders\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
cd /d "F:\fuck around\openpr06-x360"
set PY=C:\Users\zekken\AppData\Local\Programs\Python\Python312\python.exe
if not exist builddir\build.ninja (
  %PY% -m mesonbuild.mesonmain setup builddir -Dbuildtype=debugoptimized -Dwrap_mode=forcefallback -Dbuild_games=true -Db_vscrt=static_from_buildtype -Dversion_base_override=0.16.0 || exit /b 1
)
%PY% -m mesonbuild.mesonmain compile -C builddir || exit /b 1
echo BUILD_OK
