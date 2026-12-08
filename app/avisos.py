"""Avisos al dueño del negocio cuando llega una reserva, una solicitud o el agente de IA necesita a una persona.

Canales (se activan con variables en el .env del sitio; ninguno guarda datos en el repositorio):
  - Notificación al celular con la app gratis ntfy:  JARDIN_NTFY_TOPIC=nombre-largo-y-dificil-de-adivinar
        (opcional JARDIN_NTFY_URL, por omisión https://ntfy.sh)
  - Correo:  JARDIN_AVISOS_EMAIL=dueño@correo  + JARDIN_SMTP_HOST, JARDIN_SMTP_PORT (465 o 587),
             JARDIN_SMTP_USER, JARDIN_SMTP_PASSWORD (en Gmail: "contraseña de aplicación")
Idioma de los avisos: JARDIN_AVISOS_IDIOMA=es (por omisión) o en.
Los avisos salen en segundo plano: si un canal falla, la reserva del cliente no se pierde.
"""
import json
import logging
import os
import smtplib
import ssl
import threading
import urllib.request
from email.message import EmailMessage

log = logging.getLogger("avisos")

TEXTOS = {
    "es": {"booking": "Nueva reserva", "quote": "Nueva solicitud", "agent": "El asistente necesita a Martin",
           "via_agent": "por el asistente de IA", "via_web": "por la página"},
    "en": {"booking": "New booking", "quote": "New request", "agent": "The assistant needs you",
           "via_agent": "via the AI assistant", "via_web": "via the website"},
}


def idioma() -> str:
    return "en" if os.getenv("JARDIN_AVISOS_IDIOMA", "es").lower().startswith("en") else "es"


def t(clave: str) -> str:
    return TEXTOS[idioma()][clave]


def canales() -> list[str]:
    out = []
    if os.getenv("JARDIN_NTFY_TOPIC"):
        out.append("ntfy")
    if os.getenv("JARDIN_AVISOS_EMAIL") and os.getenv("JARDIN_SMTP_HOST"):
        out.append("email")
    return out


def _ntfy(titulo: str, cuerpo: str, click: str):
    base = os.getenv("JARDIN_NTFY_URL", "https://ntfy.sh").rstrip("/")
    data = {"topic": os.environ["JARDIN_NTFY_TOPIC"], "title": titulo[:120], "message": cuerpo[:3500],
            "priority": 4, "tags": ["calendar"]}
    if click:
        data["click"] = click
    req = urllib.request.Request(base, data=json.dumps(data).encode(), headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=10).read()


def _email(titulo: str, cuerpo: str):
    msg = EmailMessage()
    user = os.getenv("JARDIN_SMTP_USER", "")
    msg["From"] = os.getenv("JARDIN_SMTP_FROM", user)
    msg["To"] = os.environ["JARDIN_AVISOS_EMAIL"]
    msg["Subject"] = titulo
    msg.set_content(cuerpo)
    host, port = os.environ["JARDIN_SMTP_HOST"], int(os.getenv("JARDIN_SMTP_PORT", "465"))
    ctx = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(host, port, context=ctx, timeout=15) as s:
            if user:
                s.login(user, os.getenv("JARDIN_SMTP_PASSWORD", ""))
            s.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=15) as s:
            s.starttls(context=ctx)
            if user:
                s.login(user, os.getenv("JARDIN_SMTP_PASSWORD", ""))
            s.send_message(msg)


def _enviar(titulo: str, cuerpo: str, click: str):
    for canal in canales():
        try:
            _ntfy(titulo, cuerpo, click) if canal == "ntfy" else _email(titulo, cuerpo)
        except Exception as e:   # un canal caído no debe tumbar a los demás
            log.warning("aviso por %s falló: %s", canal, e)


def avisar(titulo: str, cuerpo: str, click: str = "", esperar: bool = False):
    """Manda el aviso por todos los canales configurados (en segundo plano salvo esperar=True)."""
    if not canales():
        return
    if esperar:
        _enviar(titulo, cuerpo, click)
    else:
        threading.Thread(target=_enviar, args=(titulo, cuerpo, click), daemon=True).start()
