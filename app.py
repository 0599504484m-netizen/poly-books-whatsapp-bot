"""WhatsApp FAQ bot: Meta Cloud API (video workflow) + Twilio TwiML webhook (textbook workflow)."""
from __future__ import annotations

import hashlib
import hmac
import logging
import os
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import httpx
from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, Response

from faq_search import build_faq_index, find_answer
from faq_store import get_database_path, get_faqs, initialize_database

try:
    from twilio.twiml.messaging_response import MessagingResponse
    from twilio.request_validator import RequestValidator
except ImportError:  # Keeps health checks usable before dependencies are installed.
    MessagingResponse = None  # type: ignore[assignment,misc]
    RequestValidator = None  # type: ignore[assignment,misc]

load_dotenv()
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("polybooks-whatsapp")

BUSINESS_NAME = os.getenv("BUSINESS_NAME", "Poly Books – مكتبة الكتب الطلابية")
FALLBACK_ANSWER = (
    "شكرًا لتواصلك مع Poly Books. لم أجد إجابة مؤكدة لسؤالك ضمن الأسئلة المتاحة. "
    "يرجى إعادة صياغة السؤال أو التواصل مع فريق المكتبة."
)
META_VERIFY_TOKEN = os.getenv("META_VERIFY_TOKEN", "")
META_TOKEN = os.getenv("META_TOKEN", "")
META_PHONE_ID = os.getenv("META_PHONE_ID", "")
META_APP_SECRET = os.getenv("META_APP_SECRET", "")
META_API_VERSION = os.getenv("META_API_VERSION", "v27.0")
WHOOSH_THRESHOLD = float(os.getenv("WHOOSH_THRESHOLD", "2.0"))

# The CSV is inserted into SQLite at first run. Search uses Whoosh when installed.
initialize_database(get_database_path())
FAQ_ROWS = get_faqs(get_database_path())
FAQ_INDEX, FAQ_PARSER = build_faq_index(FAQ_ROWS)

app = FastAPI(
    title="Poly Books WhatsApp FAQ Bot",
    description=(
        "Arabic FAQ chatbot using SQLite and Whoosh, with Meta WhatsApp Cloud API "
        "and a textbook-compatible Twilio webhook endpoint."
    ),
    version="1.0.0",
)


def lookup_reply(question: str) -> str:
    """Return the best FAQ answer, or a safe fallback when no match is strong enough."""
    answer = find_answer(
        question,
        FAQ_INDEX,
        FAQ_PARSER,
        threshold=WHOOSH_THRESHOLD,
    )
    return answer or FALLBACK_ANSWER


def _meta_signature_is_valid(raw_body: bytes, signature_header: str | None) -> bool:
    """Validate Meta's X-Hub-Signature-256 when META_APP_SECRET is configured."""
    if not META_APP_SECRET:
        return True
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(
        META_APP_SECRET.encode("utf-8"), raw_body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature_header)



def twilio_signature_is_valid(
    request: Request, form_values: dict[str, str]
) -> bool:
    """Validate Twilio's X-Twilio-Signature using the configured Auth Token."""
    auth_token = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
    signature = request.headers.get("X-Twilio-Signature", "")
    if not auth_token or RequestValidator is None or not signature:
        return False

    # Render terminates HTTPS before forwarding requests to Uvicorn. Rebuild
    # the public URL from forwarded headers so it matches Twilio's signature.
    parsed = urlsplit(str(request.url))
    scheme = request.headers.get("x-forwarded-proto", "").split(",")[0].strip() or parsed.scheme
    host = (
        request.headers.get("x-forwarded-host", "").split(",")[0].strip()
        or request.headers.get("host", "")
        or parsed.netloc
    )
    public_url = urlunsplit((scheme, host, parsed.path, parsed.query, ""))
    return RequestValidator(auth_token).validate(public_url, form_values, signature)


def send_meta_message(recipient: str, message_text: str) -> dict[str, Any]:
    """Send a text reply through Meta's WhatsApp Cloud API."""
    if not META_TOKEN or not META_PHONE_ID:
        raise RuntimeError(
            "Meta credentials are not configured. Set META_TOKEN and META_PHONE_ID."
        )

    url = (
        f"https://graph.facebook.com/{META_API_VERSION}/"
        f"{META_PHONE_ID}/messages"
    )
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": recipient,
        "type": "text",
        "text": {"preview_url": False, "body": message_text},
    }
    response = httpx.post(
        url,
        headers={"Authorization": f"Bearer {META_TOKEN}"},
        json=payload,
        timeout=20.0,
    )
    response.raise_for_status()
    return response.json()


