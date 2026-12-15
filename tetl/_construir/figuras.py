# Figuras animadas de los servicios (SVG + CSS, sin librerías).
# Cada figura tiene capas con profundidad (.d1, .d2, .d3) que se mueven con el dedo o el mouse.

def _grad(p):
    return f'''<defs>
<linearGradient id="{p}cu" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F6DCC8"/><stop offset=".45" stop-color="#D19C7E"/><stop offset="1" stop-color="#7A4A35"/></linearGradient>
<linearGradient id="{p}cu2" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#B57A5E"/><stop offset="1" stop-color="#F1CDB4"/></linearGradient>
<linearGradient id="{p}iv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FBF6F1"/><stop offset="1" stop-color="#D9CEC4"/></linearGradient>
<linearGradient id="{p}ivs" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#C9BDB2"/><stop offset="1" stop-color="#EFE6DE"/></linearGradient>
<linearGradient id="{p}dk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3A3431"/><stop offset="1" stop-color="#1B1816"/></linearGradient>
<linearGradient id="{p}gl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#4A423E" stop-opacity=".9"/><stop offset="1" stop-color="#211D1B" stop-opacity=".95"/></linearGradient>
<radialGradient id="{p}orb" cx=".36" cy=".32" r=".75"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".55" stop-color="#EDE4DC"/><stop offset="1" stop-color="#A89A8F"/></radialGradient>
<radialGradient id="{p}glow"><stop offset="0" stop-color="#E7AE8D" stop-opacity=".55"/><stop offset="1" stop-color="#E7AE8D" stop-opacity="0"/></radialGradient>
<filter id="{p}sh" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="8"/></filter>
</defs>'''

def _box(cx, y, w, h, top, left, right, cls=''):
    """Caja isométrica: centro x, y de la punta superior, medio ancho w, alto h."""
    t = f'{cx},{y} {cx+w},{y+w/2} {cx},{y+w} {cx-w},{y+w/2}'
    l = f'{cx-w},{y+w/2} {cx},{y+w} {cx},{y+w+h} {cx-w},{y+w/2+h}'
    r = f'{cx+w},{y+w/2} {cx},{y+w} {cx},{y+w+h} {cx+w},{y+w/2+h}'
    c = f' class="{cls}"' if cls else ''
    return f'<g{c}><polygon points="{l}" fill="{left}"/><polygon points="{r}" fill="{right}"/><polygon points="{t}" fill="{top}"/></g>'

ISO = 'matrix(.866 .5 -.866 .5 {x} {y})'  # plano acostado


def web():
    p = 'fw'
    iso = lambda x, y: ISO.format(x=x, y=y)
    lines = ''.join(f'<rect x="18" y="{60+i*22}" width="{[84,64,76][i]}" height="7" rx="3.5" fill="#8E847C" opacity=".55"/>' for i in range(3))
    return f'''<svg viewBox="0 0 400 400" class="fig" aria-hidden="true">{_grad(p)}
<ellipse cx="200" cy="318" rx="120" ry="34" fill="#000" opacity=".45" filter="url(#{p}sh)"/>
<g class="d1"><g transform="{iso(200,170)}">
  <rect x="-70" y="-120" width="140" height="240" rx="22" fill="url(#{p}dk)" stroke="#5A504A" stroke-width="3"/>
  <rect x="-60" y="-110" width="120" height="220" rx="16" fill="#141210"/>
</g></g>
<g class="d2"><g class="bob b1"><g transform="{iso(206,132)}">
  <rect x="-56" y="-100" width="112" height="190" rx="14" fill="url(#{p}gl)" stroke="#6B5F57" stroke-width="1.5"/>
  <g transform="translate(-56 -100)">{lines}<rect x="18" y="140" width="76" height="24" rx="12" fill="url(#{p}cu)" class="pulse"/></g>
</g></g></g>
<g class="d3"><g class="bob b2"><g transform="{iso(214,86)}">
  <rect x="-50" y="-96" width="100" height="40" rx="12" fill="url(#{p}cu)"/>
  <circle cx="-30" cy="-76" r="10" fill="#FBF1EA"/><rect x="-14" y="-80" width="48" height="8" rx="4" fill="#FBF1EA" opacity=".8"/>
</g></g></g>
<g class="d3"><g class="bob b3"><g transform="translate(270 238)">
  <rect x="-44" y="-15" width="88" height="30" rx="15" fill="url(#{p}cu)"/>
  <text x="0" y="5" text-anchor="middle" font-size="13" font-weight="600" fill="#2A1C15" font-family="Inter Tight,system-ui,sans-serif">WhatsApp</text>
  <circle class="ripple" cx="0" cy="0" r="18" fill="none" stroke="#F1CDB4" stroke-width="2"/>
</g></g></g>
</svg>'''


