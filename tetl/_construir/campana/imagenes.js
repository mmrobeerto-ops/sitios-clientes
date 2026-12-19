// Genera las imágenes de la campaña Tetl 2027.
// Uso (desde la raíz del repo):
//   node tetl/_construir/campana/imagenes.js                 -> todas las piezas en los 3 formatos
//   node tetl/_construir/campana/imagenes.js bigs,agente     -> solo esas piezas
// Salida: tetl/campana-2027/imagenes/<pieza>-<formato>.jpg  (cuadro 1080×1080, feed 1080×1350, historia 1080×1920)
// Necesita Playwright (Chromium).
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');

const DIR = __dirname, SITE = path.join(DIR, '..', '..', 'sitio');
const OUT = path.join(DIR, '..', '..', 'campana-2027', 'imagenes');
const PIEZAS = process.argv[2] ? process.argv[2].split(',') : ['diagnostico', 'bigs', 'agente', 'sistema', 'referidos', 'tzanix'];
const FORMATOS = { cuadro: 1080, feed: 1350, historia: 1920 };
const logo = fs.readFileSync(path.join(SITE, 'marca', 'tetl-logo-blanco.svg'), 'utf8').replace(/<\?xml[^>]*>/, '');

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch();
  for (const [f, h] of Object.entries(FORMATOS)) {
    const p = await b.newPage({ viewport: { width: 1080, height: h } });
    await p.addInitScript(l => { window.LOGO = l; }, logo);
    for (const pieza of PIEZAS) {
      await p.goto('file://' + path.join(DIR, 'piezas.html') + `?p=${pieza}&f=${f}`);
      await p.waitForFunction(() => window.LISTO);
      await p.evaluate(async () => { await document.fonts.ready; await Promise.all([...document.images].map(i => i.decode().catch(() => {}))); });
      const dest = path.join(OUT, `${pieza}-${f}.jpg`);
      await p.locator('#lienzo').screenshot({ path: dest, type: 'jpeg', quality: 90 });
      console.log('✓', path.relative(process.cwd(), dest));
    }
    await p.close();
  }
  await b.close();
})();
