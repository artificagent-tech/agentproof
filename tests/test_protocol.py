import unittest
from copy import deepcopy
from agentproof import Ledger
from agentproof.protocol import EvidenceGate, SourceKey, sign_envelope
from examples.livekit_reconciliation import SECRET, MID, envelope


class EvidenceGateTests(unittest.TestCase):
    def setUp(self):
        self.gate = EvidenceGate([SourceKey("mock-booking-key", "synthetic", "booking", SECRET)])
        self.event = envelope("confirmed", "e-1", MID)

    def signed(self, e=None):
        return sign_envelope(self.event if e is None else e, SECRET)

    def test_valid(self):
        e = self.gate.verify(self.event, self.signed(), now=MID)
        self.assertTrue(e.authoritative)
        self.assertEqual(e.tenant_id, "synthetic")

    def test_tamper(self):
        sig = self.signed()
        self.event["state"]["status"] = "failed"
        with self.assertRaises(PermissionError):
            self.gate.verify(self.event, sig, now=MID)

    def test_cross_tenant_even_if_signed(self):
        self.event["tenant_id"] = "another"
        with self.assertRaises(PermissionError):
            self.gate.verify(self.event, self.signed(), now=MID)

    def test_cross_source_even_if_signed(self):
        self.event["source"] = "pos"
        with self.assertRaises(PermissionError):
            self.gate.verify(self.event, self.signed(), now=MID)

    def test_expired_signature_envelope(self):
        with self.assertRaises(PermissionError):
            self.gate.verify(self.event, self.signed(), now="2026-12-22T12:08:00+00:00")

    def test_future_observation(self):
        self.event["observed_at"] = "2026-12-22T13:00:00+00:00"
        with self.assertRaises(ValueError):
            self.gate.verify(self.event, self.signed(), now=MID)

    def test_unsupported_version(self):
        self.event["version"] = "bogus"
        with self.assertRaises(ValueError):
            self.gate.verify(self.event, self.signed(), now=MID)

    def test_authoritative_override_rejected(self):
        self.event["authoritative"] = True
        with self.assertRaises(ValueError):
            self.gate.verify(self.event, self.signed(), now=MID)

    def test_replay_and_conflict(self):
        with Ledger() as ledger:
            self.assertTrue(self.gate.ingest(ledger, self.event, self.signed(), now=MID))
            self.assertFalse(self.gate.ingest(ledger, self.event, self.signed(), now=MID))
            self.event["state"] = {"status": "failed"}
            with self.assertRaises(ValueError):
                self.gate.ingest(ledger, self.event, self.signed(), now=MID)

    def test_key_length(self):
        with self.assertRaises(ValueError):
            SourceKey("key", "t", "s", b"short")

    def test_duplicate_key(self):
        key = SourceKey("key", "t", "s", SECRET)
        with self.assertRaises(ValueError):
            EvidenceGate(iter([key, key]))

    def test_size_limit(self):
        self.event["state"] = {"large": "a" * 70000}
        with self.assertRaises(ValueError):
            self.signed()
