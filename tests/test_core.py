import tempfile
import unittest
from pathlib import Path
from agentproof import Commitment, Evidence, Ledger

T0="2026-12-22T10:00:00Z"
T1="2026-12-22T10:01:00Z"
T2="2026-12-22T10:02:00Z"
T3="2026-12-22T10:03:00Z"
DUE="2026-12-22T10:05:00Z"
END="2026-12-22T10:06:00Z"

def commitment(tenant="a"):
    return Commitment(tenant,"c1","conv","reserve","booking","res1",{"status":"confirmed"},T0,DUE)

def evidence(event="e1", state=None, tenant="a", source="booking", reference="res1", time=T1, authoritative=True):
    return Evidence(tenant,event,source,reference,time,
                    {"status":"confirmed"} if state is None else state,authoritative)

class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.l = Ledger()
        self.l.add(commitment())
    def tearDown(self):
        self.l.close()
    def verdict(self, now=T2, tenant="a"):
        return self.l.verify(tenant,"c1",now=now)["verdict"]
    def test_pending(self):
        self.assertEqual(self.verdict(),"pending")
    def test_overdue_without_evidence(self):
        self.assertEqual(self.verdict(END),"overdue")
    def test_exact_deadline(self):
        self.assertEqual(self.verdict(DUE),"overdue")
    def test_authoritative_proof(self):
        self.l.observe(evidence())
        self.assertEqual(self.verdict(),"verified")
    def test_failed_action(self):
        self.l.observe(evidence(state={"status":"failed"}))
        self.assertEqual(self.verdict(),"contradicted")
    def test_wrong_reference(self):
        self.l.observe(evidence(reference="different"))
        self.assertEqual(self.verdict(),"pending")
    def test_wrong_source(self):
        self.l.observe(evidence(source="agent"))
        self.assertEqual(self.verdict(),"pending")
    def test_untrusted_claim(self):
        self.l.observe(evidence(authoritative=False))
        self.assertEqual(self.verdict(),"pending")
    def test_incomplete_evidence(self):
        self.l.observe(evidence(state={}))
        self.assertEqual(self.verdict(),"unknown")
    def test_conflicting_simultaneous_snapshots(self):
        self.l.observe(evidence())
        self.l.observe(evidence(event="e2",state={"status":"failed"}))
        self.assertEqual(self.verdict(),"unknown")
    def test_latest_state_supersedes(self):
        self.l.observe(evidence(state={"status":"failed"}))
        self.l.observe(evidence(event="e2",time=T2))
        self.assertEqual(self.verdict(T3),"verified")
    def test_future_event_excluded(self):
        self.l.observe(evidence(time=T3))
        self.assertEqual(self.verdict(),"pending")
    def test_stale_evidence_excluded(self):
        self.l.observe(evidence(time="2026-12-21T10:00:00Z"))
        self.assertEqual(self.verdict(),"pending")
    def test_tenant_isolation(self):
        self.l.add(commitment("b"))
        self.l.observe(evidence(tenant="b"))
        self.assertEqual(self.verdict(),"pending")
        self.assertEqual(self.verdict(tenant="b"),"verified")
    def test_idempotent_commitment(self):
        self.assertFalse(self.l.add(commitment()))
    def test_idempotent_evidence(self):
        self.assertTrue(self.l.observe(evidence()))
        self.assertFalse(self.l.observe(evidence()))
    def test_conflicting_id_rejected(self):
        self.l.observe(evidence())
        with self.assertRaises(ValueError):
            self.l.observe(evidence(state={"status":"failed"}))
    def test_safe_recovery_never_executes(self):
        self.l.observe(evidence(state={"status":"failed"}))
        plan=self.l.recovery_plan("a","c1",now=T2)
        self.assertTrue(plan.requires_approval)
        self.assertFalse(plan.execute)
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"ledger.sqlite"
            with Ledger(path) as a:
                a.add(commitment())
                a.observe(evidence())
            with Ledger(path) as b:
                self.assertEqual(b.verify("a","c1",now=T2)["verdict"],"verified")
    def test_timezone_required(self):
        with self.assertRaises(ValueError):
            evidence(time="2026-12-22T10:01:00")
    def test_check_before_commitment(self):
        with self.assertRaises(ValueError):
            self.verdict("2026-12-21T10:00:00Z")
if __name__=="__main__":
    unittest.main()
