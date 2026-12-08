"""Asistente de IA: se prueba con un cliente falso (no llama a la API ni gasta)."""
import copy
from types import SimpleNamespace

from app import avisos
from tests.conftest import ADMIN


class Block(SimpleNamespace):
    def model_dump(self, **kw):
        return dict(vars(self))


def resp(*blocks, stop="end_turn"):
    return SimpleNamespace(content=list(blocks), stop_reason=stop,
                           usage=SimpleNamespace(input_tokens=100, output_tokens=20, cache_read_input_tokens=0,
                                                 cache_creation_input_tokens=0))


class FakeClient:
    """Responde con una lista de respuestas preparadas y guarda lo que se le mandó."""
    def __init__(self, script):
        self.script, self.calls = list(script), []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **kw):
        self.calls.append(copy.deepcopy(kw))
        return self.script.pop(0)


def test_chat_disabled_by_default(client):
    assert client.get("/api/site").json()["settings"]["agent"] is False
    assert client.post("/api/chat", json={"message": "hi"}).status_code == 404


def test_chat_books_and_notifies_owner(client, monkeypatch):
    sent = []
    monkeypatch.setattr(avisos, "avisar", lambda titulo, cuerpo, *a, **k: sent.append((titulo, cuerpo)))
    day = next(d for d in client.get("/api/availability").json() if d["open"])["date"]
    pkg = client.get("/api/site").json()["packages"][0]["id"]
    fake = FakeClient([
        resp(Block(type="text", text="¡Claro! ¿Qué día le queda?")),
        resp(Block(type="thinking", thinking="", signature="sig"),
             Block(type="tool_use", id="t1", name="check_availability", input={"from_date": ""}), stop="tool_use"),
        resp(Block(type="tool_use", id="t2", name="book_appointment", input={
            "package_id": pkg, "size": 1, "condition": 0, "frequency": 0, "addon_ids": [], "date": day, "name": "Ana López",
            "phone": "(503) 555-0101", "email": "", "address": "123 Oak St, Salem", "zip": "", "contact_pref": "text",
            "notes": "perro en el patio"}), stop="tool_use"),
        resp(Block(type="text", text="Listo, quedó apartado. Martin le escribe para confirmar.")),
    ])
    client.app.state.agent_client = fake
    assert client.get("/api/site").json()["settings"]["agent"] is True

    r1 = client.post("/api/chat", json={"message": "Quiero cortar el pasto", "lang": "es"}).json()
    assert r1["reply"].startswith("¡Claro!") and r1["chat_id"].startswith("C-")
    r2 = client.post("/api/chat", json={"chat_id": r1["chat_id"], "message": "Sí, el primer día libre", "lang": "es"}).json()
    assert r2["booking"]["date"] == day and "Martin" in r2["reply"]

    # el historial se manda completo y sin cambios (pensamiento incluido), con instrucciones y herramientas
    last = fake.calls[-1]["messages"]
    assert last[0] == {"role": "user", "content": "Quiero cortar el pasto"}
    assert any(b.get("type") == "thinking" for m in last if m["role"] == "assistant" for b in m["content"])
    assert fake.calls[0]["tools"][0]["strict"] is True and "Business information" in fake.calls[0]["system"]
    assert fake.calls[1]["messages"][:2] == last[:2]

    b = client.get("/api/admin/bookings", headers=ADMIN).json()
    b = b if isinstance(b, list) else b.get("bookings", b)
    assert any(x["name"] == "Ana López" and x["source"].startswith("AI chat") for x in b)
    assert sent and "Ana López" in sent[0][1] and "perro" in sent[0][1]

    chats = client.get("/api/admin/chats", headers=ADMIN).json()["chats"]
    assert chats[0]["turns"] == 2 and chats[0]["outcome"].startswith("R-")
    assert [m["role"] for m in chats[0]["transcript"]][:2] == ["user", "assistant"]


def test_chat_handoff_errors_and_limits(client, monkeypatch):
    sent = []
    monkeypatch.setattr(avisos, "avisar", lambda titulo, cuerpo, *a, **k: sent.append(titulo))
    fake = FakeClient([
        # pide un precio sin servicio: la herramienta responde con error y el modelo sigue
        resp(Block(type="tool_use", id="a", name="get_price_estimate",
                   input={"package_id": 0, "size": 0, "condition": 0, "frequency": 0, "addon_ids": []}), stop="tool_use"),
        resp(Block(type="tool_use", id="b", name="message_owner",
                   input={"name": "Bob", "phone": "5035550102", "reason": "Wants a fence", "summary": "Needs 40 ft fence"}),
             stop="tool_use"),
        resp(Block(type="text", text="I passed this to Martin.")),
        resp(Block(type="text", text=""), stop="refusal"),
    ])
    client.app.state.agent_client = fake
    r = client.post("/api/chat", json={"message": "Can you build a fence?"}).json()
    assert r["reply"] == "I passed this to Martin."
    err = fake.calls[1]["messages"][-1]["content"][0]
    assert err["is_error"] is True and "service" in err["content"]
    assert sent and "Bob" in sent[0]
    quotes = client.get("/api/admin/quotes", headers=ADMIN).json()
    quotes = quotes if isinstance(quotes, list) else quotes.get("quotes", quotes)
    assert any(q["name"] == "Bob" for q in quotes)

    # si el modelo declina, el cliente recibe el teléfono y el historial no cambia
    r2 = client.post("/api/chat", json={"chat_id": r["chat_id"], "message": "??"}).json()
    assert "call or text" in r2["reply"]
    assert client.get("/api/admin/chats", headers=ADMIN).json()["chats"][0]["turns"] == 1

    # la trampa anti-spam y el tope diario
    assert client.post("/api/chat", json={"message": "x", "website": "spam"}).status_code == 422
    client.db.execute("UPDATE agent_usage SET n=100000")
    assert "call or text" in client.post("/api/chat", json={"message": "hola"}).json()["reply"]

    # el interruptor del panel apaga también el chat de la página
    client.put("/api/admin/settings", json={"agent_on": "0"}, headers=ADMIN)
    assert client.get("/api/site").json()["settings"]["agent"] is False
    assert client.post("/api/chat", json={"message": "hola"}).status_code == 404
