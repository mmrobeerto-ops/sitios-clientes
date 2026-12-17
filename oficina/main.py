"""Oficina de Tetl: el panel privado del estudio.

Clientes (ficha, accesos, servicios con su checklist, bitácora de trabajos, cobros), pagos del estudio, tarifas, costos,
las guías de operacion/ y una revisión en vivo de las páginas de los clientes.

Arranque (lo hace instalar-oficina.sh):
    uvicorn --factory oficina.main:create_app --host 127.0.0.1 --port 8100
Variables: OFICINA_DB_PATH, OFICINA_USER, OFICINA_PASSWORD, OFICINA_SECRET, OFICINA_GUIAS.
"""
import hashlib
import hmac
import html
import json
import os
import socket
import ssl
import time
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse

import httpx
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

from . import md
from .db import COLUMNAS, DB

e = lambda v: html.escape("" if v is None else str(v))

# Catálogo de servicios: clave → (nombre, guía en operacion/servicios, cobro habitual)
SERVICIOS = {
    "web": ("Página web", "pagina-web", "proyecto"),
    "alojamiento": ("Alojamiento con TZANIX", "alojamiento", "mensual"),
    "administracion": ("Administración y cambios", "administracion", "mensual"),
    "publicidad": ("Manejo de publicidad", "publicidad", "mensual"),
    "agente": ("Agente de IA", "agente-ia", "proyecto"),
    "visibilidad": ("Visibilidad en IA", "visibilidad-ia", "mensual"),
    "seguimiento": ("Seguimiento de clientes", "seguimiento", "proyecto"),
    "reporte": ("Reporte de resultados", "reporte", "mensual"),
    "optimizador": ("Optimizador", "optimizador", "proyecto"),
    "otro": ("Otro", "", "proyecto"),
}
ESTADOS_CLIENTE = ["activo", "en construcción", "pausado", "prospecto", "se fue"]
ESTADOS_SERVICIO = ["activo", "cotizado", "en construcción", "entregado", "pausado", "terminado", "incluido"]   # incluido: va dentro de otro plan, no se cobra aparte
TIPOS_TRABAJO = ["Proyecto", "Cambio menor", "Falla", "Reporte", "Publicidad", "Reunión", "Otro"]
MONEDAS = ["MXN", "USD"]
SESSION = "oficina_session"
SESSION_DIAS = 14


def nombre_servicio(k):
    return SERVICIOS.get(k, (k,))[0]


def dinero(monto, moneda="MXN"):
    try:
        m = float(monto or 0)
    except ValueError:
        m = 0
    return f"${m:,.0f} {e(moneda)}" if m == int(m) else f"${m:,.2f} {e(moneda)}"


def hoy():
    return date.today().isoformat()


def meses_desde(desde, hasta=None):
    """Mensualidades que ya empezaron desde `desde` (contando la primera). 2026-11-26 → 2026-12-05 = 1."""
    try:
        d = date.fromisoformat(desde)
    except (TypeError, ValueError):
        return 1
    h = hasta or date.today()
    if d > h:
        return 0
    return (h.year - d.year) * 12 + (h.month - d.month) + (1 if h.day >= d.day else 0)


def rango(lo, hi, moneda, mensual=False):
    txt = dinero(lo, moneda) + (f" – {dinero(hi, moneda)}" if hi and hi != lo else ("" if hi else " o más"))
    return txt + ("/mes" if mensual else "")


def valor_servicio(s, tarifas):
    """Lo que vale un servicio según su tarifa: dict con min, max (0 = sin tope), moneda, meses, tarifa o None."""
    t = tarifas.get(s.get("tarifa") or "")
    if not t:
        return None
    meses = meses_desde(s["desde"]) if s["tipo"] == "mensual" and s["estado"] in ("activo", "pausado", "terminado") else 1
    if s["tipo"] == "mensual" and s["estado"] not in ("activo", "pausado", "terminado"):
        meses = 0
    hi = t["hasta"] if t["hasta"] else 0
    return {"min": t["desde"] * meses, "max": hi * meses, "moneda": t["moneda"], "meses": meses, "tarifa": t}


