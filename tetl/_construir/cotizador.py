"""Cotizador de la portada: el cliente arma su paquete, ve el precio y lo manda por WhatsApp.
Precios de lista (los mismos del documento interno de precios). La lógica vive en tetl.js (#cot)."""

# grupo, tipo, [(valor, nombre, descripción, MXN, USD, banderas)]
#  banderas: p = entra al 10 % de paquete · q = se cotiza aparte · m = plan que da precio de paquete
GRUPOS = [
    ("pagina", "radio", "Tu página", [
        ("", "Sin página", "Ya tengo página o no la necesito.", 0, 0, ""),
        ("pag1", "Página de una sección", "Una página para celular con WhatsApp, llamada, mapa y tu ficha de Google.", 5500, 350, "p"),
        ("sitio", "Sitio de 4 a 6 secciones", "Inicio, servicios, galería, opiniones, contacto y formulario de cotización.", 11000, 690, "p"),
        ("motor", "Página con motor", "Cotizador de precios, reservas en línea y un panel para cambiar precios y fotos.", 19000, 1200, "p"),
    ]),
    ("agente", "radio", "Agente de IA para WhatsApp", [
        ("", "Sin agente", "Contesto yo mis mensajes.", 0, 0, ""),
        ("agb", "Agente básico", "Contesta 24/7 con la información de tu negocio y te pasa los casos que necesitan a una persona.", 5500, 350, "p"),
        ("agh", "Agente con herramientas", "Además agenda citas, cotiza y guarda los datos de cada cliente en tu tablero.", 11000, 690, "p"),
    ]),
    ("extra", "checkbox", "Extras", [
        ("vis", "Visibilidad en IA", "Ficha de Google completa y datos para salir en Google, ChatGPT y Gemini.", 5500, 350, "p"),
        ("tab", "Tablero de seguimiento", "Cada prospecto de la página, WhatsApp o anuncios, con su estado.", 7000, 450, "p"),
        ("idioma", "Segundo idioma", "Toda la página en inglés y español.", 2500, 150, ""),
        ("marca", "Identidad de marca", "Logotipo, colores y tipografía.", 6000, 390, ""),
        ("opt", "Optimizador a la medida", "Una herramienta propia para tu negocio: rutas, inventario o cálculos.", 0, 0, "q"),
    ]),
    ("plan", "radio", "Plan mensual", [
        ("", "Sin plan", "Solo el proyecto.", 0, 0, ""),
        ("presencia", "Presencia", "Alojamiento con TZANIX, dominio, HTTPS, respaldos, 2 cambios al mes y reporte básico.", 700, 59, "m"),
        ("crecimiento", "Crecimiento", "Presencia + redes y anuncios en Meta o Google, 8 imágenes al mes y reporte de publicidad.", 3900, 249, "m"),
        ("pro", "Pro", "Crecimiento + operación del agente de IA y reporte completo.", 6500, 399, "m"),
        ("sistema", "Sistema completo", "Pro + visibilidad en IA, tablero al día y junta mensual.", 9900, 599, "m"),
        ("tzx", "Protección TZANIX", "Para una página que ya tienes en otro servidor: vigilancia 24/7 y reporte mensual.", 900, 59, ""),
    ]),
]

PAQUETES = [
    ("presencia", "Presencia", "Para que te encuentren en Google.", "pagina=pag1;agente=;extra=;plan=presencia"),
    ("crecimiento", "Crecimiento", "Más clientes con anuncios en redes.", "pagina=sitio;agente=;extra=;plan=crecimiento"),
    ("pro", "Pro", "Un agente que contesta por ti.", "pagina=sitio;agente=agh;extra=;plan=pro"),
    ("sistema", "Sistema completo", "Todo medido, de la visita al cliente.", "pagina=motor;agente=agh;extra=vis,tab;plan=sistema"),
]


