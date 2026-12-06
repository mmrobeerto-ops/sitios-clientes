/* ====== CONFIGURA AQUÍ (lo usan todas las páginas) ====== */
const CONFIG = {
  whatsapp: "",   // ej. "5216640000000" (52 + 1 + número, sin espacios)
  correo: "",     // ej. "hola@tetl.mx"
  telefono: "",   // ej. "664 000 0000"
  redes: { instagram: "", facebook: "", linkedin: "", github: "" },
  lawn: { url: "https://bigslawn.com" },                         // dirección del sitio de Big's Lawn Service
  repos: { aether: "", tzanix: "" },         // GitHub de aether-core y TZANIX
  agente: { url: "" }                        // opcional: endpoint de un agente real para la demo (POST {negocio, mensaje} → {respuesta})
};
/* ======================================================== */

(function () {
  const EN = (document.documentElement.lang || "").startsWith("en");
  const T = EN ? {
    waHola: "Hi, I'd like to talk about a project with Tetl Digital.",
    waForm: (n, b, t) => `Hi, I'm ${n} from ${b}. I'm interested in: ${t}.`,
    asunto: "Project · ", pronto: "Contact options are coming soon. Thanks for reaching out.",
    hola: n => `Hi! I'm the assistant for ${n}. How can I help?`, sinConexion: "I couldn't reach the agent. Please try again.", cache: "cached"
  } : {
    waHola: "Hola, quiero hablar de un proyecto con Tetl Digital.",
    waForm: (n, b, t) => `Hola, soy ${n} de ${b}. Me interesa: ${t}.`,
    asunto: "Proyecto · ", pronto: "El contacto se activa muy pronto. Gracias por escribir.",
    hola: n => `¡Hola! Soy el asistente de ${n}. ¿En qué te ayudo?`, sinConexion: "No pude conectar con el agente. Intenta de nuevo.", cache: "en caché"
  };
  // carpeta donde vive este script (sirve igual desde /en/ y /casos/)
  const BASE = (document.currentScript && document.currentScript.src || "").replace(/tetl\.js(\?.*)?$/, "");
  const $ = (q, el = document) => el.querySelector(q);
  const $$ = (q, el = document) => [...el.querySelectorAll(q)];
  const ext = (a, url) => { a.href = url; a.target = "_blank"; a.rel = "noopener"; };
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;

  $$("[data-yr]").forEach(e => e.textContent = new Date().getFullYear());

  // Contacto directo
  const wa = txt => `https://wa.me/${CONFIG.whatsapp}?text=${encodeURIComponent(txt)}`;
  $$("[data-correo]").forEach(a => { if (CONFIG.correo) { a.href = "mailto:" + CONFIG.correo; a.textContent = CONFIG.correo; } else a.remove(); });
  $$("[data-tel]").forEach(a => { if (CONFIG.telefono) { a.href = "tel:+52" + CONFIG.telefono.replace(/\D/g, ""); a.textContent = CONFIG.telefono; } else a.remove(); });
  $$("[data-wa]").forEach(a => { if (CONFIG.whatsapp) ext(a, wa(T.waHola)); });
  $$("[data-red]").forEach(a => { const u = CONFIG.redes[a.dataset.red]; if (u) ext(a, u); else a.remove(); });
  $$("[data-repo]").forEach(a => { const u = CONFIG.repos[a.dataset.repo]; if (u) ext(a, u); else a.addEventListener("click", e => e.preventDefault()); });
  $$("[data-redes]").forEach(el => { if (!el.querySelector("a")) el.remove(); });

  // Formulario → WhatsApp (o correo)
  const form = $("#form");
  if (form) form.addEventListener("submit", e => {
    e.preventDefault();
    const f = new FormData(form);
    const sel = form.querySelector('[name="tipo"]:checked');   // el texto visible ya viene traducido en /en/
    const det = (f.get("detalle") || "").trim();
    const msg = T.waForm(f.get("nombre"), f.get("negocio"), sel ? sel.nextElementSibling.textContent : "") + (det ? "\n\n" + det : "");
    if (CONFIG.whatsapp) window.open(wa(msg), "_blank", "noopener");
    else if (CONFIG.correo) location.href = `mailto:${CONFIG.correo}?subject=${encodeURIComponent(T.asunto + f.get("negocio"))}&body=${encodeURIComponent(msg)}`;
    else $("#note").textContent = T.pronto;
  });

  // Cotizador: precio al instante y envío por WhatsApp. Precios en data-mxn / data-usd.
  // Moneda: USD en /en/ o si el navegador es de EE. UU.; se cambia con los botones y se recuerda.
  const cot = $("#cot");
  if (cot) {
    let USD = EN || (navigator.languages || [navigator.language]).some(l => /-US$/i.test(l || ""));
    try { const m = localStorage.getItem("tetl-moneda"); if (m) USD = m === "USD"; } catch (e) {}
    const C = EN ? {
      mes: "/mo", nada: "Choose what you need to see the price.", cotiza: "quoted separately",
      plan: "Plan", paquete: "Package", medida: "Custom", desc: "Package price (−10%)", proy: "Project", ant: "Deposit to start (50%)", mens: "Monthly",
      hola: "Hi, I built this quote on aureasystems.mx:", nom: "Name", neg: "Business", notas: "Notes",
      falta: "Add your name and business so we know who's asking."
    } : {
      mes: "/mes", nada: "Elige lo que necesitas para ver el precio.", cotiza: "se cotiza aparte",
      plan: "Plan", paquete: "Paquete", medida: "A mi medida", desc: "Precio de paquete (−10 %)", proy: "Proyecto", ant: "Anticipo para empezar (50 %)", mens: "Mensualidad",
      hola: "Hola, armé esta cotización en aureasystems.mx:", nom: "Nombre", neg: "Negocio", notas: "Notas",
      falta: "Escribe tu nombre y tu negocio para saber quién nos escribe."
    };
    const precio = el => +(USD ? el.dataset.usd : el.dataset.mxn) || 0;
    const fmt = n => "$" + Math.round(n).toLocaleString("en-US");
    const mon = () => USD ? "USD" : "MXN";
    const paso = () => USD ? 5 : 50;   // el precio de paquete se redondea hacia abajo a $5 USD o $50 MXN
    const opciones = $$(".cot-o input", cot);
    const precios = () => opciones.forEach(i => { const p = $(".cot-p", i.closest("label")); const v = precio(i);
      p.textContent = i.dataset.fl.includes("q") ? C.cotiza : v ? fmt(v) + (i.name === "plan" ? C.mes : "") : ""; });

    const calcula = () => {
      const sel = opciones.filter(i => i.checked && i.value);
      const proyecto = sel.filter(i => i.name !== "plan"), plan = sel.find(i => i.name === "plan");
      const lista = proyecto.reduce((s, i) => s + precio(i), 0);
      const conPaquete = plan && plan.dataset.fl.includes("m") && proyecto.some(i => i.name === "pagina");
      const base = proyecto.filter(i => i.dataset.fl.includes("p")).reduce((s, i) => s + precio(i), 0);
      const total = conPaquete ? Math.floor((lista - base * 0.1) / paso()) * paso() : lista;
      return { sel, proyecto, plan, lista, total, desc: lista - total, mes: plan ? precio(plan) : 0 };
    };
    const nombre = i => $(".cot-n", i.closest("label")).textContent;
    const pinta = () => {
      const r = calcula();
      const ul = $("#cot-lines"); ul.innerHTML = "";
      if (!r.sel.length) ul.innerHTML = `<li class="vacio">${C.nada}</li>`;
      r.sel.forEach(i => { const li = document.createElement("li"); const s = document.createElement("span"); const b = document.createElement("b");
        s.textContent = (i.name === "plan" ? C.plan + " " : "") + nombre(i);
        b.textContent = i.dataset.fl.includes("q") ? C.cotiza : fmt(precio(i)) + (i.name === "plan" ? C.mes : "");
        li.append(s, b); ul.append(li); });
      $$('[data-cot="proy"]', cot).forEach(e => e.textContent = fmt(r.total));
      $$('[data-cot="mes"]', cot).forEach(e => e.textContent = fmt(r.mes) + C.mes);
      $('[data-cot="ant"]', cot).textContent = fmt(r.total / 2);
      $(".cot-desc", cot).hidden = !r.desc; $('[data-cot="desc"]', cot).textContent = "−" + fmt(r.desc);
      return r;
    };
    // Paquetes: rellenan las opciones; si luego cambias algo a mano, pasa a "A mi medida"
    const aplica = set => {
      const m = Object.fromEntries(set.split(";").map(p => p.split("=")));
      opciones.forEach(i => { const v = (m[i.name] || "").split(","); i.checked = i.type === "radio" ? i.value === (m[i.name] || "") : v.includes(i.value); });
    };
    const estado = () => ["pagina", "agente", "extra", "plan"].map(g => g + "=" + opciones.filter(i => i.name === g && i.checked && i.value).map(i => i.value).join(",")).join(";");
    const paquetes = $$('[name="paquete"]', cot);
    const tarjetas = () => paquetes.forEach(p => {
      if (p.dataset.set) {   // precio de cada paquete en su tarjeta
        const antes = estado(); aplica(p.dataset.set); const r = calcula();
        $(`[data-pk="${p.value}"]`, cot).textContent = fmt(r.total) + " + " + fmt(r.mes) + C.mes; aplica(antes);
      }
    });
    paquetes.forEach(p => p.addEventListener("change", () => { if (p.dataset.set) aplica(p.dataset.set); pinta(); }));
    opciones.forEach(i => i.addEventListener("change", () => {
      const e = estado(); const igual = paquetes.find(p => p.dataset.set === e);
      (igual || paquetes.find(p => p.value === "medida")).checked = true; pinta();
    }));
    const botones = $$("[data-mon]", cot);
    const moneda = () => {
      botones.forEach(b => b.setAttribute("aria-pressed", String((b.dataset.mon === "USD") === USD)));
      precios(); tarjetas(); pinta();
    };
    botones.forEach(b => b.addEventListener("click", () => {
      USD = b.dataset.mon === "USD";
      try { localStorage.setItem("tetl-moneda", mon()); } catch (e) {}
      moneda();
    }));
    moneda();

    cot.addEventListener("submit", ev => {
      ev.preventDefault();
      const f = new FormData(cot), r = pinta();
      const nom = (f.get("nombre") || "").trim(), neg = (f.get("negocio") || "").trim(), notas = (f.get("notas") || "").trim();
      $$(".cot-f", cot).forEach(l => l.classList.toggle("err", !!$("input[required]", l) && !$("input", l).value.trim()));
      if (!nom || !neg) { $("#cot-note").textContent = C.falta; return; }
      if (!r.sel.length) { $("#cot-note").textContent = C.nada; return; }
      const pk = paquetes.find(p => p.checked);
      const lineas = r.sel.map(i => "• " + (i.name === "plan" ? C.plan + " " : "") + nombre(i) + ": " +
        (i.dataset.fl.includes("q") ? C.cotiza : fmt(precio(i)) + (i.name === "plan" ? C.mes : "")));
      const msg = [C.hola, "", `${C.paquete}: ${pk.value === "medida" ? C.medida : $("b", pk.closest("label")).textContent}`, ...lineas, "",
        ...(r.desc ? [`${C.desc}: −${fmt(r.desc)}`] : []),
        `${C.proy}: ${fmt(r.total)} ${mon()} · ${C.ant}: ${fmt(r.total / 2)}`,
        `${C.mens}: ${fmt(r.mes)} ${mon()}`, "",
        `${C.nom}: ${nom}`, `${C.neg}: ${neg}`, ...(notas ? [`${C.notas}: ${notas}`] : [])].join("\n");
      if (CONFIG.whatsapp) { $("#cot-note").textContent = ""; window.open(wa(msg), "_blank", "noopener"); }
      else if (CONFIG.correo) location.href = `mailto:${CONFIG.correo}?subject=${encodeURIComponent(T.asunto + neg)}&body=${encodeURIComponent(msg)}`;
      else $("#cot-note").textContent = T.pronto;
    });
  }

  // Plan Socio: el proyecto llega por WhatsApp para evaluarlo
  const socio = $("#socio-form");
  if (socio) socio.addEventListener("submit", ev => {
    ev.preventDefault();
    const f = new FormData(socio), v = k => (f.get(k) || "").trim();
    $$(".cot-f", socio).forEach(l => { const i = $("[required]", l); l.classList.toggle("err", !!i && !i.value.trim()); });
    if (!v("nombre") || !v("negocio") || !v("vende")) { $("#socio-note").textContent = EN ? "Please fill in your name, your business and what you sell." : "Escribe tu nombre, tu negocio y qué vendes."; return; }
    const msg = (EN ? ["Hi, I'd like to apply for the Partner Plan:", "", `Name: ${v("nombre")}`, `Business: ${v("negocio")}`, `What I sell and to whom: ${v("vende")}`, `Monthly sales today: ${v("ventas") || "—"}`]
                    : ["Hola, quiero aplicar al Plan Socio:", "", `Nombre: ${v("nombre")}`, `Negocio: ${v("negocio")}`, `Qué vendo y a quién: ${v("vende")}`, `Ventas al mes hoy: ${v("ventas") || "—"}`]).join("\n");
    if (CONFIG.whatsapp) { $("#socio-note").textContent = ""; window.open(wa(msg), "_blank", "noopener"); }
    else if (CONFIG.correo) location.href = `mailto:${CONFIG.correo}?subject=${encodeURIComponent((EN ? "Partner Plan · " : "Plan Socio · ") + v("negocio"))}&body=${encodeURIComponent(msg)}`;
    else $("#socio-note").textContent = T.pronto;
  });

  // Botones "Pedir diagnóstico", "Cotizar proyecto"…: dejan elegida esa opción en el formulario
  $$("[data-interes]").forEach(a => a.addEventListener("click", () => {
    const r = form && form.querySelector(`[name="tipo"][value="${a.dataset.interes}"]`);
    if (r) r.checked = true;
  }));

  // Menú
  const btn = $("#burger"), menu = $("#menu");
  const setMenu = o => { menu.classList.toggle("open", o); btn.setAttribute("aria-expanded", o); document.body.style.overflow = o ? "hidden" : ""; };
  if (btn) {
    btn.addEventListener("click", () => setMenu(!menu.classList.contains("open")));
    $$("a", menu).forEach(a => a.addEventListener("click", () => setMenu(false)));
    addEventListener("keydown", e => { if (e.key === "Escape") setMenu(false); });
  }

  // Barra: sombra al bajar y se oculta al bajar rápido
  const nav = $("#nav"); let lastY = 0;
  addEventListener("scroll", () => {
    const y = scrollY;
    nav.classList.toggle("scrolled", y > 8);
    nav.classList.toggle("hide", y > lastY + 4 && y > 500 && !(menu && menu.classList.contains("open")));
    if (y < lastY) nav.classList.remove("hide");
    lastY = y;
  }, { passive: true });

  // Aparición suave
  const io = new IntersectionObserver(es => es.forEach(en => { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } }), { rootMargin: "0px 0px -6% 0px" });
  $$(".rv").forEach(el => io.observe(el));

  // Acordeón: uno abierto a la vez dentro de cada grupo
  $$("[data-acc]").forEach(g => $$("details", g).forEach(d => d.addEventListener("toggle", () => {
    if (d.open) $$("details", g).forEach(o => { if (o !== d) o.open = false; });
  })));

  // Reel: altura visible para el recorrido animado
  const reel = $("#reel");
  if (reel) {
    const view = $(".view", reel), img = $("img", view);
    const setVh = () => img.style.setProperty("--vh", view.clientHeight + "px");
    addEventListener("resize", setVh); img.complete ? setVh() : img.addEventListener("load", setVh); setVh();
  }

  // Showreel: arranca solo. Los navegadores no dejan sonar un video sin que la persona toque la página,
  // así que arranca en silencio y el sonido se activa con el primer toque, clic o tecla.
  const reel2 = $("#reel2"), quieto = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const snd = $(".reel2-snd");
  const marcaSnd = () => {
    if (!snd || !reel2) return;
    const txt = snd.dataset[reel2.muted ? "on" : "off"];
    snd.classList.toggle("on", !reel2.muted); snd.setAttribute("aria-label", txt); $("span", snd).textContent = txt;
  };
  if (reel2) {
    if (quieto) { reel2.removeAttribute("autoplay"); reel2.pause(); }
    else {
      reel2.muted = false;  // intenta con sonido; si el navegador no deja, sigue en silencio
      reel2.play().catch(() => { reel2.muted = true; return reel2.play().catch(() => {}); }).finally(marcaSnd);
      const eventos = ["pointerdown", "keydown", "touchstart"];
      const primerToque = e => {
        if (e.target.closest && e.target.closest(".reel2-snd, .reel2-full, #modal")) return;
        eventos.forEach(t => window.removeEventListener(t, primerToque, true));
        reel2.muted = false; reel2.play().catch(() => {}); marcaSnd();
      };
      eventos.forEach(t => window.addEventListener(t, primerToque, { capture: true, passive: true }));
    }
    if (snd) snd.addEventListener("click", () => { reel2.muted = !reel2.muted; if (reel2.paused) reel2.play().catch(() => {}); marcaSnd(); });
    marcaSnd();
  }

  // Servicios: tarjetas con figuras que se inclinan con el dedo o el mouse y se abren al tocarlas
  const grid = $("#svc-grid");
  if (grid) {
    const cards = $$(".svc-card", grid);
    const set = (c, x, y) => { c.style.setProperty("--mx", x.toFixed(3)); c.style.setProperty("--my", y.toFixed(3)); };
    cards.forEach(c => {
      const st = $(".svc-stage", c), btn = $(".svc-plus", c);
      st.addEventListener("pointermove", e => { const r = st.getBoundingClientRect(); set(c, (e.clientX - r.left) / r.width * 2 - 1, (e.clientY - r.top) / r.height * 2 - 1); });
      st.addEventListener("pointerleave", () => set(c, 0, 0));
      c.addEventListener("click", e => {
        if (e.target.closest("a")) return;
        const on = !c.classList.contains("open"); c.classList.toggle("open", on); btn.setAttribute("aria-expanded", on);
      });
    });
    // En el celular las figuras siguen la inclinación del teléfono (donde el navegador lo permite)
    window.addEventListener("deviceorientation", e => {
      if (e.gamma == null) return;
      const x = Math.max(-1, Math.min(1, e.gamma / 25)), y = Math.max(-1, Math.min(1, (e.beta - 45) / 25));
      cards.forEach(c => set(c, x, y));
    }, { passive: true });
    // Pausa las animaciones cuando no se ven, para no gastar batería
    if ("IntersectionObserver" in window) new IntersectionObserver(([en]) => {
      grid.classList.toggle("quieto", !en.isIntersecting);
      $$("svg", grid).forEach(s => en.isIntersecting ? s.unpauseAnimations() : s.pauseAnimations());
    }).observe(grid);
  }
  // Showreel a pantalla completa
  const modal = $("#modal"), vid = $("#vid"), plays = $$("[data-reel], #play");
  let play = plays[0];
  if (modal && play) {
    const open = e => {
      play = e && e.currentTarget || play;
      if (!vid.src) {
        const mp4 = !!vid.canPlayType('video/mp4; codecs="avc1.42E01E"');
        vid.src = BASE + (mp4 ? "video/tetl-showreel.mp4" : "video/tetl-showreel-ligero.webm");
      }
      if (reel2) reel2.pause();
      modal.hidden = false; document.body.style.overflow = "hidden";
      vid.currentTime = +(play.dataset.start || 0); vid.play().catch(() => {}); $("#close").focus();
    };
    const close = () => { vid.pause(); modal.hidden = true; document.body.style.overflow = ""; if (reel2 && !quieto) reel2.play().catch(() => {}); play.focus(); };
    plays.forEach(b => b.addEventListener("click", open));
    $("#close").addEventListener("click", close);
    modal.addEventListener("click", e => { if (e.target === modal) close(); });
    vid.addEventListener("ended", close);
    addEventListener("keydown", e => { if (e.key === "Escape" && !modal.hidden) close(); });
  }

  // Demo del agente de IA: guiada con respuestas de ejemplo; libre si CONFIG.agente.url apunta a un agente real
  const demoData = $("#demo-data");
  if (demoData) {
    const D = JSON.parse(demoData.textContent), body = $("#demo-body"), sugs = $("#demo-sugs"), chips = $("#demo-chips");
    const esc = t => t.replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
    let cur = null, busy = false;
    const bubble = (txt, who) => { const b = document.createElement("div"); b.className = "bub " + who; b.innerHTML = esc(txt); body.appendChild(b); body.scrollTop = body.scrollHeight; return b; };
    const reply = async (q, a) => {
      busy = true; $$(".sug", sugs).forEach(s => s.disabled = true);
      bubble(q, "out");
      const t = bubble("", "in"); t.innerHTML = '<span class="typing"><i></i><i></i><i></i></span>';
      let txt = a;
      if (CONFIG.agente && CONFIG.agente.url) {
        try {
          const r = await fetch(CONFIG.agente.url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ negocio: cur, mensaje: q }) });
          txt = (await r.json()).respuesta || a || "…";
        } catch { txt = a || T.sinConexion; }
      } else await new Promise(r => setTimeout(r, reduce ? 0 : 900 + Math.min(a.length * 12, 1400)));
      t.innerHTML = esc(txt); body.scrollTop = body.scrollHeight;
      busy = false; $$(".sug", sugs).forEach(s => s.disabled = !!s.dataset.used);
    };
    const load = k => {
      cur = k; const n = D[k];
      $$(".chip", chips).forEach(c => c.setAttribute("aria-selected", c.dataset.k === k));
      $("#demo-name").textContent = n.nombre; $("#demo-av").textContent = n.nombre[0];
      body.innerHTML = ""; bubble(T.hola(n.nombre), "in");
      sugs.innerHTML = "";
      n.preguntas.forEach(([q, a]) => {
        const b = document.createElement("button"); b.type = "button"; b.className = "sug"; b.textContent = q;
        b.addEventListener("click", () => { if (busy) return; b.dataset.used = 1; reply(q, a); });
        sugs.appendChild(b);
      });
    };
    Object.entries(D).forEach(([k, n]) => {
      const c = document.createElement("button"); c.type = "button"; c.className = "chip"; c.dataset.k = k; c.setAttribute("role", "tab"); c.textContent = n.giro;
      c.addEventListener("click", () => !busy && load(k)); chips.appendChild(c);
    });
    load(Object.keys(D)[0]);
    if (CONFIG.agente && CONFIG.agente.url) {
      const f = $("#demo-form"); f.hidden = false;
      f.addEventListener("submit", e => { e.preventDefault(); const v = $("#demo-in").value.trim(); if (v && !busy) { $("#demo-in").value = ""; reply(v, ""); } });
    }
  }

  // Monolito: se inclina con el cursor; en pantallas táctiles, al hacer scroll
  const stone = $("#stone"), obj = $("#stone-obj");
  if (stone && obj && !reduce) {
    const set = (rx, ry) => {
      obj.style.transform = `rotateX(${rx}deg) rotateY(${ry}deg)`;
      obj.style.setProperty("--sx", (50 + ry * 4) + "%"); obj.style.setProperty("--sy", (40 - rx * 4) + "%");
    };
    if (matchMedia("(hover:hover) and (pointer:fine)").matches) {
      stone.addEventListener("pointermove", e => {
        const r = stone.getBoundingClientRect();
        const x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
        set(-y * 16, x * 20);
      });
      stone.addEventListener("pointerleave", () => set(0, 0));
    } else {
      addEventListener("scroll", () => {
        const r = stone.getBoundingClientRect(), k = (r.top + r.height / 2) / innerHeight - .5;
        if (k > -1 && k < 1) set(k * 10, k * -14);
      }, { passive: true });
    }
  }

  // Mediciones reales de esta página (Navigation Timing). Solo se muestran si el navegador las da.
  const metrics = $("#metrics");
  if (metrics && "performance" in window) addEventListener("load", () => setTimeout(() => {
    const nav = performance.getEntriesByType("navigation")[0];
    if (!nav || !nav.responseStart || location.protocol === "file:") return;
    const load = Math.round(nav.loadEventEnd || performance.now());
    const ttfb = Math.round(nav.responseStart - nav.requestStart);
    const bytes = [nav, ...performance.getEntriesByType("resource")].reduce((s, e) => s + (e.transferSize || 0), 0);
    $("#m-load").textContent = load >= 1000 ? (load / 1000).toFixed(2) + " s" : load + " ms";
    // 0 ms = la página salió de la memoria del navegador, no del servidor: se dice así en vez de mostrar 0
    $("#m-ttfb").textContent = ttfb >= 1 && nav.transferSize !== 0 ? ttfb + " ms" : T.cache;
    $("#m-kb").textContent = bytes ? Math.round(bytes / 1024) + " KB" : T.cache;
    metrics.hidden = false;
  }, 50));

  window.TETL = { CONFIG, ext };
})();
