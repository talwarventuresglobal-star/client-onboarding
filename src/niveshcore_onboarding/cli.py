"""Command line interface for the onboarding tracker."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .tracker import OnboardingTracker, STAGES


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Local-first client onboarding tracker")
    parser.add_argument(
        "--db",
        type=Path,
        default=Path("niveshcore_onboarding.sqlite3"),
        help="SQLite database path (default: ./niveshcore_onboarding.sqlite3)",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="Add a prospect")
    add.add_argument("--name", required=True)
    add.add_argument("--email")
    add.add_argument("--phone")
    add.add_argument("--follow-up")
    add.add_argument("--notes")

    listing = commands.add_parser("list", help="List prospects")
    listing.add_argument("--status", choices=STAGES)

    status = commands.add_parser("status", help="Update an onboarding stage")
    status.add_argument("lead_id", type=int)
    status.add_argument("value", choices=STAGES)

    follow_up = commands.add_parser("follow-up", help="Set or clear a follow-up date")
    follow_up.add_argument("lead_id", type=int)
    follow_up.add_argument("date", nargs="?", help="Date in YYYY-MM-DD; omit to clear")

    commands.add_parser("followups", help="List follow-ups due on or before a date").add_argument(
        "--as-of", help="Cut-off date in YYYY-MM-DD (default: today)"
    )

    checklist_add = commands.add_parser("checklist-add", help="Add a checklist label")
    checklist_add.add_argument("lead_id", type=int)
    checklist_add.add_argument("label")

    checklist = commands.add_parser("checklist", help="Show a lead's checklist")
    checklist.add_argument("lead_id", type=int)

    complete = commands.add_parser(
        "checklist-complete", help="Mark a checklist item complete"
    )
    complete.add_argument("lead_id", type=int)
    complete.add_argument("item_id", type=int)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    tracker = OnboardingTracker(args.db)

    try:
        if args.command == "add":
            lead_id = tracker.add_lead(
                args.name,
                email=args.email,
                phone=args.phone,
                next_follow_up=args.follow_up,
                notes=args.notes,
            )
            print(f"Created prospect #{lead_id}")
        elif args.command == "list":
            print(json.dumps(tracker.list_leads(status=args.status), indent=2))
        elif args.command == "status":
            tracker.update_status(args.lead_id, args.value)
            print(f"Updated prospect #{args.lead_id} to {args.value}")
        elif args.command == "follow-up":
            tracker.set_follow_up(args.lead_id, args.date)
            print(f"Updated follow-up for prospect #{args.lead_id}")
        elif args.command == "followups":
            print(json.dumps(tracker.due_followups(as_of=args.as_of), indent=2))
        elif args.command == "checklist-add":
            item_id = tracker.add_checklist_item(args.lead_id, args.label)
            print(f"Created checklist item #{item_id}")
        elif args.command == "checklist":
            print(json.dumps(tracker.get_checklist(args.lead_id), indent=2))
        elif args.command == "checklist-complete":
            tracker.set_checklist_item(args.lead_id, args.item_id, completed=True)
            print(f"Completed checklist item #{args.item_id}")
        return 0
    except (ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
