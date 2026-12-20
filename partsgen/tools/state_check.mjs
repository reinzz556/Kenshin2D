// Cocokkan tabel ST (nilai yang dibaca/ditulis oleh beberapa file pada saat itu) dengan isi mesin. Jangan gunakan browser (Refactoring B5).
// node partsgen/tools/state_check.mjs Apakah tabelnya sesuai dengan isinya?
// node partsgen/tools/state_check.mjs --print Menampilkan "tempat menulis/membaca" yang ditemukan dari konten (digunakan saat mengoreksi tabel)
// Tempat menulis : Tempat pengganti Nama ST (=・+=・-=・++・--). Tempat membaca: Tempat lain di mana nama ST. muncul (termasuk tempat di mana isinya ditulis ulang, misalnya ST.track[k] = …).
// Memastikan:
// 1. Semua item ST yang digunakan oleh mesin ada di tabel js/state.js. Semua item dalam tabel digunakan
// 2. “Tempat menulis” dan “tempat membaca” pada tabel sama dengan isi mesin.
// 3. Gunakan setiap item di lebih dari satu file (jika hanya ada dalam satu file, masukkan ke dalam LOC file tersebut). Ada tempat menulis dan ada tempat membaca.
import { readFileSync, readdirSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import { ST_TABLE } from '../../js/state.js';

const ROOT = join(fileURLToPath(new URL('.', import.meta.url)), '..', '..');
const JS = join(ROOT, 'js');
const files = [];
(function walk(d) { for (const e of readdirSync(d, { withFileTypes: true })) { const p = join(d, e.name); if (e.isDirectory()) walk(p); else if (e.name.endsWith('.js')) files.push(p); } })(JS);

const found = {};   // Nama → { w: Himpunan, r: Himpunan }
for (const f of files) {
  const rel = relative(JS, f).replace(/\\/g, '/');
  if (rel === 'state.js') continue;
  for (let line of readFileSync(f, 'utf8').split('\n')) {
    line = line.replace(/'(?:[^'\\\n]|\\.)*'/g, "''").replace(/\/\/.*$/, '');
    for (const m of line.matchAll(/\bST\.([A-Za-z_$][\w$]*)/g)) {
      const rest = line.slice(m.index + m[0].length);
      const w = /^\s*(=(?!=)|\+=|-=|\+\+|--)/.test(rest);
      const e = (found[m[1]] ||= { w: new Set(), r: new Set() });
      (w ? e.w : e.r).add(rel);
    }
  }
}

if (process.argv.includes('--print')) {
  for (const k of Object.keys(found).sort()) console.log(`  ${k}: [[${[...found[k].w].sort().map((x) => `'${x}'`).join(', ')}], [${[...found[k].r].sort().map((x) => `'${x}'`).join(', ')}], ''],`);
  process.exit(0);
}

let fail = 0, n = 0;
const ok = (cond, msg) => { n++; if (!cond) { fail++; console.log('NG ' + msg); } };
const same = (a, b) => JSON.stringify([...a].sort()) === JSON.stringify([...b].sort());
for (const k of Object.keys(found)) ok(k in ST_TABLE, `ST.${k} が js/state.js の表に無い（書く所 ${[...found[k].w].join('・') || 'なし'}・読む所 ${[...found[k].r].join('・') || 'なし'}）`);
for (const k of Object.keys(ST_TABLE)) {
  const t = ST_TABLE[k], f = found[k];
  ok(Array.isArray(t) && t.length === 3 && Array.isArray(t[0]) && Array.isArray(t[1]) && typeof t[2] === 'string' && t[2].length > 0, `表の ${k} の形が [書く所, 読む所, 意味]`);
  if (!f) { ok(false, `表の ST.${k} を、エンジンのどこも使っていない（消す）`); continue; }
  ok(same(t[0], f.w), `ST.${k} の書く所: 表 ${t[0].join('・')} / 中身 ${[...f.w].sort().join('・')}`);
  ok(same(t[1], f.r), `ST.${k} の読む所: 表 ${t[1].join('・')} / 中身 ${[...f.r].sort().join('・')}`);
  ok(new Set([...f.w, ...f.r]).size >= 2, `ST.${k} は 2 つ以上のファイルで使う（1 つだけなら、そのファイルの LOC へ）`);
  ok(f.w.size > 0 && f.r.size > 0, `ST.${k} は、書く所と読む所の両方がある`);
}
console.log(fail ? `NG ${fail} 個（${n} 項目）` : `全部 ok（ST の項目 ${Object.keys(ST_TABLE).length} 個・${n} 項目）`);
process.exit(fail ? 1 : 0);
