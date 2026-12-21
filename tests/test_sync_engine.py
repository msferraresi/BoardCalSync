from types import SimpleNamespace
from unittest.mock import MagicMock

from src.core.models import TimeCycle, WorkItem
from src.core.sync_engine import SyncEngine


def _make_board(name: str = "Board A", is_enabled: bool = True):
    return SimpleNamespace(board_name=name, is_enabled=is_enabled, board_id=1)


def _sample_items():
    return [
        WorkItem(
            id="TASK-1",
            title="Implementar SyncEngine",
            status="In Progress",
            url="https://example.atlassian.net/browse/TASK-1",
        )
    ]


def _sample_cycles():
    return [
        TimeCycle(
            id="10",
            name="Sprint 10",
            state="active",
        )
    ]


def test_sync_board_dry_run_does_not_call_calendar():
    source = MagicMock()
    calendar = MagicMock()
    source.fetch_work_items.return_value = _sample_items()
    source.fetch_time_cycles.return_value = _sample_cycles()

    engine = SyncEngine(source=source, calendar=calendar)
    result = engine.sync_board(
        board_config=_make_board(),
        workspace_name="Demo",
        dry_run=True,
    )

    assert result.dry_run is True
    assert result.planned_items == 1
    assert result.planned_cycles == 1
    assert result.created == 0
    assert result.updated == 0
    assert result.unchanged == 2
    calendar.sync_events.assert_not_called()


def test_sync_board_apply_calls_calendar():
    source = MagicMock()
    calendar = MagicMock()
    source.fetch_work_items.return_value = _sample_items()
    source.fetch_time_cycles.return_value = _sample_cycles()
    calendar.sync_events.return_value = (2, 1, 0)

    engine = SyncEngine(source=source, calendar=calendar)
    result = engine.sync_board(
        board_config=_make_board(),
        workspace_name="Demo",
        workspace_domain="example.atlassian.net",
        user_email="dev@example.com",
        dry_run=False,
    )

    assert result.dry_run is False
    assert result.created == 2
    assert result.updated == 1
    assert result.unchanged == 0
    calendar.sync_events.assert_called_once()


def test_sync_all_boards_skips_disabled_and_captures_errors():
    source = MagicMock()
    calendar = MagicMock()
    source.fetch_work_items.side_effect = [
        RuntimeError("Jira timeout"),
        _sample_items(),
    ]
    source.fetch_time_cycles.return_value = []
    calendar.sync_events.return_value = (1, 0, 0)

    boards = [
        _make_board("Disabled", is_enabled=False),
        _make_board("Broken", is_enabled=True),
        _make_board("Healthy", is_enabled=True),
    ]

    engine = SyncEngine(source=source, calendar=calendar)
    results = engine.sync_all_boards(
        boards=boards, workspace_name="Demo", dry_run=False
    )

    assert len(results) == 2
    assert results[0].board_name == "Broken"
    assert results[0].errors == ["Jira timeout"]
    assert results[1].board_name == "Healthy"
    assert results[1].created == 1
