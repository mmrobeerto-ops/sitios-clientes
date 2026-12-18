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












def ruta():
    p = 'fo'
    f = lambda u, v: (200 + .76 * (u - v), 168 + .44 * (u + v))
    def pts(lst): return ' '.join(f'{x:.1f},{y:.1f}' for x, y in (f(u, v) for u, v in lst))
    board = pts([(-100, -100), (100, -100), (100, 100), (-100, 100)])
    streets = ''.join(f'<polyline points="{pts([(s, -100), (s, 100)])}"/><polyline points="{pts([(-100, s), (100, s)])}"/>' for s in (-50, 0, 50))
    blocks = ''
    for (u, v, h) in [(-75, -75, 26), (-25, -75, 44), (25, -75, 18), (75, -25, 34), (-75, -25, 16), (-75, 25, 38), (25, 25, 50), (75, 25, 22), (-25, 75, 30), (25, 75, 14), (75, 75, 40), (-25, 25, 20)]:
        x, y = f(u, v)
        blocks += _box(round(x, 1), round(y - 8 - h, 1), 16, h, '#4A413C', '#221E1C', '#302A27')
    rt = [(-50, 100), (-50, 0), (0, 0), (0, -50), (50, -50), (50, -100)]
    route = 'M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in (f(u, v) for u, v in rt))
    pin = lambda x, y, k: (f'<g transform="translate({x:.1f} {y:.1f})"><g class="bob b{k}"><ellipse cx="0" cy="1" rx="7" ry="2.6" fill="#000" opacity=".45"/>'
                           f'<path d="M0 0 C-6 -9 -11 -15 -11 -23 a11 11 0 1 1 22 0 c0 8 -5 14 -11 23z" fill="url(#{p}cu)"/><circle cy="-23" r="4.2" fill="#2A1C15"/></g></g>')
    pins = pin(*f(-50, 100), 1) + pin(*f(0, 0), 2) + pin(*f(50, -100), 3)
    return f'''<svg viewBox="0 0 400 400" class="fig" aria-hidden="true">{_grad(p)}
<ellipse cx="200" cy="268" rx="120" ry="14" fill="#000" opacity=".4" filter="url(#{p}sh)"/>
<g class="d1"><polygon points="{pts([(-100, 100), (100, 100)])} {f(100, 100)[0]:.1f},{f(100, 100)[1] + 10:.1f} {f(-100, 100)[0]:.1f},{f(-100, 100)[1] + 10:.1f}" fill="#141110"/>
  <polygon points="{pts([(100, -100), (100, 100)])} {f(100, 100)[0]:.1f},{f(100, 100)[1] + 10:.1f} {f(100, -100)[0]:.1f},{f(100, -100)[1] + 10:.1f}" fill="#1E1A18"/>
  <polygon points="{board}" fill="#1F1B19" stroke="#4A3F39" stroke-width="1"/>
  <g stroke="#2F2A27" stroke-width="7" stroke-linecap="round" fill="none">{streets}</g>
  {blocks}</g>
<g class="d2"><path d="{route}" fill="none" stroke="#C98F72" stroke-width="9" stroke-linejoin="round" opacity=".16"/>
  <path class="route" d="{route}" fill="none" stroke="url(#{p}cu2)" stroke-width="4.5" stroke-linejoin="round" stroke-linecap="round" pathLength="100" stroke-dasharray="100"/>
  <circle r="5" fill="#FBF1EA"><animateMotion dur="4s" repeatCount="indefinite" path="{route}"/></circle>
  {pins}</g>
<g class="d3"><g class="bob b2"><g transform="translate(190 300)"><rect width="184" height="62" rx="14" fill="url(#{p}gl)" stroke="#6E5D53"/>
  <circle cx="24" cy="31" r="12" fill="url(#{p}cu)"/><path d="M18 31 l4.5 4.5 l8 -9" fill="none" stroke="#2A1C15" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
  <text x="44" y="27" font-size="13" font-weight="600" fill="#F4EDE4" font-family="Inter Tight,system-ui,sans-serif">Óptimo demostrado</text>
  <text x="44" y="45" font-size="11.5" fill="#C8957A" font-family="Inter Tight,system-ui,sans-serif">207 clientes · $17,900</text></g></g></g>
</svg>'''


