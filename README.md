<div align="center">

# BoardCalSync

**Sync your boards, tasks, and sprints with any calendar — cross-platform and agent-ready.**

<img src="resource/diagrama.gif" alt="BoardCalSync Diagram" width="180" />

<p>
  🇺🇸 <strong>English</strong> | <a href="README.es.md">🇪🇸 Español</a>
</p>

</div>

BoardCalSync is a local-first synchronization tool that bridges task management boards (starting with **Jira Software**, extensible to **Trello** and other sources) with calendars (starting with **Outlook/Teams via MAPI COM on Windows**, extensible to **Google Calendar**, **Microsoft Graph**, and universal **.ics** exports).

It includes a local **FastAPI + SQLite** web dashboard for multi-tenant configuration, dynamic field introspection, VPN/time-window guards, live log viewing, and a System Tray controller. It is designed with a **Ports & Adapters** architecture so it can run both as a desktop app and as a headless CLI/skill for AI agents.

---

## 🚀 Key Features

- **Extensible Architecture (Ports & Adapters):** Decouples task sources (`Jira`, planned `Trello`, `Linear`, etc.) from calendar destinations (`Outlook MAPI`, planned `Google Calendar`, `.ics`, etc.) using canonical models (`WorkItem` and `TimeCycle`).
- **Multi-Tenant Architecture:** Manage multiple clients/workspaces independently, each with its own sync interval (`sync_interval_minutes`) and operating time windows.
- **Connectivity & VPN Guard (`NetworkGuard`):** Validates operating hours (e.g., `07:00` – `20:00`, weekdays only) and verifies host/VPN reachability before querying APIs to avoid noisy error logs.
- **Unique Calendar Identification:** Events are prefixed with the client tag and normalized status labels (e.g., `[Acme] [PROJ-101] [ESTADO: EN CURSO]`) for easy filtering and conditional coloring.
- **Dynamic Field Introspection & Mapping:** Automatically fetches the source field catalog and lets you map roles interactively (`Real Start Date`, `Real End Date`, `Expected Start Date`, `Expected End Date`, `Story Points`).
- **Effort Calculation & Worklog Support:** Converts Story Points into projected work hours. For tickets without points (such as support tasks or bugs), it automatically calculates and displays logged user hours (worklog) in the event subject and body.
- **Collaborator & Shared Team Support:** Compatible with custom JQL filters for collaborator fields without distorting active sprint metrics.
- **Sprint / Cycle Metrics:** Generates Sprint calendar events with explicit state tags (`[ESTADO: ACTIVO]` / `[ESTADO: CERRADO]`), Story Point progress (estimated vs. completed), and resolved vs. pending ticket breakdowns.
- **Built-in Log Console:** Web UI tab with a live viewer and real-time search/filter by client, ticket, or error.
- **No Azure AD Required (Windows MAPI):** Direct native connection via MAPI COM with the locally installed Outlook desktop client.
- **External Static Frontend:** Clean separation of HTML, CSS, and JS assets under `static/` at the project root.

---

## 📁 Project Structure

```text
BoardCalSync/
├── resource/
│   ├── images.png              # System tray icon
│   └── diagrama.gif            # Architecture / demo animation
├── static/
│   ├── index.html              # Web control panel UI
│   ├── styles.css              # Dashboard styles
│   └── app.js                  # Frontend logic
├── src/
│   ├── core/
│   │   ├── models.py           # Canonical models: WorkItem, TimeCycle, SyncResult
│   │   └── sync_engine.py      # Source/calendar-agnostic orchestrator (WIP)
│   ├── providers/
│   │   ├── base.py             # Abstract interfaces: TaskSourceProvider & CalendarProvider
│   │   ├── sources/            # Jira (current), Trello (planned)
│   │   └── calendars/          # Outlook MAPI (current), Google Calendar / ICS (planned)
│   ├── db/
│   │   ├── database.py         # SQLAlchemy engine and session
│   │   └── models.py           # Models: Client, BoardConfig, AppSettings
│   ├── server/
│   │   └── web_server.py       # FastAPI REST API and static asset server
│   ├── services/
│   │   ├── jira_service.py     # Jira REST API / Agile API integration
│   │   ├── outlook_service.py  # Outlook calendar manipulation via MAPI COM
│   │   └── network_guard.py    # Time window and VPN host validation
│   └── utils/
│       ├── date_utils.py       # Effective date resolution and all-day ranges
│       ├── jira_utils.py       # JQL sanitization, Story Points, and Worklog helpers
│       └── logger.py           # Rotating logger persisted to app.log
├── tests/
│   ├── conftest.py             # Isolated pytest fixtures
│   ├── test_network_guard.py   # Network and schedule validation tests
│   ├── test_jira_service.py    # Jira filtering and parsing tests
│   └── test_web_server.py      # FastAPI and SQLite endpoint tests
├── app.db                      # SQLite database (generated at runtime)
├── app.log                     # Local log file (generated at runtime)
├── main.py                     # Desktop entry point and System Tray orchestrator
├── pytest.ini                  # Pytest configuration
├── README.md                   # Project documentation
├── requirements.txt            # Production / runtime dependencies (with platform markers)
└── requirements-dev.txt        # Development, testing, and build dependencies
```

