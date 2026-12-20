// Ukur waktu untuk setiap frame saat dijalankan pada GPU sebenarnya (periksa apakah ada kegagapan).
//
// node partsgen/tools/perfcheck.mjs <モデル名> [Nama model...] ​​[--detik 6] [--query "Spesifikasi untuk ditambahkan ke URL"] [--ukuran 1300x1000] [--uncap]
//
// Mulai Chrome tanpa kepala dengan GPU, gerakkan layar normal (pelacakan mouse, kedipan otomatis) selama beberapa detik,
// Hitung rata-rata, titik 95%, dan interval bingkai maksimum, serta jumlah bingkai dengan interval melebihi 25 mdtk (1 bingkai dijatuhkan pada 60 fps).
// "JS" adalah waktu yang diperlukan untuk menghitung dan menggambar satu frame (deformasi simpul dan memanggil WebGL; waktu yang dibutuhkan GPU untuk menyelesaikan gambar tidak termasuk).
// --uncap: Hapus batas atas pembaruan layar (60Hz) dan gambar sebanyak yang Anda bisa. Interval antar frame saat ini adalah waktu sebenarnya yang dibutuhkan untuk satu frame (perhitungan + GPU).
// Jika cukup lebih kecil dari 16,7ms, ada banyak ruang untuk 60fps. Gunakan --size untuk mengukur dengan mengubah ukuran layar (semakin besar layar, semakin banyak pekerjaan yang harus dilakukan GPU).
// Pemotretan (regress.py) menghentikan postur dan mengambil foto satu per satu, sehingga tidak dapat digunakan untuk memeriksa kecepatan.
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { readFile, mkdtemp, rm } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { closeChrome, CHROME, profDir, CHROME_FLAGS } from './chromeclose.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const argv = process.argv.slice(2);
const optS = (k, d) => { const i = argv.indexOf('--' + k); if (i < 0) return d; const v = argv[i + 1]; argv.splice(i, 2); return v; };
const SEC = +optS('sec', 6), QUERY = optS('query', ''), SIZE = String(optS('size', '1300x1000')).replace('x', ',');
const ui = argv.indexOf('--uncap'); const UNCAP = ui >= 0; if (UNCAP) argv.splice(ui, 1);
const models = argv;
if (!CHROME || !models.length) { console.log('使い方: node perfcheck.mjs <モデル名>...（Chrome / Edge が要る。環境変数 AVATAR_CHROME で指定できる）'); process.exit(1); }
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png' };
const server = createServer(async (req, res) => {
  try {
    const p = path.join(ROOT, decodeURIComponent(new URL(req.url, 'http://x').pathname));
    if (!p.startsWith(ROOT)) throw new Error('outside');
    const buf = await readFile(p);
    res.writeHead(200, { 'Content-Type': TYPES[path.extname(p)] || 'application/octet-stream', 'Cache-Control': 'no-store' }); res.end(buf);
  } catch (e) { res.writeHead(404); res.end(); }
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const port = server.address().port;
const prof = profDir('perf');   // Profil yang dapat digunakan kembali (riwayat chromeclose.mjs)
const chrome = spawn(CHROME, ['--headless=new', ...CHROME_FLAGS, '--hide-scrollbars', '--window-size=' + SIZE, '--enable-gpu', '--ignore-gpu-blocklist',
  ...(UNCAP ? ['--disable-gpu-vsync', '--disable-frame-rate-limit'] : []),
  '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--remote-debugging-port=0', '--user-data-dir=' + prof, 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const wsUrl = await new Promise((resolve, reject) => {
  let buf = ''; const t = setTimeout(() => reject(new Error('Chrome が起動しません')), 30000);
  chrome.stderr.on('data', (d) => { buf += d; const m = buf.match(/DevTools listening on (ws:\/\/\S+)/); if (m) { clearTimeout(t); resolve(m[1]); } });
});
const tabs = await (await fetch(wsUrl.replace('ws://', 'http://').replace(/\/devtools\/.*/, '') + '/json')).json();
const ws = new WebSocket(tabs.find((t) => t.type === 'page').webSocketDebuggerUrl);
await new Promise((r) => { ws.onopen = r; });
let seq = 0; const wait = new Map();
ws.onmessage = (ev) => { const m = JSON.parse(ev.data); if (m.id && wait.has(m.id)) { wait.get(m.id)(m); wait.delete(m.id); } };
const cdp = (method, params = {}) => new Promise((resolve, reject) => {
  const id = ++seq; const t = setTimeout(() => { wait.delete(id); reject(new Error('応答なし: ' + method)); }, 60000);
  wait.set(id, (m) => { clearTimeout(t); m.error ? reject(new Error(m.error.message)) : resolve(m.result); });
  ws.send(JSON.stringify({ id, method, params }));
});
const ev = async (expr) => (await cdp('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true })).result.value;
await cdp('Runtime.enable'); await cdp('Page.enable');
// Catat waktu yang dibutuhkan untuk satu frame mesin (fungsi yang disebut dengan requestAnimationFrame). Loop pengukuran menggunakan fungsi asli (__raf0)
await cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(() => { const raf = window.requestAnimationFrame.bind(window); window.__raf0 = raf; window.__js = [];
  window.requestAnimationFrame = (cb) => raf((t) => { const a = performance.now(); cb(t); window.__js.push(performance.now() - a); }); })();` });
const [SW, SH] = SIZE.split(',').map(Number);
await cdp('Emulation.setDeviceMetricsOverride', { width: SW, height: SH, deviceScaleFactor: 1, mobile: false });
for (const model of models) {
  await cdp('Page.navigate', { url: `http://127.0.0.1:${port}/index.html?model=${model}&hair=1${QUERY ? '&' + QUERY : ''}` });
  let ready = false;
  for (let i = 0; i < 120 && !ready; i++) { await sleep(250); ready = await ev('window.__ready === true').catch(() => false); }
  if (!ready) { console.log(model + ': 読み込みが終わりません'); continue; }
  await sleep(1500);
  const r = await ev(`new Promise((res) => {
    const d = []; let last = performance.now(); const t0 = last;
    const gl = document.querySelector('canvas').getContext('webgl2');
    const dbg = gl && gl.getExtension('WEBGL_debug_renderer_info');
    const cv = document.querySelector('canvas'); window.__js.length = 0;
    const f = (t) => { d.push(t - last); last = t; if (t - t0 < ${SEC * 1000}) window.__raf0(f); else {
      d.sort((a, b) => a - b); const n = d.length;
      const js = window.__js.slice().sort((a, b) => a - b), m = js.length;
      res({ n, avg: d.reduce((a, b) => a + b, 0) / n, p50: d[n >> 1], p95: d[Math.floor(n * 0.95)], max: d[n - 1], slow: d.filter((x) => x > 25).length,
            js50: m ? js[m >> 1] : 0, js95: m ? js[Math.floor(m * 0.95)] : 0, jsMax: m ? js[m - 1] : 0, w: cv.width, h: cv.height,
            gpu: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : '?' }); } };
    window.__raf0(f); })`);
  console.log(`${model.padEnd(16)} ${r.w}x${r.h}${UNCAP ? ' 上限なし' : ''}  ${SEC} 秒で ${r.n} コマ  間隔 平均 ${r.avg.toFixed(1)}ms  中央 ${r.p50.toFixed(1)}ms  95% ${r.p95.toFixed(1)}ms  最大 ${r.max.toFixed(1)}ms  25ms 超 ${r.slow} コマ  JS 中央 ${r.js50.toFixed(1)}ms  95% ${r.js95.toFixed(1)}ms  最大 ${r.jsMax.toFixed(1)}ms  [${r.gpu}]`);
}
try { ws.close(); } catch (e) { /*Tidak harus ditutup*/ }
server.close();
// Biarkan Chrome menghentikannya dengan sendirinya, dan hapus semua proses turunan jika masih ada (profil akan digunakan kembali, jadi jangan hapus. Lihat chromeclose.mjs)
await closeChrome(chrome, wsUrl);
process.exit(0);
