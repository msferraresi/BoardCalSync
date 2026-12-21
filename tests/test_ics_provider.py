from datetime import date, datetime, timezone

from src.core.models import TimeCycle, WorkItem
from src.providers.calendars.ics_provider import ICSProvider


def test_ics_provider_exports_items_and_cycles(tmp_path):
    output_file = tmp_path / "out.ics"
    provider = ICSProvider(output_path=output_file)

    items = [
        WorkItem(
            id="DEV-42",
            title="Fix, sync; parser\nline",
            status="In Review",
            url="https://example.atlassian.net/browse/DEV-42",
            start_date=datetime(2026, 12, 21, 9, 0, tzinfo=timezone.utc),
            end_date=datetime(2026, 12, 21, 10, 0, tzinfo=timezone.utc),
            description="Line 1\nLine 2",
        )
    ]
    cycles = [
        TimeCycle(
            id="7",
            name="Sprint 7",
            state="active",
            start_date=date(2026, 12, 14),
            end_date=date(2026, 12, 28),
        )
    ]

    created, updated, unchanged = provider.sync_events(
        items=items,
        cycles=cycles,
        board_config=None,
        workspace_name="FedPat",
    )

    assert (created, updated, unchanged) == (2, 0, 0)
    assert output_file.exists()

    content = output_file.read_text(encoding="utf-8")
    assert "BEGIN:VCALENDAR" in content
    assert "END:VCALENDAR" in content
    assert content.count("BEGIN:VEVENT") == 2
    assert "UID:DEV-42-FedPat@board-cal-sync" in content
    assert "DTSTART:20261221T090000Z" in content
    assert "DTSTART:20261214" in content
    assert "Fix\\, sync\\; parser\\nline" in content
    assert "URL: https://example.atlassian.net/browse/DEV-42" in content
