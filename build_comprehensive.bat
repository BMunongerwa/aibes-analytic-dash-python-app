@echo off
cls
echo ========================================
echo AIBES Analytics - EXE Builder
echo ========================================
echo.

REM Check if PyInstaller is installed
python -c "import PyInstaller" 2>nul
if errorlevel 1 (
    echo Installing PyInstaller...
    pip install pyinstaller
    echo.
)

REM Install required packages
echo Syncing dependencies...
pip install --upgrade -r requirements.txt
echo.

REM Clean previous builds
if exist dist (
    echo Cleaning previous build...
    rmdir /s /q dist
)
if exist build (
    rmdir /s /q build
)
if exist __pycache__ (
    rmdir /s /q __pycache__
)
echo.

REM Build the executable
echo Building executable...
pyinstaller --clean --noconfirm AIBES_Analytics.spec

echo.
echo ========================================
echo Build Process Completed!
echo ========================================
echo Location: dist\AIBES_Analytics\
echo To run: double-click AIBES_Analytics.exe
echo Application will be available at: http://127.0.0.1:8050
echo.
pause