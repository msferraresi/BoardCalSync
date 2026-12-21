import json
import os
import sys
from typing import Any, Optional

import requests
import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.db.database import SessionLocal, init_db
from src.db.models import AppSettings, BoardConfig, Client
from src.utils.logger import LOG_FILE

app = FastAPI(title="BoardCalSync Admin")


def get_static_dir() -> str:
    if getattr(sys, "frozen", False):
        base_dir = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    else:
        base_dir = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )
    return os.path.join(base_dir, "static")


STATIC_DIR = get_static_dir()
if os.path.isdir(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- Schemas ---
class AppSettingsSchema(BaseModel):
    interval_minutes: int
    server_port: int


class ClientSchema(BaseModel):
    name: str = Field(..., min_length=1)
    domain: str = Field(..., min_length=1)
    email: str = Field(..., min_length=1)
    api_token: str = Field(..., min_length=1)
    is_active: bool = True
    time_window_start: str = "07:00"
    time_window_end: str = "20:00"
    active_weekdays_only: bool = True
    vpn_check_host: Optional[str] = None
    sync_interval_minutes: int = 60


class BoardConfigSchema(BaseModel):
    id: Optional[int] = None
    client_id: int
    board_id: Optional[int] = None
    board_name: str
    custom_jql: str
    hours_per_sp: int = 4
    fields_mapping: list[dict[str, Any]] = []


# --- Endpoints App Settings ---
@app.get("/api/settings")
def get_settings(db: Session = Depends(get_db)):
    s = db.query(AppSettings).first() or AppSettings()
    return {
        "interval_minutes": s.interval_minutes or 15,
        "server_port": s.server_port or 8765,
    }


@app.post("/api/settings")
def update_settings(data: AppSettingsSchema, db: Session = Depends(get_db)):
    s = db.query(AppSettings).first()
    if not s:
        s = AppSettings()
        db.add(s)
    s.interval_minutes = data.interval_minutes
    s.server_port = data.server_port
    db.commit()
    return {"success": True}


# --- Endpoints Clientes ---
@app.get("/api/clients")
def list_clients(db: Session = Depends(get_db)):
    clients = db.query(Client).all()
    res = []
    for c in clients:
        if not c.name and not c.domain:
            continue
        res.append(
            {
                "id": c.id,
                "name": c.name or "Sin Nombre",
                "domain": c.domain or "",
                "email": c.email or "",
                "is_active": c.is_active if c.is_active is not None else True,
                "time_window": f"{c.time_window_start or '07:00'} - {c.time_window_end or '20:00'}",
                "sync_interval_minutes": getattr(c, "sync_interval_minutes", 60) or 60,
                "boards_count": len(c.boards) if c.boards else 0,
            }
        )
    return res


@app.post("/api/clients")
def create_client(c_data: ClientSchema, db: Session = Depends(get_db)):
    if not c_data.name.strip() or not c_data.domain.strip():
        raise HTTPException(400, "Nombre y Dominio son obligatorios")
    c = Client(
        name=c_data.name.strip(),
        domain=c_data.domain.strip()
        .replace("https://", "")
        .replace("http://", "")
        .rstrip("/"),
        email=c_data.email.strip(),
        api_token=c_data.api_token.strip(),
        time_window_start=c_data.time_window_start,
        time_window_end=c_data.time_window_end,
        sync_interval_minutes=c_data.sync_interval_minutes,
        vpn_check_host=c_data.vpn_check_host.strip() if c_data.vpn_check_host else None,
    )
    db.add(c)
    db.commit()
    return {"success": True}


@app.delete("/api/clients/{client_id}")
def delete_client(client_id: int, db: Session = Depends(get_db)):
    c = db.query(Client).filter(Client.id == client_id).first()
    if c:
        db.delete(c)
        db.commit()
    return {"success": True}


# --- Endpoints Introspección Jira ---
@app.get("/api/clients/{client_id}/jira-boards")
def get_jira_boards(client_id: int, db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(404, "Cliente no encontrado")
    auth = (client.email, client.api_token)
    all_boards, start_at = [], 0
    try:
        while True:
            r = requests.get(
                f"https://{client.domain}/rest/agile/1.0/board?startAt={start_at}&maxResults=50",
                auth=auth,
                timeout=10,
            )
            r.raise_for_status()
            data = r.json()
            vals = data.get("values", [])
            all_boards.extend(vals)
            if data.get("isLast", True) or not vals:
                break
            start_at += 50
        return sorted(all_boards, key=lambda x: str(x.get("name", "")).lower())
    except Exception as e:
        raise HTTPException(400, f"Error consultando Jira: {str(e)}")


@app.get("/api/clients/{client_id}/jira-fields")
def get_jira_fields(client_id: int, db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(404, "Cliente no encontrado")
    try:
        r = requests.get(
            f"https://{client.domain}/rest/api/3/field",
            auth=(client.email, client.api_token),
            timeout=10,
        )
        r.raise_for_status()
        fields = r.json()
        result = []
        for f in fields:
            t = f.get("schema", {}).get("type", "custom")
            result.append({"id": f.get("id", ""), "name": f.get("name", ""), "type": t})
        return sorted(result, key=lambda x: str(x["name"]).lower())
    except Exception as e:
        raise HTTPException(400, f"Error obteniendo campos: {str(e)}")


# --- Endpoints Tableros ---
@app.get("/api/clients/{client_id}/boards")
def list_boards(client_id: int, db: Session = Depends(get_db)):
    boards = db.query(BoardConfig).filter(BoardConfig.client_id == client_id).all()
    res = []
    for b in boards:
        res.append(
            {
                "id": b.id,
                "board_id": b.board_id,
                "board_name": b.board_name,
                "custom_jql": b.custom_jql,
                "hours_per_sp": b.hours_per_sp,
                "fields_mapping": json.loads(b.fields_mapping_json or "[]"),
            }
        )
    return res


@app.post("/api/boards")
def save_or_update_board(data: BoardConfigSchema, db: Session = Depends(get_db)):
    if data.id:
        board = db.query(BoardConfig).filter(BoardConfig.id == data.id).first()
        if not board:
            raise HTTPException(404, "Tablero no encontrado")
        board.board_id = data.board_id
        board.board_name = data.board_name
        board.custom_jql = data.custom_jql
        board.hours_per_sp = data.hours_per_sp
        board.fields_mapping_json = json.dumps(data.fields_mapping)
    else:
        board = BoardConfig(
            client_id=data.client_id,
            board_id=data.board_id,
            board_name=data.board_name,
            custom_jql=data.custom_jql,
            hours_per_sp=data.hours_per_sp,
            fields_mapping_json=json.dumps(data.fields_mapping),
        )
        db.add(board)
    db.commit()
    return {"success": True}


@app.delete("/api/boards/{board_id}")
def delete_board(board_id: int, db: Session = Depends(get_db)):
    b = db.query(BoardConfig).filter(BoardConfig.id == board_id).first()
    if b:
        db.delete(b)
        db.commit()
    return {"success": True}


# --- Endpoint de Logs con Filtro ---
@app.get("/api/logs")
def get_logs(filter_text: str = Query("", alias="filter"), limit: int = 300):
    if not os.path.exists(LOG_FILE):
        return {"logs": ["El archivo de log aún no se ha generado."]}
    try:
        with open(LOG_FILE, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        if filter_text.strip():
            q = filter_text.lower().strip()
            lines = [line for line in lines if q in line.lower()]
        return {"logs": lines[-limit:]}
    except Exception as e:
        return {"logs": [f"Error leyendo logs: {str(e)}"]}


@app.get("/")
def index():
    index_path = os.path.join(STATIC_DIR, "index.html")
    if not os.path.exists(index_path):
        raise HTTPException(404, "Archivo index.html no encontrado en static/")
    return FileResponse(index_path)


def run_server(port: int = 8765):
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")
    init_db()
    uvicorn.run(app, host="127.0.0.1", port=port, log_config=None, access_log=False)
