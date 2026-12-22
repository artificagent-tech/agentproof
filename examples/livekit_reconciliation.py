"""Offline end-to-end LiveKit-shaped event + signed business evidence example.

The session is a faithful minimal event fixture, not an installed LiveKit SDK
or live telephone call. The same adapter uses the documented session.on hook
in a real host. The synthetic extractor recognizes only an exact demo string.
"""
from datetime import datetime
from types import SimpleNamespace

from agentproof import Ledger
from agentproof.adapters.livekit import CommitmentCandidate, LiveKitObserver, attach_livekit
from agentproof.protocol import EvidenceGate, SourceKey, VERSION, sign_envelope

START = "2026-12-22T12:00:00+00:00"
DUE = "2026-12-22T12:05:00+00:00"
MID = "2026-12-22T12:02:00+00:00"
END = "2026-12-22T12:03:00+00:00"
# Synthetic demonstration credential; never use it in a deployment.
SECRET = bytes(range(32))


class SessionFixture:
    def __init__(self):
        self.callbacks = {}

    def on(self, name):
        def decorate(fn):
            self.callbacks[name] = fn
            return fn
        return decorate

    def emit(self, name, event):
        self.callbacks[name](event)


def demo_extractor(text, *, observed_at):
    if text == "Reservation DEMO-42 is confirmed.":
        return [CommitmentCandidate("create_booking", "booking", "DEMO-42",
                                   {"status": "confirmed"}, DUE)]
    return []


def envelope(status, event_id, time):
    return {"version": VERSION, "key_id": "mock-booking-key", "tenant_id": "synthetic",
            "source": "booking", "event_id": event_id, "reference": "DEMO-42",
            "observed_at": time, "issued_at": time, "state": {"status": status}}


def run():
    with Ledger() as ledger:
        observer = LiveKitObserver(ledger, tenant_id="synthetic", conversation_id="demo-session",
                                   allowed_sources={"booking"}, extractor=demo_extractor)
        session = SessionFixture()
        errors = []
        attach_livekit(session, observer, on_error=errors.append)
        event = SimpleNamespace(item=SimpleNamespace(id="assistant-1", role="assistant",
                                text_content="Reservation DEMO-42 is confirmed."),
                                created_at=datetime.fromisoformat(START).timestamp())
        session.emit("conversation_item_added", event)
        assert not errors
        cid = observer.ingest(event)[0]  # identical replay is idempotent
        assert ledger.verify("synthetic", cid, now=MID)["verdict"] == "pending"
        gate = EvidenceGate([SourceKey("mock-booking-key", "synthetic", "booking", SECRET)])
        failed = envelope("failed", "e-1", MID)
        gate.ingest(ledger, failed, sign_envelope(failed, SECRET), now=MID)
        before = ledger.verify("synthetic", cid, now=MID)
        plan = ledger.recovery_plan("synthetic", cid, now=MID)
        assert before["verdict"] == "contradicted" and plan.requires_approval and not plan.execute
        corrected = envelope("confirmed", "e-2", END)
        gate.ingest(ledger, corrected, sign_envelope(corrected, SECRET), now=END)
        after = ledger.verify("synthetic", cid, now=END)
        assert after["verdict"] == "verified"
        return before, after


if __name__ == "__main__":
    before, after = run()
    print("Synthetic LiveKit-shaped session; no calls, real credentials or bookings.")
    print("Independent signed evidence:", before["verdict"], before["evidence_ids"])
    print("Later signed observation:", after["verdict"], after["evidence_ids"])
