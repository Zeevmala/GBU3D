#!/usr/bin/env node
/* Live picture quality in motion, frame by frame, against a supersampled reference of the same moment.
   node tools/eval/motion.cjs <out dir> [shots=face0,wide] [height=360] [frames=3] [root=repo]
   error   = how far a live frame is from the reference (blur, jagged edges, noise), RMS in 8-bit steps
   shimmer = how much that error changes from one frame to the next (crawling, sparkle), RMS in 8-bit steps
   The clock advances 1/60 s a frame; film grain is off for both. THREE_DIR=<unpacked three@0.170.0> as in shoot.cjs. */
const { chromium } = require('playwright'), fs = require('fs'), path = require('path'), http = require('http');
const [, , out, list = 'face0,face1,face2,hand0,wide,orbit', H = '360', N = '3', root = path.join(__dirname, '../..')] = process.argv;
const CUT = { face0: 0, face1: 1, face2: 2, hand0: 3, eyes0: 8 }, REF = 8, WARM = +(process.env.WARM || 12);
const mime = { '.html': 'text/html', '.webp': 'image/webp', '.glb': 'model/gltf-binary' };
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const srv = http.createServer((q, r) => { const f = path.join(root, path.normalize(decodeURIComponent(q.url.split('?')[0]))); fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': mime[path.extname(f)] || 'application/octet-stream' }); r.end(b); }); }).listen(0, '127.0.0.1'); await new Promise(r => srv.on('listening', r));
  const h = +H, w = Math.round(h * 16 / 9), b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: w, height: h } }), errs = [];
  p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push((m.text().match(/ERROR: .*/g) || [m.text().slice(0, 300)]).slice(0, 5).join(' | ')); });
  if (process.env.THREE_DIR) await p.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**', r => r.fulfill({ contentType: 'text/javascript', headers: { 'access-control-allow-origin': '*' }, body: fs.readFileSync(path.join(process.env.THREE_DIR, new URL(r.request().url()).pathname.replace('/npm/three@0.170.0/', ''))) }));
  await p.addInitScript(() => { window.requestAnimationFrame = () => 0; });
  await p.goto(`http://127.0.0.1:${srv.address().port}/vesper-hollow.html#debug`);
  await p.waitForFunction(() => window.vesper || /could not start/.test(document.getElementById('msg')?.textContent), null, { timeout: 120000, polling: 200 });
  if (!await p.evaluate(() => !!window.vesper)) { console.error(await p.textContent('#msg'), errs); process.exit(1); }
  for (const s of list.split(',')) {
    const t0 = Date.now(), r = await p.evaluate(async ([s, cut, w, h, N, REF, WARM, scale]) => {
      const v = vesper; v.stop(); if (v.film.U.uGrain) v.film.U.uGrain.value = 0; if (scale) v.setScale?.(scale);
      const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const cx = cv.getContext('2d', { willReadFrequently: true }), grab = () => { cx.drawImage(v.renderer.domElement, 0, 0, w, h); return cx.getImageData(0, 0, w, h); };
      if (cut != null) { v.setCuts(true); v.cut.i = cut; v.cut.t = .8; v.cut.len = 9; } else { v.act['1'](); v.camera.position.copy(v.PRESET[1].p); v.controls.target.copy(v.PRESET[1].t); v.step(3); v.controls.enableDamping = false; }
      const move = () => { if (s === 'orbit') { const P = v.camera.position, T = v.controls.target, a = .0035, x = P.x - T.x, z = P.z - T.z; P.x = T.x + x * Math.cos(a) - z * Math.sin(a); P.z = T.z + x * Math.sin(a) + z * Math.cos(a); } v.step(1 / 60); };
      v.film.still_ = v.film.still; for (let i = 0; i < WARM; i++) move();
      const live = [], ref = []; let shotL, shotR;
      const canvasRef = async () => { const size = [v.renderer.domElement.width, v.renderer.domElement.height]; const bl = await v.still(w, h, REF, false), im = await createImageBitmap(bl); cx.drawImage(im, 0, 0); return cx.getImageData(0, 0, w, h); };
      // live frames first: taking a reference in between would disturb the history
      const poses = []; for (let i = 0; i < N; i++) { move(); live.push(grab()); poses.push(1); }
      // rewind and replay the same moments for the reference
      v.rewind ? v.rewind(-N / 60) : 0; const st = { t: v.cut.t }; if (cut != null) v.cut.t = st.t - N / 60; else if (s === 'orbit') { const P = v.camera.position, T = v.controls.target, a = -.0035 * N, x = P.x - T.x, z = P.z - T.z; P.x = T.x + x * Math.cos(a) - z * Math.sin(a); P.z = T.z + x * Math.sin(a) + z * Math.cos(a); }
      for (let i = 0; i < N; i++) { move(); ref.push(await canvasRef()); }
      let E = 0, Z = 0, n = 0; const L = live.length; for (let i = 0; i < L; i++) for (let k = 0; k < live[i].data.length; k++) { if ((k & 3) === 3) continue; const e = live[i].data[k] - ref[i].data[k]; E += e * e; n++; if (i) { const d = e - (live[i - 1].data[k] - ref[i - 1].data[k]); Z += d * d; } }
      const url = im => { cx.putImageData(im, 0, 0); return cv.toDataURL('image/png'); };
      return { error: Math.sqrt(E / n), shimmer: Math.sqrt(Z / (n * (L - 1) / L)), tris: v.renderer.info.render.triangles, live: url(live[L - 1]), ref: url(ref[L - 1]) };
    }, [s, CUT[s] ?? null, w, h, +N, REF, WARM, +process.env.SCALE || 0]);
    for (const k of ['live', 'ref']) { fs.writeFileSync(path.join(out, `${s}_${k}.png`), Buffer.from(r[k].split(',')[1], 'base64')); delete r[k]; }
    console.log(s.padEnd(7), 'error', r.error.toFixed(2), ' shimmer', r.shimmer.toFixed(2), ` ${Date.now() - t0} ms`);
    fs.writeFileSync(path.join(out, s + '.json'), JSON.stringify(r));
  }
  if (errs.length) { console.error('ERRORS', [...new Set(errs)].slice(0, 5)); process.exitCode = 2; }
  await b.close(); srv.close();
})();
