@echo off
echo ============================================
echo   RecoverX - Building Executable
echo ============================================
echo.

pip install pyinstaller psutil pillow

echo.
echo Building RecoverX.exe...
pyinstaller --onefile --windowed --name RecoverX recoverx.py

echo.
echo ============================================
echo   Build complete! Check dist\RecoverX.exe
echo ============================================
pause
