import datetime
import os
import tempfile
import unittest

import care_access


class SupplyHistoryTest(unittest.TestCase):
    def test_snapshot_once_per_day(self):
        now = datetime.datetime(2026, 12, 6, tzinfo=datetime.timezone.utc)
        rows = [
            {"generic_name": "Methylphenidate Hydrochloride Tablet, Extended Release", "status": "Current", "availability": "Unavailable"},
            {"generic_name": "Methylphenidate Hydrochloride Tablet, Extended Release", "status": "Current", "availability": "Available"},
            {"generic_name": "Metformin Hydrochloride Tablet, Extended Release", "status": "To Be Discontinued"},
            {"generic_name": "Albuterol Sulfate Solution", "status": "Resolved"},
        ]
        line = care_access.history_line(rows, now)
        self.assertEqual(line["current"]["methylphenidate hydrochloride"]["unavailable"], 1)
        self.assertEqual(line["discontinued"], ["metformin hydrochloride"])
        self.assertEqual(line["resolved"], ["albuterol sulfate"])
        path = os.path.join(tempfile.mkdtemp(), "h.jsonl")
        self.assertTrue(care_access.append_history(path, rows, now))
        self.assertFalse(care_access.append_history(path, rows, now))
        self.assertFalse(care_access.append_history(os.path.join(tempfile.mkdtemp(), "x.jsonl"), [], now))


if __name__ == "__main__":
    unittest.main()
