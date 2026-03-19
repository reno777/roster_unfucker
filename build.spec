# PyInstaller spec file
# Usage:
#   pip install pyinstaller
#   pyinstaller build.spec
#
# Outputs a single executable in dist/
#   Windows → dist/RosterTool.exe
#   macOS   → dist/RosterTool  (or use --windowed for a .app bundle)
#   Linux   → dist/RosterTool

import sys
from PyInstaller.building.api import PYZ, EXE
from PyInstaller.building.build_main import Analysis

block_cipher = None

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=["openpyxl", "tkinter"],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="RosterTool",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,   # No terminal window on Windows/Mac
    icon=None,       # Add a .ico path here if you have one
)
