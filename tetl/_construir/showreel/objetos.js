// Guarda los objetos 3D de los servicios en tetl/sitio/img/objetos/*.webp
// Uso (desde la raíz del repo): node tetl/_construir/showreel/objetos.js
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const path = require('path'), fs = require('fs');
const OUT = path.join(__dirname, '..', '..', 'sitio', 'img', 'objetos');

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 600, height: 4000 } });
  await p.goto('file://' + path.join(__dirname, 'objetos.html'));
  await p.evaluate(() => Promise.all([...document.images].map(i => i.decode().catch(() => {}))));
  for (const el of await p.$$('.o')) {
    const id = await el.getAttribute('id');
    const png = await el.screenshot({ omitBackground: true });
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'png_pipe', '-i', '-', '-c:v', 'libwebp', '-quality', '86', path.join(OUT, id + '.webp')], { input: png });
  }
  await b.close();
})();
