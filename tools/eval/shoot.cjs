#!/usr/bin/env node
/* Repeatable stills for grading. The clock is frozen, so two runs of the same build give the same frames.
   node tools/eval/shoot.cjs <out dir> [shots=face0,face1,...] [height=1080] [samples=6] [root=repo]
   THREE_DIR=<unpacked three@0.170.0> serves Three.js locally when the CDN is not reachable. */
const { chromium } = require('playwright'), fs = require('fs'), path = require('path'), http = require('http');
const [, , out, list = 'face0,face1,face2,eyes0,eyes1,eyes2,hand0,wide,well', H = '1080', N = '6', root = path.join(__dirname, '../..')] = process.argv;
const CUT = { face0: 0, face1: 1, face2: 2, hand0: 3, hand2: 4, hand1: 5, stone0: 6, eyes0: 8, eyes1: 10, eyes2: 11 }, VIEW = { wide: 1, holster: 2, well: 3 };
const mime = { '.html': 'text/html', '.webp': 'image/webp', '.glb': 'model/gltf-binary' };
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const srv = http.createServer((q, r) => { const f = path.join(root, path.normalize(decodeURIComponent(q.url.split('?')[0]))); fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': mime[path.extname(f)] || 'application/octet-stream' }); r.end(b); }); }).listen(0, '127.0.0.1'); await new Promise(r => srv.on('listening', r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 320, height: 180 } }), errs = [];
  p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push((m.text().match(/ERROR: .*/g) || [m.text().slice(0, 300)]).slice(0, 5).join(' | ')); });
  if (process.env.THREE_DIR) await p.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**', r => r.fulfill({ contentType: 'text/javascript', headers: { 'access-control-allow-origin': '*' }, body: fs.readFileSync(path.join(process.env.THREE_DIR, new URL(r.request().url()).pathname.replace('/npm/three@0.170.0/', ''))) }));
  await p.addInitScript(() => { window.requestAnimationFrame = () => 0; });
  await p.goto(`http://127.0.0.1:${srv.address().port}/vesper-hollow.html#debug`);
  await p.waitForFunction(() => window.vesper || /could not start/.test(document.getElementById('msg')?.textContent), null, { timeout: 120000, polling: 200 });
  if (!await p.evaluate(() => !!window.vesper)) { console.error(await p.textContent('#msg'), errs); process.exit(1); }
  await p.evaluate(() => { vesper.stop(); for (let i = 0; i < 20; i++) vesper.F.length; vesper.step(1.0); });
  for (const s of list.split(',')) {
    const t = Date.now(), url = await p.evaluate(async ([cut, view, h, n]) => {
      const v = vesper; if (cut != null) { v.setCuts(true); v.cut.i = cut; v.cut.t = 1; v.cut.len = 3.2; } else { v.act[view](); v.camera.position.copy(v.PRESET[view].p); v.controls.target.copy(v.PRESET[view].t); v.step(3); }
      v.step(0); const b = await v.still(Math.round(h * 16 / 9), h, n, false); return new Promise(r => { const f = new FileReader(); f.onload = () => r(f.result); f.readAsDataURL(b); });
    }, [CUT[s] ?? null, VIEW[s] ?? null, +H, +N]);
    fs.writeFileSync(path.join(out, s + '.png'), Buffer.from(url.split(',')[1], 'base64')); console.log(s, Date.now() - t + 'ms');
  }
  if (errs.length) { console.error('ERRORS', [...new Set(errs)].slice(0, 5)); process.exitCode = 2; }
  await b.close(); srv.close();
})();
