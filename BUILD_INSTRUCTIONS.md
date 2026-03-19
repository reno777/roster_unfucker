# Building RosterTool into a standalone executable

The goal is one file that any user can double-click — no Python, no pip, no terminal.

---

## Prerequisites (one-time, developer only)

```bash
pip install pyinstaller openpyxl
```

---

## Build for Windows (run this on a Windows machine, or VM)

```cmd
pyinstaller build.spec
```

Output: `dist\RosterTool.exe`
Hand `RosterTool.exe` to Windows users. That's it — no installation required.

---

## Build for macOS

```bash
pyinstaller build.spec
```

Output: `dist/RosterTool`

For a proper `.app` bundle (shows in Finder like a real app):

```bash
pyinstaller --onefile --windowed --name RosterTool main.py
```

Output: `dist/RosterTool.app`

---

## Build for Linux

```bash
pyinstaller build.spec
```

Output: `dist/RosterTool`  — run with `./RosterTool`

---

## Cross-platform note

PyInstaller builds for the **current OS only**.
To ship a Windows `.exe`, you must run the build on a Windows machine.
The easiest workflow:
1. Develop on Mac
2. Push to GitHub
3. Pull on a Windows machine and run `pyinstaller build.spec`
4. Share `dist/RosterTool.exe` via email, USB, or a shared folder

---

## Development (running from source)

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```
