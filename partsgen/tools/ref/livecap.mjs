// Rekam layar saat bergerak secara real time (untuk memeriksa pergerakan).
// simpul partsgen/tools/ref/livecap.mjs <モデル名> <出力フォルダ> <台本の名前 か 台本.json> [--q "Spesifikasi ditambahkan ke URL"] [--ukuran 900] [--fps 30] [--probe]
//
// regress.py/seqshoot.py mengambil ``satu pengambilan gambar sekaligus hingga waktu tersebut'' pada ?sim=detik. Arah dan pegas rambut akan tampak benar, tapi
// Karena waktu yang berlalu saat menggambar gambar terakhir adalah 0, ``nilai yang diikuti saat menggambar'' seperti bobot tombol mulut akan menghasilkan gambar yang langsung terbang ke tujuannya**
// (Dalam bingkai segera setelah perubahan ekspresi, hanya mulutnya yang terbuka penuh). "Gerakan nyata" dari peralihan, mengikuti mouse, dan sinkronisasi bibir adalah
// Sekarang, saat halaman bergerak normal, ambil gambar layar secara berkala untuk memeriksanya.
//
// Script: [[detik, tipe, nilai…],…] Detik adalah waktu dari awal perekaman.
// ["move", x, y] Gerakkan mouse ke sana sekaligus (x dan y adalah -1 berbanding 1. Bagian tengah layar adalah 0. Kanan dan bawah adalah +)
// ["meluncur", x, y, detik] Bergerak dengan lancar dari posisi saat ini ke sana dalam jumlah detik tersebut
// Tekan tombol ["tombol", "3"] (tombol angka = ekspresi wajah berbaris)
// ["eval", "ekspresi"] Jalankan ekspresi dalam halaman
// ["akhir"] Akhir rekaman
// Script yang dapat dipilih berdasarkan nama: mouse (kiri/kanan/diagonal/lingkaran), expr (mengganti ekspresi wajah), talk (demo lip sync. Tambahkan --q "talkdemo=1"), idle (tunggu)
//
// Output: <出力フォルダ>/f00000.jpg ... (gambar diambil) dan frame.json (detik dari awal perekaman untuk setiap frame)
// --probe juga menyebabkan probe.json (kira-kira 60 kali per detik [detik, orientasi kepala, dll., sudut ayunan setiap objek yang bergetar]. physstat.py menghitung jumlah guncangan dan detik hingga berhenti)
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { readFile, mkdir, writeFile, rm } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { closeChrome, CHROME, profDir, CHROME_FLAGS, RENDER_FLAGS, lowPriority } from '../chromeclose.mjs';
lowPriority();

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..');
const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(n); if (i < 0) return d; const v = args[i + 1]; args.splice(i, 2); return v; };
const flag = (n) => { const i = args.indexOf(n); if (i < 0) return false; args.splice(i, 1); return true; };
const extraQ = opt('--q', ''), SIZE = +opt('--size', 900), FPS = +opt('--fps', 30), PROBE = flag('--probe');
const [model = 'usagi', outDir, scriptArg = 'mouse'] = args;
if (!outDir) { console.log('使い方: livecap.mjs <モデル名> <出力フォルダ> <台本>'); process.exit(1); }
if (!CHROME) { console.log('NG Chrome / Edge が見つかりません'); process.exit(1); }

