# -*- mode: python ; coding: utf-8 -*-
#
# Windows build spec — produces "Roster Unfucker 9000.exe"
#
# Run on a Windows machine (or Windows GitHub Actions runner):
#   pyinstaller build_windows.spec
#
# Output: dist\Roster Unfucker 9000.exe

APP_NAME = "Roster Unfucker 9000"

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name=APP_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,           # no terminal window (windowed app)
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,               # swap in an .ico file path here if you have one
    onefile=True,            # single .exe, no folder to distribute
)