def admin():
    p = 'fa'
    vp = 'matrix(.94 .26 0 1 {x} {y})'
    rows = ''
    for i in range(3):
        y = 70 + i * 46
        rows += (f'<rect x="22" y="{y}" width="22" height="22" rx="6" fill="#2B2623" stroke="#6E625A"/>'
                 f'<path class="tick t{i}" d="M27 {y+11} l5 5 l9 -10" fill="none" stroke="#E8B898" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'
                 f'<rect x="56" y="{y+4}" width="{[120,96,132][i]}" height="7" rx="3.5" fill="#8E847C" opacity=".6"/>'
                 f'<rect x="56" y="{y+15}" width="{[70,88,52][i]}" height="5" rx="2.5" fill="#8E847C" opacity=".3"/>')
    teeth = ''.join(f'<rect x="-7" y="-46" width="14" height="16" rx="3" transform="rotate({a})" fill="url(#{p}cu)"/>' for a in range(0, 360, 45))
    return f'''<svg viewBox="0 0 400 400" class="fig" aria-hidden="true">{_grad(p)}
<ellipse cx="190" cy="330" rx="130" ry="30" fill="#000" opacity=".45" filter="url(#{p}sh)"/>
<g class="d1"><g class="bob b1"><g transform="{vp.format(x=70,y=78)}">
  <rect x="0" y="0" width="230" height="230" rx="16" fill="url(#{p}gl)" stroke="#6B5F57" stroke-width="1.5"/>
  <rect x="0" y="0" width="230" height="40" rx="16" fill="#2F2A27"/><rect x="0" y="24" width="230" height="16" fill="#2F2A27"/>
  <circle cx="22" cy="20" r="5" fill="#D19C7E"/><circle cx="38" cy="20" r="5" fill="#6E625A"/><circle cx="54" cy="20" r="5" fill="#6E625A"/>
  {rows}
  <rect x="22" y="206" width="186" height="6" rx="3" fill="#2B2623"/><rect class="bar" x="22" y="206" width="186" height="6" rx="3" fill="url(#{p}cu2)"/>
</g></g></g>
<g class="d3"><g class="bob b2"><g transform="translate(300 104)">
  <circle r="58" fill="url(#{p}glow)"/>
  <g class="spin">{teeth}<circle r="34" fill="url(#{p}cu)"/><circle r="13" fill="#1E1A18"/></g>
</g></g></g>
<g class="d2"><g class="bob b3"><g transform="translate(318 262)">
  <circle r="30" fill="url(#{p}orb)"/>
  <g class="spin rev"><path d="M-14 -4 a15 15 0 0 1 27 -4" fill="none" stroke="#B57A5E" stroke-width="4" stroke-linecap="round"/><path d="M14 4 a15 15 0 0 1 -27 4" fill="none" stroke="#B57A5E" stroke-width="4" stroke-linecap="round"/></g>
</g></g></g>
</svg>'''


def tzanix():
    p = 'ft'
    boxes = ''
    for i in range(3):
        y = 168 - i * 52
        boxes += _box(200, y, 62, 44, f'url(#{p}iv)', '#CFC4BA', '#E9E0D8')
        for k in range(3):
            boxes += f'<circle class="led l{(i+k)%3}" cx="{214+k*12}" cy="{y+62+12+k*6+10}" r="3.2" fill="#E07B4F"/>'
    shield = 'M200 52 L300 92 L300 196 C300 262 254 300 200 324 C146 300 100 262 100 196 L100 92 Z'
    atk = ''.join(f'<circle class="atk a{i}" r="5" fill="#E0663C"/>' for i in range(4))
    return f'''<svg viewBox="0 0 400 400" class="fig" aria-hidden="true">{_grad(p)}
<ellipse cx="200" cy="340" rx="110" ry="24" fill="#000" opacity=".5" filter="url(#{p}sh)"/>
<g class="d1"><path d="{shield}" fill="#C98F72" opacity=".08"/><path class="shield" d="{shield}" fill="none" stroke="url(#{p}cu)" stroke-width="3"/></g>
<g class="d2"><g class="bob b1">{boxes}</g></g>
<g class="d3">{atk}<circle class="hit" cx="200" cy="52" r="10" fill="none" stroke="#F1CDB4" stroke-width="2"/></g>
</svg>'''


def ads():
    p = 'fp'
    cols = ''
    for i, (h, x) in enumerate([(50, 150), (86, 200), (130, 250)]):
        base = 290 - (x - 150) * .42
        cols += f'<g class="col c{i}">' + _box(x, base - h, 22, h, f'url(#{p}cu)', '#8E5A42', '#C98F72') + '</g>'
    return f'''<svg viewBox="0 0 400 400" class="fig" aria-hidden="true">{_grad(p)}
<ellipse cx="205" cy="318" rx="130" ry="30" fill="#000" opacity=".45" filter="url(#{p}sh)"/>
<g class="d1"><g transform="{ISO.format(x=205,y=240)}"><rect x="-90" y="-90" width="180" height="180" rx="18" fill="url(#{p}dk)" stroke="#5A504A" stroke-width="2"/>
  <g stroke="#3E3632" stroke-width="1">{''.join(f'<line x1="-90" y1="{v}" x2="90" y2="{v}"/><line x1="{v}" y1="-90" x2="{v}" y2="90"/>' for v in (-45, 0, 45))}</g></g></g>
<g class="d2">{cols}<path class="trend" d="M118 236 C160 214 196 196 226 168 S282 120 304 96" fill="none" stroke="#F1CDB4" stroke-width="3" stroke-linecap="round" stroke-dasharray="320" />
  <path d="M292 92 l14 2 -4 14" fill="none" stroke="#F1CDB4" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" class="arrow"/></g>
<g class="d3">
  <g class="rise r0"><circle r="17" fill="url(#{p}cu)"/><path d="M0 7 C-9 0 -10 -6 -5 -8 C-2 -9 0 -7 0 -5 C0 -7 2 -9 5 -8 C10 -6 9 0 0 7Z" fill="#FBF1EA"/></g>
  <g class="rise r1"><circle r="15" fill="url(#{p}orb)"/><text y="5" text-anchor="middle" font-size="15" font-weight="700" fill="#8E5A42" font-family="Inter Tight,system-ui,sans-serif">G</text></g>
  <g class="rise r2"><circle r="13" fill="url(#{p}cu)"/><path d="M-5 0 l3 4 l7 -8" fill="none" stroke="#FBF1EA" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></g>
</g>
</svg>'''


