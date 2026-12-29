@echo off
setlocal
set "ROOT=%~dp0.."
set "INPUT=%ROOT%\assets\boot\novacore_intro.ivf"
set "OUTPUT=%ROOT%\assets\boot\novacore_intro.bax"
set "MAKEBAX=%~1"
if "%MAKEBAX%"=="" set "MAKEBAX=makebax-win64.exe"
if not exist "%INPUT%" (
  echo Missing IVF source: %INPUT%
  echo Run: python tools\generate_boot_animation.py
  exit /b 2
)
"%MAKEBAX%" "%INPUT%" "%OUTPUT%" -s 48 -c 6 -a "NoVaCORE" -i "N expands into Nova"
if errorlevel 1 exit /b %errorlevel%
echo Created: %OUTPUT%
endlocal
