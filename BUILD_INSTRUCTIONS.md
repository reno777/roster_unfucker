# Building Roster Unfucker 9000

## The short version — use GitHub Actions (recommended)

Push to `main` (or tag a release with `v*`) and GitHub Actions will automatically build all three
platforms in parallel and attach the results as downloadable artifacts:

| Platform | Output file                                                  |
|----------|--------------------------------------------------------------|
| macOS    | `Roster Unfucker 9000-mac.zip` (contains the `.app` bundle) |
| Windows  | `Roster Unfucker 9000.exe`                                   |
| Linux    | `Roster Unfucker 9000` (single binary)                       |

Download the artifacts from the **Actions** tab → select the workflow run → scroll to **Artifacts**.

To create a proper GitHub Release with files attached, push a tag:

```bash
git tag v1.0.0
git push origin v1.0.0
```

The `attach-to-release` job runs automatically and uploads all three builds to the release page.

---

## Why you can't build all three on your Mac

PyInstaller bundles the **current OS's** Python runtime and system libraries into the output.
A Mac build will never run on Windows and vice versa — there is no cross-compilation.

The only way to produce all three from one machine is to use a CI service (GitHub Actions, etc.)
that gives you a fresh runner for each OS.

---

## Building locally (one platform at a time)

### Prerequisites (one-time setup)

```bash
pip install pyinstaller openpyxl
```

### macOS → `Roster Unfucker 9000.app`

```bash
pyinstaller build_mac.spec
```

Output: `dist/Roster Unfucker 9000.app`

Zip it before sharing (the `.app` is actually a folder):

```bash
cd dist && zip -r "Roster Unfucker 9000-mac.zip" "Roster Unfucker 9000.app"
```

### Windows → `Roster Unfucker 9000.exe`

Run this on a Windows machine:

```cmd
pyinstaller build_windows.spec
```

Output: `dist\Roster Unfucker 9000.exe` — hand this file directly to Windows users.

### Linux → single binary

```bash
pyinstaller build_linux.spec
```

Output: `dist/Roster Unfucker 9000` — mark it executable and distribute:

```bash
chmod +x "dist/Roster Unfucker 9000"
```

---

## Running from source (development)

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

On macOS, if you get `No module named '_tkinter'`:

```bash
brew install python-tk@3.12
```