def ia():
    p = 'fi'
    return f'''<svg viewBox="0 0 400 400" class="fig" aria-hidden="true">{_grad(p)}
<ellipse cx="200" cy="330" rx="100" ry="22" fill="#000" opacity=".5" filter="url(#{p}sh)"/>
<g class="d1"><circle cx="200" cy="205" r="120" fill="url(#{p}glow)" class="breathe"/>
  <ellipse cx="200" cy="215" rx="150" ry="58" fill="none" stroke="#8E7A6E" stroke-width="1.4" opacity=".7"/>
  <ellipse cx="200" cy="215" rx="116" ry="92" fill="none" stroke="#C98F72" stroke-width="1.4" opacity=".5" transform="rotate(-18 200 215)"/>
  <circle r="5" fill="#F1CDB4"><animateMotion dur="6s" repeatCount="indefinite" path="M50 215 a150 58 0 1 0 300 0 a150 58 0 1 0 -300 0"/></circle>
  <circle r="4" fill="#E7AE8D"><animateMotion dur="9s" repeatCount="indefinite" begin="-3s" path="M350 215 a150 58 0 1 0 -300 0 a150 58 0 1 0 300 0"/></circle>
</g>
<g class="d2"><g class="bob b1"><circle cx="200" cy="205" r="72" fill="url(#{p}orb)"/>
  <circle cx="200" cy="205" r="40" fill="none" stroke="url(#{p}cu)" stroke-width="5" opacity=".9"/>
  <circle cx="200" cy="205" r="22" fill="url(#{p}cu)" class="core"/></g></g>
<g class="d3">
  <g class="bob b2"><g transform="translate(92 92)"><path d="M0 0 h86 a14 14 0 0 1 14 14 v34 a14 14 0 0 1 -14 14 h-58 l-16 14 v-14 h-12 a14 14 0 0 1 -14 -14 v-34 a14 14 0 0 1 14 -14z" fill="url(#{p}gl)" stroke="#7A6C63" stroke-width="1.5"/>
    <circle class="dot d0" cx="30" cy="31" r="6" fill="#D9CEC4"/><circle class="dot d1x" cx="50" cy="31" r="6" fill="#D9CEC4"/><circle class="dot d2x" cx="70" cy="31" r="6" fill="#D9CEC4"/></g></g>
  <g class="bob b3"><g transform="translate(240 78)"><g class="pop"><path d="M14 0 h70 a14 14 0 0 1 14 14 v30 a14 14 0 0 1 -14 14 h-10 v14 l-16 -14 h-44 a14 14 0 0 1 -14 -14 v-30 a14 14 0 0 1 14 -14z" fill="url(#{p}cu)"/>
    <rect x="14" y="17" width="56" height="7" rx="3.5" fill="#FBF1EA" opacity=".85"/><rect x="14" y="31" width="38" height="7" rx="3.5" fill="#FBF1EA" opacity=".6"/></g></g></g>
</g>
</svg>'''


def ruta():
    p = 'fo'
    blocks = ''
    for (x, y, h) in [(130, 196, 30), (176, 172, 52), (232, 198, 22), (270, 220, 40), (160, 248, 18), (226, 262, 34), (300, 180, 26), (110, 236, 44)]:
        blocks += _box(x, y, 18, h, '#3B3532', '#221E1C', '#2D2826')
    route = 'M96 250 L168 214 L222 241 L292 206'
    pins = ''.join(f'<g transform="translate({x} {y})"><g class="bob b{k+1}"><ellipse cx="0" cy="22" rx="12" ry="4" fill="#000" opacity=".5"/><circle cy="-4" r="17" fill="url(#{p}orb)"/><circle cx="7" cy="-14" r="5" fill="#E07B4F"/></g></g>'
                   for k, (x, y) in enumerate([(96, 228), (222, 219), (292, 184)]))
    return f'''<svg viewBox="0 0 400 400" class="fig" aria-hidden="true">{_grad(p)}
<ellipse cx="200" cy="320" rx="150" ry="34" fill="#000" opacity=".45" filter="url(#{p}sh)"/>
<g class="d1"><g transform="{ISO.format(x=200,y=150)}"><rect x="-120" y="-60" width="240" height="240" rx="16" fill="#1C1917" stroke="#3E3632"/>
  <g stroke="#2E2926" stroke-width="10">{''.join(f'<line x1="-120" y1="{v}" x2="120" y2="{v}"/><line x1="{v}" y1="-60" x2="{v}" y2="180"/>' for v in (-60, 0, 60, 120))}</g></g>
  {blocks}</g>
<g class="d2"><path d="{route}" fill="none" stroke="#C98F72" stroke-width="10" stroke-linejoin="round" opacity=".18"/>
  <path class="route" d="{route}" fill="none" stroke="url(#{p}cu2)" stroke-width="4" stroke-linejoin="round" stroke-linecap="round" pathLength="100" stroke-dasharray="100"/>
  <circle r="6" fill="#FBF1EA"><animateMotion dur="4s" repeatCount="indefinite" path="{route}"/></circle>
  <circle r="12" fill="url(#{p}glow)"><animateMotion dur="4s" repeatCount="indefinite" path="{route}"/></circle></g>
<g class="d3">{pins}</g>
</svg>'''


