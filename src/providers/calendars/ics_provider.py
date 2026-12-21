from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from src.core.models import TimeCycle, WorkItem
from src.providers.base import CalendarProvider
from src.utils.logger import logger


def _format_ics_date(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    if isinstance(value, date):
        return value.strftime("%Y%m%d")
    if isinstance(value, str):
        clean = value.strip()
        try:
            dt = datetime.fromisoformat(clean.replace("Z", "+00:00"))
            return dt.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        except ValueError:
            if len(clean) >= 10:
                return clean[:10].replace("-", "")
    return None


def _escape_ics_text(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


class ICSProvider(CalendarProvider):
    """Adaptador de calendario multiplataforma que exporta eventos a un archivo .ics."""

    def __init__(self, output_path: str | Path = "board_cal_sync.ics"):
        self.output_path = Path(output_path)

    def sync_events(
        self,
        items: list[WorkItem],
        cycles: list[TimeCycle],
        board_config: Any,
        workspace_name: str,
        domain: str = "",
        user_email: str = "",
    ) -> tuple[int, int, int]:
        now_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//BoardCalSync//CLI//EN",
            "CALSCALE:GREGORIAN",
        ]

        created = 0

        for item in items:
            dt_start = _format_ics_date(item.start_date) or now_stamp
            dt_end = _format_ics_date(item.end_date) or dt_start
            summary = f"[{workspace_name}] [{item.id}] [ESTADO: {item.status.upper()}] {item.title}"
            desc_parts = [item.description] if item.description else []
            if item.url:
                desc_parts.append(f"URL: {item.url}")
            description = _escape_ics_text("\n".join(desc_parts))

            lines.extend(
                [
                    "BEGIN:VEVENT",
                    f"UID:{item.id}-{workspace_name}@board-cal-sync",
                    f"DTSTAMP:{now_stamp}",
                    f"DTSTART:{dt_start}",
                    f"DTEND:{dt_end}",
                    f"SUMMARY:{_escape_ics_text(summary)}",
                    f"DESCRIPTION:{description}",
                    "END:VEVENT",
                ]
            )
            created += 1

        for cycle in cycles:
            dt_start = _format_ics_date(cycle.start_date) or now_stamp
            dt_end = _format_ics_date(cycle.end_date) or dt_start
            summary = (
                f"[{workspace_name}] [{cycle.name}] [ESTADO: {cycle.state.upper()}]"
            )
            lines.extend(
                [
                    "BEGIN:VEVENT",
                    f"UID:cycle-{cycle.id}-{workspace_name}@board-cal-sync",
                    f"DTSTAMP:{now_stamp}",
                    f"DTSTART:{dt_start}",
                    f"DTEND:{dt_end}",
                    f"SUMMARY:{_escape_ics_text(summary)}",
                    "END:VEVENT",
                ]
            )
            created += 1

        lines.append("END:VCALENDAR")
        self.output_path.write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")
        logger.info(f"[ICSProvider] Exportados {created} eventos en {self.output_path}")

        return created, 0, 0
