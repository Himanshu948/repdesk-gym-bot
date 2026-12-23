# RepDesk 🏋️

**A WhatsApp-style gym front-desk bot prototype.**

RepDesk explores how a gym could automate routine membership questions. It uses a local Python command interface with SQLite, plus a separate Meta webhook sandbox kit. The core requires no third-party Python packages.

![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB) ![SQLite](https://img.shields.io/badge/SQLite-Local%20storage-003B57) ![Tests](https://img.shields.io/badge/local%20tests-11%20passing-brightgreen)

## Features

| Command | Demonstrates |
| --- | --- |
| `PLANS` | Sample monthly and quarterly memberships |
| `STATUS` | Active/expired membership and renewal date |
| `DUES` | Sample fee balances without collecting money |
| `CHECKIN 4821` | Demo attendance; duplicate check-in rejected |
| `STAFF` | Store a staff request locally |
| `START` / `STOP` | Save reminder preferences, not send reminders |

## Run locally

Download the repository or clone it, then run in a terminal with Python 3.8+:

```bash
python bot.py
```

On Windows, `py bot.py` works too. Type `EXIT` to quit. All seed records are fictional. Test an expired or unregistered member with `python bot.py --demo-member demo2` or `python bot.py --demo-member unknown`.

### Example from the local CLI

```text
OFFLINE DEMO | No WhatsApp messages sent
You: STATUS
Bot: Aarav: Active. Membership end date: 2026-12-29.
You: DUES
Bot: Demo fee balance: ₹500.00. Contact staff to renew.
You: CHECKIN 4821
Bot: Check-in recorded.
You: CHECKIN 4821
Bot: Already checked in today.
```

Expiry dates are seeded relative to the first run; the output date above is from one local test.

## Architecture

```mermaid
flowchart TD
  A["Local CLI"] --> D["Command handler"]
  B["Meta test webhook (sandbox)"] --> V["Signature and recipient validation"]
  V --> E["Duplicate event guard"]
  E --> D
  D <--> S[("SQLite demo database")]
  D --> R["Response text"]
  R --> A
  R --> W["Test API sender (requires own credentials)"]
```

The webhook kit validates signatures, allows only the configured test recipient and phone ID, deduplicates event IDs and restricts WhatsApp commands. Live delivery requires a separate test configuration.

## Project files

| File | Purpose |
| --- | --- |
| `bot.py` | Command routing, demo seed data and database operations |
| `webhook.py` | Meta sandbox webhook verification and controlled sender |
| `run_test_bot.py` | Local launcher with hidden credential prompts |
| `test_bot.py` | Core membership and attendance tests |
| `test_webhook.py` | Simulated signature, recipient and event-handling tests |
| [META_TEST_SETUP.md](META_TEST_SETUP.md) | Optional, test-number-only setup instructions |

## Testing

```bash
python -m unittest -v
```

**11/11 tests passed.** Six test core command logic; five test signed webhook samples, invalid signatures, verification, duplicate events, rejected senders and retry behavior. The tests use mock sender functions: they do **not** verify a real WhatsApp message.

## Limits and roadmap

- No real gym customers, production WhatsApp delivery, actual payments, scheduled messages or physical-location verification.
- The demo desk code is not suitable for real attendance security.
- A real deployment needs verified member identities, staff authorization, HTTPS, approved message templates and consent management.
- Never commit access tokens, secrets, real member data or local databases.

AI coding assistance was used to produce this student portfolio prototype; this is not a production gym-management service.
