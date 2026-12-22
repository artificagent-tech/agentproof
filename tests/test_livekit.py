from datetime import datetime
from types import SimpleNamespace
import unittest
from agentproof import Ledger
from agentproof.adapters.livekit import LiveKitObserver, CommitmentCandidate, attach_livekit
from examples.livekit_reconciliation import START, DUE, MID, run, demo_extractor, SessionFixture


class LiveKitTests(unittest.TestCase):
    def setUp(self):
        self.ledger = Ledger()
        self.observer = LiveKitObserver(self.ledger, tenant_id="synthetic", conversation_id="s1",
                                        allowed_sources={"booking"}, extractor=demo_extractor)
        self.event = SimpleNamespace(item=SimpleNamespace(id="m1", role="assistant",
                                     text_content="Reservation DEMO-42 is confirmed."),
                                     created_at=datetime.fromisoformat(START).timestamp())

    def tearDown(self):
        self.ledger.close()

    def test_end_to_end(self):
        self.assertEqual([r["verdict"] for r in run()], ["contradicted", "verified"])

    def test_no_authoritative_evidence_from_message(self):
        cid = self.observer.ingest(self.event)[0]
        self.assertEqual(self.ledger.verify("synthetic", cid, now=MID)["verdict"], "pending")

    def test_replay(self):
        self.assertEqual(self.observer.ingest(self.event), self.observer.ingest(self.event))

    def test_user_ignored(self):
        self.event.item.role = "user"
        self.assertEqual(self.observer.ingest(self.event), [])

    def test_empty_text_ignored(self):
        self.event.item.text_content = ""
        self.assertEqual(self.observer.ingest(self.event), [])

    def test_interrupted_message_ignored(self):
        self.event.item.interrupted = True
        self.assertEqual(self.observer.ingest(self.event), [])

    def test_invalid_timestamp(self):
        self.event.created_at = None
        with self.assertRaises(ValueError):
            self.observer.ingest(self.event)

    def test_source_allowlist(self):
        self.observer.extractor = lambda text, observed_at: [
            CommitmentCandidate("create", "unauthorized", "r", {"status":"done"}, DUE)]
        with self.assertRaises(ValueError):
            self.observer.ingest(self.event)

    def test_callback_reports_error_without_mutating_session(self):
        errors = []
        session = SessionFixture()
        attach_livekit(session, self.observer, on_error=errors.append)
        self.event.created_at = None
        session.emit("conversation_item_added", self.event)
        self.assertEqual(len(errors), 1)
