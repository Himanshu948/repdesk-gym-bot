# RepDesk — Gym management bot

AI-assisted Python and SQLite portfolio prototype for a WhatsApp-style gym front desk. The offline CLI works with fictional members and sample plans. It handles membership status, dues, check-in, staff requests and reminder preferences.

## Run locally

Use Python 3.8+ (no third-party packages required).

```sh
python bot.py
python -m unittest -v
```

Type `STATUS`, `DUES`, `PLANS`, `CHECKIN 4821`, `STAFF`, or `EXIT`. The test kit includes a Meta webhook with signature validation, a test-recipient allowlist and duplicate-event handling; automated tests simulate Meta delivery. See `META_TEST_SETUP.md` for sandbox steps.

## Limitations

No real WhatsApp delivery, gym member accounts, payments or scheduled reminders were verified. This is not production-ready. Use only a Meta test number and verified test recipient; do not commit credentials or databases. All sample member records are fictional. AI coding assistance was used for this prototype.