def html():
    pk = "".join(
        f'<label class="cot-pk"><input type="radio" name="paquete" value="{v}" data-set="{s}"><b>{n}</b><span>{d}</span><em data-pk="{v}"></em></label>'
        for v, n, d, s in PAQUETES)
    pk += '<label class="cot-pk"><input type="radio" name="paquete" value="medida" data-set="" checked><b>A mi medida</b><span>Elige tú cada parte abajo.</span><em>—</em></label>'
    grupos = ""
    for i, (g, tipo, titulo, ops) in enumerate(GRUPOS, 2):
        o = ""
        for j, (v, n, d, mxn, usd, fl) in enumerate(ops):
            chk = " checked" if tipo == "radio" and j == 0 else ""
            o += (f'<label class="cot-o"><input type="{tipo}" name="{g}" value="{v}" data-mxn="{mxn}" data-usd="{usd}" data-fl="{fl}"{chk}>'
                  f'<span class="cot-n">{n}</span><span class="cot-p"></span><span class="cot-d">{d}</span></label>')
        grupos += f'<div class="cot-g"><p class="cot-t"><i>{i}</i>{titulo}</p><div class="cot-os">{o}</div></div>'
    return f'''<section class="sec" id="cotizar">
  <div class="wrap">
    <div class="sec-head rv"><h2>Cotiza tu proyecto</h2><span class="label">Precio al instante</span></div>
    <p class="lead rv" style="max-width:48ch">Elige un paquete o arma el tuyo. Ves el precio al momento y nos lo mandas por WhatsApp para prepararte la cotización formal.</p>
    <form class="cot rv" id="cot" novalidate>
      <div class="cot-opts">
        <div class="cot-mon" role="group" aria-label="Moneda"><span>Ver precios en</span><button type="button" data-mon="MXN" aria-pressed="true">MXN · México</button><button type="button" data-mon="USD" aria-pressed="false">USD · Estados Unidos</button></div>
        <div class="cot-g"><p class="cot-t"><i>1</i>Elige un paquete</p><div class="cot-pks">{pk}</div><p class="cot-hint">Los paquetes tienen 10 % menos en el proyecto con 6 meses mínimo del plan. ¿Sin capital para empezar? Mira el <a href="#socio">Plan Socio</a>.</p></div>
        {grupos}
        <div class="cot-bar" aria-hidden="true"><span>Proyecto <b data-cot="proy">$0</b></span><span>Mensual <b data-cot="mes">$0</b></span><a href="#cot-sum">Ver cotización ↓</a></div>
      </div>
      <aside class="cot-sum" id="cot-sum" aria-live="polite">
        <h3>Tu cotización</h3>
        <ul class="cot-lines" id="cot-lines"></ul>
        <dl class="cot-tot">
          <div class="cot-desc" hidden><dt>Precio de paquete (−10 %)</dt><dd data-cot="desc"></dd></div>
          <div><dt>Proyecto</dt><dd data-cot="proy">$0</dd></div>
          <div><dt>Anticipo para empezar (50 %)</dt><dd data-cot="ant">$0</dd></div>
          <div class="big"><dt>Mensualidad</dt><dd data-cot="mes">$0</dd></div>
        </dl>
        <p class="cot-small">Precios sin IVA. Los anuncios se pagan directo a Meta o Google. El consumo del agente (IA y mensajes de WhatsApp) va incluido en los planes Pro y Sistema completo hasta un límite de uso; sin esos planes se cobra según uso.</p>
        <label class="cot-f">Tu nombre<input name="nombre" autocomplete="name" required></label>
        <label class="cot-f">Tu negocio<input name="negocio" autocomplete="organization" required></label>
        <label class="cot-f">¿Algo más que debamos saber? (opcional)<textarea name="notas" rows="2" maxlength="400"></textarea></label>
        <button class="pill" type="submit">Enviar mi cotización por WhatsApp</button>
        <p class="cot-small" id="cot-note"></p>
      </aside>
    </form>
    <div class="socio rv" id="socio">
      <div>
        <span class="label">Plan Socio</span>
        <h3>¿Tienes un buen proyecto, pero no el capital?</h3>
        <p class="socio-lead">Construimos tu sistema completo sin anticipo y crecemos contigo. Pagas la página cuando tu negocio ya esté vendiendo y nos compartes el 20 % de la ganancia que te traigan los clientes que lleguen por la página, el agente o la publicidad.</p>
        <ol class="socio-pasos">
          <li><b>Nos mandas tu proyecto.</b> Qué vendes, a quién y cuánto vendes hoy.</li>
          <li><b>Lo evaluamos.</b> Si vemos que el sistema te puede traer clientes, te proponemos el plan.</li>
          <li><b>Lo armamos todo.</b> Página, agente de IA, publicidad, alojamiento con TZANIX y reportes.</li>
          <li><b>Crecemos juntos.</b> Cada mes vemos en el reporte qué clientes llegaron por el sistema; de esa ganancia, 20 % es nuestro.</li>
        </ol>
        <p class="cot-small">Cupo limitado: aceptamos pocos proyectos a la vez. Todo queda por escrito en un contrato.</p>
      </div>
      <form class="socio-form" id="socio-form" novalidate>
        <label class="cot-f">Tu nombre<input name="nombre" autocomplete="name" required></label>
        <label class="cot-f">Tu negocio o proyecto<input name="negocio" required></label>
        <label class="cot-f">¿Qué vendes y a quién?<textarea name="vende" rows="3" maxlength="500" required></textarea></label>
        <label class="cot-f">¿Cuánto vendes al mes hoy? (aproximado)<input name="ventas" inputmode="text" placeholder="Ej. $30,000 o apenas empiezo"></label>
        <button class="pill" type="submit">Mandar mi proyecto por WhatsApp</button>
        <p class="cot-small" id="socio-note"></p>
      </form>
    </div>
'''

