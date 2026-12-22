"""Deterministic synthetic scenarios for the report and incident monitor."""
from .core import Commitment, Evidence, Ledger
from .monitor import Monitor, ScanResult
from .report import render_html

T0 = "2026-12-22T10:00:00Z"
DUE = "2026-12-22T10:10:00Z"
TENANT = "demo-tenant"


def seed(ledger: Ledger) -> None:
    for name, action, source, due, state in [
        ("booking-42", "confirm_booking", "booking", DUE, {"status": "confirmed"}),
        ("order-18", "accept_order", "pos", DUE, {"status": "accepted"}),
        ("callback-07", "complete_callback", "call-log", DUE, {"status": "completed"}),
        ("refund-12", "confirm_refund", "payments", DUE, {"status": "completed"}),
        ("appointment-09", "confirm_appointment", "calendar", DUE, {"status": "confirmed"}),
        ("followup-02", "send_followup", "crm", "2026-12-22T11:00:00Z", {"status": "sent"}),
    ]:
        ledger.add(Commitment(TENANT, name, f"conversation-{name}", action,
                              source, name, state, T0, due))
    for ident, src, ref, state in [
        ("booking-failed", "booking", "booking-42", {"status": "failed"}),
        ("pos-receipt", "pos", "order-18", {"status": "accepted"}),
        ("refund-state-missing", "payments", "refund-12", {}),
        ("calendar-conflict", "calendar", "appointment-09", {"status": "failed"}),
    ]:
        ledger.observe(Evidence(TENANT, ident, src, ref,
                                "2026-12-22T10:01:00Z", state, True))


def demo_scan(ledger: Ledger) -> tuple[Monitor, ScanResult]:
    seed(ledger)
    monitor = Monitor(ledger)
    monitor.scan(TENANT, now="2026-12-22T10:02:00Z")
    ledger.observe(Evidence(TENANT, "calendar-confirmed", "calendar", "appointment-09",
                            "2026-12-22T10:09:00Z", {"status": "confirmed"}, True))
    return monitor, monitor.scan(TENANT, now="2026-12-22T10:11:00Z")


def demo_report() -> str:
    with Ledger() as ledger:
        monitor, scan = demo_scan(ledger)
        return render_html(scan, monitor.events(TENANT), synthetic=True)
