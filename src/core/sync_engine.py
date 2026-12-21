from typing import Any, Optional

from src.core.models import SyncResult, TimeCycle, WorkItem
from src.providers.base import CalendarProvider, TaskSourceProvider
from src.utils.logger import logger


class SyncEngine:
    """
    Orquestador agnóstico de sincronización entre un origen de tareas
    (TaskSourceProvider) y un calendario destino (CalendarProvider).
    """

    def __init__(self, source: TaskSourceProvider, calendar: CalendarProvider):
        self.source = source
        self.calendar = calendar

    def sync_board(
        self,
        board_config: Any,
        workspace_name: str,
        workspace_domain: str = "",
        user_email: str = "",
        force: bool = False,
        dry_run: bool = False,
    ) -> SyncResult:
        """
        Ejecuta un ciclo de sincronización para un tablero puntual.
        Si dry_run=True, obtiene los datos y calcula el plan sin mutar el calendario.
        """
        board_name = getattr(board_config, "board_name", "Unnamed Board")
        logger.info(
            f"🔄 [SyncEngine] Sincronizando '{board_name}' "
            f"(source={self.source.__class__.__name__}, "
            f"calendar={self.calendar.__class__.__name__}, dry_run={dry_run})"
        )

        # 1. Obtener ítems y ciclos desde el proveedor de origen
        work_items: list[WorkItem] = self.source.fetch_work_items(
            board_config, force=force
        )
        time_cycles: list[TimeCycle] = self.source.fetch_time_cycles(board_config)

        if dry_run:
            logger.info(
                f"🧪 [Dry-Run] '{board_name}': {len(work_items)} ítems y "
                f"{len(time_cycles)} ciclos detectados. Sin cambios en el calendario."
            )
            return SyncResult(
                board_name=board_name,
                created=0,
                updated=0,
                unchanged=len(work_items) + len(time_cycles),
                dry_run=True,
                planned_items=len(work_items),
                planned_cycles=len(time_cycles),
            )

        # 2. Volcar al proveedor de calendario
        created, updated, unchanged = self.calendar.sync_events(
            items=work_items,
            cycles=time_cycles,
            board_config=board_config,
            workspace_name=workspace_name,
            domain=workspace_domain,
            user_email=user_email,
        )

        logger.info(
            f"📊 [{board_name}] Creados: {created} | "
            f"Actualizados: {updated} | Sin cambios: {unchanged}"
        )

        return SyncResult(
            board_name=board_name,
            created=created,
            updated=updated,
            unchanged=unchanged,
            dry_run=False,
            planned_items=len(work_items),
            planned_cycles=len(time_cycles),
        )

    def sync_all_boards(
        self,
        boards: list[Any],
        workspace_name: str,
        workspace_domain: str = "",
        user_email: str = "",
        force: bool = False,
        dry_run: bool = False,
    ) -> list[SyncResult]:
        results: list[SyncResult] = []
        for board in boards:
            if not getattr(board, "is_enabled", True):
                continue
            try:
                res = self.sync_board(
                    board_config=board,
                    workspace_name=workspace_name,
                    workspace_domain=workspace_domain,
                    user_email=user_email,
                    force=force,
                    dry_run=dry_run,
                )
                results.append(res)
            except Exception as err:
                board_name = getattr(board, "board_name", "Unknown")
                logger.error(
                    f"❌ [SyncEngine] Error sincronizando '{board_name}': {err}",
                    exc_info=True,
                )
                results.append(
                    SyncResult(
                        board_name=board_name,
                        dry_run=dry_run,
                        errors=[str(err)],
                    )
                )
        return results
