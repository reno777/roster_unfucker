# Roster Tool

A desktop app that reviews, standardizes, and corrects a member roster `.xlsx` spreadsheet.
The original file is **never modified** — a new timestamped copy is always created.

---

## What it does

- Checks every member record for formatting issues (phone numbers, emails, addresses, names, etc.)
- Suggests automatic fixes and lets you **accept or reject each one** before anything is written
- Highlights remaining issues directly in the output spreadsheet with color-coded cells and comments
- Adds a **Legend sheet** to every output file explaining what each color means

| Cell Color | Meaning |
|---|---|
| 🟩 Green | Formatting was corrected automatically |
| 🟨 Yellow | A fix was suggested but rejected — review the comment |
| 🟧 Orange | Something looks wrong that can't be auto-fixed — review the comment |
| 🟥 Red | Data is missing entirely — fill it in |

---

## For end users

You should have received a `RosterTool.exe` file.
**Double-click it** — no installation required.

1. Click **Browse** and select your roster `.xlsx` file
2. Click **Analyze Roster**
3. Review suggested fixes — check the ones you want applied, uncheck the ones you don't
4. Click **Generate New Roster**
5. A new file is saved in the same folder as your original

---

## For developers

### Requirements

- Python 3.11+
- macOS: `brew install python-tk@3.x` (replace `3.x` with your Python version)

### Setup

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### Build a distributable executable

See [BUILD_INSTRUCTIONS.md](BUILD_INSTRUCTIONS.md) for full details.

```bash
pip install pyinstaller
pyinstaller build.spec
# Output → dist/RosterTool.exe  (Windows)
#           dist/RosterTool.app  (macOS)
```

### Project structure

```
roster_unfucker/
├── main.py                  Entry point
├── processor/
│   ├── issue.py             Issue data model
│   ├── analyzer.py          Runs all checks, returns list of issues
│   ├── writer.py            Writes the new .xlsx with highlights
│   └── rules/
│       ├── phone.py         Phone number formatting
│       ├── email.py         Email validation
│       ├── names.py         Name casing and swap detection
│       ├── address.py       Address formatting and ZIP validation
│       └── general.py       State abbreviations, positions, status checks
└── gui/
    ├── app.py               Main window
    ├── review_window.py     Accept/reject fixes before generating
    └── summary_window.py    Post-generation summary
```
