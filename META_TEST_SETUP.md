# RepDesk • WhatsApp sandbox kit

One real WhatsApp round trip is the target: from your verified test recipient, send STATUS to Meta’s test number and receive Aarav’s fictional membership status. DUES and PLANS also read demo data. No real gym number, payments, scheduled reminders, or automatic attendance.

## Local test (Windows, Python 3.8+)

Open PowerShell inside this folder:

    py -m unittest -v
    py bot.py

The webhook tests use signed sample events and a fake Meta sender, so passing tests do not mean a live WhatsApp message was delivered.

## Connect Meta's test number

1. Open https://developers.facebook.com/apps/ and open your own test app with the WhatsApp use case. If you haven't registered as a developer, handle that yourself; don't add a production phone number or billing. In API Setup select Meta's test number, add and verify your own recipient number, and note the test Phone Number ID and the Graph API version shown by Meta.
2. In PowerShell run `py run_test_bot.py`. Paste the temporary access token and App Secret into the hidden prompts on your own laptop only. Keep the terminal open. Do not paste credentials into chat, screenshots, or a repository.
3. For this sandbox, expose **only the local webhook port 8000** through an HTTPS tunnel or a secure HTTPS reverse proxy you control. Keep it temporary and apply request timeouts/rate limits; the Python dev server is for a single-recipient demo, not production. The callback is your HTTPS address plus `/webhook`. Configure it in WhatsApp webhooks using the verify token printed by the local script. Subscribe the test WhatsApp Business Account/app to the `messages` field as needed in Meta. If you restart the launcher, a new verify token is generated; update the callback configuration if reverifying.
4. In your personal WhatsApp, open the test-number chat and send `STATUS`. Success is a real reply starting `RepDesk demo` with the fictional name Aarav. A successful Meta challenge, test template, or delivery receipt is not proof of that round trip.
5. Stop the tunnel and bot when done. Rotate any credentials you exposed accidentally. Test API tokens are temporary. The sandbox's local SQLite file contains fictional member data and processed message IDs; don't upload it.

Official guide: https://developers.facebook.com/documentation/business-messaging/whatsapp/get-started/
