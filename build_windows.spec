# -*- mode: python ; coding: utf-8 -*-
#
# Windows build spec — produces "Roster Unfucker 9000.exe"
#
# Run on a Windows machine (or Windows GitHub Actions runner):
#   pyinstaller build_windows.spec
#
# Output: dist\Roster Unfucker 9000.exe

APP_NAME = "Roster Unfucker 9000"

# collect_all pulls in openpyxl's data files (XML templates, etc.) and any
# submodules that PyInstaller's static analysis would otherwise miss.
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
    console=False,           # no terminal window (windowed app)
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,               # swap in an .ico file path here if you have one
    onefile=True,            # single .exe, no folder to distribute
)
