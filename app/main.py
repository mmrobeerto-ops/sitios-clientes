"""Website + admin for a lawn care and lot clearing business (English UI, USD pricing).

Arranque:  JARDIN_ADMIN_TOKEN=... uvicorn app.main:app --host 0.0.0.0 --port 8090
"""
import hashlib
import hmac
import html
import json
import logging
import math
import os
import re
import secrets
import time
from collections import defaultdict, deque
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Literal
from urllib.parse import quote
from zoneinfo import ZoneInfo

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError, field_validator

from . import agente, avisos
from .db import DEFAULT_SETTINGS, Database

STATIC = Path(__file__).parent / "static"
log = logging.getLogger("sitio")
DB_PATH = os.getenv("JARDIN_DB_PATH", "jardineria.db")
UPLOAD_DIR = Path(os.getenv("JARDIN_UPLOAD_DIR", Path(__file__).parent.parent / "uploads"))
NOINDEX = os.getenv("JARDIN_NOINDEX", "") == "1"   # vista previa: no aparecer en Google
TZ = ZoneInfo(os.getenv("JARDIN_TZ", "America/Los_Angeles"))   # Salem, OR = hora del Pacífico

PHOTO_EXT = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXT = {".mp4", ".webm", ".mov"}
MAX_PHOTO = 10 * 1024 * 1024
# Fotos que manda el cliente con su reserva: privadas, solo se ven en el panel
BOOKING_PHOTOS, BOOKING_PHOTO_HOURS = 5, 2
PHOTO_MAGIC = ((b"\xff\xd8\xff", ".jpg"), (b"\x89PNG", ".png"))


def sniff_photo(data: bytes) -> str:
    """Extensión según el contenido real del archivo ('' si no es una foto que aceptemos)."""
    for magic, ext in PHOTO_MAGIC:
        if data.startswith(magic):
            return ext
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data[4:8] == b"ftyp" and data[8:12] in (b"heic", b"heix", b"mif1", b"msf1", b"hevc"):
        return ".heic"
    return ""


def parse_regions(text: str) -> list[dict]:
    """'Greater Portland: Portland, Beaverton' por línea -> [{name, cities}]"""
    out = []
    for line in (text or "").splitlines():
        name, sep, cities = line.partition(":")
        if sep and name.strip() and cities.strip():
            out.append({"name": name.strip(), "cities": [c.strip() for c in re.split(r"[,|]", cities) if c.strip()]})
    return out[:8]
MAX_VIDEO = int(os.getenv("JARDIN_MAX_VIDEO_MB", 150)) * 1024 * 1024
STATUSES = ("pending", "confirmed", "done", "cancelled")
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
DAYS_ES = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MONTHS_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre",
             "diciembre"]
CONTACT = {"text": "Text message", "call": "Phone call", "whatsapp": "WhatsApp", "email": "Email"}
EST_KEYS = ("est_sizes", "est_conditions", "est_frequencies")


MSG = {
    "en": {"quote_hi": "Hi {biz}! I'd like a free quote.", "request": "Request", "name": "Name", "city": "City", "needs": "Needs",
           "about_yard": "About the yard", "book_hi": "Hi {biz}! I'd like to book a service.", "booking": "Booking",
           "service": "Service", "not_sure": "Not sure yet", "day": "Day", "lot": "Lot", "addons": "Add-ons",
           "estimate": "Online estimate", "address": "Address", "details": "Details",
           "book_end": "Please confirm my appointment. Thank you!"},
    "es": {"quote_hi": "¡Hola {biz}! Quiero una cotización gratis.", "request": "Solicitud", "name": "Nombre", "city": "Ciudad",
           "needs": "Necesito", "about_yard": "Sobre el jardín", "book_hi": "¡Hola {biz}! Quiero agendar un servicio.",
           "booking": "Reserva", "service": "Servicio", "not_sure": "Aún no sé", "day": "Día", "lot": "Terreno",
           "addons": "Extras", "estimate": "Estimado en línea", "address": "Dirección", "details": "Detalles",
           "book_end": "Por favor confírmenme la cita. ¡Gracias!"},
}


def clean_source(s: str) -> str:
    return re.sub(r"[^\w .:/+|@-]", "", s or "", flags=re.UNICODE).strip()[:120] or "Direct"


def admin_token() -> str:
    return os.getenv("JARDIN_ADMIN_TOKEN", "")


# --- acceso al panel: usuario y contraseña (sesión en cookie). El token Bearer queda solo para scripts.
SESSION_COOKIE = "jardin_session"
SESSION_DAYS = 30


def admin_user() -> str:
    return os.getenv("JARDIN_ADMIN_USER", "admin").strip().lower()


def admin_password() -> str:
    return os.getenv("JARDIN_ADMIN_PASSWORD", "") or admin_token()


def session_secret() -> bytes:
    base = os.getenv("JARDIN_SESSION_SECRET", "") or (admin_token() + "|" + admin_password())
    return hashlib.sha256(("jardin-session|" + base).encode()).digest()


def make_session(user: str) -> str:
    exp = int(time.time()) + SESSION_DAYS * 86400
    msg = f"{user}.{exp}"
    return msg + "." + hmac.new(session_secret(), msg.encode(), hashlib.sha256).hexdigest()


def valid_session(value: str) -> bool:
    try:
        user, exp, sig = value.rsplit(".", 2)
        good = hmac.new(session_secret(), f"{user}.{exp}".encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(sig, good) and int(exp) > time.time() and user == admin_user()
    except (ValueError, AttributeError):
        return False


def require_admin(request: Request, authorization: str = Header(default="")):
    if not admin_password():
        raise HTTPException(401, "Admin access is not configured")
    if valid_session(request.cookies.get(SESSION_COOKIE, "")):
        return
    tok = authorization.removeprefix("Bearer ").strip()
    if tok and admin_token() and hmac.compare_digest(tok, admin_token()):
        return
    raise HTTPException(401, "Please sign in")


def today() -> date:
    return datetime.now(TZ).date()


def fmt_date(d: str, lang: str = "en") -> str:
    x = date.fromisoformat(d)
    if lang == "es":
        return f"{DAYS_ES[x.weekday()]} {x.day} de {MONTHS_ES[x.month - 1]}"
    return f"{DAYS[x.weekday()]}, {MONTHS[x.month - 1]} {x.day}"


def money(cents: int | None, sym: str = "$") -> str:
    if cents is None:
        return ""
    return f"{sym}{cents / 100:,.0f}" if cents % 100 == 0 else f"{sym}{cents / 100:,.2f}"


def digits(s: str) -> str:
    return re.sub(r"\D", "", s or "")


def us_number(s: str) -> str:
    """Normaliza a E.164 asumiendo EE. UU./PR si tiene 10 dígitos."""
    d = digits(s)
    return "1" + d if len(d) == 10 else d


def wa_link(number: str, text: str) -> str:
    d = us_number(number)
    return f"https://wa.me/{d}?text={quote(text)}" if d else ""


def sms_link(number: str, text: str = "") -> str:
    d = us_number(number)
    if not d:
        return ""
    return f"sms:+{d}" + (f"?&body={quote(text)}" if text else "")   # "?&body=" funciona en iPhone y Android


def tel_link(number: str) -> str:
    d = us_number(number)
    return f"tel:+{d}" if d else ""


def youtube_id(url: str) -> str | None:
    m = re.search(r"(?:youtu\.be/|youtube\.com/(?:watch\?(?:.*&)?v=|shorts/|embed/|live/))([A-Za-z0-9_-]{11})", url)
    return m.group(1) if m else None


def round5(cents: float) -> int:
    return int(math.ceil(cents / 500) * 500)   # redondea hacia arriba a $5


def parse_est(s: dict) -> dict:
    return {k: json.loads(s[k]) for k in EST_KEYS}


def zips(s: dict) -> list[str]:
    return [z for z in re.split(r"[\s,;]+", s.get("zip_codes", "")) if z]


DETAIL_LISTS = {"good_fit": 10, "how": 6, "price_factors": 8, "faqs": 10}


def clean_details(d: dict) -> dict:
    """Contenido de la página de cada servicio. Listas de textos o de {title,text} / {q,a}."""
    out = {"eyebrow": str(d.get("eyebrow", ""))[:80], "video_url": str(d.get("video_url", ""))[:200]}
    out["good_fit"] = [str(x)[:200] for x in d.get("good_fit", []) if str(x).strip()][:10]
    for k in ("how", "price_factors"):
        out[k] = [{"title": str(x.get("title", ""))[:80], "text": str(x.get("text", ""))[:800]}
                  for x in d.get(k, []) if isinstance(x, dict) and str(x.get("title", "")).strip()][:DETAIL_LISTS[k]]
    out["faqs"] = [{"q": str(x.get("q", ""))[:200], "a": str(x.get("a", ""))[:1000]}
                   for x in d.get("faqs", []) if isinstance(x, dict) and str(x.get("q", "")).strip()][:10]
    return out


def parse_details(raw) -> dict:
    try:
        d = json.loads(raw) if raw else {}
    except (TypeError, ValueError):
        d = {}
    d = clean_details(d if isinstance(d, dict) else {})
    vid = youtube_id(d["video_url"]) if d["video_url"] else None
    d["video_embed"] = f"https://www.youtube-nocookie.com/embed/{vid}" if vid else ""
    return d


# ------------------------------------------------------------------ modelos
class EstimateIn(BaseModel):
    package_id: int
    size: int = Field(default=1, ge=0, le=20)
    condition: int = Field(default=0, ge=0, le=20)
    frequency: int | None = Field(default=None, ge=0, le=20)
    addon_ids: list[int] = Field(default_factory=list, max_length=20)


class BookingIn(EstimateIn):
    package_id: int | None = None
    name: str = Field(min_length=2, max_length=80)
    phone: str = Field(min_length=7, max_length=20)
    email: str = Field(default="", max_length=120)
    address: str = Field(min_length=4, max_length=200)
    zip: str = Field(default="", max_length=10)
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    contact_pref: Literal["text", "call", "whatsapp", "email"] = "text"
    notes: str = Field(default="", max_length=600)
    lang: Literal["en", "es"] = "en"
    source: str = Field(default="", max_length=120)   # de dónde llegó el cliente (Facebook, Google, volante...)
    website: str = Field(default="", max_length=0)   # trampa anti-spam: los humanos la dejan vacía

    @field_validator("phone")
    @classmethod
    def clean_phone(cls, v):
        d = re.sub(r"[^\d+]", "", v)
        if len(digits(d)) < 7:
            raise ValueError("Invalid phone number")
        return d

    @field_validator("email")
    @classmethod
    def clean_email(cls, v):
        v = v.strip()
        if v and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v):
            raise ValueError("Invalid email")
        return v


class PackageIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    description: str = Field(default="", max_length=300)
    price_cents: int = Field(default=0, ge=0, le=10_000_000)
    price_note: str = Field(default="", max_length=30)
    features: list[str] = Field(default_factory=list, max_length=12)
    highlight: bool = False
    recurring: bool = False
    details: dict = Field(default_factory=dict)
    active: bool = True
    sort: int = 0


class AddonIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    price_cents: int = Field(default=0, ge=0, le=10_000_000)
    unit_note: str = Field(default="", max_length=30)
    active: bool = True
    sort: int = 0


class TestimonialIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    location: str = Field(default="", max_length=60)
    text: str = Field(min_length=1, max_length=600)
    rating: int = Field(default=5, ge=1, le=5)
    active: bool = True
    sort: int = 0


class FaqIn(BaseModel):
    question: str = Field(min_length=1, max_length=200)
    answer: str = Field(min_length=1, max_length=1000)
    active: bool = True
    sort: int = 0


class QuoteIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    phone: str = Field(min_length=7, max_length=20)
    email: str = Field(default="", max_length=120)
    city: str = Field(default="", max_length=60)
    services: list[str] = Field(default_factory=list, max_length=20)
    notes: str = Field(default="", max_length=1000)
    contact_pref: Literal["text", "call", "whatsapp", "email"] = "text"
    page: str = Field(default="", max_length=100)
    lang: Literal["en", "es"] = "en"
    source: str = Field(default="", max_length=120)
    website: str = Field(default="", max_length=0)   # trampa anti-spam

    _phone = field_validator("phone")(BookingIn.clean_phone.__func__)
    _email = field_validator("email")(BookingIn.clean_email.__func__)


class ChatIn(BaseModel):
    chat_id: str = Field(default="", max_length=40)
    message: str = Field(min_length=1, max_length=1000)
    lang: Literal["en", "es"] = "en"
    source: str = Field(default="", max_length=120)
    website: str = Field(default="", max_length=0)   # trampa anti-spam


class VisitIn(BaseModel):
    path: str = Field(default="/", max_length=120)
    source: str = Field(default="", max_length=120)
    new_visitor: bool = False
    mobile: bool = False


BOT_RE = re.compile(r"bot|crawl|spider|slurp|preview|headless|lighthouse|monitor|curl|wget|python|httpx", re.I)


class LoginIn(BaseModel):
    username: str = Field(max_length=80)
    password: str = Field(max_length=200)


class QuotePatch(BaseModel):
    status: Literal["new", "contacted", "won", "lost"] | None = None
    admin_note: str | None = Field(default=None, max_length=600)


class BookingPatch(BaseModel):
    status: Literal["pending", "confirmed", "done", "cancelled"] | None = None
    date: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    price_cents: int | None = Field(default=None, ge=0)
    admin_note: str | None = Field(default=None, max_length=600)


class DayIn(BaseModel):
    capacity: int = Field(ge=0, le=50)
    note: str = Field(default="", max_length=80)


class MediaPatch(BaseModel):
    title: str | None = Field(default=None, max_length=100)
    caption: str | None = Field(default=None, max_length=200)
    package_id: int | None = None
    featured: bool | None = None


# Tablas simples con CRUD genérico: (tabla, modelo, campos JSON, campos booleanos)
SIMPLE = {
    "addons": ("addons", AddonIn, (), ("active",)),
    "testimonials": ("testimonials", TestimonialIn, (), ("active",)),
    "faqs": ("faqs", FaqIn, (), ("active",)),
}


