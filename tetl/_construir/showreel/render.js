// Renderiza el showreel de Tetl a video.
// Uso (desde la raíz del repo):
//   node tetl/_construir/showreel/render.js es            -> tetl/sitio/video/tetl-showreel*.{mp4,webm} + poster
//   node tetl/_construir/showreel/render.js en            -> tetl/sitio/video/tetl-showreel*-en.*
//   node tetl/_construir/showreel/render.js es 1,5,10     -> solo capturas de esos segundos (para revisar)
// Necesita Playwright (Chromium) y ffmpeg.
const { chromium } = require('playwright');
const { spawn, execFileSync } = require('child_process');
const fs = require('fs'), path = require('path');

const DIR = __dirname, SITE = path.join(DIR, '..', '..', 'sitio'), OUT = path.join(SITE, 'video');
const lang = process.argv[2] || 'es';
const only = process.argv[3] ? process.argv[3].split(',').map(Number) : null;
const FPS = 30;

const T = {
  es: { NEGOCIO: 'Taller Ruiz', ESTADO: 'Agente de IA · en línea', demo: 'demo.json' },
  en: { NEGOCIO: 'Taller Ruiz', ESTADO: 'AI agent · online', demo: 'demo_en.json' },
}[lang];
const demo = JSON.parse(fs.readFileSync(path.join(DIR, '..', T.demo), 'utf8')).taller.preguntas;
const logo = f => fs.readFileSync(path.join(SITE, 'marca', f), 'utf8').replace(/<\?xml[^>]*>/, '');
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');

let html = fs.readFileSync(path.join(DIR, 'reel.html'), 'utf8')
  .replaceAll('@@LOGO_NEGRO@@', logo('tetl-logo-negro.svg'))
  .replaceAll('@@LOGO_BLANCO@@', logo('tetl-logo-blanco.svg'))
  .replace('@@NEGOCIO@@', T.NEGOCIO).replace('@@ESTADO@@', T.ESTADO)
  .replace('@@Q1@@', esc(demo[0][0])).replace('@@A1@@', esc(demo[0][1]))
  .replace('@@Q2@@', esc(demo[1][0])).replace('@@A2@@', esc(demo[1][1]));
const tmp = path.join(DIR, `_reel_${lang}.html`);
fs.writeFileSync(tmp, html);

(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.goto('file://' + tmp);
  await p.evaluate(async () => { await document.fonts.ready; await Promise.all([...document.images].map(i => i.decode().catch(() => {}))); });
  const dur = await p.evaluate(() => window.DUR);
  const shot = t => p.evaluate(t => render(t), t).then(() => p.screenshot({ type: 'jpeg', quality: 92 }));

  if (only) {
    for (const t of only) fs.writeFileSync(path.join(DIR, `_prev_${lang}_${t}.jpg`), await shot(t));
  } else {
    const sfx = lang === 'es' ? '' : '-' + lang;
    const master = path.join(DIR, `_master_${lang}.mp4`);
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
      '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-pix_fmt', 'yuv420p', master], { stdio: ['pipe', 'inherit', 'inherit'] });
    const n = Math.round(dur * FPS);
    for (let i = 0; i < n; i++) { const buf = await shot(i / FPS); if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r)); }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
    const run = a => execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', master, ...a]);
    run(['-c:v', 'libx264', '-preset', 'slow', '-crf', '24', '-vf', 'scale=1920:1080', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-an', path.join(OUT, `tetl-showreel${sfx}.mp4`)]);
    run(['-c:v', 'libx264', '-preset', 'slow', '-crf', '28', '-vf', 'scale=1280:720', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-an', path.join(OUT, `tetl-showreel-ligero${sfx}.mp4`)]);
    run(['-c:v', 'libvpx-vp9', '-b:v', '0', '-crf', '40', '-row-mt', '1', '-vf', 'scale=1280:720', '-an', path.join(OUT, `tetl-showreel-ligero${sfx}.webm`)]);
    if (lang === 'es') run(['-ss', '1.8', '-frames:v', '1', '-vf', 'scale=1280:720', '-c:v', 'libwebp', '-quality', '82', path.join(OUT, 'tetl-showreel-poster.webp')]);
    fs.unlinkSync(master);
  }
  await b.close(); fs.unlinkSync(tmp);
})();
