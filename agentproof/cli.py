"""Run a synthetic reconciliation demo or inspect a persisted ledger."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import json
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
    parser.add_argument("command", choices=["demo", "verify"])
    parser.add_argument("--db")
    parser.add_argument("--tenant")
    parser.add_argument("--commitment")
    args = parser.parse_args()
    if args.command == "demo":
        demo()
    elif not all((args.db, args.tenant, args.commitment)):
        parser.error("verify requires --db, --tenant and --commitment")
    else:
        with Ledger(args.db) as ledger:
            print(json.dumps(ledger.verify(args.tenant, args.commitment), indent=2))

if __name__ == "__main__":
    main()
