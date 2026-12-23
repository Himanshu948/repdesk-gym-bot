"""Single-recipient RepDesk portfolio sandbox. No recurring outbound messages."""
import hashlib
import hmac
import json
import os
import re
import sqlite3
from contextlib import closing
from datetime import datetime
from urllib.parse import parse_qs
from urllib.request import Request, urlopen
from wsgiref.simple_server import WSGIRequestHandler, make_server

import bot

MAX_BODY = 256 * 1024


def cloud_sender(version, phone_id, token):
    if not re.fullmatch(r"v[0-9]+\.[0-9]+", version) or not re.fullmatch(r"[0-9]+", phone_id):
        raise ValueError("Use the Graph API version and Phone Number ID shown in Meta.")
    url = f"https://graph.facebook.com/{version}/{phone_id}/messages"

    def send(to, body):
        payload = {"messaging_product": "whatsapp", "recipient_type": "individual",
                   "to": to, "type": "text", "text": {"body": body}}
        req = Request(url, json.dumps(payload).encode(), {
            "Authorization": f"Bearer {token}", "Content-Type": "application/json"}, method="POST")
        with urlopen(req, timeout=8) as result:
            if not json.load(result).get("messages"):
                raise RuntimeError("Meta did not acknowledge the reply")
    return send


def inbox(payload, phone_id, recipient):
    if payload.get("object") != "whatsapp_business_account":
        return
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            if change.get("field") != "messages" or value.get("metadata", {}).get("phone_number_id") != phone_id:
                continue
            for msg in value.get("messages", []):
                if msg.get("from") == recipient and msg.get("type") == "text":
                    mid, body = msg.get("id"), msg.get("text", {}).get("body")
                    if isinstance(mid, str) and 0 < len(mid) <= 512 and isinstance(body, str):
                        yield mid, body


def make_app(db_path, phone_id, recipient, secret, verify_token, send):
    with closing(sqlite3.connect(db_path)) as db:
        bot.setup(db)
        bot.seed(db, datetime.now(bot.IST).date())
        db.execute("CREATE TABLE IF NOT EXISTS processed (id TEXT PRIMARY KEY)")
        db.commit()

    def app(env, start):
        def answer(status, text):
            start(status, [("Content-Type", "text/plain; charset=utf-8"),
                           ("Cache-Control", "no-store")])
            return [text.encode()]

        if env.get("PATH_INFO") != "/webhook":
            return answer("404 Not Found", "Not found")
        if env["REQUEST_METHOD"] == "GET":
            params = parse_qs(env.get("QUERY_STRING", ""))
            if (params.get("hub.mode") == ["subscribe"] and
                hmac.compare_digest(params.get("hub.verify_token", [""])[0].encode(), verify_token.encode()) and
                re.fullmatch(r"[0-9]{1,32}", params.get("hub.challenge", [""])[0])):
                return answer("200 OK", params["hub.challenge"][0])
            return answer("403 Forbidden", "Verification failed")
        if env["REQUEST_METHOD"] != "POST":
            return answer("405 Method Not Allowed", "Method not allowed")
        try:
            n = int(env.get("CONTENT_LENGTH") or 0)
        except ValueError:
            return answer("400 Bad Request", "Invalid length")
        if not 0 < n <= MAX_BODY:
            return answer("413 Payload Too Large", "Invalid body size")
        raw = env["wsgi.input"].read(n)
        expected = b"sha256=" + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest().encode()
        signature = env.get("HTTP_X_HUB_SIGNATURE_256", "").encode()
        if not hmac.compare_digest(signature, expected):
            return answer("403 Forbidden", "Invalid signature")
        try:
            events = list(inbox(json.loads(raw), phone_id, recipient))
        except (AttributeError, TypeError, ValueError):
            return answer("400 Bad Request", "Invalid WhatsApp payload")

        try:
            with closing(sqlite3.connect(db_path, timeout=10)) as db:
                for mid, body in events:
                    with db:
                        if not db.execute("INSERT OR IGNORE INTO processed VALUES (?)", (mid,)).rowcount:
                            continue
                        command = " ".join(body.upper().split())
                        today = datetime.now(bot.IST).date()
                        if command in {"STATUS", "MEMBERSHIP", "EXPIRY", "2", "DUES", "FEES", "3", "PLANS", "1"}:
                            content = "RepDesk demo · " + bot.reply(db, "demo1", command, today)
                        else:
                            content = "RepDesk test bot. Send STATUS, DUES, or PLANS. All data is fictional."
                        send(recipient, content)
        except Exception:
            # Roll back this message so Meta can retry. Never log tokens or payloads.
            return answer("502 Bad Gateway", "Reply unavailable")
        return answer("200 OK", "OK")
    return app


def main():
    keys = ["META_API_VERSION", "META_PHONE_NUMBER_ID", "META_ACCESS_TOKEN",
            "META_APP_SECRET", "META_VERIFY_TOKEN", "META_TEST_RECIPIENT"]
    if missing := [key for key in keys if not os.environ.get(key)]:
        raise SystemExit("Missing settings: " + ", ".join(missing))
    version, phone_id, token, secret, verify, recipient = [os.environ[k] for k in keys]
    if not re.fullmatch(r"[1-9][0-9]{6,14}", recipient):
        raise SystemExit("Use the verified test recipient's country code and number, digits only.")
    app = make_app(os.environ.get("REPDESK_DB", "repdesk_test.sqlite3"), phone_id, recipient,
                   secret, verify, cloud_sender(version, phone_id, token))
    with make_server("127.0.0.1", 8000, app, handler_class=QuietHandler) as server:
        print("RepDesk sandbox listening at 127.0.0.1:8000/webhook")
        server.serve_forever()




class QuietHandler(WSGIRequestHandler):
    def log_message(self, fmt, *args):
        pass  # GET verification URLs contain a secret challenge token.


if __name__ == "__main__":
    main()
