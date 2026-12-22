"""Run a synthetic reconciliation demo or inspect a persisted ledger."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import time

from .monitor import Monitor
from .report import render_html
from .demo import demo_report
from .core import Commitment, Evidence, Ledger

def demo() -> None:
    created = "2026-12-22T10:00:00Z"
    due = "2026-12-22T10:10:00Z"
    with Ledger() as ledger:
        for case, action, source, expected in [
            ("reservation", "create_reservation", "booking", {"status": "confirmed"}),
            ("order", "submit_order", "pos", {"status": "accepted", "quantity": 2}),
            ("callback", "call_back", "call_log", {"status": "completed"}),
        ]:
            ledger.add(Commitment("demo", case, f"conv-{case}", action, source,
                                  case, expected, created, due))
        ledger.observe(Evidence("demo", "booking-failure", "booking", "reservation",
                               "2026-12-22T10:02:00Z", {"status": "failed"}, True))
        ledger.observe(Evidence("demo", "pos-ok", "pos", "order",
                               "2026-12-22T10:03:00Z", {"status": "accepted", "quantity": 2}, True))
        print("Synthetic demonstration — no live operations or customer data")
        for case in ("reservation", "order", "callback"):
            result = ledger.verify("demo", case, now="2026-12-22T10:11:00Z")
            result["recovery"] = asdict(ledger.recovery_plan("demo", case, now="2026-12-22T10:11:00Z"))
            print(json.dumps(result, indent=2))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["demo", "verify", "scan", "watch", "events", "demo-report"])
    parser.add_argument("--db")
    parser.add_argument("--tenant")
    parser.add_argument("--commitment")
    parser.add_argument("--html", type=Path, help="Write a local HTML report")
    parser.add_argument("--interval", type=float, default=15.0, help="Watch interval in seconds")
    parser.add_argument("--after", type=int, default=0, help="Incident event cursor")
    parser.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()
    if args.command == "demo":
        demo()
        return
    if args.command == "demo-report":
        if args.html is None:
            parser.error("demo-report requires --html")
        args.html.write_text(demo_report(), encoding="utf-8")
        print(f"Synthetic report written to {args.html}")
        return
    if not args.db or not args.tenant:
        parser.error(f"{args.command} requires --db and --tenant")
    if args.command == "verify" and not args.commitment:
        parser.error("verify requires --commitment")
    if not Path(args.db).is_file():
        parser.error("Ledger database must already exist")
    if args.command == "watch" and not (1 <= args.interval <= 86400):
        parser.error("Watch interval must be from 1 to 86400 seconds")
    with Ledger(args.db) as ledger:
        if args.command == "verify":
            print(json.dumps(ledger.verify(args.tenant, args.commitment), indent=2))
            return
        monitor = Monitor(ledger)
        if args.command == "events":
            print(json.dumps(monitor.events(args.tenant, after=args.after, limit=args.limit), indent=2))
            return
        try:
            while True:
                scan = monitor.scan(args.tenant)
                if args.html is not None:
                    # Report contains only the most recent page of incident events.
                    rows = monitor.recent_events(args.tenant, limit=6)
                    args.html.write_text(render_html(scan, rows), encoding="utf-8")
                print(json.dumps(scan.to_dict()), flush=True)
                if args.command == "scan":
                    break
                time.sleep(args.interval)
        except KeyboardInterrupt:
            if args.command != "watch":
                raise


if __name__ == "__main__":
    main()
