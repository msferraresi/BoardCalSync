from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Optional


@dataclass
class WorkItem:
    """Representación agnóstica de una tarea/ticket proveniente de cualquier tablero."""

    id: str
    title: str
    status: str
    url: str = ""
    start_date: Optional[date | datetime] = None
    end_date: Optional[date | datetime] = None
    story_points: Optional[float] = None
    logged_hours: Optional[float] = None
    description: str = ""
    extra_fields: dict[str, Any] = field(default_factory=dict)


@dataclass
class TimeCycle:
    """Representación agnóstica de un ciclo de tiempo (Sprint, Iteración, Milestone)."""

    id: str
    name: str
    state: str  # ej: "active", "closed", "future"
    start_date: Optional[date | datetime] = None
    end_date: Optional[date | datetime] = None
    total_points: float = 0.0
    completed_points: float = 0.0
    total_items: int = 0
    completed_items: int = 0
    extra_fields: dict[str, Any] = field(default_factory=dict)


@dataclass
class SyncResult:
    """Resultado estructurado de un ciclo de sincronización."""

    board_name: str
    created: int = 0
    updated: int = 0
    unchanged: int = 0
    dry_run: bool = False
    planned_items: int = 0
    planned_cycles: int = 0
    errors: list[str] = field(default_factory=list)