def crm():
    p = 'fc'
    vp = 'matrix(.94 .26 0 1 {x} {y})'
    cols = ''
    for i, (name_w, n) in enumerate([(34, 3), (46, 2), (30, 1)]):
        x = i * 82
        cols += (f'<rect x="{x}" y="0" width="72" height="218" rx="12" fill="url(#{p}gl)" stroke="#6B5F57" stroke-width="1.2"/>'
                 f'<rect x="{x+10}" y="14" width="{name_w}" height="6" rx="3" fill="{["#8E847C", "#8E847C", "#D19C7E"][i]}"/>')
        for k in range(n):
            y = 36 + k * 44
            cols += (f'<rect x="{x+8}" y="{y}" width="56" height="36" rx="8" fill="#2B2623" stroke="#4A413C"/>'
                     f'<circle cx="{x+20}" cy="{y+12}" r="5" fill="#6E625A"/>'
                     f'<rect x="{x+30}" y="{y+9}" width="26" height="5" rx="2.5" fill="#8E847C" opacity=".6"/>'
                     f'<rect x="{x+14}" y="{y+24}" width="40" height="4" rx="2" fill="#8E847C" opacity=".3"/>')
    return f'''<svg viewBox="0 0 400 400" class="fig" aria-hidden="true">{_grad(p)}
<ellipse cx="196" cy="334" rx="140" ry="28" fill="#000" opacity=".45" filter="url(#{p}sh)"/>
<g class="d1"><g transform="{vp.format(x=78,y=72)}">{cols}
  <g class="flow"><rect x="-28" y="-18" width="56" height="36" rx="8" fill="url(#{p}cu)"/><circle cx="-16" cy="-6" r="5" fill="#FBF1EA"/>
    <rect x="-6" y="-9" width="26" height="5" rx="2.5" fill="#FBF1EA" opacity=".85"/><rect x="-22" y="6" width="40" height="4" rx="2" fill="#FBF1EA" opacity=".55"/></g>
</g></g>
<g class="d3"><g class="bob b2"><g transform="translate(302 126)">
  <circle r="30" fill="url(#{p}orb)"/><circle class="ripple" r="30" fill="none" stroke="#F1CDB4" stroke-width="2"/>
  <path d="M-9 6 h18 l-3 -4 v-7 a6 6 0 0 0 -12 0 v7z M-3 9 a3 3 0 0 0 6 0" fill="#8E5A42"/>
  <circle cx="11" cy="-12" r="6" fill="#E07B4F" class="led"/></g></g></g>
<g class="d2"><g class="bob b3"><g transform="translate(92 276)">
  <rect x="-40" y="-17" width="80" height="34" rx="17" fill="url(#{p}gl)" stroke="#7A6C63"/>
  <circle cx="-22" r="8" fill="url(#{p}cu)"/><path class="tick t0" d="M-26 0 l3 3 l6 -6" fill="none" stroke="#FBF1EA" stroke-width="2.2" stroke-linecap="round"/>
  <rect x="-8" y="-3" width="36" height="6" rx="3" fill="#8E847C" opacity=".7"/></g></g></g>
</svg>'''


def aeo():
    p = 'fe'
    star = 'M0 -12 C2 -3 3 -2 12 0 C3 2 2 3 0 12 C-2 3 -3 2 -12 0 C-3 -2 -2 -3 0 -12Z'
    res = ''
    for i in range(3):
        y = 150 + i * 56
        res += (f'<g class="res q{i}"><rect x="96" y="{y}" width="208" height="44" rx="12" fill="url(#{p}gl)" stroke="#5A504A"/>'
                f'<circle cx="120" cy="{y+22}" r="9" fill="#4A413C"/><rect x="138" y="{y+12}" width="{[110,90,120][i]}" height="6" rx="3" fill="#8E847C" opacity=".55"/>'
                f'<rect x="138" y="{y+26}" width="{[70,96,60][i]}" height="5" rx="2.5" fill="#8E847C" opacity=".3"/></g>')
    return f'''<svg viewBox="0 0 400 400" class="fig" aria-hidden="true">{_grad(p)}
<ellipse cx="200" cy="340" rx="120" ry="24" fill="#000" opacity=".45" filter="url(#{p}sh)"/>
<g class="d1"><circle cx="200" cy="200" r="150" fill="url(#{p}glow)" class="breathe" opacity=".6"/>{res}</g>
<g class="d2"><g class="climb"><rect x="90" y="262" width="220" height="50" rx="13" fill="url(#{p}cu)"/>
  <circle cx="117" cy="287" r="11" fill="#FBF1EA"/><path d="{star}" transform="translate(117 287) scale(.62)" fill="#B57A5E"/>
  <rect x="138" y="276" width="104" height="7" rx="3.5" fill="#FBF1EA" opacity=".9"/><rect x="138" y="291" width="66" height="6" rx="3" fill="#FBF1EA" opacity=".6"/>
  <g transform="translate(284 287)"><circle r="11" fill="#FBF1EA" opacity=".25"/><path d="M-4 0 l3 4 l6 -8" fill="none" stroke="#FBF1EA" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></g></g></g>
<g class="d3"><g class="bob b1"><rect x="70" y="72" width="260" height="50" rx="25" fill="url(#{p}dk)" stroke="#7A6C63" stroke-width="1.5"/>
  <g transform="translate(100 97)"><path d="{star}" fill="url(#{p}cu)" class="spark"/></g>
  <rect x="124" y="93" width="120" height="8" rx="4" fill="#D9CEC4" opacity=".75" class="typing"/><rect x="252" y="88" width="2" height="18" fill="#F1CDB4" class="led"/>
  <circle cx="306" cy="97" r="13" fill="url(#{p}cu)"/><path d="M301 97 h9 m-4 -4 l4 4 -4 4" fill="none" stroke="#FBF1EA" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></g>
  <g transform="translate(340 168)"><path d="{star}" fill="#F1CDB4" class="spark s2" transform="scale(.7)"/></g>
  <g transform="translate(58 230)"><path d="{star}" fill="#D19C7E" class="spark s3" transform="scale(.55)"/></g></g>
</svg>'''


