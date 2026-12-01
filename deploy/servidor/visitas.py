#!/usr/bin/env python3
"""
visitas.py — cuántas PERSONAS visitaron una página de cliente (sin robots ni ataques).

Uso en el servidor:
    python3 /root/sitios-clientes/deploy/servidor/visitas.py didialiado        # últimos 7 días
    python3 /root/sitios-clientes/deploy/servidor/visitas.py bigs 30           # últimos 30 días

Lee /var/log/nginx/sitio-<SLUG>.access.log (y sus copias rotadas .1, .2.gz, ...).
Solo lee: no cambia nada. No guarda ni muestra IPs completas.

Tus propias visitas no se cuentan si pones tus IPs (una por línea, o el inicio, ej. 200.68.162.)
en /etc/sitios/ips-propias.txt. Para agregar la IP desde la que estás conectado ahora:
    echo "${SSH_CLIENT%% *}" >> /etc/sitios/ips-propias.txt
"""
import glob, gzip, re, sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

LINEA = re.compile(r'(?P<ip>\S+) \S+ \S+ \[(?P<t>[^\]]+)\] "(?P<m>\S+) (?P<path>\S+)[^"]*" '
                   r'(?P<st>\d{3}) \S+ "(?P<ref>[^"]*)" "(?P<ua>[^"]*)"')
ROBOT = re.compile(r'bot|crawl|spider|slurp|curl|wget|python|go-http|java|okhttp|scan|httpclient|'
                   r'headless|lighthouse|facebookexternalhit|whatsapp|preview|monitor|uptime|zgrab|'
                   r'masscan|nmap|nikto|sqlmap|let.?s ?encrypt|acme|certbot|censys|expanse|shodan|^-?$', re.I)
ESTATICO = re.compile(r'\.(css|js|png|jpe?g|gif|webp|svg|ico|woff2?|ttf|mp4|webm|map|txt|xml|json)$', re.I)
SOSPECHOSO = re.compile(r'(/\.well-known/|\.env|\.git|wp-|xmlrpc|phpmyadmin|\.php|config|backup|\.sql|/admin)', re.I)


def lineas(slug):
    base = f"/var/log/nginx/sitio-{slug}.access.log"
    archivos = sorted(glob.glob(base + "*"), reverse=True)
    if not archivos:
        sys.exit(f"No hay registro en {base}. ¿El SLUG es correcto? (ej. didialiado, bigs)")
    for f in archivos:
        abrir = gzip.open if f.endswith(".gz") else open
        with abrir(f, "rt", errors="replace") as fh:
            yield from fh


def dominios_propios(slug):
    """Dominios de la página (server_name de su nginx) para no contarla como 'origen'."""
    try:
        txt = open(f"/etc/nginx/sites-available/sitio-{slug}.conf").read()
    except OSError:
        return set()
    doms = set()
    for m in re.finditer(r"server_name\s+([^;]+);", txt):
        doms.update(d.removeprefix("www.") for d in m.group(1).split())
    return doms


def ips_propias():
    try:
        return tuple(l.split("#")[0].strip() for l in open("/etc/sitios/ips-propias.txt") if l.split("#")[0].strip())
    except OSError:
        return ()


def dispositivo(ua):
    u = ua.lower()
    if "ipad" in u or "tablet" in u:
        return "Tableta"
    if "mobi" in u or "android" in u or "iphone" in u:
        return "Celular"
    return "Computadora"


def origen(ref, propios):
    if not ref or ref == "-":
        return "Directo / WhatsApp / app"
    host = (urlparse(ref).hostname or "").lower().removeprefix("www.").removeprefix("m.").removeprefix("l.").removeprefix("lm.")
    if not host or any(host == d or host.endswith("." + d) for d in propios):
        return None
    for nombre, clave in (("Google", "google."), ("Facebook", "facebook."), ("Instagram", "instagram."),
                          ("WhatsApp", "whatsapp."), ("TikTok", "tiktok."), ("Bing", "bing.")):
        if clave in host:
            return nombre
    return host


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    slug = sys.argv[1]
    dias = int(sys.argv[2]) if len(sys.argv) > 2 else 7
    desde = datetime.now(timezone.utc) - timedelta(days=dias)

    por_dia = defaultdict(set)          # día -> visitantes únicos (ip+navegador)
    vistas = Counter()                  # día -> páginas vistas
    disp, orig, paginas = Counter(), Counter(), Counter()
    vistos, robots, ataques = set(), 0, 0
    confirmados = set()               # quienes pidieron /v.gif (solo un navegador con JavaScript lo hace)
    propios = dominios_propios(slug)
    mias, propias_n = ips_propias(), 0

    for ln in lineas(slug):
        m = LINEA.match(ln)
        if not m:
            continue
        try:
            t = datetime.strptime(m["t"], "%d/%b/%Y:%H:%M:%S %z")
        except ValueError:
            continue
        if t < desde:
            continue
        path, ua, st = m["path"], m["ua"], m["st"]
        if mias and m["ip"].startswith(mias):
            propias_n += 1
            continue
        if path.startswith("/v.gif"):
            if not ROBOT.search(ua):
                confirmados.add((m["ip"], ua))
            continue
        if SOSPECHOSO.search(path):
            ataques += 1
            continue
        if ROBOT.search(ua):
            robots += 1
            continue
        if m["m"] != "GET" or st not in ("200", "304") or ESTATICO.search(path.split("?")[0]):
            continue
        quien = (m["ip"], ua)
        dia = t.astimezone().strftime("%Y-%m-%d")
        por_dia[dia].add(quien)
        vistas[dia] += 1
        paginas[path.split("?")[0]] += 1
        if quien not in vistos:
            vistos.add(quien)
            disp[dispositivo(ua)] += 1
            o = origen(m["ref"], propios)
            if o:
                orig[o] += 1

    print("=" * 60)
    print(f"  VISITAS de '{slug}' · últimos {dias} días")
    print("=" * 60)
    if not vistos:
        print("  Todavía no hay visitas de personas en este periodo.")
    else:
        if confirmados:
            print(f"  Personas confirmadas (navegador real): {len(confirmados)}")
            print(f"  Visitantes sin confirmar (pueden incluir robots disfrazados): {len(vistos)}")
        else:
            print(f"  Visitantes: {len(vistos)}   ·   Páginas vistas: {sum(vistas.values())}")
            print("  OJO: sin el contador de la página no se puede separar a personas de robots disfrazados.")
        print("\n  Por día (personas · páginas vistas):")
        for d in sorted(por_dia):
            barra = "█" * min(len(por_dia[d]), 40)
            print(f"   {d}  {len(por_dia[d]):>4} · {vistas[d]:>4}  {barra}")
        print("\n  Desde dónde llegaron:")
        for o, n in orig.most_common(6):
            print(f"   {n:>4}  {o}")
        print("\n  Dispositivo:")
        for o, n in disp.most_common():
            print(f"   {n:>4}  {o}  ({100*n//len(vistos)}%)")
        if len(paginas) > 1:
            print("\n  Páginas más vistas:")
            for p, n in paginas.most_common(5):
                print(f"   {n:>4}  {p}")
    print(f"\n  (No se cuentan: {robots} visitas de robots, {ataques} intentos sospechosos y {propias_n} tuyas)")
    print("=" * 60)


if __name__ == "__main__":
    main()
