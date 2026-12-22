"""Reproducible synthetic booking failure and subsequent verification.

No real booking service is called. The later snapshot simulates evidence from
an independently corrected booking, not an action taken by AgentProof.
"""
from agentproof import Commitment, Evidence, Ledger


def main() -> list[dict]:
    with Ledger() as ledger:
        ledger.add(Commitment("synthetic", "booking-1", "conversation-1",
                              "create_booking", "booking_system", "demo-42",
                              {"status": "confirmed"}, "2026-12-22T12:00:00Z",
                              "2026-12-22T12:05:00Z"))
        first = ledger.verify("synthetic", "booking-1", now="2026-12-22T12:01:00Z")
        ledger.observe(Evidence("synthetic", "failed-1", "booking_system", "demo-42",
                                "2026-12-22T12:02:00Z", {"status": "failed"}, True))
        second = ledger.verify("synthetic", "booking-1", now="2026-12-22T12:03:00Z")
        plan = ledger.recovery_plan("synthetic", "booking-1", now="2026-12-22T12:03:00Z")
        assert plan.requires_approval and not plan.execute
        ledger.observe(Evidence("synthetic", "corrected-1", "booking_system", "demo-42",
                                "2026-12-22T12:04:00Z", {"status": "confirmed"}, True))
        third = ledger.verify("synthetic", "booking-1", now="2026-12-22T12:05:00Z")
        results = [first, second, third]
        assert [r["verdict"] for r in results] == ["pending", "contradicted", "verified"]
        return results


if __name__ == "__main__":
    labels = ["Commitment registered", "Booking source reports failure",
              "Later authoritative observation confirms recovery"]
    for i, (result, label) in enumerate(zip(main(), labels), 1):
        print(f"{i:02d}  {result['verdict']:<13} {label}")