def crm_real():
    col = lambda t, n, cards: (f'<div class="fx-col"><h6>{t} <em>{n}</em></h6>' + ''.join(cards) + '</div>')
    c = lambda nom, det, cls='': f'<div class="fx-lead {cls}"><b>{nom}</b><span>{det}</span></div>'
    return ('<div class="fig fx fxc" aria-hidden="true"><div class="d1 fx-glow"></div>'
            '<div class="d2 fx-panel fx-pc"><div class="fx-ph"><b>Prospectos</b><span class="fx-tag">Ejemplo</span></div><div class="fx-cols">'
            + col('Nuevos', 2, [c('Ana R.', 'WhatsApp · Corte de pasto'), c('Luis M.', 'Facebook · Limpieza', 'fx-move')])
            + col('En plática', 1, [c('Carla P.', 'Página · Cotización')])
            + col('Cita', 1, [c('Jorge S.', 'Jueves 9:00 ✓', 'fx-ok')])
            + '</div></div><div class="d3 fx-chip fx-cc"><b class="fx-live"></b>Luis espera respuesta · 2 h</div></div>')


def reporte_real():
    bars = ''.join(f'<i style="--h:{h}%;animation-delay:{k*.12:.2f}s"><span>{m}</span></i>' for k, (m, h) in enumerate(
        [('Jun', 38), ('Jul', 46), ('Ago', 44), ('Sep', 58), ('Oct', 66), ('Nov', 88)]))
    return ('<div class="fig fx fxr" aria-hidden="true"><div class="d1 fx-glow"></div>'
            '<div class="d2 fx-panel fx-pr"><div class="fx-ph"><b>Reporte · Noviembre</b><span class="fx-tag">Ejemplo</span></div>'
            '<div class="fx-kpis"><div><small>Mensajes</small><b>128</b><em>▲ 38 %</em></div><div><small>Citas</small><b>41</b><em>▲ 22 %</em></div></div>'
            f'<div class="fx-bars">{bars}</div></div>'
            '<div class="d3 fx-chip fx-cr"><b></b>Mejor anuncio: corte de pasto</div></div>')


def ads_real():
    return ('<div class="fig fx fxa" aria-hidden="true"><div class="d1 fx-glow"></div>'
            '<div class="d2 fx-post"><div class="fx-pt"><img src="img/bigs/logo-color.webp" alt="" loading="lazy" decoding="async"><span><b>BIG\'S Lawn</b><small>Publicidad</small></span></div>'
            '<div class="fx-pimg"><img src="img/bigs/escritorio.webp" alt="" loading="lazy" decoding="async"></div>'
            '<p>Tu jardín listo esta semana. Cotiza en un minuto.</p><div class="fx-cta">Enviar mensaje por WhatsApp</div></div>'
            '<div class="d3 fx-chip fx-ca1"><b></b>Facebook · Instagram</div><div class="d3 fx-chip fx-ca2"><b></b>Google</div>'
            '<div class="d3 fx-note fx-na"><b>Nuevo mensaje</b><span>vino de tu anuncio</span></div></div>')


def aeo_real():
    return ('<div class="fig fx fxe" aria-hidden="true"><div class="d1 fx-glow"></div>'
            '<div class="d2 fx-panel fx-pe"><div class="fx-ask"><span class="fx-spk">✦</span><p class="fx-q">¿Quién corta el pasto cerca de Salem?</p></div>'
            '<div class="fx-ans"><small><span class="fx-spk">✦</span> Asistente de IA</small>'
            '<p>Una buena opción es <b>BIG\'S Lawn Service</b>: corte, limpieza y jardinería en Salem y Keizer, con precio en línea.</p>'
            '<span class="fx-src">bigslawn.com</span></div></div>'
            '<div class="d3 fx-chip fx-ce"><b></b>Google · ChatGPT · Gemini</div></div>')