def reporte():
    p = 'fr'
    vp = 'matrix(.94 -.2 0 1 {x} {y})'
    kpis = ''.join(f'<rect x="{18+i*76}" y="54" width="66" height="50" rx="9" fill="#2B2623" stroke="#4A413C"/>'
                   f'<rect x="{28+i*76}" y="66" width="30" height="5" rx="2.5" fill="#8E847C" opacity=".55"/>'
                   f'<rect class="kpi k{i}" x="{28+i*76}" y="80" width="{[40,34,44][i]}" height="12" rx="4" fill="{["url(#"+p+"cu)", "#D9CEC4", "#D9CEC4"][i]}"/>' for i in range(3))
    bars = ''.join(f'<rect class="col c{i%3}" x="{30+i*22}" y="{196-h}" width="12" height="{h}" rx="3" fill="{"url(#"+p+"cu)" if i==6 else "#4A413C"}"/>'
                   for i, h in enumerate([28, 40, 34, 52, 46, 62, 78]))
    return f'''<svg viewBox="0 0 400 400" class="fig" aria-hidden="true">{_grad(p)}
<ellipse cx="196" cy="334" rx="134" ry="28" fill="#000" opacity=".45" filter="url(#{p}sh)"/>
<g class="d1"><g class="bob b1"><g transform="{vp.format(x=66,y=118)}">
  <rect x="0" y="0" width="250" height="214" rx="16" fill="url(#{p}gl)" stroke="#6B5F57" stroke-width="1.5"/>
  <rect x="18" y="20" width="90" height="9" rx="4.5" fill="#D9CEC4" opacity=".8"/><rect x="190" y="18" width="42" height="14" rx="7" fill="url(#{p}cu)" opacity=".9"/>
  {kpis}{bars}
  <path class="trend" d="M30 170 C70 160 90 150 120 146 S170 124 196 112" fill="none" stroke="#F1CDB4" stroke-width="2.5" stroke-linecap="round" stroke-dasharray="320"/>
</g></g></g>
<g class="d3"><g class="bob b2"><g transform="translate(304 132)">
  <circle r="44" fill="url(#{p}glow)"/><circle r="30" fill="#1E1A18" stroke="#3E3632" stroke-width="10"/>
  <circle class="donut" r="30" fill="none" stroke="url(#{p}cu2)" stroke-width="10" pathLength="100" stroke-dasharray="100" transform="rotate(-90)"/></g></g></g>
<g class="d2"><g class="bob b3"><g transform="translate(96 92)"><g class="pop">
  <rect x="-34" y="-18" width="80" height="36" rx="18" fill="url(#{p}cu)"/>
  <path d="M-20 4 l6 -6 l5 4 l9 -9" fill="none" stroke="#FBF1EA" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
  <rect x="8" y="-3" width="26" height="6" rx="3" fill="#FBF1EA" opacity=".8"/></g></g></g></g>
</svg>'''


