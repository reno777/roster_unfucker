# -*- mode: python ; coding: utf-8 -*-
#
# Linux build spec — produces a single binary called "Roster Unfucker 9000"
#
# Run on a Linux machine (or Linux GitHub Actions runner):
#   pyinstaller build_linux.spec
#
# Output: dist/Roster Unfucker 9000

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
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    onefile=True,            # single binary, no folder to distribute
)
