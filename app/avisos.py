"""Avisos al dueño cuando llega una cita, una solicitud o el asistente de IA necesita a una persona.

Usa las mismas variables del .env del sitio (/etc/sitios/SLUG.env) que el asistente de WhatsApp (agente_wa.py),
así se configuran una sola vez. Nada de esto va en el repositorio.
  Correo:     SMTP_HOST, SMTP_PORT (587 o 465), SMTP_USER, SMTP_PASSWORD (Gmail: contraseña de aplicación), SMTP_FROM
              AGENT_OWNER_EMAIL  a dónde llegan (por omisión el correo del negocio en el panel)
  Celular:    AGENT_OWNER_NTFY   tema de la app gratis ntfy (largo y al azar); opcional NTFY_URL (https://ntfy.sh)
  WhatsApp:   AGENT_OWNER_TEL (+ AGENT_OWNER_TEMPLATE), solo si el sitio tiene conectado WhatsApp (agente_wa)
  Idioma:     AGENT_OWNER_LANG = es (por omisión) o en
Los avisos salen en segundo plano: si un canal falla, la cita del cliente no se pierde.
"""
import json
import logging
import os
import re
import smtplib
import ssl
import threading
import urllib.request
from email.message import EmailMessage

log = logging.getLogger("avisos")

TEXTOS = {
    "es": {"booking": "Nueva cita", "quote": "Nueva solicitud", "agent": "El asistente te necesita",
           "via_agent": "por el chat de la página", "via_web": "por la página"},
    "en": {"booking": "New booking", "quote": "New request", "agent": "The assistant needs you",
           "via_agent": "via the website chat", "via_web": "via the website"},
}


def env(k: str, default: str = "") -> str:
    return os.getenv(k, default).strip()


def idioma() -> str:
    return "en" if env("AGENT_OWNER_LANG", "es").lower().startswith("en") else "es"


def t(clave: str) -> str:
    return TEXTOS[idioma()][clave]


def canales(email_negocio: str = "") -> list[str]:
    out = []
    if env("AGENT_OWNER_NTFY"):
        out.append("ntfy")
    if env("SMTP_HOST") and (env("AGENT_OWNER_EMAIL") or email_negocio):
        out.append("email")
    if env("AGENT_OWNER_TEL") and env("WA_TOKEN"):
        out.append("whatsapp")
    return out


def ntfy(titulo: str, cuerpo: str, click: str = ""):
    if not env("AGENT_OWNER_NTFY"):
        return
    data = {"topic": env("AGENT_OWNER_NTFY"), "title": titulo[:120], "message": cuerpo[:3500], "priority": 4, "tags": ["calendar"]}
    if click:
        data["click"] = click
    req = urllib.request.Request(env("NTFY_URL", "https://ntfy.sh").rstrip("/"), data=json.dumps(data).encode(),
                                 headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=10).read()


def _email(to: str, titulo: str, cuerpo: str):
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = env("SMTP_FROM") or env("SMTP_USER"), to, titulo
    msg.set_content(cuerpo)
    host, port, ctx = env("SMTP_HOST"), int(env("SMTP_PORT", "587")), ssl.create_default_context()
    with (smtplib.SMTP_SSL(host, port, context=ctx, timeout=20) if port == 465 else smtplib.SMTP(host, port, timeout=20)) as c:
        if port != 465:
            c.starttls(context=ctx)
        if env("SMTP_USER"):
            c.login(env("SMTP_USER"), env("SMTP_PASSWORD"))
        c.send_message(msg)


def _whatsapp(titulo: str, cuerpo: str):
    from . import agente_wa   # mismo envío que usa el asistente de WhatsApp
    to = re.sub(r"\D", "", env("AGENT_OWNER_TEL"))
    texto = f"{titulo}\n{cuerpo}"
    tpl = env("AGENT_OWNER_TEMPLATE")
    ok = agente_wa.send_template(to, tpl, [" · ".join(texto.splitlines())[:900]], env("AGENT_OWNER_TEMPLATE_LANG", "es_MX")) if tpl else False
    if not ok:
        agente_wa.send_text(to, texto)


def _enviar(titulo: str, cuerpo: str, click: str, email_negocio: str):
    for canal in canales(email_negocio):
        try:
            if canal == "ntfy":
                ntfy(titulo, cuerpo, click)
            elif canal == "email":
                _email(env("AGENT_OWNER_EMAIL") or email_negocio, titulo, cuerpo)
            else:
                _whatsapp(titulo, cuerpo)
        except Exception as e:   # un canal caído no debe tumbar a los demás
            log.warning("aviso por %s falló: %s", canal, e)


def avisar(titulo: str, cuerpo: str, click: str = "", email_negocio: str = "", esperar: bool = False):
    """Manda el aviso por todos los canales configurados (en segundo plano salvo esperar=True)."""
    if not canales(email_negocio):
        return
    if esperar:
        _enviar(titulo, cuerpo, click, email_negocio)
    else:
        threading.Thread(target=_enviar, args=(titulo, cuerpo, click, email_negocio), daemon=True).start()
