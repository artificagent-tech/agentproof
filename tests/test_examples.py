import unittest
from examples.booking_reconciliation import main


class ExampleTests(unittest.TestCase):
    def test_booking_failure_and_later_verification(self):
        pending, contradicted, verified = main()
        self.assertEqual(pending["evidence_ids"], [])
        self.assertEqual(contradicted["evidence_ids"], ["failed-1"])
        self.assertEqual(verified["evidence_ids"], ["corrected-1"])


if __name__ == "__main__":
    unittest.main()
