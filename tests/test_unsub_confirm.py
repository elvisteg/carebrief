from datetime import datetime, timezone

import unsub_confirm as u

NOW = datetime(2026, 12, 19, 15, 0, tzinfo=timezone.utc)


class FakeBrevo:
    def __init__(self, contacts):
        self.contacts, self.calls = contacts, []

    def __call__(self, method, path, body=None):
        self.calls.append((method, path, body))
        if method == "GET" and path.startswith("/contacts?"):
            return 200, {"contacts": self.contacts}
        if method == "POST" and path == "/smtp/email":
            return 201, {"messageId": "x"}
        return 204, {}


def test_confirms_each_unsubscriber_once(monkeypatch):
    monkeypatch.setenv("BREVO_API_KEY", "xkeysib-test")
    fake = FakeBrevo([
        {"email": "a@example.com", "emailBlacklisted": True, "attributes": {}},
        {"email": "b@example.com", "emailBlacklisted": False, "listUnsubscribed": [u.LIST_ID], "attributes": {}},
        {"email": "c@example.com", "emailBlacklisted": True, "attributes": {"UNSUB_CONFIRMED": "2026-12-18"}},  # already told
        {"email": "d@example.com", "emailBlacklisted": False, "attributes": {}},                                # still subscribed
    ])
    assert u.run(NOW, fake) == 2
    sent = [b["to"][0]["email"] for m, p, b in fake.calls if p == "/smtp/email"]
    assert sent == ["a@example.com", "b@example.com"]
    marked = [p for m, p, b in fake.calls if m == "PUT"]
    assert marked == ["/contacts/a%40example.com", "/contacts/b%40example.com"]
    get = [p for m, p, b in fake.calls if m == "GET"][0]
    assert "modifiedSince=2026-12-17T15:00:00.000Z" in get


def test_message_and_masking():
    subj, html, text = u.message('x<y>@example.com')
    assert "unsubscribed" in subj and "&lt;" in html and "Sign up again" in text
    assert u.masked("alice@example.com") == "a***@example.com"


def test_no_key_skips(monkeypatch):
    monkeypatch.delenv("BREVO_API_KEY", raising=False)
    fake = FakeBrevo([{"email": "a@example.com", "emailBlacklisted": True}])
    assert u.run(NOW, fake) == 0 and fake.calls == []
