import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import database
import portal


class PortalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old_path = database.DB_PATH
        database.DB_PATH = Path(self.temp.name) / "test.db"
        database.init_db()
        self.client = portal.app.test_client()

    def tearDown(self):
        database.DB_PATH = self.old_path
        self.temp.cleanup()

    def test_lookup_uses_synthetic_data_and_escapes_output(self):
        with patch("portal.intelligence.submit"), patch("portal.deception.generate_json", return_value=None):
            response = self.client.post("/lookup", data={"query": "EMP-1001"})
            attack = self.client.post("/lookup", data={"query": "<script>alert(1)</script>"})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Amina Mwakalinga", response.data)
        self.assertEqual(attack.status_code, 200)
        self.assertNotIn(b"<script>alert(1)</script>", attack.data)

    def test_trap_returns_only_decoy_records(self):
        with patch("portal.intelligence.submit"), patch("portal.deception.generate_json", return_value=None):
            response = self.client.get("/api/v1/staff-export")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"@corp-archive.example", response.data)
        self.assertNotIn(b"@corp-internal.example", response.data)

    def test_credentials_are_not_logged_and_honey_token_alerts(self):
        with patch("portal.intelligence.submit"), patch("portal.deception.generate_json", return_value=None):
            self.client.get("/api/v1/staff-export")
            credential = database.get_token("127.0.0.1")[0]["temp_password"]
            self.client.post("/admin-login", data={"username": "admin", "password": credential})
        events = database.recent_events()
        self.assertNotIn(credential, events[0]["payload"])
        with database.connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM alerts WHERE severity='high'").fetchone()[0], 2)

    def test_robots_hints_at_trap(self):
        with patch("portal.intelligence.submit"):
            response = self.client.get("/robots.txt")
        self.assertIn(b"staff-export", response.data)

    def test_chat_returns_cautious_reply_and_logs_message(self):
        with patch("portal.intelligence.submit"):
            response = self.client.post("/chat", data={"message": "I need help with access"})
        self.assertIn(b"department code and supervisor approval", response.data)
        self.assertEqual(database.recent_events()[0]["endpoint"], "/chat")


if __name__ == "__main__":
    unittest.main()
