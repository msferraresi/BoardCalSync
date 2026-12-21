<p align="right">
  <a href="README.md">English</a> | <a href="README.es.md"><b>Español</b></a>
</p>

# BoardCalSync (`board-cal-sync`)

Aplicación de escritorio y CLI *headless* diseñada para sincronizar tableros de tareas (actualmente **Jira**) con calendarios (**Outlook Desktop vía MAPI** en Windows y exportación **`.ics`** en macOS/Linux/Windows). Está construida sobre una arquitectura desacoplada **Ports & Adapters** para sumar fácilmente nuevos orígenes de tareas, calendarios destino e integraciones con agentes de IA.

<p align="center">
  <img src="resource/diagrama.gif" alt="Diagrama de flujo de BoardCalSync" width="720" />
</p>

## Características principales

- **Arquitectura desacoplada (Ports & Adapters):** `SyncEngine` agnóstico que orquesta modelos canónicos (`WorkItem`, `TimeCycle`, `SyncResult`) a través de las interfaces `TaskSourceProvider` y `CalendarProvider`.
- **CLI *headless* (`cli.py`):** Interfaz de línea de comandos con `--dry-run`, `--apply`, `--calendar {outlook,ics}`, `--output`, `--force` y `--json` pensada para terminal y *skills* de agentes de IA.
- **Soporte multi-calendario:**
  - `OutlookMAPIProvider`: Sincronización directa con Outlook Desktop vía MAPI COM en Windows.
  - `ICSProvider`: Exportador multiplataforma (solo librería estándar de Python) que genera archivos `.ics` compatibles con Apple Calendar, Google Calendar y Outlook.
- **Bandeja del sistema y panel web:** Panel local de configuración montado sobre FastAPI con archivos estáticos independientes (`static/`).
- **Guardas de red y horario:** Ventanas horarias configurables, filtro de días hábiles y verificación de VPN (`src/services/network_guard.py`).

## Estructura del proyecto

```text
board-cal-sync/
├── cli.py                       # Punto de entrada CLI headless (list-clients, sync)
├── main.py                      # Punto de entrada de escritorio (System Tray)
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt
├── resource/
│   └── diagrama.gif
├── static/                      # Frontend extraído del panel web
│   ├── app.js
│   ├── index.html
│   └── styles.css
├── src/
│   ├── core/
│   │   ├── __init__.py
│   │   ├── models.py            # Modelos canónicos (WorkItem, TimeCycle, SyncResult)
│   │   └── sync_engine.py       # Orquestador agnóstico de sincronización
│   ├── db/
│   │   ├── __init__.py
│   │   ├── database.py          # Motor SQLite y SessionLocal
│   │   └── models.py            # Modelos SQLAlchemy (Client, BoardConfig, AppSettings)
│   ├── providers/
│   │   ├── __init__.py
│   │   ├── base.py              # Interfaces TaskSourceProvider y CalendarProvider
│   │   ├── sources/
│   │   │   ├── __init__.py
│   │   │   └── jira_source.py   # Adaptador JiraSourceProvider
│   │   └── calendars/
│   │       ├── __init__.py
│   │       ├── ics_provider.py  # Exportador multiplataforma .ics
│   │       └── outlook_mapi.py  # Adaptador Outlook MAPI para Windows
│   ├── server/
│   │   ├── __init__.py
│   │   └── web_server.py        # Servidor FastAPI del panel local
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

## Instalación

```bash
git clone git@github.com:msferraresi/board-cal-sync.git
cd board-cal-sync

python3 -m venv venv
source venv/bin/activate   # En Windows: venv\Scripts\activate
pip install -r requirements-dev.txt
```

## Uso

### Modo escritorio (System Tray + Panel Web)

```bash
python main.py
```

### CLI *headless* (`cli.py`)

```bash
# Listar espacios de trabajo / clientes configurados en JSON
python cli.py list-clients --json

# Simular sincronización sin modificar el calendario (--dry-run por defecto)
python cli.py sync --dry-run --json

# Exportar ítems y sprints a un archivo .ics (multiplataforma)
python cli.py sync --calendar ics --output board_cal_sync.ics --apply

# Sincronizar un cliente específico en Windows usando Outlook MAPI
python cli.py sync --client "MiCliente" --calendar outlook --apply
```

## Ejecución de tests

```bash
pytest tests/ -v
```

Última verificación: **12 passed** (macOS / Python 3.14.0).

## Compilación del ejecutable (PyInstaller)

**Windows:**
```powershell
pyinstaller --noconfirm --onefile --windowed --add-data "static;static" --name BoardCalSync main.py
```

**macOS / Linux:**
```bash
pyinstaller --noconfirm --onefile --windowed --add-data "static:static" --name BoardCalSync main.py
```