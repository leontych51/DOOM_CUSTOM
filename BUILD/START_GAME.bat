@echo off
setlocal
cd /d "%~dp0"
if not exist "profile\saves" mkdir "profile\saves"
if not exist "profile\screenshots" mkdir "profile\screenshots"
set "FIRST_RUN="
if not exist "profile\redline.ini" (
  copy /y "initial.ini" "profile\redline.ini" >nul
  set "FIRST_RUN=-exec defaults.cfg"
)
"engine\gzdoom.exe" -iwad "data\freedoom2.wad" -file "data\REDLINE.pk3" -config "profile\redline.ini" -savedir "profile\saves" -noautoload -nospriterename %FIRST_RUN% +screenshot_dir "profile/screenshots" %*
if errorlevel 1 pause

