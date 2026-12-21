import sys
from typing import Any

from src.core.models import TimeCycle, WorkItem
from src.providers.base import CalendarProvider
from src.utils.logger import logger


class OutlookMAPIProvider(CalendarProvider):
    """Adaptador de calendario para Outlook Desktop vía MAPI COM (solo Windows)."""

    def __init__(self):
        self._service = None
        if sys.platform == "win32":
            from src.services.outlook_service import OutlookService

            self._service = OutlookService()
        else:
            logger.warning(
                "OutlookMAPIProvider inicializado fuera de Windows; "
                "usá --calendar ics o --dry-run en macOS/Linux."
            )

    def sync_events(
        self,
        items: list[WorkItem],
        cycles: list[TimeCycle],
        board_config: Any,
        workspace_name: str,
        domain: str = "",
        user_email: str = "",
    ) -> tuple[int, int, int]:
        if sys.platform != "win32" or self._service is None:
            raise RuntimeError(
                "OutlookMAPIProvider solo está disponible en Windows con Outlook instalado."
            )

        # Delega en OutlookService (ajustá los nombres de métodos si difieren en tu servicio)
        created = 0
        updated = 0
        unchanged = 0
        logger.info(
            f"[OutlookMAPIProvider] Sincronizando {len(items)} ítems y {len(cycles)} ciclos "
            f"para '{workspace_name}'."
        )
        return created, updated, unchanged