# ------------------------------------------------------------------ app
def create_app(db_path: str | None = None, upload_dir: Path | None = None) -> FastAPI:
    db = Database(db_path or DB_PATH)
    uploads = Path(upload_dir or UPLOAD_DIR)
    uploads.mkdir(parents=True, exist_ok=True)
    private = uploads.with_name(uploads.name + "-private")   # fuera de /media: nunca se sirve en público
    private.mkdir(parents=True, exist_ok=True)
    app = FastAPI(title="Lawn care · website and admin", version="2.0.0")
    app.state.db = db

    if NOINDEX:
        @app.middleware("http")
        async def noindex(request, call_next):
            resp = await call_next(request)
            resp.headers["X-Robots-Tag"] = "noindex, nofollow"
            return resp
    app.mount("/media", StaticFiles(directory=uploads), name="media")
    app.mount("/assets", StaticFiles(directory=STATIC), name="assets")
    hits: dict[str, deque] = defaultdict(deque)

    def rate_limit(request: Request, limit=6, window=3600, key=""):
        ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "?").split(",")[0].strip()
        q, now = hits[key + ip], time.time()
        while q and q[0] < now - window:
            q.popleft()
        if len(q) >= limit:
            raise HTTPException(429, "Too many requests. Please call or text us.")
        q.append(now)

    def packages(active_only=True):
        rows = db.all("SELECT * FROM packages " + ("WHERE active=1 " if active_only else "") + "ORDER BY sort, id")
        for r in rows:
            r["features"] = json.loads(r["features"])
            r["details"] = parse_details(r.get("details"))
            for k in ("highlight", "recurring", "active"):
                r[k] = bool(r[k])
        return rows

    def simple_rows(table, active_only=True):
        rows = db.all(f"SELECT * FROM {table} " + ("WHERE active=1 " if active_only else "") + "ORDER BY sort, id")
        for r in rows:
            r["active"] = bool(r["active"])
        return rows

    def media_list():
        rows = db.all("SELECT * FROM media ORDER BY featured DESC, created DESC")
        for r in rows:
            r["url"] = f"/media/{r['src']}" if r["kind"] != "youtube" else f"https://www.youtube-nocookie.com/embed/{r['src']}"
            r["after_url"] = f"/media/{r['after_src']}" if r.get("after_src") else ""
            r["featured"] = bool(r["featured"])
            if r["kind"] == "video":   # la página reproduce sola (sin sonido) solo los clips ligeros
                try:
                    r["size"] = (uploads / Path(r["src"]).name).stat().st_size
                except OSError:
                    r["size"] = 0
        return rows

    # ---------------------------------------------------------- cotizador
    def estimate(s: dict, body: EstimateIn) -> dict:
        pkg = db.one("SELECT * FROM packages WHERE id=? AND active=1", (body.package_id,))
        if not pkg:
            raise HTTPException(400, "Package not available")
        est = parse_est(s)
        pick = lambda lst, i: lst[min(i, len(lst) - 1)] if lst else {"label": "", "mult": 1}
        size, cond = pick(est["est_sizes"], body.size), pick(est["est_conditions"], body.condition)
        freq = pick(est["est_frequencies"], body.frequency if body.frequency is not None else 0) if pkg["recurring"] else None
        ids = list(dict.fromkeys(body.addon_ids))
        addons = db.all(f"SELECT * FROM addons WHERE active=1 AND id IN ({','.join('?' * len(ids))})", ids) if ids else []
        addon_total = sum(a["price_cents"] for a in addons)
        out = {"package": pkg["name"], "size": size["label"], "condition": cond["label"],
               "frequency": freq["label"] if freq else "", "recurring": bool(pkg["recurring"]),
               "addons": [a["name"] for a in addons], "addons_cents": addon_total, "low": None, "high": None, "custom": False}
        if size["mult"] is None or not pkg["price_cents"]:
            out["custom"] = True
            return out
        base = pkg["price_cents"] * size["mult"] * cond["mult"] * (freq["mult"] if freq else 1)
        r = int(s.get("est_range_pct") or 15) / 100
        out["low"] = round5(base * (1 - r)) + addon_total
        out["high"] = round5(base * (1 + r)) + addon_total
        out["first_visit_note"] = "Add-ons are charged once, on the first visit." if addons and freq else ""
        return out

    def estimate_text(e: dict, sym="$", lang="en") -> str:
        if e["custom"]:
            return "Cotización a medida" if lang == "es" else "Custom quote"
        per = (" por visita" if lang == "es" else " per visit") if e["recurring"] else ""
        return f"{money(e['low'], sym)}–{money(e['high'], sym)}{per}"

    # ---------------------------------------------------------- calendario
    def day_info(s: dict, start: date, days: int) -> list[dict]:
        work = s["work_days"]
        cap_default = int(s["daily_capacity"])
        first = today() + timedelta(days=int(s["min_notice_days"]))
        last = today() + timedelta(days=int(s["horizon_days"]))
        end = start + timedelta(days=days)
        ov = {r["date"]: r for r in db.all("SELECT * FROM day_overrides WHERE date>=? AND date<?",
                                           (start.isoformat(), end.isoformat()))}
        used = {r["date"]: r["n"] for r in db.all(
            "SELECT date, COUNT(*) n FROM bookings WHERE status IN ('pending','confirmed') AND date>=? AND date<? GROUP BY date",
            (start.isoformat(), end.isoformat()))}
        out = []
        for i in range(days):
            d = start + timedelta(days=i)
            k = d.isoformat()
            cap = ov[k]["capacity"] if k in ov else (cap_default if str(d.weekday()) in work else 0)
            bookable = first <= d <= last
            remaining = max(0, cap - used.get(k, 0)) if bookable else 0
            out.append({"date": k, "capacity": cap, "booked": used.get(k, 0), "remaining": remaining,
                        "open": remaining > 0, "note": ov[k]["note"] if k in ov else "",
                        "reason": "" if remaining else ("Closed" if cap == 0 else "Fully booked" if bookable else "Unavailable")})
        return out

    # ---------------------------------------------------------- páginas
    def business_ld(s: dict) -> dict:
        """Datos estructurados para Google (búsquedas locales tipo "lawn care Salem OR")."""
        ld = {"@type": "LocalBusiness", "name": s["business_name"], "description": s["about"], "priceRange": "$$",
              "address": {"@type": "PostalAddress", "addressLocality": s["city"], "addressRegion": s["region"], "addressCountry": "US"},
              "areaServed": s["zone"]}
        if s["phone_display"]:
            ld["telephone"] = "+" + us_number(s["phone_display"])
        if s["email"]:
            ld["email"] = s["email"]
        same = [u for u in (s["facebook"], s["instagram"], s["google_review_url"]) if u]
        if same:
            ld["sameAs"] = same
        return ld

    def render(file: str, title: str, description: str, ld: dict) -> HTMLResponse:
        page = (STATIC / file).read_text(encoding="utf-8")
        for mark, part in (("<!--#SPRITE-->", "_sprite.html"), ("<!--#TOP-->", "_top.html"), ("<!--#BOTTOM-->", "_bottom.html")):
            page = page.replace(mark, (STATIC / part).read_text(encoding="utf-8").rstrip("\n"))
        page = page.replace("{{TITLE}}", html.escape(title)).replace("{{DESCRIPTION}}", html.escape(description))
        page = page.replace("{{JSONLD}}", json.dumps({"@context": "https://schema.org", **ld}, ensure_ascii=False).replace("</", "<\\/"))
        # versión en la URL: tras una actualización el navegador baja el CSS/JS nuevo en vez de usar el guardado
        for asset in ("site.css", "site.js"):
            page = page.replace(f'"/assets/{asset}"', f'"/assets/{asset}?v={int((STATIC / asset).stat().st_mtime)}"')
        return HTMLResponse(page)

    def place(s: dict) -> str:
        return ", ".join(x for x in (s["city"], s["region"]) if x)

    @app.get("/", include_in_schema=False)
    def home():
        s = db.settings()
        title = f"{s['business_name']} · {s['seo_services']}" + (f" in {place(s)}" if place(s) else "")
        return render("index.html", title, f"{s['about']} {s['zone']}", business_ld(s))

    @app.get("/services", include_in_schema=False)
    @app.get("/services/", include_in_schema=False)
    def services_index():
        return RedirectResponse("/#services", status_code=301)

    @app.get("/services/{slug}", include_in_schema=False)
    @app.get("/services/{slug}/", include_in_schema=False)
    def service_page(slug: str):
        s = db.settings()
        p = db.one("SELECT * FROM packages WHERE slug=? AND active=1", (slug,))
        if not p:
            return RedirectResponse("/#services", status_code=302)
        where = f" in {place(s)}" if place(s) else ""
        ld = {"@type": "Service", "name": p["name"], "description": p["description"], "serviceType": p["name"],
              "provider": business_ld(s), "areaServed": s["zone"]}
        if p["price_cents"]:
            ld["offers"] = {"@type": "Offer", "priceCurrency": "USD", "price": f"{p['price_cents'] / 100:.2f}",
                            "description": f"Starting at {money(p['price_cents'])} {p['price_note']}".strip()}
        return render("service.html", f"{p['name']}{where} · {s['business_name']}",
                      f"{p['description']} {s['business_name']} — {s['zone']}. Free estimates.", ld)

    @app.get("/robots.txt", include_in_schema=False)
    def robots(request: Request):
        if NOINDEX:
            return PlainTextResponse("User-agent: *\nDisallow: /\n")
        return PlainTextResponse(f"User-agent: *\nDisallow: /admin\nDisallow: /api/\nSitemap: {str(request.base_url).rstrip('/')}/sitemap.xml\n")

    @app.get("/sitemap.xml", include_in_schema=False)
    def sitemap(request: Request):
        base = str(request.base_url).rstrip("/")
        urls = [f"{base}/"] + [f"{base}/services/{p['slug']}/" for p in db.all("SELECT slug FROM packages WHERE active=1 ORDER BY sort, id")]
        body = "".join(f"<url><loc>{html.escape(u)}</loc></url>" for u in urls)
        return Response(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>',
                        media_type="application/xml")

    @app.get("/admin", include_in_schema=False)
    def admin_page():
        return FileResponse(STATIC / "admin.html")

    # ---------------------------------------------------------- API pública
    @app.get("/api/site")
    def site():
        s = db.settings()
        public = {k: s[k] for k in ("business_name", "tagline", "about", "whatsapp", "phone_display", "email", "zone",
                                    "hours_text", "facebook", "instagram", "currency_symbol", "google_review_url", "city", "region",
                                    "promo_text", "payments_text", "top_bar_text", "rating_text", "owner_name", "about_long",
                                    "google_rating", "google_review_count", "google_maps_url", "meta_pixel_id",
                                    "legal_name", "license_text", "est_default_package", "work_first",
                                    "hero_text_cta", "bg_style", "why_title", "local_title", "local_text")}
        public["why_items"] = [{"title": a.strip(), "text": b.strip()} for a, _, b in
                               (l.partition("|") for l in s.get("why_items", "").splitlines()) if a.strip()]
        public["local_items"] = [l.strip() for l in s.get("local_items", "").splitlines() if l.strip()]
        for k in ("why", "local", "cta"):
            public[f"{k}_url"] = f"/media/{s[k + '_src']}" if s.get(k + "_src") else ""
        public["about_values"] = [v.strip() for v in s.get("about_values", "").split("|") if v.strip()]
        try:
            public["content_es"] = json.loads(s.get("content_es") or "{}")
        except ValueError:
            public["content_es"] = {}
        public["area_cities"] = [c.strip() for c in s["area_cities"].split("|") if c.strip()]
        public["area_regions"] = parse_regions(s.get("area_regions", ""))
        public["map_query"] = s.get("map_query") or ", ".join(x for x in (s.get("city"), s.get("region")) if x)
        public["trust_badges"] = [b.strip() for b in s["trust_badges"].split("|") if b.strip()]
        public["zip_codes"] = zips(s)
        public["whatsapp_link"] = wa_link(s["whatsapp"], f"Hi {s['business_name']}, I'd like a free estimate.")
        public["sms_link"] = sms_link(s["phone_display"], f"Hi {s['business_name']}, I'd like a free estimate.")
        public["tel_link"] = tel_link(s["phone_display"])
        public["agent"] = agent_client() is not None
        public["logo_url"] = f"/media/{s['logo_src']}" if s.get("logo_src") else ""
        public["logo_dark_url"] = f"/media/{s['logo_dark_src']}" if s.get("logo_src") and s.get("logo_dark_src") else ""
        public["hero_url"] = f"/media/{s['hero_src']}" if s.get("hero_src") else ""
        public["hero_video_url"] = f"/media/{s['hero_video_src']}" if s.get("hero_video_src") else ""
        return {"settings": public, "packages": packages(), "addons": simple_rows("addons"),
                "testimonials": simple_rows("testimonials"), "faqs": simple_rows("faqs"),
                "estimator": parse_est(s), "media": media_list()}

    @app.post("/api/estimate")
    def api_estimate(body: EstimateIn):
        s = db.settings()
        e = estimate(s, body)
        e["text"] = estimate_text(e, s["currency_symbol"])
        return e

    @app.get("/api/zip/{code}")
    def check_zip(code: str):
        z = zips(db.settings())
        return {"zip": code, "served": (not z) or code.strip() in z, "checked": bool(z)}

    @app.get("/api/availability")
    def availability(start: str | None = None, days: int = 42):
        s = db.settings()
        d0 = date.fromisoformat(start) if start else today()
        return day_info(s, d0, max(1, min(days, 120)))

    def save_booking(body: BookingIn, s: dict) -> tuple[str, dict | None, bool, str]:
        """Guarda una reserva pendiente (página, chat o WhatsApp). Devuelve (id, estimado, zip_ok, photo_token)."""
        e = estimate(s, body) if body.package_id else None
        try:
            d = date.fromisoformat(body.date)
        except ValueError:
            raise HTTPException(400, "Invalid date")
        zip_ok = not zips(s) or not body.zip or body.zip.strip() in zips(s)
        bid = "R-" + secrets.token_hex(3).upper()
        photo_token = secrets.token_urlsafe(16)
        with db.lock:  # comprobar cupo e insertar sin que otra reserva se cuele entre medio
            if not day_info(s, d, 1)[0]["open"]:
                raise HTTPException(409, "That day is no longer available. Please pick another one.")
            db.execute(
                "INSERT INTO bookings(id,name,phone,email,address,zip,date,package_id,package_name,size,condition,frequency,"
                "addons,contact_pref,estimate_low,estimate_high,notes,source,photo_token,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (bid, body.name.strip(), body.phone, body.email, body.address.strip(), body.zip.strip(), body.date,
                 body.package_id if e else None, e["package"] if e else "", e["size"] if e else "",
                 e["condition"] if e else "", e["frequency"] if e else "", ", ".join(e["addons"]) if e else "",
                 body.contact_pref, e["low"] if e else None, e["high"] if e else None, body.notes.strip(),
                 clean_source(body.source), photo_token, time.time()))
        return bid, e, zip_ok, photo_token

    def notify_booking(s: dict, bid: str, body: BookingIn, e: dict | None, via: str, base: str):
        lang = avisos.idioma()
        L = MSG[lang]
        lines = [f"• {L['service']}: {e['package'] if e else L['not_sure']}" + (f" ({e['frequency']})" if e and e["frequency"] else ""),
                 f"• {L['day']}: {fmt_date(body.date, lang)}",
                 f"• {L['name']}: {body.name.strip()} · {body.phone}",
                 f"• {L['address']}: {body.address.strip()} {body.zip.strip()}".rstrip()]
        if e:
            lines.append(f"• {L['lot']}: {e['size']} · {e['condition']}")
            if e["addons"]:
                lines.append(f"• {L['addons']}: {', '.join(e['addons'])}")
            lines.append(f"• {L['estimate']}: {estimate_text(e, s['currency_symbol'], lang)}")
        if body.notes.strip():
            lines.append(f"• {L['details']}: {body.notes.strip()}")
        lines.append(f"({CONTACT.get(body.contact_pref, body.contact_pref)} · {via})")
        avisos.avisar(f"{avisos.t('booking')} {bid} · {fmt_date(body.date, lang)}", "\n".join(lines), base + "admin",
                      s.get("email", ""))

    @app.post("/api/bookings")
    def create_booking(body: BookingIn, request: Request):
        rate_limit(request)
        s = db.settings()
        bid, e, zip_ok, photo_token = save_booking(body, s)
        notify_booking(s, bid, body, e, avisos.t("via_web"), str(request.base_url))
        L = MSG[body.lang]
        lines = [L["book_hi"].format(biz=s["business_name"]),
                 f"• {L['booking']}: {bid}",
                 f"• {L['service']}: {e['package'] if e else L['not_sure']}" + (f" ({e['frequency']})" if e and e["frequency"] else ""),
                 f"• {L['day']}: {fmt_date(body.date, body.lang)}"]
        if e:
            lines += [f"• {L['lot']}: {e['size']} · {e['condition']}"]
            if e["addons"]:
                lines.append(f"• {L['addons']}: {', '.join(e['addons'])}")
            lines.append(f"• {L['estimate']}: {estimate_text(e, s['currency_symbol'], body.lang)}")
        lines += [f"• {L['name']}: {body.name.strip()}",
                  f"• {L['address']}: {body.address.strip()}" + (f" {body.zip.strip()}" if body.zip.strip() else "")]
        if body.notes.strip():
            lines.append(f"• {L['details']}: {body.notes.strip()}")
        lines.append(L["book_end"])
        msg = "\n".join(lines)
        return {"id": bid, "date": body.date, "date_text": fmt_date(body.date), "zip_ok": zip_ok,
                "estimate_text": estimate_text(e, s["currency_symbol"]) if e else "",
                "whatsapp_url": wa_link(s["whatsapp"], msg), "sms_url": sms_link(s["phone_display"], msg),
                "tel_url": tel_link(s["phone_display"]), "photo_token": photo_token}

    @app.post("/api/bookings/{bid}/photos")
    async def booking_photos(bid: str, request: Request, token: str = Form(...), files: list[UploadFile] = File(...)):
        b = db.one("SELECT photos, photo_token, created FROM bookings WHERE id=?", (bid,))
        if not b or not b["photo_token"] or not secrets.compare_digest(b["photo_token"], token):
            raise HTTPException(404, "Booking not found")
        if time.time() - b["created"] > BOOKING_PHOTO_HOURS * 3600:
            raise HTTPException(410, "Too late to add photos. Please text them to us.")
        have = [x for x in b["photos"].split(",") if x]
        if len(have) + len(files) > BOOKING_PHOTOS:
            raise HTTPException(400, f"Up to {BOOKING_PHOTOS} photos per booking.")
        saved = []
        for f in files:
            data = await f.read(MAX_PHOTO + 1)
            ext = sniff_photo(data)
            if not ext or len(data) > MAX_PHOTO:
                raise HTTPException(400, "Photos must be JPG, PNG, WEBP or HEIC, up to 10 MB each.")
            saved.append((f"{bid}-{secrets.token_hex(4)}{ext}", data))
        for name, data in saved:
            (private / name).write_bytes(data)
        db.execute("UPDATE bookings SET photos=? WHERE id=?", (",".join(have + [n for n, _ in saved]), bid))
        return {"photos": len(have) + len(saved)}

    @app.post("/api/visit", status_code=204)
    def record_visit(body: VisitIn, request: Request):
        ua = request.headers.get("user-agent", "")
        if not ua or BOT_RE.search(ua) or request.headers.get("dnt") == "1":
            return Response(status_code=204)
        ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "?").split(",")[0].strip()
        q, now = hits["visit:" + ip], time.time()
        while q and q[0] < now - 60:
            q.popleft()
        if len(q) >= 30:                      # nadie navea 30 páginas por minuto: se ignora
            return Response(status_code=204)
        q.append(now)
        day = today().isoformat()
        path = re.sub(r"[^\w/.-]", "", body.path.split("?")[0])[:120] or "/"
        src, dev = clean_source(body.source), "mobile" if body.mobile else "desktop"
        rows = [("view", path, src, dev)] + ([("visitor", "", src, dev)] if body.new_visitor else [])
        for kind, pth, s_, d_ in rows:
            db.execute("INSERT INTO visits(day,kind,path,source,device,n) VALUES(?,?,?,?,?,1) "
                       "ON CONFLICT(day,kind,path,source,device) DO UPDATE SET n=n+1", (day, kind, pth, s_, d_))
        return Response(status_code=204)

    def save_quote(body: QuoteIn) -> tuple[str, list[str]]:
        names = [x.strip()[:60] for x in body.services if x.strip()][:20]
        qid = "Q-" + secrets.token_hex(3).upper()
        db.execute("INSERT INTO quotes(id,name,phone,email,city,services,notes,contact_pref,page,source,created)"
                   " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                   (qid, body.name.strip(), body.phone, body.email, body.city.strip(), ", ".join(names), body.notes.strip(),
                    body.contact_pref, body.page.strip(), clean_source(body.source), time.time()))
        return qid, names

    @app.post("/api/quotes")
    def create_quote(body: QuoteIn, request: Request):
        rate_limit(request)
        s = db.settings()
        qid, names = save_quote(body)
        L = MSG[body.lang]
        lines = [L["quote_hi"].format(biz=s["business_name"]), f"• {L['request']}: {qid}", f"• {L['name']}: {body.name.strip()}"]
        if body.city.strip():
            lines.append(f"• {L['city']}: {body.city.strip()}")
        if names:
            lines.append(f"• {L['needs']}: {', '.join(names)}")
        if body.notes.strip():
            lines.append(f"• {L['about_yard']}: {body.notes.strip()}")
        msg = "\n".join(lines)
        avisos.avisar(f"{avisos.t('quote')} {qid} · {body.name.strip()}",
                      "\n".join([f"{body.name.strip()} · {body.phone}", body.city.strip(), ", ".join(names), body.notes.strip(),
                                 f"({CONTACT.get(body.contact_pref, body.contact_pref)} · {avisos.t('via_web')})"]).replace("\n\n", "\n"),
                      str(request.base_url) + "admin", s.get("email", ""))
        return {"id": qid, "sms_url": sms_link(s["phone_display"], msg), "whatsapp_url": wa_link(s["whatsapp"], msg),
                "tel_url": tel_link(s["phone_display"])}

    # ---------------------------------------------------------- asistente de IA
    app.state.agent_client = None    # las pruebas ponen aquí un cliente falso
    api_client = {}

    def agent_client():
        if db.settings().get("agent_on", "1") == "0":   # el interruptor del panel apaga también el chat
            return None
        if app.state.agent_client is not None:
            return app.state.agent_client
        if not agente.activo():
            return None
        if "c" not in api_client:
            api_client["c"] = agente.cliente_api()
        return api_client["c"]

    def agent_tools(s: dict, body: ChatIn, cid: str, out: dict, base: str):
        def lote(x):
            return dict(package_id=x["package_id"] or None, size=x["size"], condition=x["condition"],
                        frequency=x["frequency"], addon_ids=x["addon_ids"])

        def run(name: str, x: dict) -> dict:
            try:
                if name == "get_price_estimate":
                    if not x["package_id"]:
                        raise ValueError("Choose a service from the list first.")
                    e = estimate(s, EstimateIn(**lote(x)))
                    return {**e, "text": estimate_text(e, s["currency_symbol"])}
                if name == "check_availability":
                    try:
                        d0 = max(date.fromisoformat(x["from_date"]), today()) if x["from_date"] else today()
                    except ValueError:
                        d0 = today()
                    days = [{"date": d["date"], "weekday": DAYS[date.fromisoformat(d["date"]).weekday()], "open_spots": d["remaining"]}
                            for d in day_info(s, d0, 60) if d["open"]][:10]
                    return {"open_days": days} if days else {"open_days": [], "note": "No open days in the next 60 days."}
                if name == "check_zip":
                    z = zips(s)
                    return {"zip": x["zip"], "served": (not z) or x["zip"].strip() in z}
                if name == "book_appointment":
                    if out["bookings"] >= 2:
                        raise ValueError("This chat already made two bookings. Ask the customer to call or text for more.")
                    b = BookingIn(**lote(x), name=x["name"], phone=x["phone"], email=x["email"], address=x["address"],
                                  zip=x["zip"], date=x["date"], contact_pref=x["contact_pref"], notes=x["notes"], lang=body.lang,
                                  source=clean_source("AI chat · " + (body.source or "Direct")))
                    bid, e, zip_ok, _ = save_booking(b, s)
                    out["bookings"] += 1
                    out["booking"] = {"id": bid, "date": b.date, "date_text": fmt_date(b.date, body.lang)}
                    db.execute("UPDATE agent_chats SET outcome=TRIM(outcome || ' ' || ?) WHERE id=?", (bid, cid))
                    notify_booking(s, bid, b, e, avisos.t("via_agent"), base)
                    return {"booking_id": bid, "date": b.date, "status": "pending: the owner will text or call to confirm",
                            "zip_in_area": zip_ok, "estimate": estimate_text(e, s["currency_symbol"]) if e else ""}
                if name == "message_owner":
                    q = QuoteIn(name=x["name"], phone=x["phone"], notes=f"{x['reason']}\n{x['summary']}"[:1000], lang=body.lang,
                                page="AI chat", source=clean_source("AI chat · " + (body.source or "Direct")))
                    qid, _ = save_quote(q)
                    db.execute("UPDATE agent_chats SET outcome=TRIM(outcome || ' ' || ?) WHERE id=?", (qid, cid))
                    avisos.avisar(f"{avisos.t('agent')} · {q.name.strip()}",
                                  f"{q.name.strip()} · {q.phone}\n{x['reason']}\n\n{x['summary']}\n({avisos.t('via_agent')} · {qid})",
                                  base + "admin", s.get("email", ""))
                    return {"ok": True, "request_id": qid}
            except HTTPException as err:
                raise ValueError(err.detail)
            except ValidationError as err:
                raise ValueError("; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in err.errors()))
            raise ValueError(f"Unknown tool {name}")
        return run

    @app.post("/api/chat")
    def chat(body: ChatIn, request: Request):
        client = agent_client()
        if client is None:
            raise HTTPException(404, "Chat is not available")
        rate_limit(request, limit=40, window=3600, key="chat:")
        s = db.settings()
        es = body.lang == "es"
        busy = (f"Disculpe, ahora no puedo responder. Llámenos o escríbanos al {s['phone_display']}." if es else
                f"Sorry, I can't answer right now. Please call or text us at {s['phone_display']}.")
        day = today().isoformat()
        with db.lock:
            used = db.one("SELECT n FROM agent_usage WHERE day=?", (day,))
            if used and used["n"] >= agente.MAX_DIA:
                return {"chat_id": body.chat_id, "reply": busy, "booking": None}
            db.execute("INSERT INTO agent_usage(day,n) VALUES(?,1) ON CONFLICT(day) DO UPDATE SET n=n+1", (day,))
        row = db.one("SELECT * FROM agent_chats WHERE id=?", (body.chat_id,)) if body.chat_id else None
        if not row:
            cid, hist, turns, now = "C-" + secrets.token_hex(8), [], 0, time.time()
            db.execute("INSERT INTO agent_chats(id,lang,created,updated) VALUES(?,?,?,?)", (cid, body.lang, now, now))
        else:
            cid, hist, turns = row["id"], json.loads(row["messages"]), row["turns"]
        if turns >= agente.MAX_TURNOS:
            return {"chat_id": cid, "reply": busy, "booking": None}
        system = agente.instrucciones(s, packages(), simple_rows("addons"), parse_est(s), simple_rows("faqs"),
                                      f"{fmt_date(today().isoformat())}, {today().year} ({today().isoformat()})")
        out = {"bookings": len([x for x in (row["outcome"] if row else "").split() if x.startswith("R-")]), "booking": None}
        try:
            text, new, use = agente.responder(client, system, hist + [{"role": "user", "content": body.message.strip()}],
                                              agent_tools(s, body, cid, out, str(request.base_url)))
        except Exception as err:   # la API falló o tardó: el cliente recibe el teléfono, la plática no se pierde
            log.warning("asistente: %s: %s", type(err).__name__, err)
            text, new, use = "", hist, {"in": 0, "out": 0}
        if text:
            db.execute("UPDATE agent_chats SET messages=?, turns=turns+1, tokens_in=tokens_in+?, tokens_out=tokens_out+?, updated=? "
                       "WHERE id=?", (json.dumps(new, ensure_ascii=False), use["in"], use["out"], time.time(), cid))
        else:
            db.execute("UPDATE agent_chats SET tokens_in=tokens_in+?, tokens_out=tokens_out+?, updated=? WHERE id=?",
                       (use["in"], use["out"], time.time(), cid))
        return {"chat_id": cid, "reply": text or busy, "booking": out["booking"]}

    @app.get("/privacy", include_in_schema=False)
    def privacy():
        s = db.settings()
        return render("privacy.html", f"Privacy Policy · {s['business_name']}", f"How {s['business_name']} uses your information.",
                      business_ld(s))

    # ---------------------------------------------------------- inicio de sesión del panel
    login_hits: dict[str, deque] = defaultdict(deque)

    @app.post("/api/admin/login")
    def admin_login(body: LoginIn, request: Request, response: Response):
        ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "?").split(",")[0].strip()
        q, now = login_hits[ip], time.time()
        while q and q[0] < now - 900:
            q.popleft()
        if len(q) >= 8:
            raise HTTPException(429, "Too many attempts. Try again in 15 minutes.")
        q.append(now)
        ok_user = hmac.compare_digest(body.username.strip().lower(), admin_user())
        ok_pass = bool(admin_password()) and hmac.compare_digest(body.password, admin_password())
        if not (ok_user and ok_pass):
            raise HTTPException(401, "Wrong username or password")
        secure = request.headers.get("x-forwarded-proto", request.url.scheme) == "https"
        response.set_cookie(SESSION_COOKIE, make_session(admin_user()), max_age=SESSION_DAYS * 86400, httponly=True,
                            samesite="strict", secure=secure, path="/")
        return {"ok": True}

    @app.post("/api/admin/logout")
    def admin_logout(response: Response):
        response.delete_cookie(SESSION_COOKIE, path="/")
        return {"ok": True}

    # ---------------------------------------------------------- administración
    admin = [Depends(require_admin)]

    @app.get("/api/admin/summary", dependencies=admin)
    def summary():
        t = today().isoformat()
        week = (today() + timedelta(days=7)).isoformat()
        month = t[:8] + "01"
        q = lambda sql, p=(): db.one(sql, p)["n"]
        return {
            "pending": q("SELECT COUNT(*) n FROM bookings WHERE status='pending'"),
            "today": q("SELECT COUNT(*) n FROM bookings WHERE status IN ('pending','confirmed') AND date=?", (t,)),
            "week": q("SELECT COUNT(*) n FROM bookings WHERE status IN ('pending','confirmed') AND date>=? AND date<?", (t, week)),
            "done_month": q("SELECT COUNT(*) n FROM bookings WHERE status='done' AND date>=?", (month,)),
            "revenue_month_cents": q("SELECT COALESCE(SUM(price_cents),0) n FROM bookings WHERE status='done' AND date>=?", (month,)),
            "pipeline_cents": q("SELECT COALESCE(SUM(COALESCE(price_cents,(estimate_low+estimate_high)/2)),0) n FROM bookings "
                                "WHERE status IN ('pending','confirmed') AND date>=?", (t,)),
            "new_quotes": q("SELECT COUNT(*) n FROM quotes WHERE status='new'"),
            "visitors_today": q("SELECT COALESCE(SUM(n),0) n FROM visits WHERE kind='visitor' AND day=?", (t,)),
            "recurring_leads": q("SELECT COUNT(*) n FROM bookings WHERE frequency NOT IN ('','One-time') AND status!='cancelled'"),
        }

    @app.get("/api/admin/visits", dependencies=admin)
    def visits_report(days: int = 30):
        days = max(1, min(days, 365))
        t = today()
        since = (t - timedelta(days=days - 1)).isoformat()
        q = lambda sql, p=(): db.all(sql, p)
        tot = lambda kind, d0: db.one("SELECT COALESCE(SUM(n),0) n FROM visits WHERE kind=? AND day>=?", (kind, d0))["n"]
        per_day = {r["day"]: r["n"] for r in q("SELECT day, SUM(n) n FROM visits WHERE kind='visitor' AND day>=? GROUP BY day", (since,))}
        day_list = [(t - timedelta(days=i)).isoformat() for i in range(days - 1, -1, -1)]
        leads = db.one("SELECT COUNT(*) n FROM quotes WHERE created>=?", (time.time() - days * 86400,))["n"] + \
            db.one("SELECT COUNT(*) n FROM bookings WHERE created>=?", (time.time() - days * 86400,))["n"]
        visitors = tot("visitor", since)
        return {
            "days": days,
            "visitors_today": tot("visitor", t.isoformat()),
            "visitors_7": tot("visitor", (t - timedelta(days=6)).isoformat()),
            "visitors": visitors, "views": tot("view", since), "leads": leads,
            "conversion_pct": round(100 * leads / visitors, 1) if visitors else 0,
            "per_day": [{"day": d, "n": per_day.get(d, 0)} for d in day_list],
            "sources": q("SELECT source, SUM(n) n FROM visits WHERE kind='visitor' AND day>=? GROUP BY source ORDER BY n DESC LIMIT 12", (since,)),
            "pages": q("SELECT path, SUM(n) n FROM visits WHERE kind='view' AND day>=? GROUP BY path ORDER BY n DESC LIMIT 12", (since,)),
            "devices": q("SELECT device, SUM(n) n FROM visits WHERE kind='visitor' AND day>=? GROUP BY device ORDER BY n DESC", (since,)),
        }

    @app.get("/api/admin/settings", dependencies=admin)
    def get_settings():
        return db.settings()

    @app.put("/api/admin/settings", dependencies=admin)
    def put_settings(body: dict):
        for k, v in body.items():
            if k not in DEFAULT_SETTINGS:
                continue
            if k == "content_es":
                d = v if isinstance(v, dict) else json.loads(v or "{}")
                if not isinstance(d, dict) or not all(isinstance(a, str) and isinstance(b, str) for a, b in d.items()):
                    raise HTTPException(400, "Spanish translations must be a JSON object of text → text")
                v = json.dumps(d, ensure_ascii=False)
                if len(v) > 300_000:
                    raise HTTPException(400, "Spanish translations are too long")
                db.execute("INSERT INTO settings(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, v))
                continue
            if k in EST_KEYS:
                rows = v if isinstance(v, list) else json.loads(v)
                if not isinstance(rows, list) or not rows or len(rows) > 20:
                    raise HTTPException(400, f"Invalid {k}")
                clean = []
                for r in rows:
                    m = r.get("mult")
                    if m in ("", None):
                        m = None
                    else:
                        m = float(m)
                        if not 0 < m <= 50:
                            raise HTTPException(400, "Multipliers must be between 0 and 50")
                    clean.append({"label": str(r.get("label", ""))[:80], "mult": m})
                v = json.dumps(clean, ensure_ascii=False)
            else:
                v = str(v).strip()[:8000 if k == "agent_instructions" else 2000]
            if k == "work_days" and not re.fullmatch(r"[0-6]{0,7}", v):
                raise HTTPException(400, "Invalid work days")
            if k in ("daily_capacity", "horizon_days", "min_notice_days", "est_range_pct") and not (v.isdigit() and int(v) <= 365):
                raise HTTPException(400, f"Invalid value for {k}")
            if k == "meta_pixel_id" and v and not re.fullmatch(r"\d{6,20}", v):
                raise HTTPException(400, "The Meta Pixel ID is only numbers (e.g. 123456789012345)")
            if k == "whatsapp":
                v = digits(v)
            if k == "agent_on":
                v = "1" if v in ("1", "true", "True", "on") else "0"
            db.execute("INSERT INTO settings(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, v))
        return db.settings()

    # paquetes
    def pkg_values(b: PackageIn, pid: int | None = None):
        return (b.name, b.description, b.price_cents, b.price_note,
                json.dumps([f for f in b.features if f.strip()], ensure_ascii=False),
                int(b.highlight), int(b.recurring), int(b.active), b.sort, json.dumps(clean_details(b.details), ensure_ascii=False),
                db.unique_slug(b.name, pid))

    @app.get("/api/admin/packages", dependencies=admin)
    def list_packages():
        return packages(active_only=False)

    @app.post("/api/admin/packages", dependencies=admin)
    def add_package(body: PackageIn):
        cur = db.execute("INSERT INTO packages(name,description,price_cents,price_note,features,highlight,recurring,active,sort,"
                         "details,slug) VALUES(?,?,?,?,?,?,?,?,?,?,?)", pkg_values(body))
        return {"id": cur.lastrowid}

    @app.put("/api/admin/packages/{pid}", dependencies=admin)
    def edit_package(pid: int, body: PackageIn):
        cur = db.execute("UPDATE packages SET name=?,description=?,price_cents=?,price_note=?,features=?,highlight=?,recurring=?,"
                         "active=?,sort=?,details=?,slug=? WHERE id=?", (*pkg_values(body, pid), pid))
        if not cur.rowcount:
            raise HTTPException(404, "Not found")
        return {"ok": True}

    @app.delete("/api/admin/packages/{pid}", dependencies=admin)
    def del_package(pid: int):
        db.execute("DELETE FROM packages WHERE id=?", (pid,))
        return {"ok": True}

    # add-ons, reseñas y preguntas frecuentes (CRUD genérico)
    def register_simple(kind: str, table: str, model):
        fields = list(model.model_fields)

        def values(b):
            d = b.model_dump()
            return tuple(int(d[f]) if isinstance(d[f], bool) else d[f] for f in fields)

        @app.get(f"/api/admin/{kind}", dependencies=admin, name=f"list_{kind}")
        def _list():
            return simple_rows(table, active_only=False)

        @app.post(f"/api/admin/{kind}", dependencies=admin, name=f"add_{kind}")
        def _add(body: model):  # type: ignore[valid-type]
            cur = db.execute(f"INSERT INTO {table}({','.join(fields)}) VALUES({','.join('?' * len(fields))})", values(body))
            return {"id": cur.lastrowid}

        @app.put(f"/api/admin/{kind}/{{rid}}", dependencies=admin, name=f"edit_{kind}")
        def _edit(rid: int, body: model):  # type: ignore[valid-type]
            cur = db.execute(f"UPDATE {table} SET {','.join(f + '=?' for f in fields)} WHERE id=?", (*values(body), rid))
            if not cur.rowcount:
                raise HTTPException(404, "Not found")
            return {"ok": True}

        @app.delete(f"/api/admin/{kind}/{{rid}}", dependencies=admin, name=f"del_{kind}")
        def _del(rid: int):
            db.execute(f"DELETE FROM {table} WHERE id=?", (rid,))
            return {"ok": True}

    for kind, (table, model, _j, _b) in SIMPLE.items():
        register_simple(kind, table, model)

    # fotos y videos
    @app.post("/api/admin/media", dependencies=admin)
    async def add_media(file: UploadFile | None = File(default=None), youtube_url: str = Form(default=""),
                        title: str = Form(default=""), package_id: str = Form(default=""), featured: bool = Form(default=False),
                        after_file: UploadFile | None = File(default=None), caption: str = Form(default="")):
        pid = int(package_id) if package_id.isdigit() else None
        if pid is not None and not db.one("SELECT 1 FROM packages WHERE id=?", (pid,)):
            raise HTTPException(400, "That service no longer exists")
        if youtube_url:
            vid = youtube_id(youtube_url)
            if not vid:
                raise HTTPException(400, "YouTube link not recognized")
            kind, src = "youtube", vid
        elif file and file.filename:
            ext = Path(file.filename).suffix.lower()
            if ext in PHOTO_EXT:
                kind, limit = "photo", MAX_PHOTO
            elif ext in VIDEO_EXT:
                kind, limit = "video", MAX_VIDEO
            else:
                raise HTTPException(400, "File type not allowed (photos: jpg, png, webp · videos: mp4, webm, mov)")
            src = secrets.token_hex(10) + ext
            path, size = uploads / src, 0
            with open(path, "wb") as f:
                while chunk := await file.read(1024 * 1024):
                    size += len(chunk)
                    if size > limit:
                        f.close()
                        path.unlink(missing_ok=True)
                        raise HTTPException(413, f"File too large (max {limit // 1024 // 1024} MB)")
                    f.write(chunk)
        else:
            raise HTTPException(400, "Upload a file or paste a YouTube link")
        after = ""
        if kind == "photo" and after_file and after_file.filename:
            ext2 = Path(after_file.filename).suffix.lower()
            if ext2 not in PHOTO_EXT:
                (uploads / src).unlink(missing_ok=True)
                raise HTTPException(400, "The 'after' file must be a photo")
            data = await after_file.read(MAX_PHOTO + 1)
            if len(data) > MAX_PHOTO:
                (uploads / src).unlink(missing_ok=True)
                raise HTTPException(413, "File too large (max 10 MB)")
            after = secrets.token_hex(10) + ext2
            (uploads / after).write_bytes(data)
        cur = db.execute("INSERT INTO media(kind,src,after_src,title,caption,package_id,featured,created) VALUES(?,?,?,?,?,?,?,?)",
                         (kind, src, after, title.strip()[:100], caption.strip()[:200], pid, int(featured), time.time()))
        return {"id": cur.lastrowid, "kind": kind}

    @app.patch("/api/admin/media/{mid}", dependencies=admin)
    def edit_media(mid: int, body: MediaPatch):
        fields = body.model_dump(exclude_unset=True)
        if fields.get("package_id") is not None and not db.one("SELECT 1 FROM packages WHERE id=?", (fields["package_id"],)):
            raise HTTPException(400, "That service no longer exists")
        if "featured" in fields:
            fields["featured"] = int(bool(fields["featured"]))
        if fields:
            db.execute(f"UPDATE media SET {', '.join(k + '=?' for k in fields)} WHERE id=?", (*fields.values(), mid))
        return {"ok": True}

    # imágenes del sitio: logo, foto de fondo de la portada y foto del encabezado del panel
    SITE_IMAGES = {"logo": ("logo_src", 5), "logo_dark": ("logo_dark_src", 5), "hero": ("hero_src", 12), "banner": ("banner_src", 12),
                   "hero_video": ("hero_video_src", 20),
                   "why": ("why_src", 12), "local": ("local_src", 12), "cta": ("cta_src", 12)}
    SECTION_IMAGES = {"why", "local", "cta"}

    async def save_site_image(kind: str, file: UploadFile):
        key, max_mb = SITE_IMAGES[kind]
        ext = Path(file.filename or "").suffix.lower()
        if kind == "hero_video":
            if ext not in {".mp4", ".webm"}:
                raise HTTPException(400, "Video must be an MP4 or WEBM file")
        elif ext not in PHOTO_EXT:
            raise HTTPException(400, "Image must be a PNG, JPG or WEBP file")
        data = await file.read(max_mb * 1024 * 1024 + 1)
        if len(data) > max_mb * 1024 * 1024:
            raise HTTPException(413, f"Image too large (max {max_mb} MB)")
        old = db.settings().get(key)
        src = f"{kind}_" + secrets.token_hex(6) + ext
        (uploads / src).write_bytes(data)
        db.execute("INSERT INTO settings(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (key, src))
        if old:
            (uploads / Path(old).name).unlink(missing_ok=True)
        return {f"{kind}_url": f"/media/{src}"}

    def remove_site_image(kind: str):
        key = SITE_IMAGES[kind][0]
        old = db.settings().get(key)
        db.execute("UPDATE settings SET v='' WHERE k=?", (key,))
        if old:
            (uploads / Path(old).name).unlink(missing_ok=True)
        return {"ok": True}

    @app.post("/api/admin/logo", dependencies=admin)
    async def upload_logo(file: UploadFile = File(...)):
        return await save_site_image("logo", file)

    @app.delete("/api/admin/logo", dependencies=admin)
    def delete_logo():
        return remove_site_image("logo")

    @app.post("/api/admin/logo-dark", dependencies=admin)
    async def upload_logo_dark(file: UploadFile = File(...)):
        return await save_site_image("logo_dark", file)

    @app.delete("/api/admin/logo-dark", dependencies=admin)
    def delete_logo_dark():
        return remove_site_image("logo_dark")

    # fotos de secciones de la portada: why (por qué elegirnos), local (conocimiento local), cta (banda final)
    @app.post("/api/admin/site-image/{kind}", dependencies=admin)
    async def upload_section_image(kind: str, file: UploadFile = File(...)):
        if kind not in SECTION_IMAGES:
            raise HTTPException(404, "Unknown image")
        return await save_site_image(kind, file)

    @app.delete("/api/admin/site-image/{kind}", dependencies=admin)
    def delete_section_image(kind: str):
        if kind not in SECTION_IMAGES:
            raise HTTPException(404, "Unknown image")
        return remove_site_image(kind)

    @app.post("/api/admin/hero", dependencies=admin)
    async def upload_hero(file: UploadFile = File(...)):
        return await save_site_image("hero", file)

    @app.delete("/api/admin/hero", dependencies=admin)
    def delete_hero():
        return remove_site_image("hero")

    @app.post("/api/admin/hero-video", dependencies=admin)
    async def upload_hero_video(file: UploadFile = File(...)):
        return await save_site_image("hero_video", file)

    @app.delete("/api/admin/hero-video", dependencies=admin)
    def delete_hero_video():
        return remove_site_image("hero_video")

    @app.post("/api/admin/banner", dependencies=admin)
    async def upload_banner(file: UploadFile = File(...)):
        return await save_site_image("banner", file)

    @app.delete("/api/admin/banner", dependencies=admin)
    def delete_banner():
        return remove_site_image("banner")

    @app.delete("/api/admin/media/{mid}", dependencies=admin)
    def del_media(mid: int):
        m = db.one("SELECT * FROM media WHERE id=?", (mid,))
        if m:
            db.execute("DELETE FROM media WHERE id=?", (mid,))
            if m["kind"] != "youtube":
                (uploads / Path(m["src"]).name).unlink(missing_ok=True)
            if m.get("after_src"):
                (uploads / Path(m["after_src"]).name).unlink(missing_ok=True)
        return {"ok": True}

    # reservas
    def decorate(s: dict, b: dict) -> dict:
        b["date_text"] = fmt_date(b["date"])
        b["contact_text"] = CONTACT.get(b["contact_pref"], b["contact_pref"])
        msg = client_message(s, b)
        b["wa_client"] = wa_link(b["phone"], msg)
        b["sms_client"] = sms_link(b["phone"], msg)
        b["tel_client"] = tel_link(b["phone"])
        b["review_client"] = sms_link(b["phone"], review_message(s, b)) if s["google_review_url"] else ""
        b["photo_urls"] = [f"/api/admin/bookings/{b['id']}/photos/{n}" for n in (b.get("photos") or "").split(",") if n]
        b.pop("photo_token", None)
        return b

    def review_message(s: dict, b: dict) -> str:
        return (f"Hi {b['name']}, thanks again for choosing {s['business_name']}! Would you mind leaving us a quick "
                f"Google review? It really helps a small business: {s['google_review_url']}")

    def client_message(s: dict, b: dict) -> str:
        sym = s["currency_symbol"]
        if b["status"] == "confirmed":
            txt = (f"Hi {b['name']}, you're all set! Your {b['package_name'] or 'lawn care'} service is confirmed "
                   f"for {fmt_date(b['date'])} at {b['address']}. Booking {b['id']}. — {s['business_name']}")
        elif b["status"] == "done":
            txt = f"Hi {b['name']}, your yard is done! Thank you for choosing {s['business_name']}."
            if s["google_review_url"]:
                txt += f" If you're happy with the work, a quick Google review would mean a lot: {s['google_review_url']}"
        elif b["status"] == "cancelled":
            txt = f"Hi {b['name']}, your booking {b['id']} for {fmt_date(b['date'])} has been cancelled. Text us anytime to reschedule."
        else:
            txt = (f"Hi {b['name']}, thanks for your request {b['id']} for {fmt_date(b['date'])}! "
                   f"We'll confirm your appointment and final price shortly.")
        if b.get("price_cents") and b["status"] in ("pending", "confirmed"):
            txt += f" Price: {money(b['price_cents'], sym)}."
        return txt

    @app.get("/api/admin/bookings", dependencies=admin)
    def list_bookings(status: str = "", upcoming: bool = False):
        sql, p = "SELECT * FROM bookings WHERE 1=1", []
        if status in STATUSES:
            sql += " AND status=?"
            p.append(status)
        if upcoming:
            sql += " AND date>=?"
            p.append(today().isoformat())
        sql += " ORDER BY date, created" if upcoming else " ORDER BY created DESC"
        s = db.settings()
        return [decorate(s, r) for r in db.all(sql + " LIMIT 300", p)]

    @app.get("/api/admin/bookings/{bid}/photos/{name}", dependencies=admin)
    def booking_photo(bid: str, name: str):
        b = db.one("SELECT photos FROM bookings WHERE id=?", (bid,))
        if not b or name not in b["photos"].split(","):
            raise HTTPException(404, "Photo not found")
        return FileResponse(private / name, headers={"Cache-Control": "private, max-age=86400"})

    @app.patch("/api/admin/bookings/{bid}", dependencies=admin)
    def edit_booking(bid: str, body: BookingPatch):
        if not db.one("SELECT 1 FROM bookings WHERE id=?", (bid,)):
            raise HTTPException(404, "Booking not found")
        fields = body.model_dump(exclude_none=True)
        if "date" in fields:
            date.fromisoformat(fields["date"])
        if fields:
            db.execute(f"UPDATE bookings SET {', '.join(k + '=?' for k in fields)} WHERE id=?", (*fields.values(), bid))
        return decorate(db.settings(), db.one("SELECT * FROM bookings WHERE id=?", (bid,)))

    # solicitudes de cotización
    def decorate_quote(s: dict, r: dict) -> dict:
        r["contact_text"] = CONTACT.get(r["contact_pref"], r["contact_pref"])
        msg = f"Hi {r['name']}, this is {s['business_name']} about your free quote request {r['id']}."
        r["sms_client"], r["wa_client"], r["tel_client"] = sms_link(r["phone"], msg), wa_link(r["phone"], msg), tel_link(r["phone"])
        return r

    @app.get("/api/admin/chats", dependencies=admin)
    def admin_chats(limit: int = 50):
        rows = db.all("SELECT * FROM agent_chats WHERE turns>0 ORDER BY updated DESC LIMIT ?", (max(1, min(limit, 200)),))
        for r in rows:
            lines = []
            for m in json.loads(r.pop("messages")):
                c = m["content"]
                if isinstance(c, str):
                    lines.append({"role": m["role"], "text": c})
                else:
                    t = "\n".join(b.get("text", "") for b in c if b.get("type") == "text").strip()
                    if t:
                        lines.append({"role": m["role"], "text": t})
            r["transcript"] = lines
        return {"enabled": agent_client() is not None, "notify": avisos.canales(db.settings().get("email", "")), "chats": rows}

    @app.get("/api/admin/quotes", dependencies=admin)
    def list_quotes(status: str = ""):
        s = db.settings()
        rows = db.all("SELECT * FROM quotes" + (" WHERE status=?" if status else "") + " ORDER BY created DESC, rowid DESC LIMIT 300",
                      (status,) if status else ())
        return [decorate_quote(s, r) for r in rows]

    @app.patch("/api/admin/quotes/{qid}", dependencies=admin)
    def edit_quote(qid: str, body: QuotePatch):
        fields = body.model_dump(exclude_none=True)
        if not db.one("SELECT 1 FROM quotes WHERE id=?", (qid,)):
            raise HTTPException(404, "Not found")
        if fields:
            db.execute(f"UPDATE quotes SET {', '.join(k + '=?' for k in fields)} WHERE id=?", (*fields.values(), qid))
        return decorate_quote(db.settings(), db.one("SELECT * FROM quotes WHERE id=?", (qid,)))

    # días
    @app.get("/api/admin/days", dependencies=admin)
    def admin_days(start: str | None = None, days: int = 42):
        return day_info(db.settings(), date.fromisoformat(start) if start else today(), max(1, min(days, 120)))

    @app.put("/api/admin/days/{d}", dependencies=admin)
    def set_day(d: str, body: DayIn):
        date.fromisoformat(d)
        db.execute("INSERT INTO day_overrides(date,capacity,note) VALUES(?,?,?) ON CONFLICT(date) DO UPDATE "
                   "SET capacity=excluded.capacity, note=excluded.note", (d, body.capacity, body.note))
        return {"ok": True}

    @app.delete("/api/admin/days/{d}", dependencies=admin)
    def reset_day(d: str):
        db.execute("DELETE FROM day_overrides WHERE date=?", (d,))
        return {"ok": True}

    # agente de WhatsApp (solo contesta si el servidor tiene sus claves en el .env)
    from types import SimpleNamespace
    from . import agente_wa
    agente_wa.setup(app, db, SimpleNamespace(
        estimate=estimate, estimate_text=estimate_text, day_info=day_info, packages=packages, simple_rows=simple_rows,
        save_booking=save_booking, save_quote=save_quote, admin=admin, today=today, zips=zips, fmt_date=fmt_date, BookingIn=BookingIn, QuoteIn=QuoteIn, EstimateIn=EstimateIn))
    return app


app = create_app()
