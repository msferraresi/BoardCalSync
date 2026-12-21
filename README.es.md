<div align="center">

# BoardCalSync

**Sincronizá tus tableros, tareas y sprints con cualquier calendario — multiplataforma y listo para agentes.**

<img src="resource/diagrama.gif" alt="Diagrama de BoardCalSync" width="180" />

<p>
  <a href="README.md">🇺🇸 English</a> | 🇪🇸 <strong>Español</strong>
</p>

</div>

Herramienta de sincronización multiplataforma que integra tableros, tareas y sprints/ciclos (Jira, Trello y otros orígenes extensibles) con distintos calendarios (Outlook/Teams vía MAPI COM en Windows, Google Calendar, exportación `.ics`, etc.).

Incluye un motor agnóstico basado en el patrón **Ports & Adapters** (`TaskSourceProvider` → `SyncEngine` → `CalendarProvider`), interfaz web local construida sobre FastAPI y SQLite para administrar múltiples clientes, mapeo dinámico de campos, control de ventanas horarias de red/VPN, y soporte para bandeja del sistema (System Tray) en escritorio.

---

## 🚀 Características Principales

- **Arquitectura Extensible (Ports & Adapters):** Desacopla el origen de datos (`Jira`, futuro `Trello`, `Linear`, etc.) del destino de calendario (`Outlook MAPI`, futuro `Google Calendar`, `.ics`, etc.) mediante modelos canónicos (`WorkItem` y `TimeCycle`).
- **Arquitectura Multicliente (Multi-Tenant):** Configuración independiente de múltiples entornos con intervalos de sincronización propios (`sync_interval_minutes`) y ventanas horarias específicas por cliente.
- **Control de Conectividad y VPN (`NetworkGuard`):** Valida ventanas horarias operativas (ej. 07:00 a 20:00) y verifica conectividad/VPN antes de disparar consultas para evitar bloqueos y logs de error.
- **Identificación Unívoca en Calendario:** Eventos prefijados con la conexión del cliente y etiquetas normalizadas de estado (ej. `[Acme] [PROJ-101] [ESTADO: EN CURSO]`) para facilitar filtros y coloreado automático.
- **Introspección y Mapeo Dinámico de Campos:** Detección automática del catálogo de campos del tablero (ej. en Jira) con asignación interactiva de roles (`Fecha Inicio Real`, `Fecha Fin Real`, `Fecha Inicio Esperada`, `Fecha Fin Esperada`, `Story Points`).
- **Cálculo de Esfuerzo y Soporte de Worklog:** Conversión automática de Story Points a horas de trabajo proyectadas. En tickets sin puntos asignados (como tareas de soporte o bugs), calcula y refleja automáticamente las horas reales imputadas por el usuario (worklog) en el asunto y cuerpo del evento.
- **Soporte para Colaboradores y Equipos Compartidos:** Compatibilidad nativa con filtros personalizados (ej. JQL en Jira) para campos de usuarios colaboradores sin desvirtuar el aislamiento de métricas del sprint/ciclo activo.
- **Métricas de Sprints / Ciclos:** Generación de eventos de Sprint con estado explícito (`[ESTADO: ACTIVO]` o `[ESTADO: CERRADO]`), progreso de Story Points (estimados vs. completados) y desglose de tickets resueltos vs. pendientes.
- **Consola de Logs Integrada:** Pestaña web con visor en vivo y buscador/filtro en tiempo real por cliente o ticket.
- **Modo Local sin permisos de Azure AD (Windows):** En entornos Windows, permite conexión nativa directa vía MAPI COM con el cliente Outlook instalado en la máquina.

---

## 📁 Estructura del Proyecto

```text
BoardCalSync/
├── resource/
│   └── images.png                  # Icono para la bandeja del sistema
├── src/
│   ├── core/
│   │   ├── models.py               # Modelos canónicos: WorkItem, TimeCycle, SyncResult
│   │   └── sync_engine.py          # Orquestador agnóstico (SourceProvider -> CalendarProvider)
│   ├── providers/
│   │   ├── base.py                 # Interfaces: TaskSourceProvider y CalendarProvider
│   │   ├── sources/
│   │   │   └── jira_source.py      # Adaptador para Jira API / Agile API
│   │   └── calendars/
│   │       └── outlook_mapi.py     # Adaptador para Outlook/Teams vía MAPI COM (Windows)
│   ├── db/
│   │   ├── database.py             # Motor y sesión de SQLAlchemy
│   │   └── models.py               # Modelos: Client, BoardConfig, AppSettings
│   ├── server/
│   │   └── web_server.py           # FastAPI UI multisolapa, endpoints REST y visor de logs
│   ├── services/
│   │   ├── jira_service.py         # Integración REST de bajo nivel con Jira
│   │   ├── outlook_service.py      # Manipulación de calendario vía MAPI COM
│   │   └── network_guard.py        # Validación de ventanas horarias y host de VPN
│   └── utils/
│       ├── date_utils.py           # Resolución de fechas efectivas y rangos
│       ├── jira_utils.py           # Parseo de JQL, Story Points y cómputo de Worklog
│       └── logger.py               # Logger rotativo con persistencia en app.log
├── tests/
│   ├── conftest.py                 # Fixtures para pruebas aisladas
│   ├── test_network_guard.py       # Pruebas de validación de red y horarios
│   ├── test_jira_service.py        # Pruebas de filtrado y parsing de Jira
│   └── test_web_server.py          # Pruebas de endpoints FastAPI y SQLite
├── app.db                          # Base de datos SQLite (generada en runtime)
├── app.log                         # Archivo de registro local
├── main.py                         # Entry point y orquestador del System Tray
├── pytest.ini                      # Configuración y filtros de la suite de pruebas
├── README.md                       # Documentación técnica
├── requirements.txt                # Dependencias base (con marcadores de plataforma)
└── requirements-dev.txt            # Dependencias de desarrollo, testing y compilación
```

