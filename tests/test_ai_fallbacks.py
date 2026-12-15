import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import database
import deception
import intelligence


class FallbackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old_path = database.DB_PATH
        database.DB_PATH = Path(self.temp.name) / "test.db"
        database.init_db()

    def tearDown(self):
        database.DB_PATH = self.old_path
        self.temp.cleanup()

    def test_analysis_fallback_is_saved(self):
        log_id = database.log_event("127.0.0.1", "test", "/chat", "help", "Normal Lookup")
        with patch("intelligence.generate_json", return_value=None):
            intelligence.analyze("/chat", "Normal Lookup", "help", log_id)
        event = database.recent_events(1)[0]
        self.assertEqual(event["severity"], "low")
        self.assertIn("unavailable", event["explanation"])

    def test_decoy_fallback_is_stable_per_ip(self):
        with patch("deception.generate_json", return_value=None) as generator:
            first = deception.fake_records("192.0.2.5", "Recon/Exfiltration")
            second = deception.fake_records("192.0.2.5", "Recon/Exfiltration")
        self.assertEqual(first, second)
        self.assertEqual(generator.call_count, 1)
        self.assertTrue(all(row["email"].endswith("@corp-archive.example") for row in first))


if __name__ == "__main__":
    unittest.main()
