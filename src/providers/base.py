from abc import ABC, abstractmethod
from typing import Any

from src.core.models import TimeCycle, WorkItem


class TaskSourceProvider(ABC):
    """Interfaz base para proveedores de origen de tareas (Jira, Trello, Linear, etc.)."""

    @abstractmethod
    def fetch_work_items(
        self, board_config: Any, force: bool = False
    ) -> list[WorkItem]:
        """Obtiene las tareas/tickets activos de un tablero."""
        raise NotImplementedError

    @abstractmethod
    def fetch_time_cycles(self, board_config: Any) -> list[TimeCycle]:
        """Obtiene los ciclos/sprints asociados a un tablero."""
        raise NotImplementedError


class CalendarProvider(ABC):
    """Interfaz base para proveedores de calendario destino (Outlook MAPI, Google, ICS, etc.)."""

    @abstractmethod
    def sync_events(
        self,
        items: list[WorkItem],
        cycles: list[TimeCycle],
        board_config: Any,
        workspace_name: str,
        domain: str = "",
        user_email: str = "",
    ) -> tuple[int, int, int]:
        """
        Sincroniza ítems y ciclos en el calendario destino.
        Retorna una tupla (created, updated, unchanged).
        """
        raise NotImplementedError
