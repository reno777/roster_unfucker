# -*- mode: python ; coding: utf-8 -*-
#
# macOS build spec — produces "Roster Unfucker 9000.app"
#
# Run on a Mac:
#   pyinstaller build_mac.spec
#
# Output: dist/Roster Unfucker 9000.app

APP_NAME = "Roster Unfucker 9000"

from PyInstaller.utils.hooks import collect_all
openpyxl_datas, openpyxl_binaries, openpyxl_hidden = collect_all("openpyxl")

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=openpyxl_binaries,
    datas=openpyxl_datas,
    hiddenimports=openpyxl_hidden,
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
    [],
    exclude_binaries=True,   # binaries go in COLLECT, not embedded in EXE
    name=APP_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,           # no terminal window
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,        # universal2 if your Python supports it
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name=APP_NAME,
)

app = BUNDLE(
    coll,
    name=f"{APP_NAME}.app",
    icon=None,               # swap in an .icns file path here if you have one
    bundle_identifier="com.lmci.rosterunfucker9000",
    info_plist={
        "CFBundleName": APP_NAME,
        "CFBundleDisplayName": APP_NAME,
        "CFBundleShortVersionString": "1.0.0",
        "NSHighResolutionCapable": True,
        "LSMinimumSystemVersion": "10.13.0",
    },
)
