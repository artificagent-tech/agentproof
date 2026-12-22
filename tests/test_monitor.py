import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agentproof import Commitment, Evidence, Ledger, Monitor
from agentproof.demo import demo_scan
from test_core import commitment, evidence, T0, T1, T2, T3, DUE, END


class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.ledger = Ledger()
        self.ledger.add(commitment())
        self.monitor = Monitor(self.ledger)

    def tearDown(self):
        self.ledger.close()

    def test_no_incident_for_pending(self):
        scan = self.monitor.scan("a", now=T1)
        self.assertEqual(scan.commitments[0]["verdict"], "pending")
        self.assertEqual(scan.events, ())

    def test_deadline_boundary_opens_without_evidence(self):
        scan = self.monitor.scan("a", now=DUE)
        self.assertEqual(scan.events[0]["kind"], "opened")
        self.assertEqual(scan.events[0]["verdict"], "overdue")
        self.assertEqual(scan.events[0]["severity"], "high")
        self.assertTrue(scan.events[0]["requires_approval"])

    def test_repeated_scan_no_duplicate(self):
        self.monitor.scan("a", now=DUE)
        self.assertFalse(self.monitor.scan("a", now=END).events)
        self.assertEqual(len(self.monitor.events("a")), 1)

    def test_historical_scan_rejected(self):
        self.monitor.scan("a", now=T3)
        with self.assertRaises(ValueError):
            self.monitor.scan("a", now=T1)

    def test_same_time_new_evidence_reconciled(self):
        self.monitor.scan("a", now=T2)
        self.ledger.observe(evidence(state={"status": "failed"}))
        event, = self.monitor.scan("a", now=T2).events
        self.assertEqual(event["kind"], "opened")

    def test_recovery_requires_new_authoritative_evidence(self):
        self.ledger.observe(evidence(state={"status": "failed"}))
        opened, = self.monitor.scan("a", now=T1).events
        self.ledger.observe(evidence(event="untrusted", time=T2, authoritative=False))
        self.assertFalse(self.monitor.scan("a", now=T2).events)
        self.ledger.observe(evidence(event="fixed", time=T3))
        resolved, = self.monitor.scan("a", now=T3).events
        self.assertEqual(resolved["kind"], "resolved")
        self.assertEqual(resolved["sequence"], 2)
        self.assertNotEqual(opened["event_id"], resolved["event_id"])
        self.assertEqual(resolved["evidence_ids"], ["fixed"])

    def test_reopen_after_resolution(self):
        self.ledger.observe(evidence(state={"status": "failed"}))
        self.monitor.scan("a", now=T1)
        self.ledger.observe(evidence(event="ok", time=T2))
        self.monitor.scan("a", now=T2)
        self.ledger.observe(evidence(event="failed-again", time=T3, state={"status": "failed"}))
        event, = self.monitor.scan("a", now=T3).events
        self.assertEqual((event["kind"], event["sequence"]), ("opened", 3))

    def test_unknown_and_update(self):
        self.ledger.observe(evidence(state={}))
        first, = self.monitor.scan("a", now=T1).events
        self.assertEqual((first["verdict"], first["severity"]), ("unknown", "medium"))
        self.ledger.observe(evidence(event="bad", time=T2, state={"status": "failed"}))
        second, = self.monitor.scan("a", now=T2).events
        self.assertEqual((second["kind"], second["previous_verdict"]), ("updated", "unknown"))

    def test_new_proof_updates_incident(self):
        self.ledger.observe(evidence(state={"status": "failed"}))
        self.monitor.scan("a", now=T1)
        self.ledger.observe(evidence(event="new", time=T2, state={"status": "failed"}))
        event, = self.monitor.scan("a", now=T2).events
        self.assertEqual(event["kind"], "updated")
        self.assertEqual(event["evidence_ids"], ["new"])

    def test_tenant_isolation(self):
        self.ledger.add(commitment("b"))
        self.monitor.scan("a", now=END)
        self.assertEqual(self.monitor.events("b"), [])
        event, = self.monitor.scan("b", now=END).events
        a_event, = self.monitor.events("a")
        self.assertNotEqual(event["event_id"], a_event["event_id"])
        self.assertEqual(self.monitor.events("b"), [event])

    def test_future_commitment_skipped(self):
        self.ledger.add(Commitment("a", "future", "conv", "reserve", "booking", "r",
                                   {"status":"confirmed"}, T3, DUE))
        scan = self.monitor.scan("a", now=T1)
        self.assertEqual(len(scan.commitments), 1)

    def test_durable_cursor_and_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ledger.sqlite"
            with Ledger(path) as first:
                first.add(commitment())
                e, = Monitor(first).scan("a", now=DUE).events
            with Ledger(path) as second:
                monitor = Monitor(second)
                self.assertFalse(monitor.scan("a", now=END).events)
                self.assertEqual(monitor.events("a"), [e])
                self.assertEqual(monitor.events("a", after=e["cursor"]), [])
                second.observe(evidence(time=END))
                resolved, = monitor.scan("a", now=END).events
                self.assertEqual(monitor.events("a", after=e["cursor"]), [resolved])
                self.assertEqual(monitor.recent_events("a", limit=1), [resolved])

    def test_invalid_cursor_and_limit(self):
        for args in [{"after": -1}, {"after": True}, {"limit": 0}, {"limit": 1001}]:
            with self.assertRaises(ValueError):
                self.monitor.events("a", **args)

    def test_rollback_keeps_outbox_and_state_consistent(self):
        self.ledger.add(Commitment("a", "c2", "conv", "reserve", "booking", "r",
                                   {"status":"confirmed"}, T0, DUE))
        original = self.ledger.verify
        def fail_on_second(tenant, ident, **kwargs):
            if ident == "c2":
                raise RuntimeError("simulated scan failure")
            return original(tenant, ident, **kwargs)
        with patch.object(self.ledger, "verify", side_effect=fail_on_second):
            with self.assertRaises(RuntimeError):
                self.monitor.scan("a", now=DUE)
        self.assertEqual(self.monitor.events("a"), [])
        events = self.monitor.scan("a", now=DUE).events
        self.assertEqual(len(events), 2)
        self.assertEqual({e["sequence"] for e in events}, {1})

    def test_empty_tenant(self):
        self.assertFalse(self.monitor.scan("empty", now=T1).commitments)

    def test_demo_has_all_verdicts(self):
        with Ledger() as ledger:
            monitor, scan = demo_scan(ledger)
            self.assertEqual(len(scan.commitments), 6)
            self.assertEqual({r["verdict"] for r in scan.commitments},
                             {"verified", "contradicted", "unknown", "pending", "overdue"})
            self.assertIn("resolved", {e["kind"] for e in monitor.events(scan.tenant_id)})