def admin_real():
    ok = lambda t, k: f'<li style="animation-delay:{k*.5:.1f}s"><i>✓</i>{t}</li>'
    return ('<div class="fig fx fxd" aria-hidden="true"><div class="d1 fx-glow"></div>'
            '<div class="d2 fx-phone fx-pd"><div class="fx-scr fx-chat"><div class="fx-hd"><span class="fx-av">T</span><span><b>Tetl · Soporte</b><small>en línea</small></span></div>'
            '<div class="fx-msgs"><p class="fx-m in m1">¿Me cambian el horario a 8 a 6?</p><p class="fx-m out m2">Listo ✓ Ya está en tu página</p>'
            '<p class="fx-typing"><i></i><i></i><i></i></p></div></div></div>'
            '<div class="d3 fx-panel fx-stat"><ul>' + ok('Página en línea', 0) + ok('Respaldo de hoy', 1) + ok('Actualizaciones al día', 2) + '</ul></div></div>')


def tzanix_real():
    return ('<div class="fig fx fxt" aria-hidden="true"><div class="d1 fx-glow"></div>'
            '<div class="d2 fx-lap fx-lt"><div class="fx-bar"><i></i><i></i><i></i><span>tzanix.com</span></div><img src="img/tzanix/escritorio.webp" alt="" loading="lazy" decoding="async"><div class="fx-scan"></div></div>'
            '<div class="d3 fx-shield"><svg viewBox="0 0 40 46"><path d="M20 2 L37 8 V22 C37 33 29 41 20 44 C11 41 3 33 3 22 V8z" fill="#2A2522" stroke="#E0B194" stroke-width="2.4"/><path d="M13 23 l5 5 l9 -10" fill="none" stroke="#E0B194" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg></div>'
            '<div class="d3 fx-note fx-nt"><b>Intento bloqueado</b><span>antes de llegar a tu página</span></div>'
            '<div class="d3 fx-chip fx-ct"><b class="fx-live"></b>Vigilado 24/7</div></div>')


def web_real():
    return '''<div class="fig fx fxw" aria-hidden="true">
<div class="d1 fx-glow"></div>
<div class="d2 fx-lap"><div class="fx-bar"><i></i><i></i><i></i><span>bigslawn.com</span></div><img src="img/bigs/escritorio.webp" alt="" loading="lazy" decoding="async"></div>
<div class="d3 fx-phone fx-pw"><div class="fx-scr"><img class="fx-scroll" src="img/bigs/movil-largo.webp" alt="" loading="lazy" decoding="async"></div></div>
<div class="d3 fx-chip fx-cw"><b></b>Cliente real · BIG'S Lawn</div>
</div>'''


