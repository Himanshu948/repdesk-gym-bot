"""RepDesk WhatsApp-style gym bot. Offline demo; no outbound connections."""
import argparse
import sqlite3
from datetime import datetime, timedelta, timezone
from contextlib import closing

IST = timezone(timedelta(hours=5, minutes=30))
MENU = "1 Plans | 2 Membership | 3 Fee dues | 4 Check in | 5 Contact staff\nSTOP disables reminders. START enables them."
PLANS = "Sample plans: Monthly ₹1,200 | Quarterly ₹3,000. Message STAFF to ask about joining or renewing."


def setup(db):
    db.executescript("""
      CREATE TABLE IF NOT EXISTS members (
        member_id TEXT PRIMARY KEY, name TEXT NOT NULL, expiry TEXT NOT NULL,
        dues_paise INTEGER NOT NULL CHECK(dues_paise >= 0),
        reminders INTEGER NOT NULL DEFAULT 0 CHECK(reminders IN (0, 1))
      );
      CREATE TABLE IF NOT EXISTS attendance (
        member_id TEXT NOT NULL REFERENCES members(member_id),
        day TEXT NOT NULL, PRIMARY KEY(member_id, day)
      );
      CREATE TABLE IF NOT EXISTS staff_requests (
        member_id TEXT NOT NULL, day TEXT NOT NULL, PRIMARY KEY(member_id, day)
      );
    """)


def seed(db, today):
    with db:
        db.executemany("INSERT OR IGNORE INTO members VALUES(?,?,?,?,?)", [
            ("demo1", "Aarav", str(today + timedelta(days=5)), 50000, 0),
            ("demo2", "Diya", str(today - timedelta(days=1)), 120000, 0),
        ])


def reply(db, member_id, text, today, desk_code="4821"):
    """member_id comes from the caller, never from the member's message."""
    cmd = " ".join(text.upper().split())
    member = db.execute(
        "SELECT name, expiry, dues_paise FROM members WHERE member_id=?",
        (member_id,),
    ).fetchone()
    if cmd in {"1", "PLANS", "JOIN", "RENEW"}:
        return PLANS
    if cmd in {"5", "STAFF", "HELP"}:
        if not member:
            return "Please visit the front desk to register your number. No personal account details are available here."
        with db:
            db.execute("INSERT OR IGNORE INTO staff_requests VALUES(?,?)", (member_id, str(today)))
        return "Staff request recorded in the demo. No staff message was sent."
    if cmd in {"HI", "HELLO", "MENU", "NAMASTE"}:
        return MENU
    if not member:
        return "Please register your number at the front desk. Type PLANS to see sample plans."
    name, expiry, dues = member
    if cmd in {"2", "STATUS", "MEMBERSHIP", "EXPIRY"}:
        state = "Active" if expiry >= str(today) else "Expired"
        return f"{name}: {state}. Membership end date: {expiry}."
    if cmd in {"3", "DUES", "FEES", "BALANCE"}:
        rupees, paise = divmod(dues, 100)
        return f"Demo fee balance: ₹{rupees}.{paise:02}. Contact staff to renew. The bot does not take payments."
    if cmd in {"STOP", "START"}:
        with db:
            db.execute("UPDATE members SET reminders=? WHERE member_id=?", (int(cmd == "START"), member_id))
        return "Reminder preference saved in the demo. No reminders are sent."
    if cmd in {"4", "CHECKIN"}:
        return "Type CHECKIN followed by the demo desk code, e.g. CHECKIN 4821. This does not verify your physical location."
    if cmd.startswith("CHECKIN "):
        if expiry < str(today):
            return "Membership expired. Please contact staff to renew."
        if cmd.split(" ", 1)[1] != desk_code:
            return "Incorrect desk code. Check-in was not recorded."
        with db:
            added = db.execute("INSERT OR IGNORE INTO attendance VALUES(?,?)", (member_id, str(today))).rowcount
        return "Check-in recorded." if added else "Already checked in today."
    return MENU


def reminder_preview(db, today):
    """A list for staff: no templates or WhatsApp messages are sent."""
    return db.execute(
        "SELECT member_id, name, expiry FROM members WHERE reminders=1 AND expiry BETWEEN ? AND ? ORDER BY expiry",
        (str(today), str(today + timedelta(days=7))),
    ).fetchall()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo-member", default="demo1", choices=["demo1", "demo2", "unknown"])
    parser.add_argument("--preview-reminders", action="store_true")
    args = parser.parse_args()
    today = datetime.now(IST).date()
    with closing(sqlite3.connect("repdesk_demo.sqlite3")) as db:
        db.execute("PRAGMA foreign_keys=ON")
        setup(db)
        seed(db, today)
        if args.preview_reminders:
            for mid, name, expiry in reminder_preview(db, today):
                print(f"{mid}: {name}, expires {expiry}")
            return
        print("OFFLINE DEMO | No WhatsApp messages sent | Type EXIT to quit")
        print(MENU)
        while True:
            try:
                text = input("You: ")
            except (EOFError, KeyboardInterrupt):
                break
            if text.strip().upper() == "EXIT":
                break
            print("Bot:", reply(db, args.demo_member, text, today))


if __name__ == "__main__":
    main()
