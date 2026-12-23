import sqlite3
import unittest
from datetime import date
from bot import setup, seed, reply, reminder_preview


class GymBotTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.day = date(2026, 12, 20)
        setup(self.db)
        seed(self.db, self.day)
        self.addCleanup(self.db.close)

    def send(self, command, member="demo1"):
        return reply(self.db, member, command, self.day)

    def test_menu_and_public_prices(self):
        self.assertIn("Check in", self.send("Hi"))
        self.assertIn("1,200", self.send("plans", "unknown"))

    def test_lookup_only_shows_callers_record(self):
        self.assertIn("Aarav: Active", self.send("status"))
        self.assertIn("Diya: Expired", self.send("status", "demo2"))
        self.assertNotIn("Aarav", self.send("status", "unknown"))
        self.assertIn("₹500.00", self.send("dues"))

    def test_valid_checkin_is_idempotent(self):
        self.assertEqual(self.send("CHECKIN 4821"), "Check-in recorded.")
        self.assertEqual(self.send("CHECKIN 4821"), "Already checked in today.")
        self.assertEqual(self.db.execute("SELECT count(*) FROM attendance").fetchone()[0], 1)

    def test_invalid_checkins_have_no_side_effects(self):
        self.assertIn("Incorrect", self.send("CHECKIN 0000"))
        self.assertIn("expired", self.send("CHECKIN 4821", "demo2"))
        self.assertIn("register", self.send("CHECKIN 4821", "unknown"))
        self.assertEqual(self.db.execute("SELECT count(*) FROM attendance").fetchone()[0], 0)

    def test_opt_in_and_out(self):
        self.assertEqual(reminder_preview(self.db, self.day), [])
        self.send("START")
        self.assertEqual(len(reminder_preview(self.db, self.day)), 1)
        self.send("STOP")
        self.assertEqual(reminder_preview(self.db, self.day), [])

    def test_repeat_staff_request_is_stored_once(self):
        self.send("STAFF")
        self.send("STAFF")
        self.assertEqual(self.db.execute("SELECT count(*) FROM staff_requests").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
