"""Agente de WhatsApp: webhook, herramientas y pausas. Claude se sustituye por un cliente falso (no gasta API)."""
import hashlib
import hmac
import json
from datetime import timedelta
from types import SimpleNamespace

import pytest

from app import agente_wa
from app.main import today
from tests.conftest import ADMIN

CUSTOMER = "15035550123"


def msg(text, mid="wamid.1", tel=CUSTOMER, name="Ana"):
    return {"entry": [{"changes": [{"field": "messages", "value": {
        "contacts": [{"wa_id": tel, "profile": {"name": name}}],
        "messages": [{"id": mid, "from": tel, "type": "text", "text": {"body": text}}]}}]}]}


def echo(text, tel=CUSTOMER):
    return {"entry": [{"changes": [{"field": "smb_message_echoes", "value": {
        "message_echoes": [{"to": tel, "type": "text", "text": {"body": text}}]}}]}]}


class Block(SimpleNamespace):
    def model_dump(self, **_):
        return {k: v for k, v in vars(self).items()}


def text(t):
    return Block(type="text", text=t)


def use(name, inp, i="tu_1"):
    return Block(type="tool_use", id=i, name=name, input=inp)


class FakeLLM:
    """Devuelve las respuestas en orden y guarda cada petición."""
    def __init__(self, *turns):
        self.turns, self.calls = list(turns), []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **kw):
        self.calls.append(json.loads(json.dumps(kw, default=str)))
        content = self.turns.pop(0)
        stop = "tool_use" if any(b.type == "tool_use" for b in content) else "end_turn"
        return SimpleNamespace(content=content, stop_reason=stop)


