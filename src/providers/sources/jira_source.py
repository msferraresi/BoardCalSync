from typing import Any

from src.core.models import TimeCycle, WorkItem
from src.providers.base import TaskSourceProvider
from src.services.jira_service import JiraService


class JiraSourceProvider(TaskSourceProvider):
    """Adaptador de origen para Jira Software / Jira Cloud."""

    def __init__(self, client: Any):
        self.client = client
        self.service = JiraService(
            domain=client.domain,
            email=client.email,
            api_token=client.api_token,
        )

    def fetch_work_items(
        self, board_config: Any, force: bool = False
    ) -> list[WorkItem]:
        """Obtiene los issues del tablero desde Jira y los convierte a WorkItem."""
        raw_issues = (
            self.service.fetch_issues(board_config)
            if hasattr(self.service, "fetch_issues")
            else []
        )
        items: list[WorkItem] = []

        for issue in raw_issues:
            if isinstance(issue, WorkItem):
                items.append(issue)
                continue

            fields = issue.get("fields", {}) if isinstance(issue, dict) else {}
            key = (
                issue.get("key", "")
                if isinstance(issue, dict)
                else getattr(issue, "key", "")
            )
            summary = (
                fields.get("summary", key)
                if isinstance(issue, dict)
                else getattr(issue, "summary", key)
            )
            status_obj = fields.get("status", {}) if isinstance(fields, dict) else {}
            status = (
                status_obj.get("name", "UNKNOWN")
                if isinstance(status_obj, dict)
                else str(status_obj)
            )

            items.append(
                WorkItem(
                    id=str(key),
                    title=str(summary),
                    status=str(status),
                    url=(
                        f"https://{self.client.domain}/browse/{key}"
                        if key and self.client.domain
                        else ""
                    ),
                    description=str(fields.get("description") or ""),
                    extra_fields=issue if isinstance(issue, dict) else {},
                )
            )

        return items

    def fetch_time_cycles(self, board_config: Any) -> list[TimeCycle]:
        """Obtiene los sprints del tablero desde Jira y los convierte a TimeCycle."""
        board_id = getattr(board_config, "board_id", None)
        if not board_id or not hasattr(self.service, "fetch_board_sprints"):
            return []

        raw_sprints = self.service.fetch_board_sprints(board_id) or []
        cycles: list[TimeCycle] = []

        for sprint in raw_sprints:
            if isinstance(sprint, TimeCycle):
                cycles.append(sprint)
                continue

            if isinstance(sprint, dict):
                cycles.append(
                    TimeCycle(
                        id=str(sprint.get("id", "")),
                        name=str(sprint.get("name", "Sprint")),
                        state=str(sprint.get("state", "unknown")),
                        start_date=sprint.get("startDate"),
                        end_date=sprint.get("endDate"),
                        extra_fields=sprint,
                    )
                )

        return cycles
