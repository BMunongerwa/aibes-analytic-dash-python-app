# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas_mysql, binaries_mysql, hidden_mysql = collect_all('mysql.connector')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries_mysql,
    datas=[('assets', 'assets'), ('apps', 'apps'), ('settings.db', '.')] + datas_mysql,
    hiddenimports=['dash', 'dash_bootstrap_components', 'sqlalchemy', 'sqlalchemy.dialects.mysql', 'sqlalchemy.dialects.mysql.pymysql', 'pandas', 'pymysql', 'reportlab', 'matplotlib', 'qrcode', 'PIL', 'dateutil', 'sklearn', 'flask_session', 'email.mime.multipart', 'email.mime.text', 'email.mime.base', 'ssl', 'hashlib', 'urllib.parse', 'sqlite3', 'pystray', 'pystray._win32', 'matplotlib.backends.backend_agg', 'schedule', 'cryptography'] + hidden_mysql,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='AIBES_Analytics',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['assets\\aibes.png'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='AIBES_Analytics',
)