@pytest.fixture
def wa(client, monkeypatch):
    for k in ("WA_TOKEN", "WA_APP_SECRET", "WA_WEBHOOK_KEY", "AGENT_OWNER_TEL"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("AGENT_MOCK", "1")
    for k in ("SMTP_HOST", "AGENT_OWNER_TEMPLATE", "AGENT_OWNER_EMAIL"):
        monkeypatch.delenv(k, raising=False)
    agente_wa.SENT.clear()
    agente_wa.NOTICES.clear()
    client.put("/api/admin/settings", headers=ADMIN, json={"work_days": "0123456", "daily_capacity": "2", "min_notice_days": "1",
                                                           "owner_name": "Martin", "zip_codes": "97301, 97302"})
    client.agent = client.app.state.wa_agent
    return client


def sent_texts():
    return [m["text"]["body"] for m in agente_wa.SENT]


def test_webhook_off_without_keys(client, monkeypatch):
    monkeypatch.delenv("WA_TOKEN", raising=False)
    monkeypatch.delenv("AGENT_MOCK", raising=False)
    assert client.post("/api/whatsapp/webhook", json=msg("hi")).status_code == 404


def test_verify_handshake(client, monkeypatch):
    monkeypatch.setenv("WA_VERIFY_TOKEN", "frase")
    ok = client.get("/api/whatsapp/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "frase", "hub.challenge": "42"})
    assert ok.status_code == 200 and ok.text == "42"
    assert client.get("/api/whatsapp/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "x"}).status_code == 403


def test_replies_in_spanish_and_english_and_ignores_duplicates(wa):
    wa.post("/api/whatsapp/webhook", json=msg("Hola, ¿cuánto cuesta cortar el pasto?", "m1"))
    wa.post("/api/whatsapp/webhook", json=msg("Hola, ¿cuánto cuesta cortar el pasto?", "m1"))   # Meta lo reenvía
    wa.post("/api/whatsapp/webhook", json=msg("Hi, how much for mowing?", "m2", tel="15035550999"))
    t = sent_texts()
    assert len(t) == 2 and "asistente virtual" in t[0] and "virtual assistant" in t[1]
    assert [m["to"] for m in agente_wa.SENT] == [CUSTOMER, "15035550999"]


def test_webhook_key_and_signature(wa, monkeypatch):
    monkeypatch.setenv("WA_WEBHOOK_KEY", "k1")
    assert wa.post("/api/whatsapp/webhook", json=msg("hi")).status_code == 401
    monkeypatch.setenv("WA_APP_SECRET", "s3")
    raw = json.dumps(msg("hi", "m9")).encode()
    bad = wa.post("/api/whatsapp/webhook?k=k1", content=raw, headers={"x-hub-signature-256": "sha256=00"})
    assert bad.status_code == 401
    sig = "sha256=" + hmac.new(b"s3", raw, hashlib.sha256).hexdigest()
    assert wa.post("/api/whatsapp/webhook?k=k1", content=raw, headers={"x-hub-signature-256": sig, "content-type": "application/json"}).status_code == 200
    assert len(agente_wa.SENT) == 1


def test_owner_reply_pauses_the_agent(wa):
    wa.post("/api/whatsapp/webhook", json=echo("Hi Ana, I'll be there Tuesday"))
    wa.post("/api/whatsapp/webhook", json=msg("Great, thanks!", "m3"))
    assert agente_wa.SENT == []
    chats = wa.get("/api/admin/whatsapp", headers=ADMIN).json()["chats"]
    assert chats[0]["paused"] and chats[0]["tel"] == CUSTOMER
    assert [m["role"] for m in wa.get(f"/api/admin/whatsapp/{CUSTOMER}", headers=ADMIN).json()] == ["owner", "user"]
    wa.post(f"/api/admin/whatsapp/{CUSTOMER}/resume", headers=ADMIN)
    wa.post("/api/whatsapp/webhook", json=msg("One more question", "m4"))
    assert len(agente_wa.SENT) == 1


def test_agent_switch_in_panel(wa):
    wa.put("/api/admin/settings", headers=ADMIN, json={"agent_on": "0"})
    wa.post("/api/whatsapp/webhook", json=msg("hello", "m5"))
    assert agente_wa.SENT == []


def test_handoff_pauses_and_marks_chat(wa):
    wa.post("/api/whatsapp/webhook", json=msg("Quiero hablar con una persona", "m6"))
    assert "Martin" in sent_texts()[0]
    wa.post("/api/whatsapp/webhook", json=msg("¿Hola?", "m7"))
    assert len(agente_wa.SENT) == 1
    c = wa.get("/api/admin/whatsapp", headers=ADMIN).json()["chats"][0]
    assert c["handoff"] == 1 and c["paused"] and c["name"] == "Ana"


def test_tool_loop_estimate_then_booking(wa):
    pkg = wa.get("/api/site").json()["packages"][0]
    day = next(d["date"] for d in wa.get("/api/availability?days=10").json() if d["open"])
    size = "Standard — 1/4 acre (≈10,000 sq ft)"
    wa.agent.llm = FakeLLM(
        [use("estimate_price", {"service": pkg["name"], "lot_size": size, "condition": "Well maintained", "frequency": "Weekly"})],
        [text("Weekly mowing runs about $40–$55 per visit. Want me to book it?")],
        [use("open_days", {}, "a"), use("check_zip", {"zip": "97301"}, "b")],
        [use("request_booking", {"name": "Ana Ruiz", "address": "123 Oak St", "zip": "97301", "date": day, "service": pkg["name"],
                                 "lot_size": "standard", "condition": "well maintained", "frequency": "weekly", "notes": "Dog in back yard"})],
        [text("Done! Martin will confirm by message.")])
    wa.post("/api/whatsapp/webhook", json=msg("How much is weekly mowing?", "t1"))
    wa.post("/api/whatsapp/webhook", json=msg("Yes please, 123 Oak St 97301", "t2"))
    assert sent_texts() == ["Weekly mowing runs about $40–$55 per visit. Want me to book it?", "Done! Martin will confirm by message."]
    # el resultado de la herramienta llega al modelo con el rango del cotizador
    tool_result = json.loads(wa.agent.llm.calls[1]["messages"][-1]["content"][0]["content"])
    assert "–" in tool_result["range"] and tool_result["service"] == pkg["name"]
    # las dos herramientas en paralelo vuelven en un solo mensaje
    assert len(wa.agent.llm.calls[3]["messages"][-1]["content"]) == 2
    # la reserva queda pendiente en el panel, con el teléfono de WhatsApp y el origen
    b = wa.get("/api/admin/bookings?status=pending", headers=ADMIN).json()[0]
    assert (b["name"], b["phone"], b["date"], b["source"], b["contact_pref"]) == ("Ana Ruiz", "+" + CUSTOMER, day, "WhatsApp assistant", "whatsapp")
    # Martin recibe el aviso en español con todo para confirmar
    aviso = agente_wa.NOTICES[-1]
    assert b["id"] in aviso and "Ana Ruiz" in aviso and "123 Oak St 97301" in aviso and "(503) 555-0123" in aviso and "Confírmala" in aviso
    # el sistema lleva lo que sabe del negocio, con caché, y fallbacks por si el modelo declina
    call = wa.agent.llm.calls[0]
    assert pkg["name"] in call["system"][0]["text"] and call["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert call["model"] == "claude-opus-5-5" and call["fallbacks"] == "default" and all(t["strict"] for t in call["tools"])


def test_quote_request_tool_and_bad_input_is_reported_to_model(wa):
    wa.agent.llm = FakeLLM(
        [use("estimate_price", {"service": "Pool cleaning", "lot_size": "x", "condition": "x", "frequency": ""})],
        [use("save_quote_request", {"name": "Luis P", "city": "Keizer", "services": ["Yard Cleanup"], "notes": "Back yard overgrown"})],
        [text("Listo, Martin le escribe pronto.")])
    wa.post("/api/whatsapp/webhook", json=msg("¿Limpian albercas?", "q1"))
    err = wa.agent.llm.calls[1]["messages"][-1]["content"][0]
    assert err["is_error"] and "Unknown service" in err["content"]
    q = wa.get("/api/admin/quotes", headers=ADMIN).json()[0]
    assert (q["name"], q["phone"], q["city"], q["page"]) == ("Luis P", "+" + CUSTOMER, "Keizer", "WhatsApp")


def test_full_day_booking_fails_gracefully(wa):
    pkg = wa.get("/api/site").json()["packages"][0]
    far = (today() + timedelta(days=400)).isoformat()
    wa.agent.llm = FakeLLM(
        [use("request_booking", {"name": "Ana", "address": "1 Main St", "zip": "97301", "date": far, "service": pkg["name"],
                                 "lot_size": "standard", "condition": "well maintained", "frequency": "", "notes": ""})],
        [text("That day isn't available, here are other options.")])
    wa.post("/api/whatsapp/webhook", json=msg("Book me next year", "f1"))
    res = json.loads(wa.agent.llm.calls[1]["messages"][-1]["content"][0]["content"])
    assert res["ok"] is False and wa.get("/api/admin/bookings", headers=ADMIN).json() == []


def test_gives_up_and_hands_off_when_stuck(wa):
    wa.agent.llm = FakeLLM(*[[use("open_days", {}, f"x{i}")] for i in range(agente_wa.MAX_ROUNDS)])
    wa.post("/api/whatsapp/webhook", json=msg("hola, quiero una cita", "g1"))
    assert "Martin" in sent_texts()[0] and wa.get("/api/admin/whatsapp", headers=ADMIN).json()["chats"][0]["handoff"] == 1


def test_admin_endpoints_need_login(client):
    assert client.get("/api/admin/whatsapp").status_code == 401


def test_owner_notice_by_email_and_whatsapp_template(wa, monkeypatch):
    sent = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            sent.append(("connect", host, port))
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def starttls(self): pass
        def login(self, u, p): sent.append(("login", u))
        def send_message(self, m): sent.append(("mail", m["To"], m["Subject"], m.get_content()))

    monkeypatch.setattr("smtplib.SMTP", FakeSMTP)
    monkeypatch.setenv("SMTP_HOST", "smtp.gmail.com")
    monkeypatch.setenv("SMTP_USER", "bot@example.com")
    monkeypatch.setenv("AGENT_OWNER_EMAIL", "martin@example.com")
    monkeypatch.setenv("AGENT_OWNER_TEL", "1 (971) 555-0000")
    monkeypatch.setenv("AGENT_OWNER_TEMPLATE", "aviso_dueno")
    wa.agent._deliver("Nueva cita", "📋 Nueva cita por confirmar R-1\nCliente: Ana")
    mail = [x for x in sent if x[0] == "mail"][0]
    assert mail[1] == "martin@example.com" and "Nueva cita" in mail[2] and "Cliente: Ana" in mail[3]
    tpl = agente_wa.SENT[-1]
    assert tpl["to"] == "19715550000" and tpl["template"]["name"] == "aviso_dueno"
    assert "\n" not in tpl["template"]["components"][0]["parameters"][0]["text"]   # Meta no acepta saltos de línea


def test_handoff_notice_in_spanish(wa):
    wa.post("/api/whatsapp/webhook", json=msg("I want to talk to a person", "h1"))
    assert "Un cliente te necesita" in agente_wa.NOTICES[-1] and "(503) 555-0123" in agente_wa.NOTICES[-1]
