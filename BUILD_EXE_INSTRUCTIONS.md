# Building an Executable for AIBES Analytics Dashboard

## Quick Start (Easiest Method)

Simply run the batch file that's already configured:

```bash
build_comprehensive.bat
```

This will automatically:
- Install PyInstaller (if not installed)
- Install all required dependencies
- Clean previous builds
- Build the executable in one go
- Create a `dist` folder with your application

## What Gets Generated

After running the build, you'll have:
- `dist/AIBES_Analytics/` - The complete application folder
- `dist/AIBES_Analytics/AIBES_Analytics.exe` - The main executable

## How to Run the Application

1. **From the dist folder:**
   - Navigate to `dist/AIBES_Analytics/`
   - Double-click `AIBES_Analytics.exe`
   - The app will launch in your default browser

2. **Create a Desktop Shortcut:**
   - Right-click `AIBES_Analytics.exe`
   - Select "Send to" → "Desktop (create shortcut)"
   - Use the shortcut to launch the app anytime

## Alternative: Manual Build Method

If you prefer to build manually, use these commands:

```bash
# Activate the virtual environment (if not already activated)
Scripts\Activate.ps1

# Install PyInstaller if needed
pip install pyinstaller

# Build the executable
pyinstaller --name=AIBES_Analytics ^
    --onedir ^
    --windowed ^
    --add-data="assets;assets" ^
    --add-data="apps;apps" ^
    --add-data="templates;templates" ^
    --add-data="settings.db;." ^
    --hidden-import=dash ^
    --hidden-import=dash_bootstrap_components ^
    --hidden-import=sqlalchemy ^
    --hidden-import=pandas ^
    --hidden-import=pymysql ^
    --hidden-import=reportlab ^
    --hidden-import=matplotlib ^
    --hidden-import=qrcode ^
    main.py
```

## Building a One-File Executable (Larger, Slower to Start)

If you want everything in a single .exe file instead of a folder:

```bash
# Modify the batch file or use:
pyinstaller --onefile --windowed ^
    --add-data="assets;assets" ^
    --add-data="apps;apps" ^
    --add-data="templates;templates" ^
    --hidden-import=dash ^
    --hidden-import=sqlalchemy ^
    --hidden-import=pandas ^
    --hidden-import=pymysql ^
    --hidden-import=reportlab ^
    --hidden-import=matplotlib ^
    main.py
```

Note: One-file executables are larger (~200-300MB) and take longer to start.

## Troubleshooting

### "The application failed to start"
- Check that the exe is in the correct directory
- Ensure `templates`, `assets`, and database files are in the `dist/AIBES_Analytics/` folder
- Verify the database connection settings in the app

### "Port already in use"
- Close any other instances of the app
- Or modify the port in `main.py` or `app.py`

### Missing dependencies
- Run: `pip install -r requirements.txt`
- Then rebuild using the batch file

### Icon not showing
- Ensure `assets/aibes.png` exists
- The spec file includes the icon reference

## Distribution

To share the application:
1. Copy the entire `dist/AIBES_Analytics/` folder
2. Create a ZIP file of that folder
3. Share the ZIP - users just need to extract and run the exe

## Updating the Executable

Whenever you make code changes:
1. Run `build_comprehensive.bat` again
2. Or delete the `dist/` and `build/` folders and run the batch file
3. The new executable will be created

## Size and Performance

- **Folder Size:** ~150-200MB
- **Start Time:** 3-10 seconds (cold start)
- **Memory Usage:** ~200-400MB when running
- **Performance:** Same as running from Python source

## Optional: Create a Windows Installer

For professional distribution, you can create a Windows installer using NSIS:

1. Install NSIS: https://nsis.sourceforge.io/
2. Create an installer script
3. Build the installer - users can then run an "Setup" program to install the app

This is optional and more advanced.

## Need Help?

If you encounter issues:
1. Check that all dependencies are installed: `pip install -r requirements.txt`
2. Ensure you're in the virtual environment: `Scripts\Activate.ps1`
3. Check the console output for specific error messages
4. Verify that `main.py` runs correctly without building: `python main.py`