CSS = '''
/* ===== Servicios: tarjetas con figuras animadas ===== */
.svc-grid{display:grid;align-items:start;grid-template-columns:repeat(3,1fr);gap:clamp(12px,1.6vw,24px);margin-top:clamp(28px,3vw,44px)}
.svc-card{position:relative;display:flex;flex-direction:column;cursor:pointer;border-radius:18px;background:linear-gradient(170deg,#262220,#1A1716 70%);box-shadow:inset 0 0 0 1px var(--line),0 30px 60px -40px rgba(0,0,0,.9);overflow:hidden;transition:box-shadow .5s var(--ease),transform .5s var(--ease)}
.svc-card:hover,.svc-card.open{box-shadow:inset 0 0 0 1px rgba(214,164,135,.45),0 40px 70px -40px rgba(0,0,0,.95)}
.svc-plus:focus-visible{outline:2px solid var(--copper);outline-offset:3px}
.svc-stage{position:relative;aspect-ratio:1/1;perspective:900px;overflow:hidden}
.svc-stage::after{content:"";position:absolute;left:8%;right:8%;bottom:0;height:1px;background:var(--line)}
.svc-stage .fig{position:absolute;inset:0;width:100%;height:100%;transform:rotateX(calc(var(--my,0)*-7deg)) rotateY(calc(var(--mx,0)*9deg));transition:transform .6s cubic-bezier(.2,.7,.2,1)}
.fig .d1{transform:translate(calc(var(--mx,0)*-5px),calc(var(--my,0)*-4px));transition:transform .6s cubic-bezier(.2,.7,.2,1)}
.fig .d2{transform:translate(calc(var(--mx,0)*8px),calc(var(--my,0)*6px));transition:transform .6s cubic-bezier(.2,.7,.2,1)}
.fig .d3{transform:translate(calc(var(--mx,0)*18px),calc(var(--my,0)*13px));transition:transform .6s cubic-bezier(.2,.7,.2,1)}
.svc-txt{padding:clamp(16px,2vw,26px) clamp(16px,2vw,28px) clamp(18px,2.2vw,28px)}
.svc-txt h3{font-family:var(--serif);font-weight:500;font-size:clamp(21px,2vw,30px);letter-spacing:-.01em;line-height:1.1;color:var(--ink)}
.svc-txt .sub{margin-top:8px;color:var(--ink-2);font-size:clamp(14px,1.15vw,17px);line-height:1.4}
.svc-more{display:grid;grid-template-rows:0fr;transition:grid-template-rows .5s var(--ease)}
.svc-more>div{overflow:hidden}
.svc-card.open .svc-more{grid-template-rows:1fr}
.svc-more p{color:var(--ink-2);font-size:15px;margin-top:14px}
.svc-more ul{list-style:none;display:flex;flex-wrap:wrap;gap:6px;margin-top:12px}
.svc-more li{font-size:13px;padding:5px 10px;border-radius:999px;background:var(--soft);box-shadow:inset 0 0 0 1px var(--line)}
.svc-plus{position:absolute;top:14px;right:14px;width:30px;height:30px;border-radius:50%;box-shadow:inset 0 0 0 1px var(--line);display:grid;place-items:center;color:var(--copper-2);font:inherit;font-size:18px;line-height:1;border:0;cursor:pointer;z-index:2;background:rgba(26,24,23,.6);transition:transform .4s var(--ease)}
.svc-card.open .svc-plus{transform:rotate(45deg)}
/* movimiento propio de cada figura */
.fig .bob{animation:bob 5s ease-in-out infinite}.fig .b2{animation-duration:6s;animation-delay:-2s}.fig .b3{animation-duration:4.4s;animation-delay:-1s}
@keyframes bob{50%{transform:translateY(-9px)}}
.fig .pulse{animation:pulse 2.4s ease-in-out infinite}@keyframes pulse{50%{opacity:.72}}
.fig .ripple{transform-box:fill-box;transform-origin:center;animation:ripple 2.4s ease-out infinite}@keyframes ripple{0%{transform:scale(1);opacity:.9}100%{transform:scale(2.4);opacity:0}}
.fig .spin{transform-box:fill-box;transform-origin:center;animation:spin 9s linear infinite}.fig .spin.rev{animation-duration:3s;animation-direction:reverse}@keyframes spin{to{transform:rotate(360deg)}}
.fig .tick{stroke-dasharray:24;stroke-dashoffset:24;animation:tick 6s ease-in-out infinite}.fig .t1{animation-delay:.6s}.fig .t2{animation-delay:1.2s}
@keyframes tick{0%,8%{stroke-dashoffset:24}20%,85%{stroke-dashoffset:0}100%{stroke-dashoffset:24}}
.fig .bar{transform-box:fill-box;transform-origin:left;animation:fill 6s ease-in-out infinite}@keyframes fill{0%{transform:scaleX(0)}70%,90%{transform:scaleX(1)}100%{transform:scaleX(0)}}
.fig .shield{animation:shield 3s ease-in-out infinite}@keyframes shield{50%{stroke-width:5;filter:drop-shadow(0 0 10px #E7AE8D)}}
.fig .led{animation:led 1.6s steps(2) infinite}.fig .l1{animation-delay:-.5s}.fig .l2{animation-delay:-1.1s}@keyframes led{50%{opacity:.25}}
.fig .atk{offset-rotate:0deg;animation:atk 3.2s cubic-bezier(.5,0,.8,.6) infinite;opacity:0}
.fig .a0{offset-path:path("M20 20 L118 98")}.fig .a1{offset-path:path("M390 60 L292 110");animation-delay:-.8s}
.fig .a2{offset-path:path("M10 300 L112 238");animation-delay:-1.6s}.fig .a3{offset-path:path("M392 300 L290 236");animation-delay:-2.4s}
@keyframes atk{0%{offset-distance:0%;opacity:0}15%{opacity:1}80%{offset-distance:100%;opacity:1;transform:scale(1)}100%{offset-distance:100%;opacity:0;transform:scale(2.2)}}
.fig .hit{transform-box:fill-box;transform-origin:center;opacity:0}
.fig .col{transform-box:fill-box;transform-origin:bottom;animation:grow 5s cubic-bezier(.3,.7,.3,1) infinite}.fig .c1{animation-delay:.25s}.fig .c2{animation-delay:.5s}
@keyframes grow{0%{transform:scaleY(.15)}35%,85%{transform:scaleY(1)}100%{transform:scaleY(.15)}}
.fig .trend{stroke-dashoffset:320;animation:trend 5s ease-in-out infinite}@keyframes trend{0%,10%{stroke-dashoffset:320}45%,85%{stroke-dashoffset:0}100%{stroke-dashoffset:320}}
.fig .arrow{animation:arw 5s ease-in-out infinite}@keyframes arw{0%,40%{opacity:0}48%,85%{opacity:1}100%{opacity:0}}
.fig .rise{animation:rise 4.5s ease-out infinite;opacity:0}.fig .r0{offset-path:path("M100 250 C90 200 120 160 110 110")}.fig .r1{offset-path:path("M330 230 C350 180 320 150 340 100");animation-delay:-1.5s}.fig .r2{offset-path:path("M300 280 C280 240 300 200 280 160");animation-delay:-3s}
.fig .rise{offset-rotate:0deg}@keyframes rise{0%{offset-distance:0%;opacity:0}20%{opacity:1}80%{opacity:1}100%{offset-distance:100%;opacity:0}}
.fig .breathe{transform-box:fill-box;transform-origin:center;animation:breathe 4s ease-in-out infinite}@keyframes breathe{50%{transform:scale(1.12);opacity:.7}}
.fig .core{transform-box:fill-box;transform-origin:center;animation:breathe 2.2s ease-in-out infinite}
.fig .dot{animation:typing 1.2s ease-in-out infinite}.fig .d1x{animation-delay:.15s}.fig .d2x{animation-delay:.3s}@keyframes typing{30%{transform:translateY(-5px);opacity:.5}60%{transform:none}}
.fig .pop{transform-box:fill-box;transform-origin:left bottom;animation:pop2 6s ease-in-out infinite}@keyframes pop2{0%,30%{transform:scale(.2);opacity:0}40%,90%{transform:scale(1);opacity:1}100%{transform:scale(.2);opacity:0}}
.fig .route{stroke-dashoffset:100;animation:route 4s linear infinite}@keyframes route{0%{stroke-dashoffset:100}60%,100%{stroke-dashoffset:0}}
.fig .flow{offset-path:path("M36 54 L36 54 L118 54 L118 54 L200 54 L200 54");offset-rotate:0deg;animation:flow 7s cubic-bezier(.6,0,.3,1) infinite}
@keyframes flow{0%,12%{offset-distance:0%}33%,45%{offset-distance:50%}66%,92%{offset-distance:100%}100%{offset-distance:100%;opacity:0}}
.fig .climb{animation:climb 6s cubic-bezier(.5,0,.2,1) infinite}@keyframes climb{0%,10%{transform:translateY(0)}40%,88%{transform:translateY(-112px)}100%{transform:translateY(0)}}
.fig .res{animation:sink 6s cubic-bezier(.5,0,.2,1) infinite}@keyframes sink{0%,10%{transform:translateY(0)}40%,88%{transform:translateY(56px)}100%{transform:translateY(0)}}
.fig .q2.res{animation-name:sink2}@keyframes sink2{0%,10%{transform:translateY(0);opacity:1}40%,88%{transform:translateY(56px);opacity:0}100%{transform:translateY(0);opacity:1}}
.fig .spark{transform-box:fill-box;transform-origin:center;animation:spark 2.6s ease-in-out infinite}.fig .s2{animation-delay:-.9s}.fig .s3{animation-delay:-1.7s}
@keyframes spark{0%,100%{opacity:.4;scale:.7;rotate:0deg}50%{opacity:1;scale:1.1;rotate:45deg}}
.fig .typing{transform-box:fill-box;transform-origin:left;animation:fill 6s steps(12) infinite}
.fig .kpi{transform-box:fill-box;transform-origin:left;animation:fill 6s ease-in-out infinite}.fig .k1{animation-delay:.3s}.fig .k2{animation-delay:.6s}
.fig .donut{stroke-dashoffset:100;animation:donut 6s ease-in-out infinite}@keyframes donut{0%,8%{stroke-dashoffset:100}45%,88%{stroke-dashoffset:28}100%{stroke-dashoffset:100}}
/* Todo conectado: atraer, atender, medir */
.sys{margin-top:clamp(28px,3.4vw,52px);padding:clamp(22px,3vw,40px);border-radius:18px;background:linear-gradient(170deg,#262220,#1A1716 70%);box-shadow:inset 0 0 0 1px var(--line)}
.sys-h{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:8px 24px}
.sys-h h3{font-family:var(--serif);font-weight:500;font-size:clamp(22px,2.3vw,34px);line-height:1.15;color:var(--ink)}
.sys-steps{list-style:none;display:grid;grid-template-columns:repeat(3,1fr);gap:clamp(14px,2vw,28px);margin-top:clamp(20px,2.4vw,32px);position:relative}
.sys-steps::before{content:"";position:absolute;left:0;right:0;top:15px;height:1px;background:linear-gradient(90deg,transparent,var(--copper) 15%,var(--copper) 85%,transparent);opacity:.5}
.sys-steps li{position:relative;padding-top:42px}
.sys-steps li::before{content:attr(data-n);position:absolute;top:0;left:0;width:30px;height:30px;border-radius:50%;display:grid;place-items:center;font-size:13px;font-weight:600;color:var(--accent-ink);background:var(--gold);box-shadow:0 0 0 6px #201D1B}
.sys-steps b{display:block;font-size:17px;color:var(--ink)}
.sys-steps span{display:block;margin-top:6px;color:var(--ink-2);font-size:15px;line-height:1.45}
@media (max-width:700px){.sys-steps{grid-template-columns:1fr}.sys-steps::before{left:15px;right:auto;top:0;bottom:0;width:1px;height:auto;background:linear-gradient(180deg,var(--copper),transparent)}.sys-steps li{padding:0 0 0 46px}}
.svc-grid.quieto .fig *{animation-play-state:paused!important}
@media (max-width:960px){.svc-grid{grid-template-columns:1fr 1fr;grid-auto-flow:dense}.svc-card.open{grid-column:1/-1}.svc-card.open .svc-stage{aspect-ratio:16/10}}
@media (max-width:560px){.svc-grid{gap:10px}.svc-txt{padding:14px 14px 16px}.svc-txt .sub{font-size:13.5px}.svc-plus{width:26px;height:26px;top:10px;right:10px;font-size:16px}}
@media (prefers-reduced-motion:reduce){.fig *{animation:none!important}}
'''

