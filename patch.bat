@echo off
REM Throwback patcher - just drag your Pixel Gun 3D .ipa file onto this icon.
REM It writes a new "-throwback.ipa" next to it, pointed at your server.
if "%~1"=="" (
  echo.
  echo   Drag your Pixel Gun 3D .ipa file onto this patch.bat icon.
  echo.
  pause
  exit /b
)
python "%~dp0patch_ipa.py" "%~1" turki72737.pythonanywhere.com
echo.
pause
