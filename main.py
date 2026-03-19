#!/usr/bin/env python3
"""
Roster Tool — entry point.
Run directly:  python main.py
Or build to an executable with PyInstaller (see build/ folder).
"""
import sys
import os

# Allow running from the project root without installing as a package
sys.path.insert(0, os.path.dirname(__file__))

from gui.app import App


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