const SCRIPTS = {
  // Sekaligus dari titik berhenti (pegas kembali) → mulus kiri dan kanan → diagonal → lingkaran
  mouse: [[0.5, 'move', 0, 0], [1.2, 'move', -1, 0], [2.4, 'glide', 1, 0, 0.5], [3.6, 'move', 0, 0], [4.6, 'glide', 1, -1, 0.4], [5.6, 'glide', -1, 1, 0.6],
    [6.8, 'glide', 0, -1, 0.4], [7.6, 'glide', 0, 1, 0.5], [8.6, 'glide', 0, 0, 0.3], [9.4, 'circle', 1.6], [11.2, 'glide', 0, 0, 0.3], [12.2, 'end']],
  expr: [[0.5, 'move', 0, 0], [1.0, 'key', '3'], [2.0, 'key', '1'], [2.8, 'key', '6'], [3.6, 'key', '8'], [4.4, 'key', '5'], [5.2, 'key', '7'], [6.0, 'key', '4'], [6.8, 'key', '2'], [7.6, 'key', '1'], [8.6, 'end']],
  talk: [[0.2, 'move', 0, 0], [4.5, 'end']],
  idle: [[0.2, 'move', 0, 0], [6.0, 'end']],
};
const script = SCRIPTS[scriptArg] || JSON.parse(await readFile(scriptArg, 'utf8'));
await rm(outDir, { recursive: true, force: true }); await mkdir(outDir, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.wasm': 'application/wasm' };
const server = createServer(async (req, res) => {
  try {
    const p = path.join(ROOT, decodeURIComponent(new URL(req.url, 'http://x').pathname));
    if (!p.startsWith(ROOT)) throw new Error('outside');
    res.writeHead(200, { 'Content-Type': TYPES[path.extname(p)] || 'application/octet-stream', 'Cache-Control': 'no-store' }); res.end(await readFile(p));
  } catch (e) { res.writeHead(404); res.end(); }
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const port = server.address().port;

const chrome = spawn(CHROME, ['--headless=new', ...CHROME_FLAGS, ...RENDER_FLAGS, '--hide-scrollbars', `--window-size=${SIZE},${SIZE}`,
  '--remote-debugging-port=0', '--user-data-dir=' + profDir('livecap'), 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
let ws = null, browserWs = '';
const finish = async (code) => { try { if (ws) ws.close(); } catch (e) { /*Tidak harus ditutup*/ } server.close(); await closeChrome(chrome, browserWs); process.exit(code); };
const wsUrl = browserWs = await new Promise((resolve, reject) => {
  let buf = ''; const t = setTimeout(() => reject(new Error('Chrome が起動しません')), 20000);
  chrome.stderr.on('data', (d) => { buf += d; const m = buf.match(/DevTools listening on (ws:\/\/\S+)/); if (m) { clearTimeout(t); resolve(m[1]); } });
}).catch((e) => { console.log('NG ' + e.message); return null; });
if (!wsUrl) await finish(1);
const base = wsUrl.replace('ws://', 'http://').replace(/\/devtools\/.*/, '');
const tabs = await (await fetch(base + '/json')).json();
ws = new WebSocket(tabs.find((t) => t.type === 'page').webSocketDebuggerUrl);
await new Promise((r) => { ws.onopen = r; });
let seq = 0; const wait = new Map();
let onFrame = null;
ws.onmessage = (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && wait.has(m.id)) { wait.get(m.id)(m); wait.delete(m.id); }
  if (m.method === 'Page.screencastFrame' && onFrame) onFrame(m.params);
};
const cdp = (method, params = {}) => new Promise((resolve, reject) => {
  const id = ++seq; const t = setTimeout(() => { wait.delete(id); reject(new Error('応答なし: ' + method)); }, 20000);
  wait.set(id, (m) => { clearTimeout(t); m.error ? reject(new Error(m.error.message)) : resolve(m.result); });
  ws.send(JSON.stringify({ id, method, params }));
});
const ev = async (expr) => (await cdp('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true })).result.value;

try {
  await cdp('Page.enable'); await cdp('Runtime.enable');
  await cdp('Emulation.setDeviceMetricsOverride', { width: SIZE, height: SIZE, deviceScaleFactor: 1, mobile: false });
  await cdp('Page.navigate', { url: `http://127.0.0.1:${port}/index.html?model=${encodeURIComponent(model)}&ui=0${extraQ ? '&' + extraQ : ''}` });
  for (let i = 0; i < 300 && !(await ev('!!window.__ready')); i++) await sleep(100);
  await sleep(1200);   // Tunggu hingga gambar dimuat dan pegas pertama mereda
  const px = (v) => Math.round((v + 1) / 2 * (SIZE - 1));
  const mm = (x, y) => cdp('Input.dispatchMouseEvent', { type: 'mouseMoved', x: px(x), y: px(y), buttons: 0 });
  let cur = [0, 0];
  await mm(0, 0);
  const times = [], writes = []; let n = 0, done = false;
  const t0 = performance.now(), w0 = Date.now() / 1000;
  // Cara merekam layar Anda: Screencast Chrome. Setiap kali halaman tersebut digambar, Anda akan menerima gambar tersebut dan waktu pembuatannya (halaman akan tetap bergerak secara real time).
  // Cara mengambil gambar satu per satu (captureScreenshot) hanya bisa memakan waktu sekitar 8 frame per detik.
  let last = -1;
  onFrame = (p) => {
    ws.send(JSON.stringify({ id: ++seq, method: 'Page.screencastFrameAck', params: { sessionId: p.sessionId } }));
    if (done) return;
    const t = (p.metadata && p.metadata.timestamp ? p.metadata.timestamp : Date.now() / 1000) - w0;
    if (t - last < 1 / FPS - 0.004) return;                       // Jangan meninggalkan detail lebih dari jumlah frame yang ditentukan.
    last = t;
    writes.push(writeFile(path.join(outDir, 'f' + String(n).padStart(5, '0') + '.jpg'), Buffer.from(p.data, 'base64')));
    times.push(+t.toFixed(4)); n++;
  };
  await cdp('Page.startScreencast', { format: 'jpeg', quality: 90, maxWidth: SIZE, maxHeight: SIZE, everyNthFrame: 1 });
  // --probe: Catat angka beserta gambarnya (arah kepala dan sudut ayunan benda yang bergetar, kurang lebih 60 kali per detik). Mengetahui berapa kali dan berapa detik guncangan berlangsung lebih akurat dengan melihat angka dibandingkan dengan menyusun gambar.
  const probe = []; let probing = false;
  const probeTimer = PROBE ? setInterval(async () => {
    if (probing || done) return;
    probing = true;
    try { const v = await ev('JSON.stringify([window.__state ? window.__state() : null, window.__phys ? window.__phys() : null])'); if (!done) probe.push([+(Date.now() / 1000 - w0).toFixed(4), ...JSON.parse(v)]); } catch (e) { /*Lewati bingkai yang tidak dapat Anda ambil.*/ }
    probing = false;
  }, 16) : null;
  const key = async (k) => { const o = { key: k, text: k, code: /\d/.test(k) ? 'Digit' + k : 'Key' + k.toUpperCase(), windowsVirtualKeyCode: k.toUpperCase().charCodeAt(0) }; await cdp('Input.dispatchKeyEvent', Object.assign({ type: 'keyDown' }, o)); await cdp('Input.dispatchKeyEvent', Object.assign({ type: 'keyUp' }, o)); };
  const log = [];
  for (const [at, kind, ...v] of script) {
    const w = t0 + at * 1000 - performance.now();
    if (w > 0) await sleep(w);
    log.push([+((performance.now() - t0) / 1000).toFixed(3), kind, ...v]);
    if (kind === 'end') break;
    if (kind === 'move') { cur = [v[0], v[1]]; await mm(...cur); }
    if (kind === 'key') await key(String(v[0]));
    if (kind === 'eval') await ev(v[0]);
    if (kind === 'glide' || kind === 'circle') {
      const dur = kind === 'glide' ? v[2] : v[0], a = cur.slice(), ts = performance.now();
      for (;;) {
        const u = Math.min(1, (performance.now() - ts) / (dur * 1000));
        if (kind === 'glide') { const e = u * u * (3 - 2 * u); cur = [a[0] + (v[0] - a[0]) * e, a[1] + (v[1] - a[1]) * e]; }
        else { const r = 0.9 * Math.min(1, u * 5, (1 - u) * 5 + 0.0001), ph = Math.PI * 2 * u * 1.5; cur = [r * Math.sin(ph), -r * Math.cos(ph) * 0.9]; }
        await mm(...cur);
        if (u >= 1) break;
        await sleep(12);
      }
    }
  }
  done = true; if (probeTimer) clearInterval(probeTimer);
  await cdp('Page.stopScreencast'); await Promise.all(writes);
  await writeFile(path.join(outDir, 'frames.json'), JSON.stringify({ model, script: scriptArg, size: SIZE, times, log }));
  if (PROBE) await writeFile(path.join(outDir, 'probe.json'), JSON.stringify(probe));
  const span = times[times.length - 1] - times[0];
  console.log(`done: ${outDir}  ${n} コマ  ${span.toFixed(1)} 秒（1 秒あたり ${(n / Math.max(span, 0.01)).toFixed(1)} コマ）`);
  await finish(0);
} catch (e) { console.log('NG ' + e.message); await finish(1); }
