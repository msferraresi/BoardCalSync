<p align="right">
  <a href="README.md"><b>English</b></a> | <a href="README.es.md">Español</a>
</p>

# BoardCalSync (`board-cal-sync`)

Desktop application and headless CLI designed to synchronize task boards (currently **Jira**) with calendars (**Outlook Desktop via MAPI** on Windows and **`.ics` export** on macOS/Linux/Windows). Built on a decoupled **Ports & Adapters** architecture so new task sources, destination calendars, and AI agent integrations can be plugged in cleanly.

<p align="center">
  <img src="resource/diagrama.gif" alt="BoardCalSync workflow diagram" width="720" />
</p>

## Key Features

- **Decoupled Architecture (Ports & Adapters):** Agnostic `SyncEngine` orchestrates canonical domain models (`WorkItem`, `TimeCycle`, `SyncResult`) across pluggable `TaskSourceProvider` and `CalendarProvider` interfaces.
- **Headless CLI (`cli.py`):** Scriptable command-line interface with `--dry-run`, `--apply`, `--calendar {outlook,ics}`, `--output`, `--force`, and `--json` for terminal workflows and AI agent skills.
- **Multi-Calendar Support:**
  - `OutlookMAPIProvider`: Syncs directly with Outlook Desktop via MAPI COM on Windows.
  - `ICSProvider`: Cross-platform standard library exporter generating RFC-compatible `.ics` files (compatible with Apple Calendar, Google Calendar, and Outlook).
- **Desktop System Tray & Web Dashboard:** FastAPI-powered local configuration dashboard with standalone static assets (`static/`).
- **Network & Schedule Guards:** Configurable time windows, active-weekday rules, and VPN reachability checks (`src/services/network_guard.py`).

## Project Structure

```text
board-cal-sync/
├── cli.py                       # Headless CLI entrypoint (list-clients, sync)
├── main.py                      # Desktop System Tray entrypoint
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt
├── resource/
│   └── diagrama.gif
├── static/                      # Extracted web dashboard frontend
│   ├── app.js
│   ├── index.html
│   └── styles.css
├── src/
│   ├── core/
│   │   ├── __init__.py
│   │   ├── models.py            # Canonical models (WorkItem, TimeCycle, SyncResult)
│   │   └── sync_engine.py       # Agnostic sync orchestrator
│   ├── db/
│   │   ├── __init__.py
│   │   ├── database.py          # SQLite engine & SessionLocal
│   │   └── models.py            # SQLAlchemy models (Client, BoardConfig, AppSettings)
│   ├── providers/
│   │   ├── __init__.py
│   │   ├── base.py              # TaskSourceProvider & CalendarProvider interfaces
│   │   ├── sources/
│   │   │   ├── __init__.py
│   │   │   └── jira_source.py   # JiraSourceProvider adapter
│   │   └── calendars/
│   │       ├── __init__.py
│   │       ├── ics_provider.py  # Cross-platform .ics exporter
│   │       └── outlook_mapi.py  # Windows Outlook MAPI adapter
│   ├── server/
│   │   ├── __init__.py
│   │   └── web_server.py        # FastAPI local dashboard server
│   ├── services/
│   │   ├── __init__.py
│   │   ├── jira_service.py
│   │   ├── network_guard.py
│   │   └── outlook_service.py
│   └── utils/
│       ├── __init__.py
│       ├── date_utils.py
│       ├── jira_utils.py
│       └── logger.py
└── tests/
    ├── test_ics_provider.py
    ├── test_jira_service.py
    ├── test_network_guard.py
    ├── test_sync_engine.py
    └── test_web_server.py
```

## Installation

```bash
git clone git@github.com:msferraresi/board-cal-sync.git
cd board-cal-sync

python3 -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate
pip install -r requirements-dev.txt
```

## Usage

### Desktop Mode (System Tray + Web Dashboard)

```bash
python main.py
```

### Headless CLI (`cli.py`)

```bash
# List configured workspaces/clients as JSON
python cli.py list-clients --json

# Simulate sync without modifying the destination calendar (default: --dry-run)
python cli.py sync --dry-run --json

# Export synced items and sprints to an .ics file (cross-platform)
python cli.py sync --calendar ics --output board_cal_sync.ics --apply

# Target a specific client on Windows using Outlook MAPI
python cli.py sync --client "MyClient" --calendar outlook --apply
```

## Running Tests

```bash
pytest tests/ -v
```

Latest verification: **12 passed** (macOS / Python 3.14.0).

## Building the Executable (PyInstaller)

**Windows:**
```powershell
pyinstaller --noconfirm --onefile --windowed --add-data "static;static" --name BoardCalSync main.py
```

**macOS / Linux:**
```bash
pyinstaller --noconfirm --onefile --windowed --add-data "static:static" --name BoardCalSync main.py
```