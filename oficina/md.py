"""Markdown mínimo para mostrar las guías de operacion/ dentro del panel (sin dependencias).
Soporta: títulos, párrafos, listas (con casillas), tablas, bloques de código, citas, negritas, código y enlaces.
Todo el texto se escapa antes de dar formato."""
import html
import posixpath
import re


def _inline(t: str) -> str:
    t = html.escape(t, quote=False)
    codes = []
    t = re.sub(r"`([^`]+)`", lambda m: codes.append(m.group(1)) or f"\x00{len(codes) - 1}\x00", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<i>\1</i>", t)

    def link(m):
        txt, href = m.group(1), m.group(2)
        if href.startswith(("http://", "https://")):
            return f'<a href="{html.escape(href)}" target="_blank" rel="noopener">{txt}</a>'
        if ".md" in href:   # enlaces entre guías de operacion/
            ruta, _, ancla = href.partition("#")
            dest = posixpath.normpath(posixpath.join(_ACTUAL.get("base", ""), ruta))
            if dest.startswith("..") or not dest.endswith(".md"):
                return txt
            dest = dest[:-3]
            if dest.endswith("README"):
                dest = dest[:-6].rstrip("/") or "README"
            return f'<a href="/guias/{html.escape(dest)}{"#" + html.escape(ancla) if ancla else ""}">{txt}</a>'
        if href.endswith("/") and not href.startswith(".."):
            dest = posixpath.normpath(posixpath.join(_ACTUAL.get("base", ""), href))
            return f'<a href="/guias/{html.escape(dest)}">{txt}</a>'
        if href.startswith("#"):
            return f'<a href="{html.escape(href)}">{txt}</a>'
        return txt
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, t)
    return re.sub(r"\x00(\d+)\x00", lambda m: f"<code>{codes[int(m.group(1))]}</code>", t)


_ACTUAL = {}


def _slug(t):
    t = re.sub(r"[^\w\s-]", "", t.lower(), flags=re.UNICODE)
    return re.sub(r"\s+", "-", t.strip())


def render(texto: str, base: str = "") -> str:
    """base: carpeta de la guía dentro de operacion/ ("" o "servicios"), para resolver enlaces."""
    _ACTUAL["base"] = base
    out, lines, i = [], texto.split("\n"), 0
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if s.startswith("```"):
            buf = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            out.append("<pre><code>" + html.escape("\n".join(buf)) + "</code></pre>")
            i += 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", s)
        if m:
            n = len(m.group(1))
            out.append(f'<h{n} id="{_slug(m.group(2))}">{_inline(m.group(2))}</h{n}>')
            i += 1
            continue
        if s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[1:] if not all(re.fullmatch(r":?-+:?", c or "-") for c in r)]
            out.append('<div class="tabla"><table><thead><tr>' + "".join(f"<th>{_inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in body) + "</tbody></table></div>")
            continue
        if re.match(r"^([-*]|\d+\.)\s+", s):
            ordered = bool(re.match(r"^\d+\.", s))
            items = []
            while i < len(lines) and (re.match(r"^\s*([-*]|\d+\.)\s+", lines[i]) or (lines[i].startswith("   ") and lines[i].strip() and items)):
                cur = lines[i]
                if re.match(r"^\s*([-*]|\d+\.)\s+", cur) and not cur.startswith("   "):
                    items.append(re.sub(r"^\s*([-*]|\d+\.)\s+", "", cur))
                elif items:
                    items[-1] += "\n" + cur.strip()
                i += 1
            tag = "ol" if ordered else "ul"
            li = []
            for it in items:
                first, *rest = it.split("\n")
                box = re.match(r"^\[( |x)\]\s+(.*)", first)
                txt = (f'<span class="box{" on" if box.group(1) == "x" else ""}"></span>' + _inline(box.group(2))) if box else _inline(first)
                extra = "".join(f"<br>{_inline(r.lstrip('-* '))}" for r in rest if not r.startswith("```"))
                li.append(f"<li>{txt}{extra}</li>")
            out.append(f"<{tag}>{''.join(li)}</{tag}>")
            continue
        if s.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip()[1:].strip())
                i += 1
            out.append("<blockquote>" + _inline(" ".join(buf)) + "</blockquote>")
            continue
        if s == "---":
            out.append("<hr>")
            i += 1
            continue
        if not s:
            i += 1
            continue
        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||```|>|[-*]\s|\d+\.\s|---$)", lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        out.append("<p>" + _inline(" ".join(buf)) + "</p>")
    return "\n".join(out)


def pasos(texto: str) -> list[str]:
    """Saca la lista de tareas de una guía de servicio: los pasos numerados de '## Paso a paso…'
    (si un paso termina en ':' y trae sub-puntos, cada sub-punto es una tarea) y las casillas '- [ ]'
    de cualquier sección. Sirve para crear el checklist de un cliente."""
    items, seccion, en_codigo = [], "", False   # items: [tipo, texto, sangría]
    for ln in texto.split("\n"):
        s = ln.strip()
        if s.startswith("```"):
            en_codigo = not en_codigo
            continue
        if en_codigo:
            continue
        if s.startswith("## "):
            seccion = s[3:].lower()
            continue
        sangria = len(ln) - len(ln.lstrip())
        m_num = re.match(r"^(\d+)\.\s+(.*)", s)
        m_box = re.match(r"^-\s+\[ \]\s+(.*)", s)
        m_sub = re.match(r"^[-*]\s+(.*)", s)
        if m_num and sangria == 0 and seccion.startswith("paso a paso"):
            items.append(["paso", m_num.group(2), 0])
        elif m_box:
            items.append(["caja", m_box.group(1), sangria])
        elif (m_sub and sangria > 0 and items and items[-1][0] in ("paso", "sub")
              and _plano((items[-1] if items[-1][0] == "paso" else items[-1][3])[1]).endswith(":")):
            padre = items[-1] if items[-1][0] == "paso" else items[-1][3]
            items.append(["sub", _plano(padre[1]).rstrip(":") + ": " + m_sub.group(1), sangria, padre])
        elif s and sangria > 0 and items and not m_num:
            items[-1][1] += " " + re.sub(r"^[-*]\s+", "", s)   # continuación o sub-punto del paso anterior
        elif not s:
            continue
    out = []
    for it in items:
        if it[0] == "paso" and any(x[0] == "sub" and x[3] is it for x in items if len(x) > 3):
            continue                          # el paso se reparte en sus sub-puntos
        out.append(_plano(it[1]))
    return [t for t in out if t]


def _plano(t: str) -> str:
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    t = t.replace("**", "").replace("`", "")
    return t.strip()[:300]
