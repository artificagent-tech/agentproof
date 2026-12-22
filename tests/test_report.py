import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from agentproof import Commitment, Ledger, Monitor
from agentproof.demo import demo_report
from agentproof.report import render_html
from test_core import T0, T1, DUE


class ReportTests(unittest.TestCase):
    def test_demo_is_synthetic_and_read_only(self):
        output = demo_report()
        for text in ("Synthetic demonstration", "Outcome monitor", "Contradicted",
                     "Overdue", "Resolved", "Recommendations only", "Unknown", "Pending"):
            self.assertIn(text, output)
        self.assertNotIn("<script", output)

    def test_untrusted_fields_are_escaped(self):
        with Ledger() as ledger:
            ledger.add(Commitment("a<script>", "<img src=x>", "c", "<svg>",
                                  "<b>", "r", {"status": "confirmed"}, T0, DUE))
            scan = Monitor(ledger).scan("a<script>", now=T1)
            output = render_html(scan)
            self.assertIn("&lt;script&gt;", output)
            self.assertIn("&lt;img src=x&gt;", output)
            self.assertNotIn("<script>", output)
            self.assertNotIn("<img src=x>", output)
            self.assertNotIn("<svg>", output)

    def test_cli_demo_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo.html"
            subprocess.run([sys.executable, "-m", "agentproof.cli", "demo-report",
                            "--html", str(path)], check=True, capture_output=True)
            self.assertIn("Synthetic demonstration", path.read_text())

    def test_cli_scan_creates_outbox_and_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            db, html = Path(tmp)/"db.sqlite", Path(tmp)/"report.html"
            with Ledger(db) as ledger:
                ledger.add(Commitment("a", "a", "c", "callback", "calls", "r",
                                      {"status":"complete"}, "2000-01-01T00:00:00Z",
                                      "2000-01-01T00:01:00Z"))
            args = [sys.executable, "-m", "agentproof.cli"]
            subprocess.run(args + ["scan", "--db", str(db), "--tenant", "a",
                                    "--html", str(html)], check=True, capture_output=True)
            self.assertIn("Overdue", html.read_text())
            events = subprocess.run(args + ["events", "--db", str(db), "--tenant", "a"],
                                    check=True, capture_output=True, text=True)
            self.assertIn('"kind": "opened"', events.stdout)