def sumar_meses(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    y, m = d.year + y, m + 1
    for dia in (d.day, 30, 29, 28):
        try:
            return date(y, m, dia)
        except ValueError:
            continue


def concepto_mes(servicio, inicio):
    """El mismo texto que usa 'Generar cobro del mes', para que se reconozcan entre sí."""
    return f"Mensualidad {inicio.isoformat()[:7]} · {nombre_servicio(servicio)}"


def desglose(s, tarifas, hasta=None):
    """Los pagos que ya debió hacer un servicio, uno por renglón:
    proyecto → anticipo 50 % (al empezar) y entrega 50 % (al entregar); mensual → una mensualidad por mes transcurrido.
    Cada renglón: concepto, cuando, min, max (según tarifa), acordado (según el precio de la ficha), moneda."""
    t = tarifas.get(s.get("tarifa") or "")
    lo, hi = (t["desde"], t["hasta"]) if t else (0, 0)
    moneda = t["moneda"] if t else (s.get("moneda") or "MXN")
    precio = float(s.get("precio") or 0)
    if s["estado"] == "incluido":
        return []
    nombre = nombre_servicio(s["servicio"])
    filas = []
    try:
        inicio = date.fromisoformat(s.get("desde") or "")
    except ValueError:
        inicio = None
    if s["tipo"] == "mensual":
        if s["estado"] not in ("activo", "pausado", "terminado") or not inicio:
            return filas
        for k in range(meses_desde(s["desde"], hasta)):
            d = sumar_meses(inicio, k)
            filas.append({"concepto": concepto_mes(s["servicio"], d), "cuando": d.isoformat(), "min": lo, "max": hi,
                          "acordado": precio, "moneda": moneda, "parte": f"Mensualidad {k + 1}"})
    else:
        if s["estado"] == "cotizado":
            return filas
        cuando = s.get("desde") or ""
        filas.append({"concepto": f"{nombre} · anticipo 50 %", "cuando": cuando, "min": lo / 2, "max": hi / 2,
                      "acordado": precio / 2, "moneda": moneda, "parte": "Anticipo 50 % (al empezar)"})
        if s["estado"] in ("entregado", "terminado", "activo"):
            filas.append({"concepto": f"{nombre} · entrega 50 %", "cuando": "al entregar", "min": lo / 2, "max": hi / 2,
                          "acordado": precio / 2, "moneda": moneda, "parte": "Entrega 50 % (al terminar)"})
    for f in filas:
        f["tarifa"] = t["concepto"] if t else ""
    return filas


def sumas(filas, campo="monto"):
    """{'MXN': 1000, 'USD': 50} → '$1,000 MXN · $50 USD'"""
    t = defaultdict(float)
    for f in filas:
        t[f.get("moneda") or "MXN"] += float(f.get(campo) or 0)
    return " · ".join(dinero(v, k) for k, v in sorted(t.items()) if v) or "$0"


CSS = """
:root{--bg:#141210;--card:#1E1B19;--card2:#262220;--line:#3A3431;--ink:#F3ECE6;--ink2:#B9ADA4;--cu:#D19C7E;--cu2:#F1CDB4;--ok:#7FC49A;--bad:#E9846A;--warn:#E8C27A}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--ink);font:15px/1.5 "Inter",system-ui,-apple-system,"Segoe UI",sans-serif;-webkit-text-size-adjust:100%}
a{color:var(--cu2)}
header{position:sticky;top:0;z-index:5;background:rgba(20,18,16,.92);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
.bar{max-width:1180px;margin:auto;display:flex;align-items:center;gap:6px;padding:10px 16px;overflow-x:auto;scrollbar-width:none}
.bar::-webkit-scrollbar{display:none}
.logo{font-weight:800;letter-spacing:.08em;color:var(--cu2);margin-right:10px;text-decoration:none;white-space:nowrap}
.bar a.nav{color:var(--ink2);text-decoration:none;padding:7px 11px;border-radius:8px;white-space:nowrap;font-size:14px}
.bar a.nav.on,.bar a.nav:hover{background:var(--card2);color:var(--ink)}
.bar form{margin-left:auto}
main{max-width:1180px;margin:auto;padding:22px 16px 80px}
h1{font-size:26px;font-weight:650;margin-bottom:4px}
h2{font-size:18px;font-weight:650;margin:28px 0 10px}
h3{font-size:16px;margin:18px 0 8px}
.sub{color:var(--ink2);margin-bottom:18px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px}
.kpi b{display:block;font-size:22px;margin-top:4px}
.kpi span{color:var(--ink2);font-size:13px}
.tabla{overflow-x:auto;border:1px solid var(--line);border-radius:12px;background:var(--card)}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{text-align:left;padding:9px 12px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--ink2);font-weight:500;font-size:12.5px;text-transform:uppercase;letter-spacing:.04em;white-space:nowrap}
tr:last-child td{border-bottom:0}
.pill{display:inline-block;padding:2px 9px;border-radius:99px;font-size:12px;background:var(--card2);border:1px solid var(--line);white-space:nowrap}
.pill.ok{color:var(--ok);border-color:#3c5a46}.pill.bad{color:var(--bad);border-color:#6a3a2e}.pill.warn{color:var(--warn);border-color:#6a5a33}
.btn,button{display:inline-flex;align-items:center;gap:6px;font:inherit;font-size:14px;font-weight:600;padding:8px 14px;border-radius:9px;border:0;cursor:pointer;background:linear-gradient(135deg,#F1CDB4,#C98F72);color:#2A1C15;text-decoration:none}
.btn.sec,button.sec{background:var(--card2);color:var(--ink);border:1px solid var(--line)}
button.mini{padding:3px 9px;font-size:12.5px;font-weight:500}
button.del{background:none;color:var(--bad);border:1px solid #5a3329;padding:3px 9px;font-size:12.5px;font-weight:500}
form.inline{display:inline}
form.f{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;align-items:end}
label{display:grid;gap:4px;font-size:13px;color:var(--ink2)}
input,select,textarea{font:inherit;font-size:14px;color:var(--ink);background:#151311;border:1px solid var(--line);border-radius:8px;padding:8px 10px;width:100%}
textarea{min-height:90px}
input:focus,select:focus,textarea:focus{outline:2px solid var(--cu);outline-offset:0}
.full{grid-column:1/-1}
.row{display:flex;flex-wrap:wrap;gap:10px;align-items:center}
.aviso{padding:10px 14px;border-radius:10px;background:#2b2116;border:1px solid #5d4527;color:var(--warn);margin:10px 0}
.muted{color:var(--ink2)}
details.card summary{cursor:pointer;font-weight:600}
details.card[open] summary{margin-bottom:12px}
.tareas li{list-style:none;display:flex;gap:8px;align-items:flex-start;padding:5px 0;border-bottom:1px solid var(--line)}
.tareas li.hecho span{color:var(--ink2);text-decoration:line-through}
.chk{width:20px;height:20px;border-radius:6px;border:1.5px solid var(--cu);background:none;padding:0;flex:none;margin-top:1px}
.chk.on{background:var(--cu)}
.guia{max-width:860px}
.guia h1{margin:6px 0 12px}.guia h2{margin-top:30px}
.guia p,.guia ul,.guia ol,.guia blockquote,.guia .tabla,.guia pre{margin:10px 0}
.guia ul,.guia ol{padding-left:22px}
.guia li{margin:4px 0}
.guia pre{background:#0E0D0C;border:1px solid var(--line);border-radius:10px;padding:12px;overflow-x:auto;font-size:13px}
.guia code{font:13px ui-monospace,Menlo,Consolas,monospace;background:#0E0D0C;padding:1px 5px;border-radius:5px}
.guia pre code{padding:0;background:none}
.guia blockquote{border-left:3px solid var(--cu);padding-left:12px;color:var(--ink2)}
.box{display:inline-block;width:14px;height:14px;border:1.5px solid var(--cu);border-radius:4px;margin-right:7px;vertical-align:-2px}
.login{max-width:360px;margin:12vh auto;padding:0 16px}
@media (max-width:640px){h1{font-size:22px}th,td{padding:8px}}
"""


def create_app(db_path: str | None = None, guias_dir: str | None = None) -> FastAPI:
    db = DB(db_path or os.getenv("OFICINA_DB_PATH", "/var/lib/oficina/oficina.db"))
    GUIAS = Path(guias_dir or os.getenv("OFICINA_GUIAS", str(Path(__file__).resolve().parent.parent / "operacion")))
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.state.db = db

    # ------------------------------------------------------------------ acceso
    usuario = lambda: os.getenv("OFICINA_USER", "admin").strip().lower()
    clave = lambda: os.getenv("OFICINA_PASSWORD", "")

    def secreto():
        base = os.getenv("OFICINA_SECRET", "") or clave()
        return hashlib.sha256(("oficina|" + base).encode()).digest()

    def firmar(u):
        exp = int(time.time()) + SESSION_DIAS * 86400
        msg = f"{u}.{exp}"
        return msg + "." + hmac.new(secreto(), msg.encode(), hashlib.sha256).hexdigest()

    def sesion_ok(v):
        try:
            u, exp, sig = v.rsplit(".", 2)
            good = hmac.new(secreto(), f"{u}.{exp}".encode(), hashlib.sha256).hexdigest()
            return bool(clave()) and hmac.compare_digest(sig, good) and int(exp) > time.time() and u == usuario()
        except (ValueError, AttributeError):
            return False

    intentos: dict[str, deque] = defaultdict(deque)

    @app.middleware("http")
    async def guardia(request: Request, call_next):
        p = request.url.path
        if request.method == "POST":
            # Formularios solo desde esta misma página (además de la cookie SameSite=Strict)
            org = request.headers.get("origin") or request.headers.get("referer") or ""
            if org and urlparse(org).netloc != request.headers.get("host", ""):
                return Response("Origen no permitido", status_code=403)
        if p not in ("/login",) and not sesion_ok(request.cookies.get(SESSION, "")):
            if request.method == "GET":
                return RedirectResponse("/login", status_code=303)
            return Response("Inicia sesión", status_code=401)
        r = await call_next(request)
        r.headers["X-Robots-Tag"] = "noindex, nofollow"
        r.headers["X-Frame-Options"] = "DENY"
        r.headers["Cache-Control"] = "no-store"
        r.headers["Referrer-Policy"] = "same-origin"
        return r

    def pagina(titulo, cuerpo, activo=""):
        nav = [("/", "Inicio"), ("/clientes", "Clientes"), ("/cobros", "Cobros"), ("/pagos", "Pagos"), ("/tarifas", "Tarifas"), ("/costos", "Costos"),
               ("/guias", "Guías"), ("/revisar", "Revisar páginas"), ("/respaldo", "Respaldo")]
        links = "".join(f'<a class="nav{" on" if activo == h else ""}" href="{h}">{t}</a>' for h, t in nav)
        return HTMLResponse(f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<meta name="theme-color" content="#141210"><title>{e(titulo)} · Oficina Tetl</title><style>{CSS}</style></head><body>
<header><div class="bar"><a class="logo" href="/">TETL · OFICINA</a>{links}
<form method="post" action="/salir"><button class="sec mini" type="submit">Salir</button></form></div></header>
<main>{cuerpo}</main></body></html>""")

    def volver(request: Request, ancla=""):
        ref = request.headers.get("referer") or "/"
        path = urlparse(ref).path or "/"
        return RedirectResponse(path + (f"#{ancla}" if ancla else ""), status_code=303)

    @app.get("/login", response_class=HTMLResponse)
    def login_form(error: str = ""):
        aviso = f'<div class="aviso">{e(error)}</div>' if error else ""
        if not clave():
            aviso = '<div class="aviso">Falta configurar OFICINA_PASSWORD en el servidor.</div>'
        return HTMLResponse(f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>Oficina Tetl</title><style>{CSS}</style></head><body>
<div class="login"><div class="card"><h1 style="color:var(--cu2)">Oficina Tetl</h1><p class="sub">Panel privado del estudio</p>{aviso}
<form method="post" action="/login" style="display:grid;gap:12px">
<label>Usuario<input name="usuario" autocomplete="username" required></label>
<label>Contraseña<input name="clave" type="password" autocomplete="current-password" required></label>
<button type="submit">Entrar</button></form></div></div></body></html>""",
                            headers={"X-Robots-Tag": "noindex", "X-Frame-Options": "DENY"})

    @app.post("/login")
    def login(request: Request, usuario_f: str = Form("", alias="usuario"), clave_f: str = Form("", alias="clave")):
        ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "?").split(",")[0].strip()
        q, now = intentos[ip], time.time()
        while q and q[0] < now - 900:
            q.popleft()
        if len(q) >= 6:
            return RedirectResponse("/login?error=Demasiados+intentos.+Espera+15+minutos.", status_code=303)
        q.append(now)
        ok = bool(clave()) and hmac.compare_digest(usuario_f.strip().lower(), usuario()) and hmac.compare_digest(clave_f, clave())
        if not ok:
            return RedirectResponse("/login?error=Usuario+o+contrase%C3%B1a+incorrectos", status_code=303)
        r = RedirectResponse("/", status_code=303)
        secure = request.headers.get("x-forwarded-proto", request.url.scheme) == "https"
        r.set_cookie(SESSION, firmar(usuario()), max_age=SESSION_DIAS * 86400, httponly=True, samesite="strict", secure=secure, path="/")
        return r

    @app.post("/salir")
    def salir():
        r = RedirectResponse("/login", status_code=303)
        r.delete_cookie(SESSION, path="/")
        return r

    # ------------------------------------------------------------------ ayudas
    def cliente(slug):
        c = db.one("SELECT * FROM clientes WHERE slug=?", (slug,))
        if not c:
            raise HTTPException(404, "No existe ese cliente")
        return c

    def opciones(lista, actual, etiquetas=None):
        return "".join(f'<option value="{e(v)}"{" selected" if v == actual else ""}>{e((etiquetas or {}).get(v, v))}</option>' for v in lista)

    def pill_estado(s):
        cls = {"activo": "ok", "entregado": "ok", "pagado": "ok", "se fue": "bad", "terminado": "", "pausado": "warn",
               "cotizado": "warn", "en construcción": "warn", "prospecto": "warn", "incluido": ""}.get(s, "")
        return f'<span class="pill {cls}">{e(s)}</span>'

    def dias_para(fecha):
        try:
            return (date.fromisoformat(fecha) - date.today()).days
        except (ValueError, TypeError):
            return None

    def tarifas_por_concepto():
        return {t["concepto"]: t for t in db.all("SELECT * FROM tarifas ORDER BY orden, id")}

    def resumen_valor(srv, cob, tarifas):
        """Totales por moneda: según tarifa (mín/máx), cobrado (pagado) y registrado. Para la ficha y para Cobros."""
        mn, mx, sin_tope, pag = defaultdict(float), defaultdict(float), set(), defaultdict(float)
        sin_tarifa = []
        for s in srv:
            if s["estado"] == "incluido":
                continue
            v = valor_servicio(s, tarifas)
            if not v:
                sin_tarifa.append(s)
                continue
            mn[v["moneda"]] += v["min"]
            mx[v["moneda"]] += v["max"] or v["min"]
            if not v["max"]:
                sin_tope.add(v["moneda"])
        for b in cob:
            if b["pagado_el"]:
                pag[b["moneda"] or "MXN"] += float(b["monto"] or 0)
        monedas = sorted(set(mn) | set(pag))
        return {"min": mn, "max": mx, "sin_tope": sin_tope, "pagado": pag, "monedas": monedas, "sin_tarifa": sin_tarifa}

    def tabla_desglose(c, srv, cob, tfs):
        """Renglón por renglón: qué se cobra, por qué, cuándo, cuánto según tarifa, lo acordado y si ya está pagado."""
        por_concepto = {b["concepto"]: b for b in cob}
        filas, faltan = "", 0
        for s in srv:
            nom = e(nombre_servicio(s["servicio"])) + (f'<br><span class="muted">{e(s["tarifa"])}</span>' if s.get("tarifa") else
                                                       '<br><span class="muted">sin tarifa ligada</span>')
            for f in desglose(s, tfs):
                b = por_concepto.get(f["concepto"])
                if b and b["pagado_el"]:
                    est = f'<span class="pill ok">pagado {e(b["pagado_el"])}</span> {dinero(b["monto"], b["moneda"])}'
                elif b:
                    est = f'<span class="pill warn">por cobrar</span> {dinero(b["monto"], b["moneda"])}'
                else:
                    est = '<span class="pill bad">sin registrar</span>'
                    faltan += 1
                tar = rango(f["min"], f["max"], f["moneda"]) if f["tarifa"] else '<span class="muted">—</span>'
                acu = dinero(f["acordado"], f["moneda"]) if f["acordado"] else '<span class="muted">sin acordar</span>'
                filas += (f'<tr><td>{nom}</td><td>{e(f["parte"])}<br><span class="muted">{e(f["concepto"])}</span></td><td>{e(f["cuando"])}</td>'
                          f'<td>{tar}</td><td>{acu}</td><td>{est}</td></tr>')
                nom = ""
        if not filas:
            return '<p class="muted">Sin pagos que calcular todavía (agrega sus servicios con fecha de inicio).</p>'
        boton = (f'<form class="inline" method="post" action="/clientes/{e(c["slug"])}/cobros-tarifa" style="display:block;margin-top:8px">'
                 f'<button class="sec mini" type="submit" title="Crea como “por cobrar” los renglones sin registrar, con el precio acordado o, si no hay, el mínimo de la tarifa">'
                 f'Registrar los {faltan} pagos que faltan</button></form>') if faltan else ""
        return (f'<div class="tabla"><table><tr><th>Servicio</th><th>Pago</th><th>Cuándo</th><th>Según tarifa</th><th>Acordado</th><th>Estado</th></tr>{filas}</table></div>{boton}')

    def texto_rango_total(r, m):
        return rango(r["min"][m], 0 if m in r["sin_tope"] else r["max"][m], m)

    def mensual_activo(where="", p=()):
        return db.all("SELECT s.*, c.nombre AS cliente, c.slug FROM servicios s JOIN clientes c ON c.id=s.cliente_id "
                      "WHERE s.tipo='mensual' AND s.estado='activo' AND c.estado IN ('activo','en construcción') " + where, p)

    # ------------------------------------------------------------------ inicio
    @app.get("/", response_class=HTMLResponse)
    def inicio():
        activos = db.one("SELECT COUNT(*) n FROM clientes WHERE estado IN ('activo','en construcción')")["n"]
        pend = db.all("SELECT b.*, c.nombre AS cliente, c.slug FROM cobros b JOIN clientes c ON c.id=b.cliente_id WHERE b.pagado_el='' ORDER BY b.fecha")
        mes = hoy()[:7]
        cobrado = db.all("SELECT * FROM cobros WHERE substr(pagado_el,1,7)=?", (mes,))
        tareas = db.all("SELECT c.slug, c.nombre, COUNT(*) n FROM tareas t JOIN clientes c ON c.id=t.cliente_id WHERE t.hecho=0 GROUP BY c.id ORDER BY n DESC")
        vencen = [c for c in db.all("SELECT * FROM clientes WHERE dominio_vence!='' AND estado!='se fue'") if (dias_para(c["dominio_vence"]) or 999) <= 60]
        trabajos = db.all("SELECT t.*, c.nombre AS cliente, c.slug FROM trabajos t JOIN clientes c ON c.id=t.cliente_id ORDER BY t.fecha DESC, t.id DESC LIMIT 8")
        avisos = ""
        for pg in pagos_por_vencer(7):
            d = dias_para(pg["proximo"])
            cuando = "HOY" if d == 0 else f"en {d} días" if d > 0 else f"hace {-d} días"
            avisos += (f'<div class="aviso">Pago de <b>{e(pg["concepto"])}</b> ({e(pg["proveedor"])}, {dinero(pg["monto"], pg["moneda"])}) '
                       f'{"venció" if d < 0 else "vence"} {cuando}{" · se cobra solo" if pg["automatico"] else ""}. <a href="/pagos">Ver pagos</a></div>')
        for c in vencen:
            d = dias_para(c["dominio_vence"])
            avisos += f'<div class="aviso">El dominio <b>{e(c["dominio"])}</b> de <a href="/clientes/{e(c["slug"])}">{e(c["nombre"])}</a> vence {"HOY" if d == 0 else f"en {d} días" if d > 0 else f"hace {-d} días"} ({e(c["dominio_vence"])}). Renuévalo.</div>'
        filas_p = "".join(f'<tr><td>{e(b["fecha"])}</td><td><a href="/clientes/{e(b["slug"])}#cobros">{e(b["cliente"])}</a></td><td>{e(b["concepto"])}</td><td>{dinero(b["monto"], b["moneda"])}</td></tr>' for b in pend[:10])
        filas_t = "".join(f'<tr><td>{e(t["fecha"])}</td><td><a href="/clientes/{e(t["slug"])}#bitacora">{e(t["cliente"])}</a></td><td>{e(t["descripcion"])}</td><td>{e(t["tipo"])}</td></tr>' for t in trabajos)
        filas_k = "".join(f'<tr><td><a href="/clientes/{e(t["slug"])}#servicios">{e(t["nombre"])}</a></td><td>{t["n"]} pendientes</td></tr>' for t in tareas)
        cuerpo = f"""<h1>Inicio</h1><p class="sub">{datetime.now().strftime('%d/%m/%Y')} · lo importante de un vistazo</p>{avisos}
<div class="grid">
 <div class="card kpi"><span>Clientes activos</span><b>{activos}</b></div>
 <div class="card kpi"><span>Ingreso mensual fijo (mensualidades activas)</span><b>{sumas(mensual_activo(), "precio")}</b></div>
 <div class="card kpi"><span>Por cobrar</span><b>{sumas(pend)}</b></div>
 <div class="card kpi"><span>Cobrado este mes</span><b>{sumas(cobrado)}</b></div>
</div>
<div class="row" style="margin-top:16px"><a class="btn" href="/clientes/nuevo">+ Cliente nuevo</a><a class="btn sec" href="/revisar">Revisar páginas ahora</a><a class="btn sec" href="/guias/FALLAS">Si algo falla</a></div>
<h2>Por cobrar</h2>{'<div class="tabla"><table><tr><th>Fecha</th><th>Cliente</th><th>Concepto</th><th>Monto</th></tr>' + filas_p + '</table></div>' if pend else '<p class="muted">Nada pendiente.</p>'}
<h2>Pendientes de entrega</h2>{'<div class="tabla"><table>' + filas_k + '</table></div>' if tareas else '<p class="muted">Sin pendientes.</p>'}
<h2>Últimos trabajos</h2>{'<div class="tabla"><table><tr><th>Fecha</th><th>Cliente</th><th>Qué se hizo</th><th>Tipo</th></tr>' + filas_t + '</table></div>' if trabajos else '<p class="muted">Todavía no hay trabajos anotados.</p>'}"""
        return pagina("Inicio", cuerpo, "/")

    # ------------------------------------------------------------------ clientes
    CAMPOS_CLIENTE = [("nombre", "Nombre del negocio", "text"), ("slug", "Slug (minúsculas, sin espacios)", "text"),
                      ("estado", "Estado", ESTADOS_CLIENTE), ("contacto", "Persona de contacto", "text"),
                      ("telefono", "Teléfono / WhatsApp", "tel"), ("correo", "Correo", "email"), ("ciudad", "Ciudad / zona", "text"),
                      ("idioma", "Idioma de la página", "text"), ("desde", "Cliente desde", "date"),
                      ("dominio", "Dominio (sin https://)", "text"), ("dominio_vence", "El dominio vence", "date"),
                      ("registrador", "Registrador y de quién es la cuenta", "text"), ("repo", "Repo de su contenido", "text"),
                      ("tipo_pagina", "Tipo de página", ["", "estática", "con motor"]), ("servidor", "Servidor · servicio · puerto", "text"),
                      ("panel_url", "URL de su panel", "url"), ("notas", "Notas", "area")]

    def form_cliente(c, accion, boton):
        campos = ""
        for k, label, tipo in CAMPOS_CLIENTE:
            v = c.get(k, "")
            if isinstance(tipo, list):
                inp = f'<select name="{k}">{opciones(tipo, v)}</select>'
            elif tipo == "area":
                inp = f'<textarea name="{k}">{e(v)}</textarea>'
            else:
                req = " required" if k in ("nombre", "slug") else ""
                pat = ' pattern="[a-z0-9-]+"' if k == "slug" else ""
                inp = f'<input name="{k}" type="{tipo}" value="{e(v)}"{req}{pat}>'
            campos += f'<label class="{"full" if tipo == "area" else ""}">{label}{inp}</label>'
        return f'<form class="f card" method="post" action="{accion}">{campos}<div class="full"><button type="submit">{boton}</button></div></form>'

    def leer_cliente(form):
        d = {k: (form.get(k) or "").strip() for k, *_ in CAMPOS_CLIENTE}
        d["slug"] = "".join(ch for ch in d["slug"].lower() if ch.isalnum() or ch == "-")
        d["dominio"] = d["dominio"].removeprefix("https://").removeprefix("http://").strip("/")
        if not d["slug"] or not d["nombre"]:
            raise HTTPException(400, "Falta nombre o slug")
        return d

    @app.get("/clientes", response_class=HTMLResponse)
    def clientes():
        cs = db.all("""SELECT c.*,
            (SELECT COUNT(*) FROM tareas t WHERE t.cliente_id=c.id AND t.hecho=0) pend,
            (SELECT MAX(fecha) FROM trabajos t WHERE t.cliente_id=c.id) ultimo
            FROM clientes c ORDER BY CASE c.estado WHEN 'activo' THEN 0 WHEN 'en construcción' THEN 1 WHEN 'prospecto' THEN 2 ELSE 3 END, c.nombre""")
        filas = ""
        for c in cs:
            debe = sumas(db.all("SELECT * FROM cobros WHERE cliente_id=? AND pagado_el=''", (c["id"],)))
            mens = sumas(mensual_activo("AND c.id=?", (c["id"],)), "precio")
            dom = f'<a href="https://{e(c["dominio"])}" target="_blank" rel="noopener">{e(c["dominio"])}</a>' if c["dominio"] else ""
            filas += (f'<tr><td><a href="/clientes/{e(c["slug"])}"><b>{e(c["nombre"])}</b></a><br><span class="muted">{e(c["slug"])}</span></td>'
                      f'<td>{pill_estado(c["estado"])}</td><td>{dom}</td><td>{mens}</td><td>{debe}</td><td>{c["pend"] or ""}</td><td>{e(c["ultimo"] or "")}</td></tr>')
        cuerpo = f"""<div class="row" style="justify-content:space-between"><div><h1>Clientes</h1><p class="sub">{len(cs)} en total</p></div><a class="btn" href="/clientes/nuevo">+ Cliente nuevo</a></div>
<div class="tabla"><table><tr><th>Cliente</th><th>Estado</th><th>Página</th><th>Mensualidad</th><th>Debe</th><th>Pendientes</th><th>Último trabajo</th></tr>{filas}</table></div>"""
        return pagina("Clientes", cuerpo, "/clientes")

    @app.get("/clientes/nuevo", response_class=HTMLResponse)
    def cliente_nuevo():
        cuerpo = f"""<h1>Cliente nuevo</h1><p class="sub">Antes: cotización cerrada y 50 % de anticipo. Después de guardarlo, agrega sus servicios: cada uno crea su checklist con los pasos de la guía.</p>
<div class="aviso">Las contraseñas NO van aquí: van en Bitwarden, en una carpeta con el mismo slug. Aquí solo se anota dónde están.</div>
{form_cliente({"estado": "en construcción", "desde": hoy()}, "/clientes", "Guardar cliente")}"""
        return pagina("Cliente nuevo", cuerpo, "/clientes")

    @app.post("/clientes")
    async def cliente_crear(request: Request):
        d = leer_cliente(await request.form())
        if db.one("SELECT id FROM clientes WHERE slug=?", (d["slug"],)):
            raise HTTPException(400, "Ya existe un cliente con ese slug")
        db.insert("clientes", d)
        return RedirectResponse(f"/clientes/{d['slug']}", status_code=303)

    @app.get("/clientes/{slug}/editar", response_class=HTMLResponse)
    def cliente_editar_form(slug: str):
        c = cliente(slug)
        borrar = f"""<details class="card" style="margin-top:24px"><summary style="color:var(--bad)">Borrar cliente</summary>
<p class="muted">Se borra todo: servicios, bitácora, cobros y accesos. Descarga antes un respaldo. Escribe el slug para confirmar.</p>
<form method="post" action="/clientes/{e(slug)}/borrar" class="row" style="margin-top:10px"><input name="confirmar" placeholder="{e(slug)}" style="max-width:220px" required><button class="del" type="submit">Borrar para siempre</button></form></details>"""
        return pagina(c["nombre"], f'<h1>Editar · {e(c["nombre"])}</h1><p class="sub"><a href="/clientes/{e(slug)}">← Volver a la ficha</a></p>'
                      + form_cliente(c, f"/clientes/{e(slug)}/editar", "Guardar cambios") + borrar, "/clientes")

    @app.post("/clientes/{slug}/editar")
    async def cliente_editar(slug: str, request: Request):
        c = cliente(slug)
        d = leer_cliente(await request.form())
        if d["slug"] != slug and db.one("SELECT id FROM clientes WHERE slug=?", (d["slug"],)):
            raise HTTPException(400, "Ya existe un cliente con ese slug")
        db.update("clientes", c["id"], d)
        return RedirectResponse(f"/clientes/{d['slug']}", status_code=303)

    @app.post("/clientes/{slug}/borrar")
    def cliente_borrar(slug: str, confirmar: str = Form("")):
        c = cliente(slug)
        if confirmar.strip() != slug:
            raise HTTPException(400, "Para borrar escribe el slug exacto")
        db.delete("clientes", c["id"])
        return RedirectResponse("/clientes", status_code=303)

    @app.get("/clientes/{slug}", response_class=HTMLResponse)
    def ficha(slug: str):
        c = cliente(slug)
        cid = c["id"]
        srv = db.all("SELECT * FROM servicios WHERE cliente_id=? ORDER BY CASE estado WHEN 'activo' THEN 0 ELSE 1 END, id", (cid,))
        tar = db.all("SELECT * FROM tareas WHERE cliente_id=? ORDER BY servicio_id, orden, id", (cid,))
        trab = db.all("SELECT * FROM trabajos WHERE cliente_id=? ORDER BY fecha DESC, id DESC", (cid,))
        cob = db.all("SELECT * FROM cobros WHERE cliente_id=? ORDER BY fecha DESC, id DESC", (cid,))
        acc = db.all("SELECT * FROM accesos WHERE cliente_id=? ORDER BY id", (cid,))
        tfs = tarifas_por_concepto()
        S = e(slug)

        # Cuánto vale según tus tarifas
        rv = resumen_valor(srv, cob, tfs)
        lineas_val = ""
        for m in rv["monedas"]:
            falta = rv["min"][m] - rv["pagado"][m]
            lineas_val += (f'<div class="card kpi"><span>Según tus tarifas ({m})</span><b>{texto_rango_total(rv, m)}</b>'
                           f'<span>Pagado: {dinero(rv["pagado"][m], m)} · {"Falta al menos " + dinero(falta, m) if falta > 0 else "Cubre el mínimo de la tarifa"}</span></div>')
        bloque_valor = (f'<div class="grid">{lineas_val}</div><h3 style="margin:16px 0 8px">Desglose de pagos</h3>{tabla_desglose(c, srv, cob, tfs)}'
                        '<p class="muted">Los proyectos se cobran 50 % al empezar y 50 % al entregar; las mensualidades, una por mes desde que empezó el servicio. Rango de tu lista de tarifas. Las mensualidades se cuentan desde la fecha en que empezó el servicio hasta hoy. '
                        '“Pagado” suma los cobros marcados como pagados (en todas sus monedas por separado).</p>') if srv else '<p class="muted">Agrega sus servicios para calcularlo.</p>'

        # Datos
        dato = lambda k, v: f'<tr><th>{k}</th><td>{v}</td></tr>' if v else ""
        d = dias_para(c["dominio_vence"])
        alerta = ('<span class="pill bad">vence en ' + str(d) + ' días</span>') if d is not None and d <= 60 else ""
        vence = (e(c["dominio_vence"]) + " " + alerta) if c["dominio_vence"] else ""
        datos = "".join([
            dato("Contacto", e(c["contacto"])), dato("Teléfono", f'<a href="https://wa.me/{e("".join(ch for ch in c["telefono"] if ch.isdigit()))}">{e(c["telefono"])}</a>' if c["telefono"] else ""),
            dato("Correo", f'<a href="mailto:{e(c["correo"])}">{e(c["correo"])}</a>' if c["correo"] else ""), dato("Ciudad", e(c["ciudad"])),
            dato("Página", f'<a href="https://{e(c["dominio"])}" target="_blank" rel="noopener">{e(c["dominio"])}</a> · {e(c["tipo_pagina"])}' if c["dominio"] else ""),
            dato("Dominio vence", vence), dato("Registrador", e(c["registrador"])), dato("Panel", f'<a href="{e(c["panel_url"])}" target="_blank" rel="noopener">{e(c["panel_url"])}</a>' if c["panel_url"] else ""),
            dato("Repo", e(c["repo"])), dato("Servidor", e(c["servidor"])), dato("Idioma", e(c["idioma"])), dato("Cliente desde", e(c["desde"])),
            dato("Notas", e(c["notas"]).replace("\n", "<br>")),
        ])

        # Servicios con su checklist
        bloques = ""
        for s in srv:
            ts = [t for t in tar if t["servicio_id"] == s["id"]]
            hechas = sum(t["hecho"] for t in ts)
            guia = SERVICIOS.get(s["servicio"], ("", "", ""))[1]
            li = "".join(f'<li class="{"hecho" if t["hecho"] else ""}"><form class="inline" method="post" action="/tareas/{t["id"]}/marcar"><button class="chk{" on" if t["hecho"] else ""}" title="Marcar" type="submit"></button></form><span>{e(t["texto"])}</span></li>' for t in ts)
            bloques += f"""<details class="card" {'open' if ts and hechas < len(ts) and s['estado'] != 'terminado' else ''} style="margin-bottom:10px"><summary>{e(nombre_servicio(s['servicio']))} · {pill_estado(s['estado'])} · {s['tipo']} · {dinero(s['precio'], s['moneda'])}{'/mes' if s['tipo'] == 'mensual' else ''} {f'<span class="muted">· {hechas}/{len(ts)} pasos</span>' if ts else ''}</summary>
<p class="muted">{('Desde ' + e(s['desde'])) if s['desde'] else ''} {e(s['notas'])} {f'· <a href="/guias/servicios/{guia}">Ver la guía paso a paso</a>' if guia else ''}</p>
<ul class="tareas">{li}</ul>
<form class="row" method="post" action="/servicios/{s['id']}/tarea" style="margin-top:8px"><input name="texto" placeholder="Agregar un paso" style="flex:1;min-width:200px" required><button class="sec mini" type="submit">Agregar</button></form>
<form class="f" method="post" action="/servicios/{s['id']}/editar" style="margin-top:12px">
<label>Estado<select name="estado">{opciones(ESTADOS_SERVICIO, s['estado'])}</select></label>
<label>Desde<input name="desde" type="date" value="{e(s['desde'])}"></label>
<label>Precio<input name="precio" type="number" step="0.01" min="0" value="{e(s['precio'])}"></label>
<label>Moneda<select name="moneda">{opciones(MONEDAS, s['moneda'])}</select></label>
<label>Cobro<select name="tipo">{opciones(['proyecto', 'mensual'], s['tipo'])}</select></label>
<label class="full">Tarifa (para calcular cuánto vale)<select name="tarifa">{opciones([''] + list(tfs), s.get('tarifa') or '', {'': '— Sin tarifa —', **{k: k + ' · ' + rango(t['desde'], t['hasta'], t['moneda'], t['tipo'] == 'mensual') for k, t in tfs.items()}})}</select></label>
<label class="full">Notas<input name="notas" value="{e(s['notas'])}"></label>
<div class="row"><button class="sec mini" type="submit">Guardar</button></div></form>
<form class="inline" method="post" action="/servicios/{s['id']}/borrar" style="display:block;margin-top:8px"><button class="del" type="submit" onclick="return confirm('¿Quitar este servicio y su checklist?')">Quitar servicio</button></form></details>"""
        alta_srv = f"""<form class="f card" method="post" action="/clientes/{S}/servicios">
<label>Servicio<select name="servicio">{opciones(list(SERVICIOS), 'web', {k: v[0] for k, v in SERVICIOS.items()})}</select></label>
<label>Cobro<select name="tipo"><option value="">Lo normal del servicio</option><option value="proyecto">Proyecto (una vez)</option><option value="mensual">Mensual</option></select></label>
<label>Precio acordado<input name="precio" type="number" step="0.01" min="0" value="0"></label>
<label>Moneda<select name="moneda">{opciones(MONEDAS, 'MXN')}</select></label>
<label>Estado<select name="estado">{opciones(ESTADOS_SERVICIO, 'en construcción')}</select></label>
<label>Desde<input name="desde" type="date" value="{hoy()}"></label>
<label class="full">Notas<input name="notas" placeholder="Ej. incluye 4 cambios al mes"></label>
<label class="full" style="display:flex;gap:8px;align-items:center;color:var(--ink)"><input type="checkbox" name="checklist" value="1" checked style="width:auto"> Crear su checklist con los pasos de la guía</label>
<div class="full"><button type="submit">Agregar servicio</button></div></form>"""

        # Bitácora
        f_trab = "".join(f'<tr><td>{e(t["fecha"])}</td><td>{e(t["descripcion"])}</td><td>{e(t["tipo"])}</td><td>{t["minutos"] or ""}</td><td>{"Sí" if t["cobrable"] else ""}</td>'
                         f'<td><form class="inline" method="post" action="/trabajos/{t["id"]}/borrar"><button class="del" type="submit" onclick="return confirm(\'¿Borrar?\')">×</button></form></td></tr>' for t in trab)
        mins = sum(t["minutos"] or 0 for t in trab if t["fecha"][:7] == hoy()[:7])
        alta_trab = f"""<form class="f card" method="post" action="/clientes/{S}/trabajos">
<label>Fecha<input name="fecha" type="date" value="{hoy()}" required></label>
<label>Tipo<select name="tipo">{opciones(TIPOS_TRABAJO, 'Cambio menor')}</select></label>
<label>Minutos<input name="minutos" type="number" min="0" value="0"></label>
<label>¿Se cobra aparte?<select name="cobrable"><option value="0">No (incluido)</option><option value="1">Sí</option></select></label>
<label class="full">Qué se hizo<input name="descripcion" required placeholder="Ej. cambié los precios de corte de pasto"></label>
<div class="full"><button type="submit">Anotar trabajo</button></div></form>"""

        # Cobros
        f_cob = ""
        for b in cob:
            estado = (f'<span class="pill ok">pagado {e(b["pagado_el"])}</span>' if b["pagado_el"] else
                      f'<form class="inline" method="post" action="/cobros/{b["id"]}/pagado"><input name="forma" placeholder="Forma de pago" style="width:130px;padding:3px 6px"> <button class="mini" type="submit">Marcar pagado</button></form>')
            monto_ed = (f'<details><summary style="cursor:pointer">{dinero(b["monto"], b["moneda"])}</summary><form class="inline" method="post" action="/cobros/{b["id"]}/monto">'
                        f'<input name="monto" type="number" step="0.01" min="0" value="{e(b["monto"])}" style="width:110px;padding:3px 6px"> '
                        f'<select name="moneda" style="padding:3px 6px">{opciones(MONEDAS, b["moneda"])}</select> <button class="mini" type="submit">Guardar</button></form></details>')
            f_cob += (f'<tr><td>{e(b["fecha"])}</td><td>{e(b["concepto"])}{"<br><span class=muted>" + e(b["notas"]) + "</span>" if b["notas"] else ""}</td><td>{monto_ed}</td><td>{estado} {e(b["forma"])}</td>'
                      f'<td><form class="inline" method="post" action="/cobros/{b["id"]}/borrar"><button class="del" type="submit" onclick="return confirm(\'¿Borrar este cobro?\')">×</button></form></td></tr>')
        debe = sumas([b for b in cob if not b["pagado_el"]])
        alta_cob = f"""<form class="f card" method="post" action="/clientes/{S}/cobros">
<label>Fecha<input name="fecha" type="date" value="{hoy()}" required></label>
<label class="full">Concepto<input name="concepto" required placeholder="Ej. Página web, anticipo 50 %"></label>
<label>Monto<input name="monto" type="number" step="0.01" min="0" required></label>
<label>Moneda<select name="moneda">{opciones(MONEDAS, 'MXN')}</select></label>
<label>¿Ya pagó?<select name="pagado"><option value="">No</option><option value="1">Sí, hoy</option></select></label>
<label>Forma de pago<input name="forma" placeholder="Transferencia, efectivo…"></label>
<div class="full"><button type="submit">Agregar cobro</button></div></form>"""

        # Accesos
        def liga(u):
            return f'<a href="{e(u)}" target="_blank" rel="noopener">{e(u)}</a>' if u.startswith(("http://", "https://")) else e(u)
        f_acc = "".join(f'<tr><td>{e(a["nombre"])}</td><td>{liga(a["url"])}</td><td>{e(a["usuario"])}</td><td>{e(a["donde"])}</td><td>{e(a["dueno"])}</td>'
                        f'<td><form class="inline" method="post" action="/accesos/{a["id"]}/borrar"><button class="del" type="submit">×</button></form></td></tr>' for a in acc)
        alta_acc = f"""<form class="f card" method="post" action="/clientes/{S}/accesos">
<label>Qué acceso<input name="nombre" required placeholder="Panel admin, GoDaddy, Meta…"></label>
<label>URL<input name="url" placeholder="https://…"></label>
<label>Usuario<input name="usuario" autocomplete="off"></label>
<label>Dónde está la contraseña<input name="donde" placeholder="Bitwarden → {S} → Panel" autocomplete="off"></label>
<label>¿De quién es la cuenta?<input name="dueno" placeholder="Del cliente / Nuestra"></label>
<div class="full"><button type="submit">Agregar acceso</button></div></form>"""

        cuerpo = f"""<div class="row" style="justify-content:space-between"><div><h1>{e(c['nombre'])}</h1><p class="sub">{pill_estado(c['estado'])} · <span class="muted">{S}</span> · Mensualidad: {sumas(mensual_activo('AND c.id=?', (cid,)), 'precio')} · Debe: {debe}</p></div>
<div class="row" style="margin-bottom:14px"><a class="btn sec" href="/clientes/{S}/editar">Editar datos</a><form class="inline" method="post" action="/clientes/{S}/cobrar-mes"><button class="sec" type="submit" title="Crea un cobro por cada mensualidad activa de este mes">Generar cobro del mes</button></form></div></div>
<div class="tabla"><table>{datos or '<tr><td class="muted">Sin datos todavía. Usa “Editar datos”.</td></tr>'}</table></div>
<h2 id="valor">Cuánto debería pagar (según tus tarifas)</h2>{bloque_valor}
<h2 id="servicios">Servicios contratados</h2>{bloques or '<p class="muted">Sin servicios todavía.</p>'}
<details class="card"><summary>+ Agregar servicio</summary>{alta_srv}</details>
<h2 id="bitacora">Bitácora de trabajos</h2><p class="muted">Este mes: {mins // 60} h {mins % 60} min anotados.</p>
{'<div class="tabla"><table><tr><th>Fecha</th><th>Qué se hizo</th><th>Tipo</th><th>Min</th><th>Se cobra</th><th></th></tr>' + f_trab + '</table></div>' if trab else '<p class="muted">Nada anotado todavía.</p>'}
<details class="card" style="margin-top:10px"><summary>+ Anotar trabajo</summary>{alta_trab}</details>
<h2 id="cobros">Cobros</h2><p class="muted">Debe hoy: <b>{debe}</b></p>
{'<div class="tabla"><table><tr><th>Fecha</th><th>Concepto</th><th>Monto</th><th>Estado</th><th></th></tr>' + f_cob + '</table></div>' if cob else '<p class="muted">Sin cobros todavía.</p>'}
<details class="card" style="margin-top:10px"><summary>+ Agregar cobro</summary>{alta_cob}</details>
<h2 id="accesos">Accesos</h2><div class="aviso">Aquí NO se guardan contraseñas: solo dónde están (Bitwarden). Si alguien entra a este panel, no se lleva tus claves.</div>
{'<div class="tabla"><table><tr><th>Acceso</th><th>URL</th><th>Usuario</th><th>Contraseña en</th><th>Cuenta de</th><th></th></tr>' + f_acc + '</table></div>' if acc else ''}
<details class="card" style="margin-top:10px"><summary>+ Agregar acceso</summary>{alta_acc}</details>"""
        return pagina(c["nombre"], cuerpo, "/clientes")

    # ------------------------------------------------------------------ servicios y checklist
    def leer_guia(nombre):
        f = GUIAS / "servicios" / f"{nombre}.md"
        return f.read_text(encoding="utf-8") if nombre and f.is_file() else ""

    @app.post("/clientes/{slug}/servicios")
    def servicio_alta(request: Request, slug: str, servicio: str = Form(...), tipo: str = Form(""), precio: float = Form(0),
                      moneda: str = Form("MXN"), estado: str = Form("en construcción"), desde: str = Form(""), notas: str = Form(""),
                      checklist: str = Form("")):
        c = cliente(slug)
        if servicio not in SERVICIOS:
            raise HTTPException(400, "Servicio desconocido")
        sid = db.insert("servicios", {"servicio": servicio, "tipo": tipo or SERVICIOS[servicio][2], "precio": max(precio, 0),
                                      "moneda": moneda if moneda in MONEDAS else "MXN", "estado": estado, "desde": desde, "notas": notas.strip()},
                        cliente_id=c["id"])
        if checklist:
            for i, t in enumerate(md.pasos(leer_guia(SERVICIOS[servicio][1]))):
                db.insert("tareas", {"texto": t, "orden": i}, cliente_id=c["id"], servicio_id=sid)
        return RedirectResponse(f"/clientes/{slug}#servicios", status_code=303)

    def servicio(sid):
        s = db.one("SELECT s.*, c.slug FROM servicios s JOIN clientes c ON c.id=s.cliente_id WHERE s.id=?", (sid,))
        if not s:
            raise HTTPException(404, "No existe")
        return s

    @app.post("/servicios/{sid}/editar")
    def servicio_editar(sid: int, estado: str = Form(...), precio: float = Form(0), moneda: str = Form("MXN"), tipo: str = Form("mensual"), notas: str = Form(""),
                        tarifa: str = Form(""), desde: str = Form("")):
        s = servicio(sid)
        tarifa = tarifa if tarifa in tarifas_por_concepto() else ""
        datos = {"estado": estado, "precio": max(precio, 0), "moneda": moneda, "tipo": tipo, "notas": notas.strip(), "tarifa": tarifa}
        if desde:
            datos["desde"] = desde
        db.update("servicios", sid, datos)
        return RedirectResponse(f"/clientes/{s['slug']}#servicios", status_code=303)

    @app.post("/servicios/{sid}/borrar")
    def servicio_borrar(sid: int):
        s = servicio(sid)
        db.delete("servicios", sid)
        return RedirectResponse(f"/clientes/{s['slug']}#servicios", status_code=303)

    @app.post("/servicios/{sid}/tarea")
    def tarea_alta(sid: int, texto: str = Form(...)):
        s = servicio(sid)
        db.insert("tareas", {"texto": texto.strip()[:300], "orden": 999}, cliente_id=s["cliente_id"], servicio_id=sid)
        return RedirectResponse(f"/clientes/{s['slug']}#servicios", status_code=303)

    @app.post("/tareas/{tid}/marcar")
    def tarea_marcar(tid: int):
        t = db.one("SELECT t.*, c.slug FROM tareas t JOIN clientes c ON c.id=t.cliente_id WHERE t.id=?", (tid,))
        if not t:
            raise HTTPException(404, "No existe")
        db.update("tareas", tid, {"hecho": 0 if t["hecho"] else 1})
        return RedirectResponse(f"/clientes/{t['slug']}#servicios", status_code=303)

    # ------------------------------------------------------------------ bitácora, cobros, accesos
    @app.post("/clientes/{slug}/trabajos")
    def trabajo_alta(slug: str, fecha: str = Form(...), descripcion: str = Form(...), tipo: str = Form(""), minutos: int = Form(0), cobrable: int = Form(0)):
        c = cliente(slug)
        db.insert("trabajos", {"fecha": fecha, "descripcion": descripcion.strip(), "tipo": tipo, "minutos": max(minutos, 0), "cobrable": 1 if cobrable else 0}, cliente_id=c["id"])
        return RedirectResponse(f"/clientes/{slug}#bitacora", status_code=303)

    @app.post("/trabajos/{rid}/borrar")
    def trabajo_borrar(rid: int, request: Request):
        db.delete("trabajos", rid)
        return volver(request, "bitacora")

    @app.post("/clientes/{slug}/cobros")
    def cobro_alta(slug: str, fecha: str = Form(...), concepto: str = Form(...), monto: float = Form(0), moneda: str = Form("MXN"),
                   pagado: str = Form(""), forma: str = Form("")):
        c = cliente(slug)
        db.insert("cobros", {"fecha": fecha, "concepto": concepto.strip(), "monto": max(monto, 0), "moneda": moneda if moneda in MONEDAS else "MXN",
                             "pagado_el": hoy() if pagado else "", "forma": forma.strip()}, cliente_id=c["id"])
        return RedirectResponse(f"/clientes/{slug}#cobros", status_code=303)

    @app.post("/clientes/{slug}/cobrar-mes")
    def cobrar_mes(slug: str):
        c = cliente(slug)
        mes = hoy()[:7]
        for s in mensual_activo("AND c.id=?", (c["id"],)):
            concepto = f"Mensualidad {mes} · {nombre_servicio(s['servicio'])}"
            if not db.one("SELECT id FROM cobros WHERE cliente_id=? AND concepto=?", (c["id"], concepto)):
                db.insert("cobros", {"fecha": hoy(), "concepto": concepto, "monto": s["precio"], "moneda": s["moneda"]}, cliente_id=c["id"])
        return RedirectResponse(f"/clientes/{slug}#cobros", status_code=303)

    @app.post("/clientes/{slug}/cobros-tarifa")
    def cobros_segun_tarifa(slug: str):
        c = cliente(slug)
        tfs = tarifas_por_concepto()
        ya = {b["concepto"] for b in db.all("SELECT concepto FROM cobros WHERE cliente_id=?", (c["id"],))}
        for s in db.all("SELECT * FROM servicios WHERE cliente_id=?", (c["id"],)):
            for f in desglose(s, tfs):
                if f["concepto"] in ya:
                    continue
                monto = f["acordado"] or f["min"]
                nota = "Precio acordado" if f["acordado"] else ("Mínimo de la tarifa: ajústalo si acordaste otro" if f["tarifa"] else "Sin precio: pon el monto")
                fecha = f["cuando"] if f["cuando"][:2] == "20" else hoy()
                db.insert("cobros", {"fecha": fecha, "concepto": f["concepto"], "monto": monto, "moneda": f["moneda"], "notas": nota}, cliente_id=c["id"])
                ya.add(f["concepto"])
        return RedirectResponse(f"/clientes/{slug}#cobros", status_code=303)

    @app.post("/cobros/{rid}/monto")
    def cobro_monto(rid: int, request: Request, monto: float = Form(...), moneda: str = Form("MXN")):
        if not db.one("SELECT id FROM cobros WHERE id=?", (rid,)):
            raise HTTPException(404, "No existe")
        db.update("cobros", rid, {"monto": max(monto, 0), "moneda": moneda if moneda in MONEDAS else "MXN"})
        return volver(request, "cobros")

    @app.post("/cobros/{rid}/pagado")
    def cobro_pagado(rid: int, request: Request, forma: str = Form("")):
        b = db.one("SELECT * FROM cobros WHERE id=?", (rid,))
        if not b:
            raise HTTPException(404, "No existe")
        db.update("cobros", rid, {"pagado_el": hoy(), "forma": forma.strip() or b["forma"]})
        return volver(request, "cobros")

    @app.post("/cobros/{rid}/borrar")
    def cobro_borrar(rid: int, request: Request):
        db.delete("cobros", rid)
        return volver(request, "cobros")

    @app.post("/clientes/{slug}/accesos")
    def acceso_alta(slug: str, nombre: str = Form(...), url: str = Form(""), usuario_a: str = Form("", alias="usuario"), donde: str = Form(""), dueno: str = Form("")):
        c = cliente(slug)
        db.insert("accesos", {"nombre": nombre.strip(), "url": url.strip(), "usuario": usuario_a.strip(), "donde": donde.strip(), "dueno": dueno.strip()}, cliente_id=c["id"])
        return RedirectResponse(f"/clientes/{slug}#accesos", status_code=303)

    @app.post("/accesos/{rid}/borrar")
    def acceso_borrar(rid: int, request: Request):
        db.delete("accesos", rid)
        return volver(request, "accesos")

    # ------------------------------------------------------------------ cobros (todos)
    @app.get("/cobros", response_class=HTMLResponse)
    def cobros_todos():
        pend = db.all("SELECT b.*, c.nombre AS cliente, c.slug FROM cobros b JOIN clientes c ON c.id=b.cliente_id WHERE b.pagado_el='' ORDER BY b.fecha")
        pag = db.all("SELECT b.*, c.nombre AS cliente, c.slug FROM cobros b JOIN clientes c ON c.id=b.cliente_id WHERE b.pagado_el!='' ORDER BY b.pagado_el DESC LIMIT 60")
        fila = lambda b, extra: f'<tr><td>{e(b["fecha"])}</td><td><a href="/clientes/{e(b["slug"])}#cobros">{e(b["cliente"])}</a></td><td>{e(b["concepto"])}</td><td>{dinero(b["monto"], b["moneda"])}</td><td>{extra}</td></tr>'
        fp = "".join(fila(b, f'<form class="inline" method="post" action="/cobros/{b["id"]}/pagado"><button class="mini" type="submit">Marcar pagado</button></form>') for b in pend)
        fg = "".join(fila(b, f'{e(b["pagado_el"])} {e(b["forma"])}') for b in pag)
        por_mes = defaultdict(list)
        for b in db.all("SELECT * FROM cobros WHERE pagado_el!=''"):
            por_mes[b["pagado_el"][:7]].append(b)
        meses = "".join(f"<tr><td>{m}</td><td>{sumas(v)}</td></tr>" for m, v in sorted(por_mes.items(), reverse=True)[:12])
        tfs = tarifas_por_concepto()
        CUBIERTO = '<span class="pill ok">cubierto</span>'
        f_val = ""
        for c in db.all("SELECT * FROM clientes WHERE estado!='se fue' ORDER BY nombre"):
            srv_c = db.all("SELECT * FROM servicios WHERE cliente_id=?", (c["id"],))
            if not srv_c:
                continue
            rv = resumen_valor(srv_c, db.all("SELECT * FROM cobros WHERE cliente_id=?", (c["id"],)), tfs)
            cob_c = db.all("SELECT * FROM cobros WHERE cliente_id=?", (c["id"],))
            tot = " · ".join(f'{texto_rango_total(rv, m)} · pagado {dinero(rv["pagado"][m], m)} · '
                             + (f'falta al menos <b>{dinero(rv["min"][m] - rv["pagado"][m], m)}</b>' if rv["min"][m] > rv["pagado"][m] else CUBIERTO)
                             for m in rv["monedas"])
            f_val += (f'<div class="card" style="margin-bottom:12px"><h3 style="margin:0 0 4px"><a href="/clientes/{e(c["slug"])}#valor">{e(c["nombre"])}</a></h3>'
                      f'<p class="muted" style="margin-bottom:10px">Debería pagar {tot}</p>{tabla_desglose(c, srv_c, cob_c, tfs)}</div>')
        mensual = mensual_activo("ORDER BY c.nombre")
        fm = "".join(f'<tr><td><a href="/clientes/{e(s["slug"])}">{e(s["cliente"])}</a></td><td>{e(nombre_servicio(s["servicio"]))}</td><td>{dinero(s["precio"], s["moneda"])}</td></tr>' for s in mensual)
        cuerpo = f"""<h1>Cobros</h1><p class="sub">Por cobrar: <b>{sumas(pend)}</b> · Ingreso mensual fijo: <b>{sumas(mensual, 'precio')}</b></p>
<h2>Por cobrar</h2>{'<div class="tabla"><table><tr><th>Fecha</th><th>Cliente</th><th>Concepto</th><th>Monto</th><th></th></tr>' + fp + '</table></div>' if pend else '<p class="muted">Nada pendiente.</p>'}
<h2>Desglose por cliente</h2><p class="muted">Cada pago que ya debió hacer cada cliente según tu lista de tarifas: qué es, cuándo, cuánto y si ya está pagado.
Proyectos: 50 % al empezar y 50 % al entregar. Mensualidades: una por mes desde que empezó el servicio.</p>
{f_val if f_val else '<p class="muted">Liga una tarifa a los servicios de tus clientes para verlo aquí.</p>'}
<h2>Mensualidades activas</h2><p class="muted">Cada mes, en la ficha de cada cliente, usa “Generar cobro del mes”.</p>{'<div class="tabla"><table><tr><th>Cliente</th><th>Servicio</th><th>Precio</th></tr>' + fm + '</table></div>' if mensual else '<p class="muted">Ninguna todavía.</p>'}
<h2>Cobrado por mes</h2>{'<div class="tabla"><table><tr><th>Mes</th><th>Cobrado</th></tr>' + meses + '</table></div>' if meses else '<p class="muted">Sin pagos registrados.</p>'}
<h2>Últimos pagos</h2>{'<div class="tabla"><table><tr><th>Fecha</th><th>Cliente</th><th>Concepto</th><th>Monto</th><th>Pagado</th></tr>' + fg + '</table></div>' if pag else ''}"""
        return pagina("Cobros", cuerpo, "/cobros")

    # ------------------------------------------------------------------ tarifas
    @app.get("/tarifas", response_class=HTMLResponse)
    def tarifas():
        ts = db.all("SELECT * FROM tarifas ORDER BY tipo DESC, orden, id")
        filas = ""
        for t in ts:
            rango = dinero(t["desde"], t["moneda"]) + (f" – {dinero(t['hasta'], t['moneda'])}" if t["hasta"] and t["hasta"] != t["desde"] else "")
            filas += f"""<tr><td><b>{e(t['concepto'])}</b><br><span class="muted">{e(nombre_servicio(t['servicio'])) if t['servicio'] else ''}</span></td>
<td>{'Mensual' if t['tipo'] == 'mensual' else 'Proyecto'}</td><td>{rango}{'/mes' if t['tipo'] == 'mensual' else ''}</td><td>{e(t['notas'])}</td>
<td><details><summary class="muted" style="cursor:pointer">Editar</summary><form class="f" method="post" action="/tarifas/{t['id']}" style="margin-top:8px;min-width:260px">
<label class="full">Concepto<input name="concepto" value="{e(t['concepto'])}" required></label>
<label>Desde<input name="desde" type="number" step="0.01" value="{e(t['desde'])}"></label><label>Hasta<input name="hasta" type="number" step="0.01" value="{e(t['hasta'])}"></label>
<label>Moneda<select name="moneda">{opciones(MONEDAS, t['moneda'])}</select></label><label>Cobro<select name="tipo">{opciones(['proyecto', 'mensual'], t['tipo'])}</select></label>
<label class="full">Notas<input name="notas" value="{e(t['notas'])}"></label><input type="hidden" name="servicio" value="{e(t['servicio'])}"><input type="hidden" name="orden" value="{e(t['orden'])}">
<div class="row"><button class="mini" type="submit">Guardar</button></div></form>
<form method="post" action="/tarifas/{t['id']}/borrar" style="margin-top:6px"><button class="del" type="submit">Borrar</button></form></details></td></tr>"""
        cuerpo = f"""<h1>Tarifas</h1><p class="sub">Tu lista de precios privada (no sale en la página). Úsala para cotizar; el precio final de cada cliente se guarda en su ficha.</p>
{'<div class="tabla"><table><tr><th>Concepto</th><th>Cobro</th><th>Precio</th><th>Notas</th><th></th></tr>' + filas + '</table></div>' if ts else '<p class="muted">Sin tarifas todavía. Agrégalas abajo o cárgalas desde <a href="/respaldo">Respaldo → Importar</a>.</p>'}
<details class="card" style="margin-top:14px"><summary>+ Agregar tarifa</summary><form class="f" method="post" action="/tarifas">
<label class="full">Concepto<input name="concepto" required placeholder="Ej. Sitio de 4 a 6 secciones"></label>
<label>Servicio<select name="servicio">{opciones([''] + list(SERVICIOS), '', {'': '—', **{k: v[0] for k, v in SERVICIOS.items()}})}</select></label>
<label>Cobro<select name="tipo"><option value="proyecto">Proyecto</option><option value="mensual">Mensual</option></select></label>
<label>Desde<input name="desde" type="number" step="0.01" min="0" required></label><label>Hasta<input name="hasta" type="number" step="0.01" min="0"></label>
<label>Moneda<select name="moneda">{opciones(MONEDAS, 'MXN')}</select></label><label class="full">Notas<input name="notas"></label>
<div class="full"><button type="submit">Agregar</button></div></form></details>"""
        return pagina("Tarifas", cuerpo, "/tarifas")

    def leer_tarifa(form):
        d = {k: (form.get(k) or "").strip() for k in COLUMNAS["tarifas"]}
        for k in ("desde", "hasta"):
            try:
                d[k] = max(float(d[k] or 0), 0)
            except ValueError:
                d[k] = 0
        d["orden"] = int(d["orden"]) if str(d["orden"]).isdigit() else 0
        if not d["concepto"]:
            raise HTTPException(400, "Falta el concepto")
        return d

    @app.post("/tarifas")
    async def tarifa_alta(request: Request):
        db.insert("tarifas", leer_tarifa(await request.form()))
        return RedirectResponse("/tarifas", status_code=303)

    @app.post("/tarifas/{rid}")
    async def tarifa_editar(rid: int, request: Request):
        db.update("tarifas", rid, leer_tarifa(await request.form()))
        return RedirectResponse("/tarifas", status_code=303)

    @app.post("/tarifas/{rid}/borrar")
    def tarifa_borrar(rid: int):
        db.delete("tarifas", rid)
        return RedirectResponse("/tarifas", status_code=303)

    # ------------------------------------------------------------------ costos (lo que le cuesta al estudio dar cada servicio)
    CATEGORIAS_COSTO = [
        ("fijo", "Fijos del estudio", "Los pagas aunque no tengas clientes."),
        ("cliente", "Por cada cliente", "Se suman con cada página o agente nuevo (estimados por cliente)."),
        ("uso", "Por uso", "Suben con las conversaciones de los agentes y los mensajes de WhatsApp. Usa la calculadora de abajo."),
        ("tiempo", "Tu tiempo", "Horas que te lleva cada servicio, al valor de tu hora. Es el costo más grande: no lo regales."),
        ("crecer", "Para crecer u opcional", "Lo que contratarías si llega un proyecto más grande. No entra en los totales."),
    ]
    FRECUENCIAS = ["mensual", "anual", "único", "por uso", "horas al mes", "horas (único)"]
    AJUSTES = {"tipo_cambio": ("Tipo de cambio (MXN por 1 USD)", 18.0), "valor_hora": ("Valor de tu hora (MXN)", 250.0)}

    def ajuste(clave):
        r = db.one("SELECT valor FROM ajustes WHERE clave=?", (clave,))
        try:
            return float(r["valor"]) if r and r["valor"] not in ("", None) else AJUSTES[clave][1]
        except ValueError:
            return AJUSTES[clave][1]

    def a_mxn(monto, moneda, tc):
        return float(monto or 0) * (tc if moneda == "USD" else 1)

    def costo_mxn(c, tc, hora):
        """(al mes, una vez) en MXN de un renglón de costos."""
        f, m = c["frecuencia"], float(c["monto"] or 0)
        if f == "mensual":
            return a_mxn(m, c["moneda"], tc), 0
        if f == "anual":
            return a_mxn(m, c["moneda"], tc) / 12, 0
        if f == "horas al mes":
            return m * hora, 0
        if f in ("único", "horas (único)"):
            return 0, (m * hora if f == "horas (único)" else a_mxn(m, c["moneda"], tc))
        return 0, 0   # por uso: depende de cuánto se use (calculadora)

    def pesos(v):
        return dinero(round(v), "MXN")

    def texto_costo(c):
        f = c["frecuencia"]
        if f.startswith("horas"):
            return f'{float(c["monto"] or 0):g} h{"/mes" if f == "horas al mes" else ""}'
        if not float(c["monto"] or 0):
            return '<span class="pill ok">gratis</span>'
        suf = {"mensual": "/mes", "anual": "/año", "único": " una vez", "por uso": f' por {e(c["unidad"] or "uso")}'}.get(f, "")
        return dinero(c["monto"], c["moneda"]) + suf

    @app.get("/costos", response_class=HTMLResponse)
    def costos(request: Request):
        tc, hora = ajuste("tipo_cambio"), ajuste("valor_hora")
        cs = db.all("SELECT * FROM costos ORDER BY orden, id")
        q = request.query_params
        secciones, fijo_mes = "", 0
        for cat, titulo, ayuda in CATEGORIAS_COSTO:
            filas = ""
            for c in [c for c in cs if c["categoria"] == cat]:
                mes, una = costo_mxn(c, tc, hora)
                if cat == "fijo":
                    fijo_mes += mes
                equiv = pesos(mes) + "/mes" if mes else (pesos(una) + " una vez" if una else "—")
                filas += f"""<tr><td><b>{e(c['concepto'])}</b><br><span class="muted">{e(c['proveedor'])}</span></td><td>{texto_costo(c)}</td>
<td>{equiv if c['frecuencia'] != 'por uso' else '<span class="muted">calculadora</span>'}</td><td class="muted">{e(c['notas'])}{('<br>Va en: ' + e(c['tarifas'].replace(';', ' · '))) if c['tarifas'] else ''}</td>
<td><details><summary class="muted" style="cursor:pointer">Editar</summary>{form_costo(c, f"/costos/{c['id']}", "Guardar")}
<form method="post" action="/costos/{c['id']}/borrar" style="margin-top:6px"><button class="del" type="submit">Borrar</button></form></details></td></tr>"""
            if filas:
                secciones += (f'<h2>{titulo}</h2><p class="muted">{ayuda}</p><div class="tabla"><table><tr><th>Qué</th><th>Cuesta</th>'
                              f'<th>En pesos</th><th>Notas</th><th></th></tr>{filas}</table></div>')
        # Calculadora de uso
        uso, total_uso, filas_u = [c for c in cs if c["frecuencia"] == "por uso"], 0, ""
        for c in uso:
            try:
                n = max(float(q.get(f"u{c['id']}") or 0), 0)
            except ValueError:
                n = 0
            sub = a_mxn(c["monto"], c["moneda"], tc) * n
            total_uso += sub
            filas_u += (f'<tr><td>{e(c["concepto"])}<br><span class="muted">{texto_costo(c)}</span></td>'
                        f'<td><input name="u{c["id"]}" type="number" min="0" step="1" value="{n:g}" style="max-width:110px"> {e(c["unidad"])}s</td><td>{pesos(sub)}</td></tr>')
        calc = (f"""<h2>Calculadora: ¿cuánto me va a costar este agente?</h2><p class="muted">Escribe cuántas conversaciones o mensajes al mes esperas.
Una conversación ≈ 6 mensajes del cliente con sus respuestas.</p><form method="get" action="/costos#calc" id="calc"><div class="tabla"><table>
<tr><th>Qué</th><th>Cuántos al mes</th><th>Cuesta</th></tr>{filas_u}<tr><td><b>Total al mes</b></td><td><button class="mini" type="submit">Calcular</button></td><td><b>{pesos(total_uso)}</b></td></tr></table></div></form>""" if uso else "")
        # Márgenes por tarifa
        filas_m = ""
        for t in db.all("SELECT * FROM tarifas ORDER BY tipo DESC, orden, id"):
            ligados = [c for c in cs if t["concepto"] in [x.strip() for x in (c["tarifas"] or "").split(";")]]
            if not ligados:
                continue
            precio = a_mxn(t["desde"], t["moneda"], tc)
            mensual = t["tipo"] == "mensual"
            costo = sum(costo_mxn(c, tc, hora)[0 if mensual else 1] for c in ligados)
            gan = precio - costo
            pct = (gan / precio * 100) if precio else 0
            cls = "ok" if pct >= 50 else "warn" if pct >= 25 else "bad"
            detalle = " · ".join(e(c["concepto"]) for c in ligados)
            filas_m += (f'<tr><td><b>{e(t["concepto"])}</b><br><span class="muted">{detalle}</span></td><td>{dinero(t["desde"], t["moneda"])}{"/mes" if mensual else ""}</td>'
                        f'<td>{pesos(costo)}{"/mes" if mensual else ""}</td><td>{pesos(gan)}</td><td><span class="pill {cls}">{pct:.0f} %</span></td></tr>')
        margen = (f"""<h2>Lo que te queda de cada servicio</h2><p class="muted">Precio de lista menos lo que te cuesta darlo (tu tiempo incluido). Verde: 50 % o más · amarillo: 25–50 % · rojo: menos de 25 %.
Los planes mensuales cuentan lo de cada mes; los proyectos, lo de una vez.</p><div class="tabla"><table><tr><th>Servicio</th><th>Precio</th><th>Te cuesta</th><th>Te queda</th><th>Margen</th></tr>{filas_m}</table></div>""" if filas_m else "")
        aj = "".join(f'<label>{lbl}<input name="{k}" type="number" step="0.01" min="0" value="{ajuste(k):g}"></label>' for k, (lbl, _) in AJUSTES.items())
        cuerpo = f"""<h1>Costos</h1><p class="sub">Lo que te cuesta a ti dar cada servicio: servidor, dominios, IA, WhatsApp y tu tiempo. Privado (no sale en la página).
Cómo se consigue cada cosa: <a href="/guias/costos">guía de costos</a>.</p>
<div class="grid"><div class="card kpi"><span>Fijos del estudio al mes</span><b>{pesos(fijo_mes)}</b></div>
<div class="card kpi"><span>Ingreso mensual fijo (mensualidades activas)</span><b>{sumas(mensual_activo(), "precio")}</b></div>
<div class="card kpi"><span>Tipo de cambio · tu hora</span><b>${tc:g} · ${hora:g}</b></div></div>
<form class="f card" method="post" action="/costos/ajustes" style="margin-top:12px">{aj}<div><button class="mini" type="submit">Guardar</button></div></form>
{margen}{secciones or '<p class="muted">Sin costos todavía. Agrégalos abajo o cárgalos desde <a href="/respaldo">Respaldo → Importar</a>.</p>'}{calc}
<details class="card" style="margin-top:14px"><summary>+ Agregar costo</summary>{form_costo({}, "/costos", "Agregar")}</details>"""
        return pagina("Costos", cuerpo, "/costos")

    def form_costo(c, accion, boton):
        return f"""<form class="f" method="post" action="{accion}" style="margin-top:8px;min-width:260px">
<label class="full">Qué<input name="concepto" value="{e(c.get('concepto', ''))}" required placeholder="Ej. Servidor de 4 GB"></label>
<label>Proveedor<input name="proveedor" value="{e(c.get('proveedor', ''))}"></label>
<label>Tipo<select name="categoria">{opciones([k for k, *_ in CATEGORIAS_COSTO], c.get('categoria', 'fijo'), {k: t for k, t, _ in CATEGORIAS_COSTO})}</select></label>
<label>Monto<input name="monto" type="number" step="0.0001" min="0" value="{e(c.get('monto', ''))}"></label>
<label>Moneda<select name="moneda">{opciones(MONEDAS, c.get('moneda', 'USD'))}</select></label>
<label>Cada cuándo<select name="frecuencia">{opciones(FRECUENCIAS, c.get('frecuencia', 'mensual'))}</select></label>
<label>Unidad (si es por uso)<input name="unidad" value="{e(c.get('unidad', ''))}" placeholder="conversación, mensaje…"></label>
<label class="full">Va en las tarifas (separadas por ;)<input name="tarifas" value="{e(c.get('tarifas', ''))}"></label>
<label class="full">Notas<input name="notas" value="{e(c.get('notas', ''))}"></label><input type="hidden" name="orden" value="{e(c.get('orden', 0))}">
<div class="full"><button class="mini" type="submit">{boton}</button></div></form>"""

    def leer_costo(form):
        d = {k: (form.get(k) or "").strip() for k in COLUMNAS["costos"]}
        try:
            d["monto"] = max(float(d["monto"] or 0), 0)
        except ValueError:
            d["monto"] = 0
        d["orden"] = int(d["orden"]) if str(d["orden"]).isdigit() else 0
        if d["categoria"] not in [k for k, *_ in CATEGORIAS_COSTO]:
            d["categoria"] = "fijo"
        if d["frecuencia"] not in FRECUENCIAS:
            d["frecuencia"] = "mensual"
        if d["moneda"] not in MONEDAS:
            d["moneda"] = "USD"
        if not d["concepto"]:
            raise HTTPException(400, "Falta qué es")
        return d

    @app.post("/costos")
    async def costo_alta(request: Request):
        db.insert("costos", leer_costo(await request.form()))
        return RedirectResponse("/costos", status_code=303)

    @app.post("/costos/ajustes")
    async def costos_ajustes(request: Request):
        form = await request.form()
        for k in AJUSTES:
            try:
                v = max(float(form.get(k) or 0), 0)
            except ValueError:
                continue
            if v:
                db.run("INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)", (k, str(v)))
        return RedirectResponse("/costos", status_code=303)

    @app.post("/costos/{rid}")
    async def costo_editar(rid: int, request: Request):
        db.update("costos", rid, leer_costo(await request.form()))
        return RedirectResponse("/costos", status_code=303)

    @app.post("/costos/{rid}/borrar")
    def costo_borrar(rid: int):
        db.delete("costos", rid)
        return RedirectResponse("/costos", status_code=303)

    # ------------------------------------------------------------------ pagos (lo que paga el estudio y cuándo vence)
    FREC_PAGO = {"mensual": 1, "cada 3 meses": 3, "cada 6 meses": 6, "anual": 12, "cada 2 años": 24, "único": 0}
    ESTADOS_PAGO = ["activo", "cancelado"]
    PROVEEDORES = ["DigitalOcean", "GoDaddy", "Cloudflare", "Anthropic (Claude API)", "Claude (plan)", "Meta / WhatsApp",
                   "360dialog", "Google", "GitHub", "Otro"]

    def pago_al_mes_mxn(pg, tc):
        meses = FREC_PAGO.get(pg["frecuencia"], 0)
        return a_mxn(pg["monto"], pg["moneda"], tc) / meses if meses else 0

    def pill_vence(fecha, automatico=0):
        d = dias_para(fecha)
        if d is None:
            return '<span class="pill">sin fecha</span>'
        auto = " · se cobra solo" if automatico else ""
        if d < 0:
            return f'<span class="pill bad">vencido hace {-d} d{auto}</span>'
        if d == 0:
            return f'<span class="pill bad">vence HOY{auto}</span>'
        cls = "warn" if d <= 7 else "ok" if d > 30 else ""
        return f'<span class="pill {cls}">en {d} días{auto}</span>'

    def link_cuenta(v):
        v = v or ""
        if v.startswith(("https://", "http://")):
            return f'<a href="{e(v)}" target="_blank" rel="noopener">Pagar aquí ↗</a>'
        return e(v)

    def form_pago(pg, accion, boton, clientes):
        slugs = [""] + [c["slug"] for c in clientes]
        nombres = {"": "— del estudio —", **{c["slug"]: c["nombre"] for c in clientes}}
        prov = pg.get("proveedor", "")
        return f"""<form class="f" method="post" action="{accion}" style="margin-top:8px;min-width:260px">
<label class="full">Qué pagas<input name="concepto" value="{e(pg.get('concepto', ''))}" required placeholder="Ej. Servidor sitios-sfo, dominio tetldigital.com"></label>
<label>Proveedor<input name="proveedor" list="provs" value="{e(prov)}" placeholder="GoDaddy, DigitalOcean…"></label>
<label>Es por el cliente<select name="cliente">{opciones(slugs, pg.get('cliente', ''), nombres)}</select></label>
<label>Monto<input name="monto" type="number" step="0.01" min="0" value="{e(pg.get('monto', ''))}"></label>
<label>Moneda<select name="moneda">{opciones(MONEDAS, pg.get('moneda', 'USD'))}</select></label>
<label>Cada cuándo<select name="frecuencia">{opciones(list(FREC_PAGO), pg.get('frecuencia', 'mensual'))}</select></label>
<label>Próximo pago<input name="proximo" type="date" value="{e(pg.get('proximo', ''))}"></label>
<label>Con qué se paga<input name="forma" value="{e(pg.get('forma', ''))}" placeholder="Tarjeta terminación 1234"></label>
<label>¿Se cobra solo?<select name="automatico">{opciones(["0", "1"], str(pg.get('automatico', 0) or 0), {"0": "No, lo pago yo", "1": "Sí, cargo automático"})}</select></label>
<label>Estado<select name="estado">{opciones(ESTADOS_PAGO, pg.get('estado', 'activo'))}</select></label>
<label class="full">Dónde se paga (enlace o cuenta)<input name="cuenta" value="{e(pg.get('cuenta', ''))}" placeholder="https://cloud.digitalocean.com/account/billing"></label>
<label class="full">Notas<input name="notas" value="{e(pg.get('notas', ''))}"></label>
<div class="full"><button class="mini" type="submit">{boton}</button></div></form>"""

    def leer_pago(form):
        d = {k: (form.get(k) or "").strip() for k in COLUMNAS["pagos"]}
        try:
            d["monto"] = max(float(d["monto"] or 0), 0)
        except ValueError:
            d["monto"] = 0
        d["automatico"] = 1 if d["automatico"] == "1" else 0
        if d["frecuencia"] not in FREC_PAGO:
            d["frecuencia"] = "mensual"
        if d["moneda"] not in MONEDAS:
            d["moneda"] = "USD"
        if d["estado"] not in ESTADOS_PAGO:
            d["estado"] = "activo"
        if d["proximo"]:
            try:
                date.fromisoformat(d["proximo"])
            except ValueError:
                d["proximo"] = ""
        if not d["concepto"]:
            raise HTTPException(400, "Falta qué pagas")
        return d

    GRUPOS_PAGO = [
        ("servidor", "Servidores y dominios", "Lo que mantiene las páginas en línea."),
        ("ia", "Agentes de IA", "La IA de cada agente (Claude API, con saldo prepagado) y su WhatsApp (360dialog o Meta)."),
        ("otro", "Herramientas y otros", "Lo demás que usa el estudio."),
    ]

    def grupo_pago(pg):
        t = (pg["proveedor"] + " " + pg["concepto"]).lower()
        if any(k in t for k in ("anthropic", "claude api", "360dialog", "whatsapp", "meta", "agente", "openai")):
            return "ia"
        if any(k in t for k in ("digitalocean", "godaddy", "cloudflare", "dominio", "servidor", "hosting", "droplet", "namecheap", "respaldo")):
            return "servidor"
        return "otro"

    def pagos_por_vencer(dias):
        return [pg for pg in db.all("SELECT * FROM pagos WHERE estado='activo' AND proximo!='' ORDER BY proximo")
                if (dias_para(pg["proximo"]) if dias_para(pg["proximo"]) is not None else 999) <= dias]

    @app.get("/pagos", response_class=HTMLResponse)
    def pagos():
        tc = ajuste("tipo_cambio")
        clientes = db.all("SELECT slug, nombre, dominio, dominio_vence, registrador FROM clientes WHERE estado!='se fue' ORDER BY nombre")
        nom = {c["slug"]: c["nombre"] for c in clientes}
        act = db.all("SELECT * FROM pagos WHERE estado='activo' ORDER BY CASE WHEN proximo='' THEN 1 ELSE 0 END, proximo, id")
        canc = db.all("SELECT * FROM pagos WHERE estado!='activo' ORDER BY concepto")
        vencidos = [pg for pg in act if (dias_para(pg["proximo"]) if pg["proximo"] else 1) < 0]
        prox30 = [pg for pg in act if pg["proximo"] and 0 <= dias_para(pg["proximo"]) <= 30]
        al_mes = sum(pago_al_mes_mxn(pg, tc) for pg in act)
        mes = hoy()[:7]
        hechos_mes = db.all("SELECT * FROM pagos_hechos WHERE substr(fecha,1,7)=?", (mes,))

        def fila(pg):
            quien = (f'<br><span class="muted">por {e(nom.get(pg["cliente"], pg["cliente"]))}</span>' if pg["cliente"] else "")
            frec = pg["frecuencia"] + (f' · {e(pg["forma"])}' if pg["forma"] else "")
            boton = (f'<form class="inline" method="post" action="/pagos/{pg["id"]}/pagado"><button class="mini" type="submit" '
                     f'title="Lo anota en el historial con la fecha de hoy y mueve el próximo pago">Ya lo pagué</button></form>')
            return (f'<tr><td><b>{e(pg["concepto"])}</b><br><span class="muted">{e(pg["proveedor"])}</span>{quien}</td>'
                    f'<td>{dinero(pg["monto"], pg["moneda"])}<br><span class="muted">{frec}</span></td>'
                    f'<td>{e(pg["proximo"]) or "—"}<br>{pill_vence(pg["proximo"], pg["automatico"]) if pg["proximo"] else ""}</td>'
                    f'<td>{link_cuenta(pg["cuenta"])}</td><td>{boton}<details><summary class="muted" style="cursor:pointer">Editar</summary>'
                    f'{form_pago(pg, f"/pagos/{pg["id"]}", "Guardar", clientes)}<form method="post" action="/pagos/{pg["id"]}/borrar" style="margin-top:6px">'
                    f'<button class="del" type="submit">Borrar</button></form></details></td></tr>')
        cab = '<tr><th>Qué</th><th>Monto</th><th>Próximo pago</th><th>Dónde se paga</th><th></th></tr>'
        tabla = ""
        for grupo, titulo, ayuda in GRUPOS_PAGO:
            g = [pg for pg in act if grupo_pago(pg) == grupo]
            if g:
                tabla += (f'<h3>{titulo} <span class="muted" style="font-weight:400">· {sumas(g)}</span></h3><p class="muted">{ayuda}</p>'
                          f'<div class="tabla"><table>{cab}{"".join(fila(pg) for pg in g)}</table></div>')
        tabla = tabla or '<p class="muted">Todavía no anotas ningún pago. Agrega el servidor, tus dominios y la IA con el botón de abajo.</p>'
        # Agentes de IA de clientes sin su pago de IA o de WhatsApp anotado
        sug = ""
        for c in db.all("SELECT DISTINCT c.slug, c.nombre FROM servicios s JOIN clientes c ON c.id=s.cliente_id "
                        "WHERE s.servicio='agente' AND s.estado NOT IN ('cotizado','terminado') AND c.estado!='se fue' ORDER BY c.nombre"):
            suyos = [pg for pg in act + canc if pg["cliente"] == c["slug"]]
            for prov, concepto, cuenta in (("Anthropic (Claude API)", f"IA del agente de {c['nombre']}", "https://platform.claude.com/settings/billing"),
                                           ("360dialog", f"WhatsApp del agente de {c['nombre']}", "https://hub.360dialog.com")):
                if any(pg["proveedor"] == prov for pg in suyos):
                    continue
                sug += (f'<tr><td><b>{e(concepto)}</b><br><span class="muted">{e(prov)}</span></td><td><form class="inline" method="post" action="/pagos">'
                        f'<input type="hidden" name="concepto" value="{e(concepto)}"><input type="hidden" name="cliente" value="{e(c["slug"])}">'
                        f'<input type="hidden" name="proveedor" value="{e(prov)}"><input type="hidden" name="frecuencia" value="mensual">'
                        f'<input type="hidden" name="cuenta" value="{e(cuenta)}"><input type="hidden" name="moneda" value="USD">'
                        f'<button class="sec mini" type="submit">Agregar a mis pagos</button></form></td></tr>')
        sug = (f'<h2>Agentes de IA sin pago anotado</h2><p class="muted">Cada agente gasta en la IA (saldo en platform.claude.com, un espacio de trabajo por cliente) '
               f'y en WhatsApp (360dialog o Meta). Agrégalos y pon en “Editar” lo que gastas al mes y la fecha en que recargas o te cobran. '
               f'Si WhatsApp lo paga el cliente con su tarjeta, ignóralo.</p><div class="tabla"><table>{sug}</table></div>') if sug else ""
        # Dominios de clientes que no tienen un pago anotado
        faltan = ""
        for c in clientes:
            if not c["dominio"]:
                continue
            if any(pg["cliente"] == c["slug"] and c["dominio"].lower() in pg["concepto"].lower() for pg in act + canc):
                continue
            prov = next((pv for pv in PROVEEDORES if pv.split()[0].lower() in (c["registrador"] or "").lower()), "")
            faltan += (f'<tr><td><b>{e(c["dominio"])}</b><br><span class="muted">{e(c["nombre"])} · {e(c["registrador"]) or "registrador sin anotar"}</span></td>'
                       f'<td>{e(c["dominio_vence"]) or "—"}</td><td><form class="inline" method="post" action="/pagos">'
                       f'<input type="hidden" name="concepto" value="Dominio {e(c["dominio"])}"><input type="hidden" name="cliente" value="{e(c["slug"])}">'
                       f'<input type="hidden" name="proveedor" value="{e(prov)}"><input type="hidden" name="frecuencia" value="anual">'
                       f'<input type="hidden" name="proximo" value="{e(c["dominio_vence"])}"><input type="hidden" name="moneda" value="USD">'
                       f'<button class="sec mini" type="submit">Agregar a mis pagos</button></form></td></tr>')
        faltan = (f'<h2>Dominios de clientes sin anotar</h2><p class="muted">Salen de la ficha de cada cliente. Si tú los pagas, agrégalos para que te avise antes de que venzan '
                  f'(luego pon el monto en “Editar”). Si los paga el cliente, ignóralos.</p>'
                  f'<div class="tabla"><table><tr><th>Dominio</th><th>Vence</th><th></th></tr>{faltan}</table></div>') if faltan else ""
        hist = db.all("SELECT h.*, p.concepto, p.proveedor FROM pagos_hechos h JOIN pagos p ON p.id=h.pago_id ORDER BY h.fecha DESC, h.id DESC LIMIT 60")
        fh = "".join(f'<tr><td>{e(h["fecha"])}</td><td>{e(h["concepto"])}<br><span class="muted">{e(h["proveedor"])}</span></td>'
                     f'<td>{dinero(h["monto"], h["moneda"])}</td><td class="muted">{e(h["notas"])}</td>'
                     f'<td><form class="inline" method="post" action="/pagos/hecho/{h["id"]}/borrar"><button class="del" type="submit" title="Quita este registro del historial">Quitar</button></form></td></tr>' for h in hist)
        por_mes = defaultdict(list)
        for h in db.all("SELECT * FROM pagos_hechos"):
            por_mes[h["fecha"][:7]].append(h)
        meses = "".join(f"<tr><td>{m}</td><td>{sumas(v)}</td></tr>" for m, v in sorted(por_mes.items(), reverse=True)[:12])
        fc = "".join(f'<tr><td>{e(pg["concepto"])}<br><span class="muted">{e(pg["proveedor"])}</span></td><td>{dinero(pg["monto"], pg["moneda"])}</td>'
                     f'<td><details><summary class="muted" style="cursor:pointer">Editar</summary>{form_pago(pg, f"/pagos/{pg["id"]}", "Guardar", clientes)}</details></td></tr>' for pg in canc)
        avisos = "".join(f'<div class="aviso"><b>{e(pg["concepto"])}</b> ({e(pg["proveedor"])}) venció el {e(pg["proximo"])}. '
                         f'{"Revisa que el cargo automático sí pasó." if pg["automatico"] else "Págalo para que no se caiga nada."}</div>' for pg in vencidos)
        cuerpo = f"""<h1>Pagos</h1><p class="sub">Lo que tú pagas para que funcionen las páginas: servidor, dominios, IA, WhatsApp… Cuándo vence cada uno y dónde se paga.
Privado (no sale en la página). Qué se paga en cada lugar: <a href="/guias/costos">guía de costos</a>.</p>{avisos}
<datalist id="provs">{"".join(f'<option value="{e(pv)}">' for pv in PROVEEDORES)}</datalist>
<div class="grid"><div class="card kpi"><span>Vencidos</span><b>{len(vencidos)} · {sumas(vencidos)}</b></div>
<div class="card kpi"><span>Por pagar en los próximos 30 días</span><b>{sumas(prox30)}</b></div>
<div class="card kpi"><span>Gasto fijo al mes (anuales ÷ 12)</span><b>{pesos(al_mes)}</b></div>
<div class="card kpi"><span>Pagado este mes</span><b>{sumas(hechos_mes)}</b></div></div>
<div class="row" style="margin-top:14px"><details class="card" style="flex:1"><summary>+ Agregar pago</summary>{form_pago({}, "/pagos", "Agregar", clientes)}</details></div>
<h2>Próximos pagos</h2><p class="muted">“Ya lo pagué” lo anota en el historial con la fecha de hoy y mueve la fecha al siguiente mes o año.
Te avisa en Inicio 7 días antes.</p>{tabla}
{sug}
{faltan}
<h2>Pagado por mes</h2>{'<div class="tabla"><table><tr><th>Mes</th><th>Pagado</th></tr>' + meses + '</table></div>' if meses else '<p class="muted">Sin pagos registrados.</p>'}
<h2>Historial</h2>{'<div class="tabla"><table><tr><th>Fecha</th><th>Qué</th><th>Monto</th><th>Notas</th><th></th></tr>' + fh + '</table></div>' if fh else '<p class="muted">Aquí aparece cada pago que marques.</p>'}
{('<h2>Cancelados</h2><div class="tabla"><table>' + fc + '</table></div>') if fc else ''}"""
        return pagina("Pagos", cuerpo, "/pagos")

    @app.post("/pagos")
    async def pago_alta(request: Request):
        db.insert("pagos", leer_pago(await request.form()))
        return RedirectResponse("/pagos", status_code=303)

    @app.post("/pagos/hecho/{hid}/borrar")
    def pago_hecho_borrar(hid: int):
        db.delete("pagos_hechos", hid)
        return RedirectResponse("/pagos", status_code=303)

    @app.post("/pagos/{rid}")
    async def pago_editar(rid: int, request: Request):
        db.update("pagos", rid, leer_pago(await request.form()))
        return RedirectResponse("/pagos", status_code=303)

    @app.post("/pagos/{rid}/borrar")
    def pago_borrar(rid: int):
        db.delete("pagos", rid)
        return RedirectResponse("/pagos", status_code=303)

    @app.post("/pagos/{rid}/pagado")
    def pago_pagado(rid: int):
        pg = db.one("SELECT * FROM pagos WHERE id=?", (rid,))
        if not pg:
            raise HTTPException(404, "No existe ese pago")
        db.run("INSERT INTO pagos_hechos (pago_id, fecha, monto, moneda, notas) VALUES (?, ?, ?, ?, ?)",
               (rid, hoy(), pg["monto"], pg["moneda"], f'tocaba el {pg["proximo"]}' if pg["proximo"] else ""))
        meses = FREC_PAGO.get(pg["frecuencia"], 0)
        if not meses:
            db.update("pagos", rid, {"estado": "cancelado"})   # pago único: ya quedó
        elif pg["proximo"]:
            try:
                base = date.fromisoformat(pg["proximo"])
            except ValueError:
                base = date.today()
            nuevo = sumar_meses(base, meses)
            while nuevo < date.today():   # si se atrasó varios periodos, salta al siguiente que viene
                nuevo = sumar_meses(nuevo, meses)
            db.update("pagos", rid, {"proximo": nuevo.isoformat()})
            # Si es el dominio de un cliente, también se actualiza su ficha
            if pg["cliente"]:
                c = db.one("SELECT id, dominio, dominio_vence FROM clientes WHERE slug=?", (pg["cliente"],))
                if c and c["dominio"] and c["dominio"].lower() in pg["concepto"].lower():
                    db.run("UPDATE clientes SET dominio_vence=? WHERE id=?", (nuevo.isoformat(), c["id"]))
        return RedirectResponse("/pagos", status_code=303)

    # ------------------------------------------------------------------ guías
    @app.get("/guias", response_class=HTMLResponse)
    def guias():
        return guia("README")

    @app.get("/guias/{ruta:path}", response_class=HTMLResponse)
    def guia(ruta: str):
        ruta = ruta.strip("/") or "README"
        base = GUIAS.resolve()
        f = (base / f"{ruta}.md").resolve()
        if f.is_dir() or not f.is_file():
            f = (base / ruta / "README.md").resolve()
        if base not in f.parents or not f.is_file():
            raise HTTPException(404, "No existe esa guía")
        carpeta = str(f.parent.relative_to(base)).replace("\\", "/")
        carpeta = "" if carpeta == "." else carpeta
        indice = '<p class="sub"><a href="/guias">Operación</a> · <a href="/guias/servicios">Servicios</a> · <a href="/guias/costos">Costos</a> · <a href="/guias/FALLAS">Si algo falla</a></p>'
        return pagina("Guías", f'{indice}<article class="guia">{md.render(f.read_text(encoding="utf-8"), carpeta)}</article>', "/guias")

    # ------------------------------------------------------------------ revisar páginas en vivo
    def revisar_dominio(dom):
        r = {"dominio": dom, "codigo": None, "ms": None, "cert_dias": None, "error": ""}
        try:
            t0 = time.time()
            resp = httpx.get(f"https://{dom}/", timeout=10, follow_redirects=True, headers={"User-Agent": "Tetl-Oficina/1 (revision)"})
            r["codigo"], r["ms"] = resp.status_code, int((time.time() - t0) * 1000)
        except Exception as ex:  # noqa: BLE001 — se muestra tal cual
            r["error"] = type(ex).__name__ + (": " + str(ex)[:120] if str(ex) else "")
        try:
            ctx = ssl.create_default_context()
            with socket.create_connection((dom, 443), timeout=6) as s, ctx.wrap_socket(s, server_hostname=dom) as ss:
                fin = ssl.cert_time_to_seconds(ss.getpeercert()["notAfter"])
                r["cert_dias"] = int((fin - time.time()) // 86400)
        except Exception as ex:  # noqa: BLE001
            r["error"] = r["error"] or ("Certificado: " + type(ex).__name__)
        return r

    @app.get("/revisar", response_class=HTMLResponse)
    def revisar():
        cs = [c for c in db.all("SELECT * FROM clientes WHERE dominio!='' AND estado!='se fue' ORDER BY nombre")]
        with ThreadPoolExecutor(max_workers=8) as ex:
            res = list(ex.map(lambda c: revisar_dominio(c["dominio"]), cs))
        filas, malos = "", 0
        PILL_OK, PILL_MAL = '<span class="pill ok">Funciona</span>', '<span class="pill bad">Revisar</span>'
        for c, r in zip(cs, res):
            ok = r["codigo"] == 200 and (r["cert_dias"] or 0) >= 14
            malos += not ok
            cert = "—" if r["cert_dias"] is None else f'<span class="pill {"ok" if r["cert_dias"] >= 14 else "bad"}">{r["cert_dias"]} días</span>'
            lento = f' <span class="pill warn">lenta</span>' if (r["ms"] or 0) > 3000 else ""
            filas += (f'<tr><td><a href="/clientes/{e(c["slug"])}">{e(c["nombre"])}</a><br><a class="muted" href="https://{e(c["dominio"])}" target="_blank" rel="noopener">{e(c["dominio"])}</a></td>'
                      f'<td>{PILL_OK if ok else PILL_MAL}</td>'
                      f'<td>{r["codigo"] or "—"}</td><td>{(str(r["ms"]) + " ms") if r["ms"] else "—"}{lento}</td><td>{cert}</td><td class="muted">{e(r["error"])}</td></tr>')
        resumen = ('<div class="aviso" style="color:var(--ok);background:#16241b;border-color:#2f5a3c">Todas las páginas funcionan ✓</div>' if cs and not malos else
                   f'<div class="aviso">{malos} página(s) con problema. Corre el diagnóstico en el servidor y sigue <a href="/guias/FALLAS">la guía de fallas</a>.</div>' if malos else "")
        cuerpo = f"""<h1>Revisar páginas</h1><p class="sub">Lo que ve un visitante ahora mismo: si abre, qué tan rápido y cuántos días le quedan al certificado HTTPS.</p>{resumen}
{'<div class="tabla"><table><tr><th>Página</th><th>Estado</th><th>Código</th><th>Tiempo</th><th>HTTPS vence</th><th>Detalle</th></tr>' + filas + '</table></div>' if cs else '<p class="muted">Ningún cliente tiene dominio anotado.</p>'}
<h2>Para revisar a fondo (en el servidor)</h2><pre style="background:#0E0D0C;border:1px solid var(--line);border-radius:10px;padding:12px;overflow-x:auto">ssh root@167.99.160.90
bash /root/sitios-clientes/deploy/servidor/diagnostico.sh</pre><p class="muted">Si algo sale mal, copia el reporte completo y pégaselo a Claude con una línea de qué pasó.</p>"""
        return pagina("Revisar páginas", cuerpo, "/revisar")

    # ------------------------------------------------------------------ respaldo: exportar / importar
    def exportar_datos():
        out = {"version": 1, "exportado": datetime.now().isoformat(timespec="seconds"),
               "tarifas": [{k: t[k] for k in COLUMNAS["tarifas"]} for t in db.all("SELECT * FROM tarifas ORDER BY orden, id")],
               "costos": [{k: t[k] for k in COLUMNAS["costos"]} for t in db.all("SELECT * FROM costos ORDER BY orden, id")],
               "ajustes": {r["clave"]: r["valor"] for r in db.all("SELECT * FROM ajustes")}, "clientes": [],
               "pagos": [{**{k: p[k] for k in COLUMNAS["pagos"]},
                          "hechos": [{k: h[k] for k in COLUMNAS["pagos_hechos"]} for h in db.all("SELECT * FROM pagos_hechos WHERE pago_id=? ORDER BY fecha, id", (p["id"],))]}
                         for p in db.all("SELECT * FROM pagos ORDER BY id")]}
        for c in db.all("SELECT * FROM clientes ORDER BY id"):
            d = {k: c[k] for k in COLUMNAS["clientes"]}
            for tabla in ("accesos", "trabajos", "cobros"):
                d[tabla] = [{k: r[k] for k in COLUMNAS[tabla]} for r in db.all(f"SELECT * FROM {tabla} WHERE cliente_id=? ORDER BY id", (c["id"],))]
            d["servicios"] = []
            for s in db.all("SELECT * FROM servicios WHERE cliente_id=? ORDER BY id", (c["id"],)):
                sd = {k: s[k] for k in COLUMNAS["servicios"]}
                sd["tareas"] = [{k: t[k] for k in COLUMNAS["tareas"]} for t in db.all("SELECT * FROM tareas WHERE servicio_id=? ORDER BY orden, id", (s["id"],))]
                d["servicios"].append(sd)
            out["clientes"].append(d)
        return out

    def importar_datos(data: dict):
        n = defaultdict(int)
        if isinstance(data.get("tarifas"), list) and data["tarifas"]:
            db.run("DELETE FROM tarifas")
            for i, t in enumerate(data["tarifas"]):
                db.insert("tarifas", {"orden": i, **{k: v for k, v in t.items() if k in COLUMNAS["tarifas"]}})
                n["tarifas"] += 1
        if isinstance(data.get("costos"), list) and data["costos"]:
            db.run("DELETE FROM costos")
            for i, t in enumerate(data["costos"]):
                if isinstance(t, dict) and t.get("concepto"):
                    db.insert("costos", {"orden": i, **{k: v for k, v in t.items() if k in COLUMNAS["costos"]}})
                    n["costos"] += 1
        for pg in data.get("pagos") or []:
            if not isinstance(pg, dict) or not pg.get("concepto"):
                continue
            d = {k: v for k, v in pg.items() if k in COLUMNAS["pagos"] and v is not None}
            ya = db.one("SELECT id FROM pagos WHERE concepto=? AND proveedor=? AND cliente=?", (d["concepto"], d.get("proveedor", ""), d.get("cliente", "")))
            if ya:
                pid = ya["id"]
                db.update("pagos", pid, d)
            else:
                pid = db.insert("pagos", d)
                n["pagos"] += 1
            for h in pg.get("hechos") or []:
                h = {k: v for k, v in h.items() if k in COLUMNAS["pagos_hechos"]}
                if h.get("fecha") and not db.one("SELECT id FROM pagos_hechos WHERE pago_id=? AND fecha=? AND monto=?", (pid, h["fecha"], h.get("monto", 0))):
                    db.insert("pagos_hechos", h, pago_id=pid)
        if isinstance(data.get("ajustes"), dict):
            for k, v in data["ajustes"].items():
                if k in ("tipo_cambio", "valor_hora"):
                    db.run("INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)", (k, str(v)))
        for c in data.get("clientes") or []:
            datos = {k: v for k, v in c.items() if k in COLUMNAS["clientes"] and v is not None}
            if not datos.get("slug") or not datos.get("nombre"):
                continue
            ya = db.one("SELECT id FROM clientes WHERE slug=?", (datos["slug"],))
            if ya:
                cid = ya["id"]
                db.update("clientes", cid, datos)
            else:
                cid = db.insert("clientes", datos)
                n["clientes"] += 1
            llaves = {"accesos": ("nombre",), "trabajos": ("fecha", "descripcion"), "cobros": ("fecha", "concepto")}
            for tabla, claves in llaves.items():
                for r in c.get(tabla) or []:
                    quitar = r.get("quitar") is True
                    r = {k: v for k, v in r.items() if k in COLUMNAS[tabla]}
                    if tabla == "cobros" and quitar:
                        # "quitar": true borra ese cobro si sigue pendiente (lo pagado nunca se borra)
                        db.run("DELETE FROM cobros WHERE cliente_id=? AND concepto=? AND (pagado_el IS NULL OR pagado_el='')",
                               (cid, r.get("concepto") or ""))
                        continue
                    if tabla == "cobros" and r.get("concepto") and not r.get("pagado_el"):
                        # Un cobro pendiente con el mismo concepto se actualiza (fecha, monto) en vez de duplicarse
                        pend = db.one("SELECT id FROM cobros WHERE cliente_id=? AND concepto=? AND (pagado_el IS NULL OR pagado_el='')",
                                      (cid, r["concepto"]))
                        if pend:
                            db.update("cobros", pend["id"], {k: v for k, v in r.items() if k in ("fecha", "monto", "moneda", "notas")})
                            continue
                        if db.one("SELECT id FROM cobros WHERE cliente_id=? AND concepto=?", (cid, r["concepto"])):
                            continue   # ya está pagado: no se toca

                    if all(r.get(k) for k in claves) and not db.one(
                            f"SELECT id FROM {tabla} WHERE cliente_id=? AND " + " AND ".join(f"{k}=?" for k in claves), (cid, *[r[k] for k in claves])):
                        db.insert(tabla, r, cliente_id=cid)
                        n[tabla] += 1
            for s in c.get("servicios") or []:
                sd = {k: v for k, v in s.items() if k in COLUMNAS["servicios"]}
                if sd.get("servicio") not in SERVICIOS:
                    continue
                ya_s = db.one("SELECT id FROM servicios WHERE cliente_id=? AND servicio=? AND tipo=?", (cid, sd["servicio"], sd.get("tipo", "mensual")))
                if ya_s:
                    db.update("servicios", ya_s["id"], sd)
                    continue
                sid = db.insert("servicios", sd, cliente_id=cid)
                n["servicios"] += 1
                for t in s.get("tareas") or []:
                    t = {k: v for k, v in t.items() if k in COLUMNAS["tareas"]}
                    if t.get("texto"):
                        db.insert("tareas", t, cliente_id=cid, servicio_id=sid)
        return dict(n)

    @app.get("/respaldo", response_class=HTMLResponse)
    def respaldo(ok: str = "", error: str = ""):
        aviso = f'<div class="aviso" style="color:var(--ok);background:#16241b;border-color:#2f5a3c">Importado: {e(ok)}</div>' if ok else ""
        if error:
            aviso += f'<div class="aviso">No se importó nada: {e(error)}</div>'
        cuerpo = f"""<h1>Respaldo</h1><p class="sub">El servidor guarda una copia diaria de este panel (14 días). Además, descarga una copia a tu computadora o celular de vez en cuando.</p>{aviso}
<div class="card"><h3 style="margin-top:0">Descargar todo</h3><p class="muted">Un archivo con clientes, servicios, checklist, bitácora, cobros, accesos (sin contraseñas), pagos, tarifas y costos.</p>
<p style="margin-top:10px"><a class="btn" href="/exportar">Descargar respaldo (.json)</a></p></div>
<div class="card" style="margin-top:12px"><h3 style="margin-top:0">Importar</h3><p class="muted">Pega aquí un respaldo o el archivo que te preparó Claude. Los clientes se identifican por su slug: si ya existe se actualiza, si no se crea.
Los trabajos y cobros repetidos (misma fecha y texto) no se duplican. Si el archivo trae tarifas o costos, <b>reemplaza</b> esa lista.</p>
<form method="post" action="/importar" enctype="multipart/form-data" style="display:grid;gap:10px;margin-top:10px">
<label style="color:var(--ink)"><b>Opción 1 (la fácil): elige el archivo .json</b><input type="file" name="archivo" accept=".json,application/json,text/plain" style="margin-top:6px"></label>
<label style="color:var(--ink)"><b>Opción 2: o pega aquí su contenido completo</b><textarea name="datos" style="min-height:180px;margin-top:6px;font:12.5px ui-monospace,Menlo,monospace" placeholder='{{"clientes": [...], "tarifas": [...]}}'></textarea></label>
<div><button type="submit">Importar</button></div></form></div>"""
        return pagina("Respaldo", cuerpo, "/respaldo")

    @app.get("/exportar")
    def exportar():
        nombre = f"oficina-tetl-{hoy()}.json"
        return JSONResponse(exportar_datos(), headers={"Content-Disposition": f'attachment; filename="{nombre}"'})

    def leer_respaldo(texto):
        """JSON del respaldo, tolerando lo que meten los celulares al copiar: comillas tipográficas, BOM y texto antes o después."""
        t = (texto or "").strip().lstrip("\ufeff")
        t = t.translate(str.maketrans({"\u201c": '"', "\u201d": '"', "\u201e": '"', "\u00ab": '"', "\u00bb": '"', "\u00a0": " "}))
        if "{" in t and "}" in t:
            t = t[t.index("{"):t.rindex("}") + 1]
        try:
            data = json.loads(t)
        except ValueError:
            return None
        return data if isinstance(data, dict) else None

    @app.post("/importar")
    async def importar(datos: str = Form(""), archivo: UploadFile | None = File(None)):
        texto = datos
        if archivo is not None and archivo.filename:
            crudo = await archivo.read(5_000_000)
            texto = crudo.decode("utf-8-sig", errors="replace")
        data = leer_respaldo(texto)
        if data is None:
            msg = ("No elegiste archivo ni pegaste nada." if not texto.strip() else
                   "El texto no es un respaldo válido. Usa la opción 1 (elegir el archivo .json) o copia el archivo completo, desde la { del inicio hasta la } del final.")
            return RedirectResponse("/respaldo?error=" + msg.replace(" ", "+"), status_code=303)
        n = importar_datos(data)
        res = ", ".join(f"{v} {k}" for k, v in n.items()) or "nada nuevo"
        return RedirectResponse("/respaldo?ok=" + res.replace(" ", "+"), status_code=303)

    app.state.exportar = exportar_datos
    app.state.importar = importar_datos
    return app
