@echo off
rem Builds dist\LongPsych\LongPsych.exe and dist\LongPsych-<version>-windows.zip on Windows.
rem Needs Python 3.10-3.13 from python.org with "tcl/tk and IDLE" selected during install.
chcp 65001 >nul
cd /d "%~dp0\.."
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist .build-venv rmdir /s /q .build-venv
py -3 -m venv .build-venv || goto :error
.build-venv\Scripts\python -m pip install --upgrade pip || goto :error
.build-venv\Scripts\pip install -r requirements-lock.txt || goto :error
.build-venv\Scripts\python -m unittest discover -s tests || goto :error
.build-venv\Scripts\pyinstaller --noconfirm packaging\longpsych.spec || goto :error
for /f %%v in ('.build-venv\Scripts\python -c "import longpsych;print(longpsych.__version__)"') do set VERSION=%%v
powershell -NoProfile -Command "Compress-Archive -Path dist\LongPsych -DestinationPath dist\LongPsych-%VERSION%-windows.zip -Force" || goto :error
echo 完成：dist\LongPsych-%VERSION%-windows.zip
echo 如已安装 Inno Setup，可再运行：iscc packaging\windows_installer.iss
exit /b 0
:error
echo 构建失败，请查看上方错误。
pause
exit /b 1