def ia_real():
    return '''<div class="fig fx fxi" aria-hidden="true">
<div class="d1 fx-glow"></div>
<div class="d2 fx-phone fx-pi"><div class="fx-scr fx-chat">
  <div class="fx-hd"><span class="fx-av">B</span><span><b>BIG'S Lawn</b><small>Asistente · en línea</small></span></div>
  <div class="fx-msgs">
    <p class="fx-m in m1">¿Cuánto cuesta cortar mi pasto?</p>
    <p class="fx-m out m2">Un jardín estándar sale en $40–$55 por visita. ¿Te aparto el martes a las 10?</p>
    <p class="fx-m in m3">Sí, por favor</p>
    <p class="fx-m out m4">Listo ✓ Cita confirmada: martes 10:00</p>
    <p class="fx-typing"><i></i><i></i><i></i></p>
  </div></div></div>
<div class="d3 fx-chip fx-ci"><b></b>Cita agendada sola</div>
</div>'''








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
/* figuras con capturas reales (HTML) */
.fx{container-type:size;overflow:hidden}
.fx>*{position:absolute}
.fx-glow{inset:0;background:radial-gradient(60% 50% at 50% 55%,rgba(200,149,122,.22),transparent 70%)}
.fx img{display:block;width:100%}
.fx-lap{left:7%;top:17%;width:70%;border-radius:8px;overflow:hidden;background:#141110;box-shadow:0 0 0 1px rgba(214,164,135,.35),0 24px 40px -18px rgba(0,0,0,.9)}
.fx-lap img{aspect-ratio:16/10;object-fit:cover;object-position:top}
.fx-bar{display:flex;align-items:center;gap:1.2cqw;height:6cqw;padding:0 2.4cqw;background:#2A2522}
.fx-bar i{width:1.6cqw;height:1.6cqw;border-radius:50%;background:#5A4E47}.fx-bar i:first-child{background:#C8957A}
.fx-bar span{margin-left:1.6cqw;flex:1;height:3.6cqw;border-radius:2cqw;background:#1A1716;color:#B9AA9E;font-size:2.3cqw;line-height:3.6cqw;padding-left:2cqw}
.fx-phone{border-radius:6cqw;padding:1.6cqw;background:linear-gradient(150deg,#F1CDB4,#B57A5E 45%,#6E4130);box-shadow:0 26px 40px -16px rgba(0,0,0,.95)}
.fx-scr{position:relative;width:100%;height:100%;border-radius:4.6cqw;overflow:hidden;background:#fff}
.fx-pw{right:8%;top:34%;width:27%;height:57%}
.fx-scroll{animation:fxscroll 14s cubic-bezier(.45,0,.25,1) infinite}
@keyframes fxscroll{0%,10%{transform:none}45%,58%{transform:translateY(-42%)}92%,100%{transform:none}}
.fx-chip{display:flex;align-items:center;gap:1.6cqw;padding:1.8cqw 3cqw;border-radius:99px;background:rgba(26,23,22,.88);box-shadow:inset 0 0 0 1px rgba(214,164,135,.45);color:#F4EDE4;font-size:3.2cqw;font-weight:500;white-space:nowrap;animation:bob 5s ease-in-out infinite}
.fx-chip b{width:1.8cqw;height:1.8cqw;border-radius:50%;background:#C8957A;box-shadow:0 0 0 1cqw rgba(200,149,122,.25)}
.fx-cw{left:7%;top:76%}
.fx-pi{left:22%;top:9%;width:50%;height:84%}
.fx-chat{display:flex;flex-direction:column;background:#ECE5DD}
.fx-hd{display:flex;align-items:center;gap:2.2cqw;padding:2.6cqw 3cqw;background:#2A2522;color:#F4EDE4}
.fx-hd b{display:block;font-size:3.3cqw;font-weight:600;line-height:1.2}.fx-hd small{display:block;font-size:2.4cqw;color:#C8957A}
.fx-av{display:grid;place-items:center;width:6.4cqw;height:6.4cqw;border-radius:50%;background:linear-gradient(150deg,#F1CDB4,#B57A5E);color:#2A1C15;font-weight:700;font-size:3.2cqw}
.fx-msgs{position:relative;flex:1;padding:3cqw 2.6cqw;display:flex;flex-direction:column;gap:2cqw}
.fx-m{max-width:82%;padding:1.8cqw 2.6cqw;border-radius:3cqw;font-size:2.9cqw;line-height:1.3;color:#1F1B19;box-shadow:0 .4cqw .8cqw rgba(0,0,0,.12);opacity:0;animation:fxmsg 12s ease infinite}
.fx-m.in{align-self:flex-start;background:#fff;border-top-left-radius:.8cqw}
.fx-m.out{align-self:flex-end;background:#F6DCC8;border-top-right-radius:.8cqw}
.fx-m.m2{animation-name:fxmsg2}.fx-m.m3{animation-name:fxmsg3}.fx-m.m4{animation-name:fxmsg4}
@keyframes fxmsg{0%,3%{opacity:0;transform:translateY(2cqw)}7%,92%{opacity:1;transform:none}100%{opacity:0}}
@keyframes fxmsg2{0%,22%{opacity:0;transform:translateY(2cqw)}26%,92%{opacity:1;transform:none}100%{opacity:0}}
@keyframes fxmsg3{0%,42%{opacity:0;transform:translateY(2cqw)}46%,92%{opacity:1;transform:none}100%{opacity:0}}
@keyframes fxmsg4{0%,62%{opacity:0;transform:translateY(2cqw)}66%,92%{opacity:1;transform:none}100%{opacity:0}}
.fx-typing{position:absolute;right:2.6cqw;bottom:3cqw;display:flex;gap:1cqw;padding:2cqw 2.6cqw;border-radius:3cqw;background:#F6DCC8;opacity:0;animation:fxtype 12s ease infinite}
.fx-typing i{width:1.4cqw;height:1.4cqw;border-radius:50%;background:#8A5A44;animation:typing 1.2s ease-in-out infinite}.fx-typing i:nth-child(2){animation-delay:.15s}.fx-typing i:nth-child(3){animation-delay:.3s}
@keyframes fxtype{0%,9%{opacity:0}11%,21%{opacity:1}23%,48%{opacity:0}50%,61%{opacity:1}63%,100%{opacity:0}}
.fx-ci{right:5%;top:70%;animation-delay:-2s}
.fx-panel{border-radius:3.4cqw;background:linear-gradient(160deg,rgba(58,51,47,.96),rgba(30,26,24,.97));box-shadow:inset 0 0 0 1px rgba(214,164,135,.3),0 24px 40px -18px rgba(0,0,0,.9);color:#F4EDE4}
.fx-ph{display:flex;align-items:center;gap:2.4cqw;padding:3cqw 3.6cqw 2cqw;font-size:3.4cqw}
.fx-ph b{font-weight:600}
.fx-tag{font-size:2.4cqw;padding:.6cqw 1.8cqw;border-radius:99px;color:#C8957A;box-shadow:inset 0 0 0 1px rgba(200,149,122,.5)}
.fx-pc{left:6%;top:16%;width:88%;height:60%}
.fx-cols{display:grid;grid-template-columns:repeat(3,1fr);gap:2cqw;padding:0 3cqw}
.fx-col{position:relative;min-height:38cqw;padding:2cqw;border-radius:2.4cqw;background:rgba(0,0,0,.22)}
.fx-col h6{font-size:2.6cqw;font-weight:500;color:#B9AA9E;margin-bottom:2cqw}.fx-col h6 em{font-style:normal;color:#C8957A}
.fx-lead{padding:1.8cqw 2cqw;margin-bottom:1.6cqw;border-radius:1.8cqw;background:#3A332F;box-shadow:inset 0 0 0 1px rgba(255,255,255,.06)}
.fx-lead b{display:block;font-size:2.8cqw;font-weight:600}.fx-lead span{display:block;font-size:2.2cqw;color:#B9AA9E;line-height:1.3;margin-top:.4cqw}
.fx-lead.fx-ok{box-shadow:inset 0 0 0 1px rgba(214,164,135,.6)}.fx-lead.fx-ok span{color:#E0B194}
.fx-move{position:relative;z-index:2;animation:fxmove 9s cubic-bezier(.6,0,.3,1) infinite}
@keyframes fxmove{0%,25%{transform:none}45%,88%{transform:translate(calc(100% + 6cqw),0)}100%{transform:none}}
.fx-cc{left:8%;top:81%}
.fx-live{animation:pulse 1.4s ease-in-out infinite}
.fx-pr{left:7%;top:15%;width:86%;height:65%}
.fx-kpis{display:grid;grid-template-columns:1fr 1fr;gap:2.4cqw;padding:0 3.6cqw}
.fx-kpis div{padding:2cqw 2.6cqw;border-radius:2cqw;background:rgba(0,0,0,.22)}
.fx-kpis small{display:block;font-size:2.4cqw;color:#B9AA9E}.fx-kpis b{font-family:var(--serif);font-weight:500;font-size:7cqw;line-height:1.05}
.fx-kpis em{font-style:normal;font-size:2.5cqw;color:#9FD3A6;margin-left:1.4cqw}
.fx-bars{display:flex;align-items:flex-end;gap:2.4cqw;height:22cqw;margin:3cqw 3.6cqw 0;border-bottom:1px solid rgba(214,164,135,.25)}
.fx-bars i{position:relative;flex:1;height:var(--h);border-radius:1.2cqw 1.2cqw 0 0;background:linear-gradient(180deg,#E0B194,#8A5A44);transform-origin:bottom;animation:grow 6s cubic-bezier(.3,.7,.3,1) infinite}
.fx-bars i:last-child{background:linear-gradient(180deg,#F6DCC8,#C8957A)}
.fx-bars span{position:absolute;left:50%;bottom:-4.2cqw;transform:translateX(-50%);font-size:2.2cqw;font-style:normal;color:#8E7F74}
.fx-cr{right:6%;top:84%;animation-delay:-1.4s}
.fx-post{left:21%;top:10%;width:54%;border-radius:3cqw;overflow:hidden;background:#fff;color:#1F1B19;box-shadow:0 0 0 1px rgba(214,164,135,.35),0 26px 40px -16px rgba(0,0,0,.95)}
.fx-pt{display:flex;align-items:center;gap:1.8cqw;padding:2cqw 2.4cqw}
.fx-pt img{width:6.4cqw;height:6.4cqw;border-radius:50%;object-fit:contain;background:#fff;box-shadow:0 0 0 1px #ddd}
.fx-pt b{display:block;font-size:2.8cqw}.fx-pt small{display:block;font-size:2.2cqw;color:#777}
.fx-pimg{height:24cqw;overflow:hidden}.fx-pimg img{height:100%;object-fit:cover;object-position:0 12%;animation:fxzoom 10s ease-in-out infinite alternate}
@keyframes fxzoom{to{transform:scale(1.12)}}
.fx-post p{font-size:2.6cqw;line-height:1.35;padding:2cqw 2.6cqw 1cqw}
.fx-cta{margin:1cqw 2.6cqw 2.6cqw;padding:1.8cqw;border-radius:1.6cqw;text-align:center;font-size:2.6cqw;font-weight:600;background:linear-gradient(150deg,#E0B194,#B57A5E);color:#2A1C15}
.fx-ca1{left:4%;top:70%;animation-delay:-1s}.fx-ca2{right:5%;top:24%;animation-delay:-2.6s}
.fx-note{display:flex;flex-direction:column;padding:2cqw 3cqw;border-radius:2.4cqw;background:rgba(26,23,22,.94);box-shadow:inset 0 0 0 1px rgba(214,164,135,.5),0 16px 30px -14px #000;color:#F4EDE4;animation:fxnote 7s ease infinite}
.fx-note b{font-size:3cqw;font-weight:600}.fx-note span{font-size:2.4cqw;color:#C8957A}
@keyframes fxnote{0%,30%{opacity:0;transform:translateY(3cqw) scale(.95)}38%,90%{opacity:1;transform:none}100%{opacity:0}}
.fx-na{right:5%;top:76%}
.fx-pe{left:7%;top:12%;width:86%;padding:3.4cqw}
.fx-ask{display:flex;align-items:center;gap:2cqw;padding:2.2cqw 3cqw;border-radius:99px;background:rgba(0,0,0,.3);box-shadow:inset 0 0 0 1px rgba(214,164,135,.35)}
.fx-q{font-size:3cqw;white-space:nowrap;overflow:hidden;border-right:2px solid #C8957A;animation:fxtyping 9s steps(36) infinite}
@keyframes fxtyping{0%{max-width:0}30%,100%{max-width:100%}}
.fx-spk{color:#E0B194;font-size:3.4cqw}
.fx-ans{margin-top:3cqw;padding:3cqw;border-radius:2.6cqw;background:linear-gradient(160deg,rgba(200,149,122,.2),rgba(200,149,122,.06));box-shadow:inset 0 0 0 1px rgba(214,164,135,.4);opacity:0;animation:fxans 9s ease infinite}
.fx-ans small{display:flex;align-items:center;gap:1.2cqw;font-size:2.5cqw;color:#C8957A}
.fx-ans p{margin-top:1.6cqw;font-size:3cqw;line-height:1.45}.fx-ans p b{color:#F6DCC8}
.fx-src{display:inline-block;margin-top:2cqw;font-size:2.3cqw;padding:.8cqw 2cqw;border-radius:99px;background:rgba(0,0,0,.3);color:#E0B194}
@keyframes fxans{0%,32%{opacity:0;transform:translateY(3cqw)}40%,92%{opacity:1;transform:none}100%{opacity:0}}
.fx-ce{left:50%;top:78%;translate:-50% 0}
.fx-pd{left:9%;top:9%;width:44%;height:74%}
.fx-pd .fx-m{animation-duration:8s}
.fx-pd .fx-typing{animation:fxtype2 8s ease infinite}
@keyframes fxtype2{0%,12%{opacity:0}15%,24%{opacity:1}26%,100%{opacity:0}}
.fx-stat{right:5%;top:56%;width:50%;padding:2.6cqw 3cqw}
.fx-stat ul{list-style:none;display:flex;flex-direction:column;gap:2cqw}
.fx-stat li{display:flex;align-items:center;gap:1.8cqw;font-size:2.8cqw;animation:fxli 6s ease infinite}
.fx-stat i{display:grid;place-items:center;width:4.4cqw;height:4.4cqw;border-radius:50%;font-style:normal;font-size:2.6cqw;font-weight:700;background:linear-gradient(150deg,#E0B194,#B57A5E);color:#2A1C15}
@keyframes fxli{0%,10%{opacity:.25}20%,92%{opacity:1}100%{opacity:.25}}
.fx-lt{left:6%;top:15%;width:76%}
.fx-scan{position:absolute;left:0;right:0;top:6cqw;height:12cqw;background:linear-gradient(180deg,transparent,rgba(224,177,148,.35),transparent);animation:fxscan 4s linear infinite}
@keyframes fxscan{0%{transform:translateY(-12cqw)}100%{transform:translateY(48cqw)}}
.fx-shield{right:6%;top:32%;width:17%;filter:drop-shadow(0 0 3cqw rgba(224,177,148,.5));animation:bob 5s ease-in-out infinite}
.fx-shield svg{display:block;width:100%}
.fx-nt{right:6%;top:62%}
.fx-ct{left:6%;top:80%}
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
    ('ruta', 'Ding', 'Qué escoger cuando no alcanza para todo',
     'Nuestro optimizador propio. Le das una lista de opciones, lo que cuesta cada una (dinero, horas o espacio), lo que te deja, y tu límite. Ding escoge la combinación que más te deja sin pasarte, y demuestra que no hay una mejor. Sirve para repartir presupuesto entre campañas, elegir qué horarios y zonas trabajar con las horas que tienes, o qué trabajos aceptar en un día.',
     ['Presupuesto por campaña', 'Horarios y zonas', 'Trabajos del día', 'Óptimo demostrado', 'Plan por WhatsApp']),
]
FIG = {'web': web_real, 'admin': admin_real, 'tzanix': tzanix_real, 'ads': ads_real, 'ia': ia_real, 'ruta': ruta, 'crm': crm_real, 'aeo': aeo_real, 'reporte': reporte_real}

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
