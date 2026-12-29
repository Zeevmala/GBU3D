#!/usr/bin/env node
/* Everything a change must pass, except the blind picture judging. Any failed or missing check fails the run.
   node tools/eval/gate.cjs [--packed]      THREE_DIR=<unpacked three@0.170.0> to run without the CDN
   Loads the page as a desktop and as a phone, plays every speed-test shot, at the size it is really drawn, and checks errors, triangles, hair memory and download size.
   Frame rate is printed but only judged on real graphics hardware: a software renderer says nothing about it. */
const { chromium, devices } = require('playwright'), fs = require('fs'), path = require('path'), http = require('http');
const root = path.join(__dirname, '../..'), packed = process.argv.includes('--packed'), page = packed ? 'dist/vesper-hollow.html' : 'vesper-hollow.html';
const LIMIT = { desktop: { tris: 4e6, hair: 150 }, phone: { tris: 3e6, hair: 60 }, download: 40 }, SHOTS = 7;
const mime = { '.html': 'text/html', '.webp': 'image/webp' }, fails = [], check = (n, ok, v) => { console.log((ok ? 'pass ' : 'FAIL ') + n.padEnd(26) + v); if (!ok) fails.push(n); };
const size = () => { const du = d => fs.statSync(d).isDirectory() ? fs.readdirSync(d).reduce((n, f) => n + du(path.join(d, f)), 0) : fs.statSync(d).size; return (packed ? du(path.join(root, page)) : du(path.join(root, 'assets')) + du(path.join(root, page))) / 1e6; };
async function run(kind, port) {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage(kind === 'phone' ? { ...devices['Pixel 7 landscape'], viewport: { width: 960, height: 540 }, deviceScaleFactor: 2 } : { viewport: { width: 2560, height: 1440 } }), errs = [];
  p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text().slice(0, 400)));
  if (process.env.THREE_DIR) await p.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**', r => r.fulfill({ contentType: 'text/javascript', headers: { 'access-control-allow-origin': '*' }, body: fs.readFileSync(path.join(process.env.THREE_DIR, new URL(r.request().url()).pathname.replace('/npm/three@0.170.0/', ''))) }));
  try {
    await p.goto(`http://127.0.0.1:${port}/${page}#debug`); await p.waitForFunction(() => window.vesper || /could not start/.test(document.getElementById('msg')?.textContent), null, { timeout: 150000, polling: 300 });
    const r = await p.evaluate(async () => { const v = vesper; Object.assign(v.bench, { settle: 0, hold: 0, fixed: true }); v.bench.start(); const t0 = performance.now(); while (v.bench.on && performance.now() - t0 < 240000) await new Promise(r => setTimeout(r, 200)); return v.bench.result; });
    if (!r) throw new Error('the speed test did not finish');
    const t = Math.max(...r.rows.map(q => q.triangles)), L = LIMIT[kind];
    check(`${kind} shots played`, r.rows.length === SHOTS, `${r.rows.length} of ${SHOTS}`); check(`${kind} triangles`, t <= L.tris, `${(t / 1e6).toFixed(2)} M, limit ${L.tris / 1e6} at ${r.rows[0].drawn} (${r.rows.map(q => q.shot + ' ' + (q.triangles / 1e6).toFixed(1)).join(', ')})`); check(`${kind} hair memory`, r.hairMB <= L.hair, `${r.hairMB} MB, limit ${L.hair}`);
    if (/swiftshader|llvmpipe|software/i.test(r.graphics)) console.log(`n/a  ${kind} frame rate`.padEnd(31) + 'software renderer; run the speed test on a real device'); else check(`${kind} frame rate`, r.pass, r.rows.map(q => `${q.shot} ${q.fps}`).join(', '));
  } catch (e) { check(`${kind} run`, false, e.message.split('\n')[0]); }
  check(`${kind} no errors`, !errs.length, errs[0] || 'clean'); await b.close();
}
(async () => {
  if (!fs.existsSync(path.join(root, page))) { console.error(`FAIL ${page} is missing; build it first`); process.exit(1); }
  const srv = http.createServer((q, r) => fs.readFile(path.join(root, path.normalize(decodeURIComponent(q.url.split('?')[0]))), (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': mime[path.extname(q.url)] || 'application/octet-stream' }); r.end(d); })).listen(0, '127.0.0.1'); await new Promise(r => srv.on('listening', r));
  check('download', size() <= LIMIT.download, `${size().toFixed(1)} MB, limit ${LIMIT.download}`);
  await Promise.all(['desktop', 'phone'].map(k => run(k, srv.address().port))); srv.close(); console.log(fails.length ? `\n${fails.length} failed: ${fails.join(', ')}` : '\nall passed'); process.exit(fails.length ? 1 : 0);
})();
