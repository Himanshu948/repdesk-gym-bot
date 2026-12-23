import hashlib
import hmac
import io
import json
import tempfile
import unittest
from pathlib import Path
from wsgiref.util import setup_testing_defaults
from webhook import make_app

class WebhookTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.sent = []
        self.path = Path(tmp.name) / "test.sqlite3"
        self.app = make_app(self.path, "123", "919000000001", "test-secret", "verify-me",
                            lambda to, body: self.sent.append((to, body)))

    def request(self, *, body=b"", query="", sig=None):
        env = {}
        setup_testing_defaults(env)
        env.update(PATH_INFO="/webhook", REQUEST_METHOD="POST" if body else "GET",
                   QUERY_STRING=query, CONTENT_LENGTH=str(len(body)))
        env["wsgi.input"] = io.BytesIO(body)
        if sig is not None:
            env["HTTP_X_HUB_SIGNATURE_256"] = sig
        results = []
        out = b"".join(self.app(env, lambda status, headers: results.append(status)))
        return results[0], out

    def event(self, sender="919000000001", phone_id="123"):
        return json.dumps({"object": "whatsapp_business_account", "entry": [
            {"changes": [{"field": "messages", "value": {
                "metadata": {"phone_number_id": phone_id}, "messages": [
                    {"from": sender, "id": "wamid.synthetic", "type": "text",
                     "text": {"body": "status"}}]}}]}]}).encode()

    def deliver(self, body):
        sig = hmac.new(b"test-secret", body, hashlib.sha256).hexdigest()
        return self.request(body=body, sig="sha256="+sig)

    def test_challenge(self):
        self.assertEqual(self.request(query="hub.mode=subscribe&hub.verify_token=verify-me&hub.challenge=321"),
                         ("200 OK", b"321"))
        self.assertTrue(self.request(query="hub.mode=subscribe&hub.verify_token=wrong&hub.challenge=321")[0].startswith("403"))

    def test_bad_signature(self):
        self.assertTrue(self.request(body=self.event(), sig="sha256=unknown")[0].startswith("403"))
        self.assertEqual(self.sent, [])

    def test_correct_reply_and_deduplication(self):
        for _ in range(2):
            self.assertEqual(self.deliver(self.event())[0], "200 OK")
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.sent[0][0], "919000000001")
        self.assertIn("Aarav: Active", self.sent[0][1])

    def test_unlisted_sender_or_phone(self):
        self.assertEqual(self.deliver(self.event(sender="919000000002"))[0], "200 OK")
        self.assertEqual(self.deliver(self.event(phone_id="999"))[0], "200 OK")
        self.assertEqual(self.sent, [])

    def test_reply_failure_is_retryable(self):
        def fail(to, body):
            raise OSError
        original = self.app
        self.app = make_app(self.path, "123", "919000000001", "test-secret", "verify-me", fail)
        self.assertTrue(self.deliver(self.event())[0].startswith("502"))
        self.app = original
        self.assertEqual(self.deliver(self.event())[0], "200 OK")
        self.assertEqual(len(self.sent), 1)