SERVICIOS = [
    ('web', 'Página web', 'Diseño para celular que abre al instante',
     'Tu negocio en línea, pensado primero para el celular: abre al instante y lleva al cliente directo a escribirte o llamarte.',
     ['Diseño para celular', 'Botón de WhatsApp', 'Formulario de cotización', 'Bilingüe']),
    ('ads', 'Manejo de publicidad', 'Anuncios que sí traen clientes',
     'Creamos y manejamos tus anuncios en Meta y Google para llegar a la gente correcta, y te decimos qué está funcionando.',
     ['Facebook e Instagram', 'Google', 'Anuncios a WhatsApp', 'Creación de anuncios']),
    ('aeo', 'Visibilidad en IA', 'Que te encuentren en Google, ChatGPT y Gemini',
     'Cada vez más gente le pregunta a la IA a quién contratar. Preparamos tu página y tu ficha de Google para que los buscadores y los asistentes de IA entiendan tu negocio y lo puedan recomendar.',
     ['SEO', 'Ficha de Google', 'Datos estructurados', 'ChatGPT y Gemini']),
    ('ia', 'Agente de IA', 'Atiende por WhatsApp y pasa a una persona',
     'Atiende a tus clientes por WhatsApp día y noche: responde dudas, aparta citas, registra prospectos y te pasa la plática cuando hace falta una persona.',
     ['Atención 24/7', 'WhatsApp', 'Registro de prospectos', 'Pasa a una persona']),
    ('crm', 'Seguimiento de clientes', 'Ningún mensaje se queda sin respuesta',
     'Todos los mensajes de WhatsApp, Facebook y tu página llegan a un solo tablero: ves quién escribió, en qué va cada uno y a quién falta contestar. Te avisamos cuando alguien se queda esperando.',
     ['Tablero de prospectos', 'WhatsApp y Facebook', 'Etapas de venta', 'Avisos de seguimiento']),
    ('reporte', 'Reporte de resultados', 'Cada mes, números claros',
     'Cada mes recibes un reporte en una página privada: cuántas personas te escribieron, de dónde llegaron, qué anuncios funcionaron y cómo vas contra el mes pasado. Solo datos reales de tu cuenta.',
     ['Página privada', 'Mensajes y prospectos', 'Anuncios', 'Mes contra mes']),
    ('admin', 'Administración y cambios', 'Tu página siempre al día',
     'Tu página siempre funcionando: la revisamos, la actualizamos y hacemos los cambios que nos pidas por WhatsApp, para que nunca se caiga.',
     ['Monitoreo', 'Actualizaciones', 'Cambios por WhatsApp', 'Respaldos']),
    ('tzanix', 'Alojamiento con TZANIX', 'Servidores propios, vigilados 24/7',
     'Tu página vive en nuestros propios servidores, no en un hosting compartido. TZANIX la vigila las 24 horas y frena los ataques antes de que lleguen.',
     ['Servidores propios', 'Protección 24/7', 'HTTPS', 'Dominio']),
    ('ruta', 'Optimizador', 'Rutas y turnos por zona, en tiempo real',
     'Para negocios con equipo en la calle o presupuesto que repartir: acomoda a tus conductores, cuadrillas o técnicos por zona y horario, o reparte tu dinero entre campañas, y te dice cuál es la mejor combinación. Funciona con Ding, nuestro optimizador propio: además de darte la respuesta, demuestra cuándo es la mejor posible.',
     ['Conductores y cuadrillas', 'Zonas y horarios', 'Presupuesto por campaña', 'Óptimo demostrado con Ding', 'Plan diario por WhatsApp']),
]
FIG = {'web': web, 'admin': admin, 'tzanix': tzanix, 'ads': ads, 'ia': ia, 'ruta': ruta, 'crm': crm, 'aeo': aeo, 'reporte': reporte}

