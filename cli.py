import argparse
import json
import sys
from typing import Any

from src.core.sync_engine import SyncEngine
from src.db.database import SessionLocal, init_db
from src.db.models import Client
from src.utils.logger import logger


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="board-cal-sync",
        description="Sync task boards with calendars (headless CLI / AI agent interface).",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Subcomando: list-clients
    sub_list = subparsers.add_parser(
        "list-clients", help="List configured workspaces/clients."
    )
    sub_list.add_argument("--json", action="store_true", help="Output result as JSON.")

    # Subcomando: sync
    sub_sync = subparsers.add_parser("sync", help="Run a synchronization cycle.")
    sub_sync.add_argument(
        "--client",
        type=str,
        default=None,
        help="Target client name (case-insensitive). If omitted, syncs all active clients.",
    )
    sub_sync.add_argument(
        "--calendar",
        type=str,
        choices=["outlook", "ics"],
        default="outlook" if sys.platform == "win32" else "ics",
        help="Destination calendar provider (default: 'outlook' on Windows, 'ics' on macOS/Linux).",
    )
    sub_sync.add_argument(
        "--output",
        type=str,
        default="board_cal_sync.ics",
        help="Output .ics file path when using --calendar ics (default: board_cal_sync.ics).",
    )
    sub_sync.add_argument(
        "--force",
        action="store_true",
        help="Ignore client sync interval and force execution.",
    )
    mode_group = sub_sync.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulate sync without modifying the destination calendar (default).",
    )
    mode_group.add_argument(
        "--apply",
        action="store_true",
        help="Apply changes to the destination calendar.",
    )
    sub_sync.add_argument(
        "--json", action="store_true", help="Output structured JSON for agents."
    )

    return parser


def _result_to_dict(res: Any) -> dict[str, Any]:
    if hasattr(res, "model_dump"):
        return res.model_dump()
    if hasattr(res, "__dict__"):
        return dict(res.__dict__)
    return {"result": str(res)}


def _build_calendar_provider(calendar_type: str, output_path: str):
    if calendar_type == "ics":
        from src.providers.calendars.ics_provider import ICSProvider

        return ICSProvider(output_path=output_path)

    if calendar_type == "outlook":
        from src.providers.calendars.outlook_mapi import OutlookMAPIProvider

        return OutlookMAPIProvider()

    raise ValueError(f"Unsupported calendar provider: '{calendar_type}'")


def handle_list_clients(as_json: bool) -> int:
    init_db()
    session = SessionLocal()
    try:
        clients = session.query(Client).all()
        data = [
            {
                "id": c.id,
                "name": c.name,
                "domain": c.domain,
                "is_active": c.is_active,
                "boards_count": len(c.boards) if c.boards else 0,
            }
            for c in clients
        ]
        if as_json:
            print(json.dumps({"clients": data}, ensure_ascii=False, indent=2))
        else:
            if not data:
                print("No clients configured.")
            for c in data:
                status = "active" if c["is_active"] else "inactive"
                print(
                    f"[{c['id']}] {c['name']} ({c['domain']}) - {status}, "
                    f"{c['boards_count']} boards"
                )
        return 0
    finally:
        session.close()


def handle_sync(
    client_name: str | None,
    calendar_type: str,
    output_path: str,
    force: bool,
    dry_run: bool,
    as_json: bool,
) -> int:
    init_db()
    session = SessionLocal()
    try:
        query = session.query(Client).filter(Client.is_active == True)
        if client_name:
            query = query.filter(Client.name.ilike(client_name))
        clients = query.all()

        if not clients:
            msg = (
                f"No active client matching '{client_name}'."
                if client_name
                else "No active clients configured."
            )
            if as_json:
                print(json.dumps({"ok": False, "error": msg, "results": []}))
            else:
                print(msg)
            return 1

        from src.providers.sources.jira_source import JiraSourceProvider

        calendar_provider = _build_calendar_provider(calendar_type, output_path)
        all_results: list[dict[str, Any]] = []

        for client in clients:
            source_provider = JiraSourceProvider(client)
            engine = SyncEngine(source=source_provider, calendar=calendar_provider)
            results = engine.sync_all_boards(
                boards=client.boards or [],
                workspace_name=client.name,
                workspace_domain=client.domain,
                user_email=client.email,
                force=force,
                dry_run=dry_run,
            )
            for r in results:
                item = _result_to_dict(r)
                item["client"] = client.name
                item["calendar"] = calendar_type
                all_results.append(item)

        if as_json:
            payload = {
                "ok": True,
                "dry_run": dry_run,
                "calendar": calendar_type,
                "results": all_results,
            }
            if calendar_type == "ics":
                payload["output"] = output_path
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            mode = "DRY-RUN" if dry_run else "APPLY"
            for r in all_results:
                print(
                    f"[{mode}] [{calendar_type}] {r.get('client')} / {r.get('board_name')} -> "
                    f"created={r.get('created', 0)} updated={r.get('updated', 0)} "
                    f"unchanged={r.get('unchanged', 0)}"
                )
        return 0
    except Exception as err:
        logger.error(f"❌ [CLI] Error: {err}", exc_info=True)
        if as_json:
            print(json.dumps({"ok": False, "error": str(err)}))
        else:
            print(f"Error: {err}", file=sys.stderr)
        return 1
    finally:
        session.close()


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "list-clients":
        return handle_list_clients(as_json=args.json)

    if args.command == "sync":
        # Por defecto seguro: dry_run=True salvo que se pase --apply explícitamente
        dry_run = not args.apply
        return handle_sync(
            client_name=args.client,
            calendar_type=args.calendar,
            output_path=args.output,
            force=args.force,
            dry_run=dry_run,
            as_json=args.json,
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