CSS = '''
/* Cotizador */
.cot{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(0,1fr);gap:clamp(28px,4vw,64px);margin-top:clamp(36px,4vw,56px);align-items:start}
.cot-g+.cot-g{margin-top:36px}
.cot-mon{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-bottom:28px;font-size:13px;color:var(--ink-2)}
.cot-mon span{margin-right:4px}
.cot-mon button{font:inherit;color:var(--ink-2);background:transparent;border:1px solid var(--line);border-radius:99px;padding:7px 14px;cursor:pointer;transition:border-color .25s var(--ease),color .25s var(--ease)}
.cot-mon button[aria-pressed="true"]{color:var(--copper-2);border-color:var(--copper)}
.cot-t{display:flex;align-items:center;gap:12px;font-size:13px;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-2);margin-bottom:14px}
.cot-t i{font-style:normal;width:26px;height:26px;display:grid;place-items:center;border:1px solid var(--copper);border-radius:50%;color:var(--copper-2);letter-spacing:0;font-size:12px}
.cot-pks{display:grid;grid-template-columns:repeat(auto-fit,minmax(128px,1fr));gap:10px}
.cot-pk,.cot-o{position:relative;display:block;border:1px solid var(--line);border-radius:6px;cursor:pointer;transition:border-color .25s var(--ease),background .25s var(--ease)}
.cot-pk{padding:16px}
.cot-pk b{display:block;font-weight:500;font-size:17px}
.cot-pk span{display:block;font-size:14px;color:var(--ink-2);margin-top:4px}
.cot-pk em{display:block;font-style:normal;color:var(--copper-2);font-size:14px;margin-top:10px;font-variant-numeric:tabular-nums}
.cot-pk input,.cot-o input{position:absolute;opacity:0;pointer-events:none}
.cot-pk:hover,.cot-o:hover{border-color:rgba(214,164,135,.5)}
.cot-pk:has(input:checked),.cot-o:has(input:checked){border-color:var(--copper);background:rgba(214,164,135,.08)}
.cot-pk:has(input:focus-visible),.cot-o:has(input:focus-visible){outline:2px solid var(--copper-2);outline-offset:2px}
.cot-hint{font-size:14px;color:var(--ink-3);margin-top:10px}
.cot-os{display:grid;gap:8px}
.cot-o{display:grid;grid-template-columns:22px 1fr auto;column-gap:12px;row-gap:2px;padding:14px 16px;align-items:baseline}
.cot-o::before{content:"";grid-row:1/span 2;width:16px;height:16px;border:1.5px solid var(--ink-3);border-radius:50%;align-self:start;margin-top:3px;transition:all .2s}
.cot-o:has(input[type=checkbox])::before{border-radius:4px}
.cot-o:has(input:checked)::before{border-color:var(--copper);background:var(--copper);box-shadow:inset 0 0 0 3px var(--bg,#1A1817)}
.cot-n{font-weight:500}
.cot-p{color:var(--copper-2);font-variant-numeric:tabular-nums;white-space:nowrap;text-align:right}
.cot-d{grid-column:2/4;font-size:14px;color:var(--ink-2)}
.cot-sum{position:sticky;top:96px;border:1px solid var(--line);border-radius:8px;padding:clamp(20px,2.4vw,32px);background:rgba(255,255,255,.02)}
.cot-sum h3{font-family:var(--serif);font-weight:500;font-size:clamp(26px,2.4vw,34px);color:var(--copper-2)}
.cot-lines{list-style:none;padding:0;margin:16px 0;display:grid;gap:8px;font-size:15px;color:var(--ink-2)}
.cot-lines li{display:flex;justify-content:space-between;gap:12px}
.cot-lines li b{font-weight:400;color:var(--ink);white-space:nowrap;font-variant-numeric:tabular-nums}
.cot-lines .vacio{color:var(--ink-3)}
.cot-tot{border-top:1px solid var(--line);padding-top:14px;display:grid;gap:8px}
.cot-tot div{display:flex;justify-content:space-between;gap:12px;font-size:15px}
.cot-tot dt{color:var(--ink-2)}
.cot-tot dd{margin:0;font-variant-numeric:tabular-nums;white-space:nowrap}
.cot-tot .big{font-size:18px}
.cot-tot .big dd,.cot-tot div:nth-child(2) dd{font-family:var(--serif);font-size:clamp(24px,2.2vw,30px);color:var(--copper-2);line-height:1}
.cot-desc dd{color:#7FD4A0}
.cot-small{font-size:13px;color:var(--ink-3);margin:12px 0}
.cot-f{display:block;font-size:14px;color:var(--ink-2);margin-top:12px}
.cot-f input,.cot-f textarea{display:block;width:100%;margin-top:6px;padding:11px 12px;border:1px solid var(--line);border-radius:4px;background:transparent;color:var(--ink);font:inherit;font-size:16px}
.cot-f input:focus,.cot-f textarea:focus{outline:none;border-color:var(--copper)}
.cot-f.err input{border-color:#E06B5F}
.cot-sum .pill{width:100%;justify-content:center;margin-top:16px}
.cot-bar{display:none}
.cot-hint a{color:var(--copper-2);text-decoration:underline;text-underline-offset:3px}
.socio{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1fr);gap:clamp(28px,4vw,64px);margin:clamp(56px,7vw,96px) 0 clamp(40px,5vw,64px);padding:clamp(24px,3.4vw,48px);border:1px solid rgba(214,164,135,.4);border-radius:10px;background:radial-gradient(120% 120% at 0% 0%,rgba(214,164,135,.12),transparent 60%)}
.socio h3{font-family:var(--serif);font-weight:500;font-size:clamp(30px,3.2vw,46px);line-height:1.08;letter-spacing:-.02em;color:var(--copper-2);margin-top:14px;max-width:18ch}
.socio-lead{color:var(--ink-2);font-size:clamp(16px,1.3vw,19px);margin-top:16px;max-width:52ch}
.socio-pasos{list-style:none;counter-reset:p;padding:0;margin:24px 0 0;display:grid;gap:14px}
.socio-pasos li{counter-increment:p;position:relative;padding-left:40px;color:var(--ink-2);font-size:15px}
.socio-pasos li::before{content:counter(p);position:absolute;left:0;top:0;width:26px;height:26px;display:grid;place-items:center;border:1px solid var(--copper);border-radius:50%;color:var(--copper-2);font-size:12px}
.socio-pasos b{color:var(--ink);font-weight:500}
.socio-form .pill{width:100%;justify-content:center;margin-top:16px}
@media (max-width:900px){.socio{grid-template-columns:1fr}}
@media (max-width:900px){
  .cot{grid-template-columns:1fr}
  .cot-sum{position:static}
  .cot-bar{position:sticky;bottom:0;z-index:5;display:flex;justify-content:space-between;align-items:center;gap:10px;margin:24px -16px 0;padding:12px 16px;background:rgba(20,18,17,.94);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);border-top:1px solid var(--line);font-size:13px;color:var(--ink-2)}
  .cot-bar b{display:block;color:var(--copper-2);font-weight:500;font-size:16px}
  .cot-bar a{color:var(--ink);font-size:14px;white-space:nowrap}
}
'''