SISTEMA = [('Atraer', 'Página web, anuncios y visibilidad en IA para que te encuentren.'),
           ('Atender', 'El agente de IA contesta en segundos y cada cliente queda en tu tablero de seguimiento.'),
           ('Medir', 'Un reporte cada mes con lo que funcionó, para invertir donde sí hay resultados.')]


def html():
    cards = ''
    for k, t, sub, body, chips in SERVICIOS:
        li = ''.join(f'<li>{c}</li>' for c in chips)
        cards += (f'<article class="svc-card rv">'
                  f'<div class="svc-stage">{FIG[k]()}</div>'
                  f'<button class="svc-plus" type="button" aria-expanded="false" aria-label="Ver detalles: {t}">+</button>'
                  f'<div class="svc-txt"><h3>{t}</h3><p class="sub">{sub}</p>'
                  f'<div class="svc-more"><div><p>{body}</p><ul>{li}</ul></div></div></div></article>\n')
    pasos = ''.join(f'<li data-n="{n}"><b>{t}</b><span>{d}</span></li>' for n, (t, d) in enumerate(SISTEMA, 1))
    sistema = (f'<div class="sys rv"><div class="sys-h"><h3>Todo conectado en un solo sistema</h3>'
               f'<span class="label">Atraer · Atender · Medir</span></div><ol class="sys-steps">{pasos}</ol></div>')
    return f'<div class="svc-grid" id="svc-grid">\n{cards}</div>\n{sistema}'