def _extract_text(message: dict[str, Any]) -> str | None:
    """Read normal text messages and common interactive replies from Meta payloads."""
    message_type = message.get("type")
    if message_type == "text":
        return str(message.get("text", {}).get("body", "")).strip()
    if message_type == "interactive":
        interactive = message.get("interactive", {})
        button = interactive.get("button_reply", {})
        list_reply = interactive.get("list_reply", {})
        return str(button.get("title") or list_reply.get("title") or "").strip()
    return None


def process_meta_payload(payload: dict[str, Any]) -> int:
    """Process incoming customer messages and send FAQ replies; return reply count."""
    reply_count = 0
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for message in value.get("messages", []) or []:
                sender = str(message.get("from", "")).strip()
                question = _extract_text(message)
                if not sender or question is None:
                    # Delivery/read status notifications and unsupported media are ignored.
                    continue
                reply = lookup_reply(question)
                try:
                    result = send_meta_message(sender, reply)
                    reply_count += 1
                    logger.info(
                        "Meta reply sent to recipient ending %s; response keys=%s",
                        sender[-4:], list(result.keys()) if isinstance(result, dict) else [],
                    )
                except Exception:
                    # Return 200 to avoid repeated webhook deliveries while logging the error.
                    logger.exception("Failed to send WhatsApp reply through Meta API")
    return reply_count


@app.get("/", response_model=dict[str, Any])
def home() -> dict[str, Any]:
    return {
        "status": "ok",
        "business": BUSINESS_NAME,
        "faqs": len(FAQ_ROWS),
        "meta_webhook": "/meta-webhook",
        "twilio_webhook": "/whatsapp-webhook",
        "docs": "/docs",
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/privacy", response_class=HTMLResponse)
def privacy_policy() -> str:
    """A simple privacy-policy page suitable for the Meta app configuration demo."""
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Privacy Policy</title></head>
<body><main><h1>Privacy Policy – Poly Books FAQ Bot</h1>
<p>This educational demonstration processes the text of WhatsApp messages only
so it can search the store's FAQ and send a reply. It does not intentionally store
message text, sender phone numbers, or conversation history.</p>
<p>The FAQ knowledge base is stored locally in SQLite. Meta or Twilio may process
messages as part of their messaging platforms under their own terms and privacy
policies. Do not send passwords, payment-card details, or other sensitive data.</p>
<p>For questions about this demonstration, contact the project administrator.</p>
</main></body></html>"""


@app.get("/meta-webhook")
async def verify_meta_webhook(request: Request) -> PlainTextResponse:
    """Meta verification: validate hub.verify_token and echo hub.challenge."""
    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if mode == "subscribe" and META_VERIFY_TOKEN and token == META_VERIFY_TOKEN:
        return PlainTextResponse(challenge or "")
    raise HTTPException(status_code=403, detail="Webhook verification failed")


@app.post("/meta-webhook")
async def receive_meta_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
) -> dict[str, str]:
    """Receive Meta's JSON notifications and process them after acknowledging the hook."""
    raw_body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256")
    if not _meta_signature_is_valid(raw_body, signature):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    try:
        payload = await request.json()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON payload") from exc

    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Webhook payload must be a JSON object")

    # Fast ACK is important; Meta receives 200 while outgoing sends run in the background.
    background_tasks.add_task(process_meta_payload, payload)
    return {"status": "received"}


@app.post("/whatsapp-webhook")
def receive_twilio_webhook(
    Body: str = Form(...),
    From: str = Form(...),
) -> Response:
    """Textbook Chapter 16 endpoint: Twilio form fields + TwiML MessagingResponse."""
    if MessagingResponse is None:
        raise HTTPException(
            status_code=503,
            detail="Twilio package is missing. Install requirements.txt first.",
        )

    logger.info("Twilio inbound message received from sender ending %s", From[-4:])
    answer = lookup_reply(Body)
    twiml = MessagingResponse()
    twiml.message(answer)
    return Response(content=str(twiml), media_type="application/xml")


@app.get("/faqs")
def list_faqs() -> dict[str, Any]:
    """Expose the seeded FAQ questions for local demonstration and verification."""
    return {
        "count": len(FAQ_ROWS),
        "items": [
            {"id": row[0], "question": row[1], "answer": row[2]}
            for row in FAQ_ROWS
        ],
    }


@app.post("/ask")
def ask_faq(question: str = Form(...)) -> dict[str, str]:
    """Small local test endpoint; it does not send a WhatsApp message."""
    return {"question": question, "answer": lookup_reply(question)}
