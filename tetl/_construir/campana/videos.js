// Genera los videos verticales (1080×1920) de la campaña Tetl 2027.
// Uso (desde la raíz del repo):
//   node tetl/_construir/campana/videos.js                    -> los 4 anuncios
//   node tetl/_construir/campana/videos.js noche,caso         -> solo esos
//   node tetl/_construir/campana/videos.js noche 1,5,13       -> solo capturas de esos segundos (para revisar)
// Salida: tetl/campana-2027/videos/tetl-<anuncio>.mp4 (Reels, TikTok, Shorts, Facebook) y tetl-<anuncio>-portada.jpg
// Los anuncios animados salen SIN audio: la música se pone en Meta/TikTok con su biblioteca libre de derechos.
// "showreel" reutiliza el showreel de la portada (con su audio) en vertical, con gancho y cierre de Tetl.
// Necesita Playwright (Chromium) y ffmpeg.
const { chromium } = require('playwright');
const { spawn, execFileSync } = require('child_process');
const fs = require('fs'), path = require('path');

const DIR = __dirname, SITE = path.join(DIR, '..', '..', 'sitio');
const OUT = path.join(DIR, '..', '..', 'campana-2027', 'videos');
const LISTA = process.argv[2] ? process.argv[2].split(',') : ['noche', 'caso', 'sistema', 'showreel'];
const only = process.argv[3] ? process.argv[3].split(',').map(Number) : null;
const FPS = 30;
const logo = fs.readFileSync(path.join(SITE, 'marca', 'tetl-logo-blanco.svg'), 'utf8').replace(/<\?xml[^>]*>/, '');
const ff = a => execFileSync('ffmpeg', ['-v', 'error', '-y', ...a]);

async function animado(b, nombre) {
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.addInitScript(l => { window.LOGO = l; }, logo);
  await p.goto('file://' + path.join(DIR, 'anuncio.html') + '?a=' + nombre);
  await p.waitForFunction(() => window.LISTO);
  await p.evaluate(async () => { await document.fonts.ready; await Promise.all([...document.images].map(i => i.decode().catch(() => {}))); });
  const dur = await p.evaluate(() => window.DUR);
  const shot = t => p.evaluate(t => render(t), t).then(() => p.screenshot({ type: 'jpeg', quality: 92 }));
  if (only) {
    for (const t of only) fs.writeFileSync(path.join(DIR, `_prev_${nombre}_${t}.jpg`), await shot(t));
    return p.close();
  }
  const dest = path.join(OUT, `tetl-${nombre}.mp4`);
  const enc = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '22', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', dest], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let i = 0, n = Math.round(dur * FPS); i < n; i++) {
    const buf = await shot(i / FPS);
    if (!enc.stdin.write(buf)) await new Promise(r => enc.stdin.once('drain', r));
  }
  enc.stdin.end(); await new Promise(r => enc.on('close', r));
  ff(['-ss', '2.5', '-i', dest, '-frames:v', '1', '-q:v', '3', dest.replace('.mp4', '-portada.jpg')]);
  await p.close();
  console.log('✓', path.relative(process.cwd(), dest));
}

// Showreel de la portada en vertical: video al centro, gancho arriba y cierre de Tetl al final.
async function showreel(b) {
  const src = path.join(SITE, 'video', 'tetl-showreel.mp4');
  const capa = path.join(DIR, '_capa.png'), cierre = path.join(DIR, '_cierre.png');
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.addInitScript(l => { window.LOGO = l; }, logo);
  await p.goto('file://' + path.join(DIR, 'anuncio.html') + '?a=noche');
  await p.waitForFunction(() => window.LISTO);
  await p.evaluate(async () => { await document.fonts.ready; });
  // capa transparente: gancho arriba, dirección abajo
  await p.evaluate(() => {
    document.getElementById('fondo').style.display = 'none'; document.body.style.background = document.documentElement.style.background = 'transparent';
    document.getElementById('esc').innerHTML = `
      <div class="e t" style="opacity:1;top:300px;font-size:92px">Páginas web e IA que le traen clientes a tu negocio.</div>
      <div class="e url" style="opacity:1;top:1500px">tetldigital.com</div>`;
  });
  await p.screenshot({ path: capa, omitBackground: true });
  // cierre: igual que los animados, ya completo
  await p.goto('file://' + path.join(DIR, 'anuncio.html') + '?a=noche');
  await p.waitForFunction(() => window.LISTO);
  await p.evaluate(async () => { await document.fonts.ready; render(15.9); });
  await p.screenshot({ path: cierre });
  await p.close();
  if (only) { fs.copyFileSync(capa, path.join(DIR, '_prev_showreel_capa.png')); return; }

  const dest = path.join(OUT, 'tetl-showreel.mp4');
  // fondo carbón + video 1080 de ancho al centro + capa; 3.5 s de cierre al final; audio normalizado con fundido
  ff(['-i', src, '-i', capa, '-loop', '1', '-t', '3.5', '-i', cierre, '-filter_complex',
    '[0:v]crop=1872:1053:22:12,scale=1080:-2,setsar=1[v];' +
    'color=c=0x1A1817:s=1080x1920:r=30:d=16.2[bg];[bg][v]overlay=0:(H-h)/2+60:shortest=1[a];[a][1:v]overlay=0:0,fps=30,format=yuv420p[m];' +
    '[2:v]scale=1080:1920,fps=30,format=yuv420p,setsar=1[c];[m][c]concat=n=2:v=1:a=0[out];' +
    '[0:a]loudnorm=I=-14:TP=-1.5,apad=pad_dur=3.5,afade=t=out:st=16.2:d=3.3[au]',
    '-map', '[out]', '-map', '[au]', '-t', '19.7', '-c:v', 'libx264', '-preset', 'slow', '-crf', '22', '-c:a', 'aac', '-b:a', '160k',
    '-movflags', '+faststart', dest]);
  ff(['-ss', '3', '-i', dest, '-frames:v', '1', '-q:v', '3', dest.replace('.mp4', '-portada.jpg')]);
  fs.unlinkSync(capa); fs.unlinkSync(cierre);
  console.log('✓', path.relative(process.cwd(), dest));
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch();
  for (const n of LISTA) n === 'showreel' ? await showreel(b) : await animado(b, n);
  await b.close();
})();