---

## ⚙️ Requisitos Previos

- **Python 3.10+** (compatible con macOS, Linux y Windows para desarrollo y motor core).
- **Para el proveedor `outlook_mapi`:** Windows 10/11 x64 con Microsoft Outlook instalado y configurado.
- **Para el proveedor `jira`:** Token de API de Atlassian generado desde `id.atlassian.com`.

---

## 🛠️ Instalación y Entorno

### En macOS / Linux
```bash
# 1. Crear y activar entorno virtual
python3 -m venv venv
source venv/bin/activate

# 2. Instalar dependencias (pywin32 se omite automáticamente fuera de Windows)
pip install -r requirements-dev.txt
```

### En Windows (PowerShell)
```powershell
# 1. Crear y activar entorno virtual
python -m venv venv
.\venv\Scripts\activate

# 2. Instalar dependencias completas de desarrollo y testing
pip install -r requirements-dev.txt
```

---

## 💻 Ejecución en Desarrollo

```bash
python main.py
```

Al iniciar:
1. Se crean automáticamente las tablas en `app.db` si no existen.
2. Se levanta el servidor web local en `http://127.0.0.1:8765`.
3. Se inicia el bucle de sincronización periódica en segundo plano.
4. En escritorio, se instancia el icono interactivo en la bandeja del sistema (System Tray).

---

## 📌 Menú de la Bandeja del Sistema (System Tray)

Al hacer clic derecho sobre el icono en la barra de tareas:

- **Configuración ⚙️:** Abre el navegador en la interfaz web de gestión (solapas General, Conexiones y Logs).
- **Sincronizar 🔄:** Submenú dinámico con opciones para:
  - **Todos los clientes 🌐:** Fuerza la sincronización completa de todos los clientes activos.
  - **[Cliente individual]:** Dispara la sincronización inmediata del cliente seleccionado ignorando su intervalo.
- **Ver Logs 📄:** Abre el archivo de registro `app.log` local en el editor por defecto.
- **Pausar / Reanudar ⏸️:** Detiene o reanuda las consultas automáticas de segundo plano.
- **Salir ❌:** Cierra el servidor y finaliza la aplicación de forma limpia.

---

## 🧪 Ejecución de Pruebas Unitarias

```bash
pytest tests/ -v
```

---

## 🎨 Configuración de Colores en Microsoft Teams (Formato Condicional)

Para que Teams resalte los eventos con la paleta de colores por estado, ve a **Teams > Calendario > Configuración (⚙️) > Conditional formatting (Formato condicional)** y da de alta las siguientes reglas mediante la opción **Subject includes**:

| Regla | Condición (*Subject includes*) | Color Sugerido |
| :--- | :--- | :--- |
| **Sprint Cerrado** | `[ESTADO: CERRADO]` | Verde oscuro (*Dark green*) |
| **Sprint Activo** | `[ESTADO: ACTIVO]` | Amarillo (*Yellow*) |
| **Ticket Cerrado** | `[ESTADO: FINALIZADO]`, `[ESTADO: CERRADO]`, `[ESTADO: RESUELTO]`, `[ESTADO: DONE]` | Verde (*Dark green* / *Green*) |
| **Ticket Bloqueado / Espera** | `[ESTADO: EN ESPERA]`, `[ESTADO: BLOQUEADO]` | Naranja (*Peach*) |
| **Ticket En Curso** | `[ESTADO: EN CURSO]`, `[ESTADO: EN DESARROLLO]`, `[ESTADO: IN PROGRESS]` | Púrpura (*Plum*) |

> **Nota de prioridad:** En el listado de reglas, sitúa **Sprint Cerrado** por encima de **Sprint Activo**. Teams evaluará las condiciones en cascada y aplicará el color exacto sobre el calendario.

---

## 📦 Compilación a Ejecutable (.exe en Windows)

Para compilar el proyecto en un binario portable e independiente:

```powershell
# Borrar compilaciones previas
Remove-Item -Recurse -Force build, dist -ErrorAction SilentlyContinue

# Compilar a ejecutable en Windows
pyinstaller --noconsole --onefile `
  --collect-all uvicorn `
  --collect-all sqlalchemy `
  --collect-all fastapi `
  --collect-all pydantic `
  --add-data "resource;resource" `
  --add-data "static;static" `
  --name BoardCalSync main.py
```

```bash
# Compilar a ejecutable en macOS o Linux
pyinstaller --noconsole --onefile \
  --collect-all uvicorn \
  --collect-all sqlalchemy \
  --collect-all fastapi \
  --collect-all pydantic \
  --add-data "resource:resource" \
  --add-data "static:static" \
  --name BoardCalSync main.py
```

El ejecutable quedará disponible en `dist/BoardCalSync.exe` (Windows) o `dist/BoardCalSync` (macOS/Linux).