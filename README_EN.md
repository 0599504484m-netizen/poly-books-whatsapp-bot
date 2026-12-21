# NLP Assignment 16 — WhatsApp FAQ Bot

Poly Books is a fictional student bookstore used as the assignment's sample business. The project contains 14 editable Arabic FAQs and supports both integration paths:

- Meta WhatsApp Cloud API (`GET/POST /meta-webhook`) to match the instructor's video.
- Twilio-compatible `POST /whatsapp-webhook` using FastAPI form fields `Body` and `From`, plus TwiML `MessagingResponse`, to match the textbook.

Both paths use the same SQLite FAQ table and Whoosh retrieval index. See `README_AR.md` for complete Windows, GitHub, Render, Meta, and Twilio setup steps.

Do not commit `.env` or real access tokens. The store policies are sample content and should be edited before real use.