---

## ⚙️ Prerequisites

- **Python 3.10+** (Windows, macOS, or Linux for development and testing).
- **For Outlook/Teams MAPI local sync:** Windows 10/11 x64 with Microsoft Outlook installed and configured.
- **For Jira Cloud:** An Atlassian API token generated at `id.atlassian.com`.

---

## 🛠️ Installation & Setup

### Windows (PowerShell)

```powershell
# 1. Create and activate a virtual environment
python -m venv venv
.\venv\Scripts\activate

# 2. Install development and testing dependencies
pip install -r requirements-dev.txt
```

### macOS / Linux (Bash/Zsh)

```bash
# 1. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install development and testing dependencies (pywin32 is skipped automatically)
pip install -r requirements-dev.txt
```

---

## 💻 Running in Development

```bash
python main.py
```

On startup:

1. Database tables are automatically created in `app.db` if they do not exist.
2. The local web server starts at `http://127.0.0.1:8765`.
3. The background synchronization loop begins.
4. An interactive icon is placed in the System Tray.

---

## 📌 System Tray Menu

Right-click the tray icon to access:

- **Configuración ⚙️:** Opens the web management UI in your browser (`General`, `Connections`, and `Logs` tabs).
- **Sincronizar 🔄:** Dynamic submenu to trigger:
  - **Todos los clientes 🌐:** Forces a full sync of all active clients.
  - **[Individual client]:** Forces an immediate sync for the selected client, ignoring its interval.
- **Ver Logs 📄:** Opens the local `app.log` file with your default editor.
- **Pausar / Reanudar ⏸️:** Pauses or resumes automatic background polling.
- **Salir ❌:** Cleanly stops the server and exits the application.

---

## 🧪 Running Tests

```bash
pytest tests/ -v
```

---

## 🎨 Conditional Formatting in Microsoft Teams

To highlight synced events by status in **Teams > Calendar > Settings (⚙️) > Conditional formatting**, create the following rules using **Subject includes**:

| Rule | Condition (*Subject includes*) | Suggested Color |
| :--- | :--- | :--- |
| **Closed Sprint** | `[ESTADO: CERRADO]` | Dark green |
| **Active Sprint** | `[ESTADO: ACTIVO]` | Yellow |
| **Closed Ticket** | `[ESTADO: FINALIZADO]`, `[ESTADO: CERRADO]`, `[ESTADO: RESUELTO]`, `[ESTADO: DONE]` | Dark green / Green |
| **Blocked / Waiting Ticket** | `[ESTADO: EN ESPERA]`, `[ESTADO: BLOQUEADO]` | Peach / Orange |
| **In Progress Ticket** | `[ESTADO: EN CURSO]`, `[ESTADO: EN DESARROLLO]`, `[ESTADO: IN PROGRESS]` | Plum / Purple |

> **Priority note:** Place **Closed Sprint** above **Active Sprint** so Teams evaluates rules in cascade and applies the right color.

---

## 📦 Packaging to Executable

### Windows (PowerShell)

```powershell
# Remove previous builds
Remove-Item -Recurse -Force build, dist -ErrorAction SilentlyContinue

# Build standalone executable
pyinstaller --noconsole --onefile `
  --collect-all uvicorn `
  --collect-all sqlalchemy `
  --collect-all fastapi `
  --collect-all pydantic `
  --add-data "resource;resource" `
  --add-data "static;static" `
  --name BoardCalSync main.py
```

### macOS / Linux (Bash/Zsh)

```bash
pyinstaller --noconsole --onefile \
  --collect-all uvicorn \
  --collect-all sqlalchemy \
  --collect-all fastapi \
  --collect-all pydantic \
  --add-data "resource:resource" \
  --add-data "static:static" \
  --name BoardCalSync main.py
```

The executable will be generated at `dist/BoardCalSync.exe` (Windows) or `dist/BoardCalSync` (macOS/Linux).