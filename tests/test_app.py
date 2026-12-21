from __future__ import annotations

from fastapi.testclient import TestClient

import app as app_module
from faq_search import build_faq_index, find_answer
from faq_store import get_faqs

client = TestClient(app_module.app)


def test_root_reports_at_least_ten_faqs():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["faqs"] >= 10


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_privacy_page_is_available():
    response = client.get("/privacy")
    assert response.status_code == 200
    assert "Privacy Policy" in response.text


def test_database_contains_at_least_ten_faqs():
    rows = get_faqs(app_module.get_database_path())
    assert len(rows) >= 10


def test_faq_search_finds_known_question():
    rows = get_faqs(app_module.get_database_path())
    index, parser = build_faq_index(rows)
    answer = find_answer("هل تتوفر الكتب الجامعية؟", index, parser, threshold=0.5)
    assert answer is not None
    assert "كتبًا" in answer or "كتب" in answer


def test_faq_search_returns_none_for_unrelated_question():
    rows = get_faqs(app_module.get_database_path())
    index, parser = build_faq_index(rows)
    answer = find_answer("ما حالة الطقس في المريخ؟", index, parser, threshold=0.8)
    assert answer is None


def test_meta_webhook_verification(monkeypatch):
    monkeypatch.setattr(app_module, "META_VERIFY_TOKEN", "test-secret")
    response = client.get(
        "/meta-webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "test-secret",
            "hub.challenge": "123456",
        },
    )
    assert response.status_code == 200
    assert response.text == "123456"


def test_meta_webhook_rejects_wrong_verify_token(monkeypatch):
    monkeypatch.setattr(app_module, "META_VERIFY_TOKEN", "test-secret")
    response = client.get(
        "/meta-webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "wrong",
            "hub.challenge": "123456",
        },
    )
    assert response.status_code == 403


def test_meta_post_acknowledges_payload():
    response = client.post(
        "/meta-webhook",
        json={"object": "whatsapp_business_account", "entry": []},
    )
    assert response.status_code == 200
    assert response.json() == {"status": "received"}


def test_twilio_endpoint_returns_twiml_when_package_is_installed():
    if app_module.MessagingResponse is None:
        import pytest
        pytest.skip("Install requirements.txt to test the Twilio MessagingResponse path")
    response = client.post(
        "/whatsapp-webhook",
        data={
            "Body": "كيف أطلب كتابًا؟",
            "From": "whatsapp:+970599000000",
        },
    )
    assert response.status_code == 200
    assert "<Message>" in response.text
    assert "application/xml" in response.headers["content-type"]



def test_twilio_tryout_webhook_sends_api_reply(monkeypatch):
    monkeypatch.setenv("TWILIO_ACCOUNT_SID", "AC" + "1" * 32)
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "test-auth-token")
    monkeypatch.setattr(
        app_module, "twilio_signature_is_valid", lambda request, form: True
    )
    sent = {}

    def fake_send(recipient, sender, message_text):
        sent.update(recipient=recipient, sender=sender, message_text=message_text)
        return {"sid": "SM" + "1" * 32}

    monkeypatch.setattr(app_module, "send_twilio_api_message", fake_send)
    response = client.post(
        "/whatsapp-tryout-webhook",
        data={
            "Body": "كيف أطلب كتابًا؟",
            "From": "whatsapp:+970599504484",
            "To": "whatsapp:+17372508034",
        },
    )
    assert response.status_code == 200
    assert response.text == "OK"
    assert sent["recipient"] == "whatsapp:+970599504484"
    assert sent["sender"] == "whatsapp:+17372508034"
    assert "أرسل اسم الكتاب" in sent["message_text"]


def test_twilio_tryout_webhook_requires_credentials(monkeypatch):
    monkeypatch.delenv("TWILIO_ACCOUNT_SID", raising=False)
    monkeypatch.delenv("TWILIO_AUTH_TOKEN", raising=False)
    response = client.post(
        "/whatsapp-tryout-webhook",
        data={
            "Body": "كيف أطلب كتابًا؟",
            "From": "whatsapp:+970599504484",
            "To": "whatsapp:+17372508034",
        },
    )
    assert response.status_code == 503
