// Pemeriksaan tunggal perhitungan postur tubuh dan kepala (js/pose.js). Jangan menggunakan browser (Refactoring B2).
//   node partsgen/tools/pose_check.mjs
// 1. Apakah ini menghasilkan jumlah bit yang sama dengan ekspresi render.js sebelumnya (disalin di bawah) (dengan berbagai masukan)?
// 2. Orientasi : Bila anda berbelok ke kanan (yaw+), badan anda juga akan memutar + / Pelacakan tubuh akan berhenti memutar pada batas atas / Jangan melihat ke arah bt saat tidak membaca badan anda
// 3. Pegas: Dari titik berhenti, pergi terlalu jauh ke nilai target lalu kembali/dekati titik yang sama baik Anda mengukir dt atau mengelompokkannya
import { motionScale, spring, bodyTargets, hipTarget, shoulderTargets } from '../../js/pose.js';

let fail = 0, n = 0;
const ok = (cond, msg) => { n++; if (!cond) { fail++; console.log('NG ' + msg); } else console.log('ok ' + msg); };
const DEG = Math.PI / 180, TAU = Math.PI * 2;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;

// ---- Rumus sebelumnya (disalin langsung dari render.js, sekedar perbandingan)
function oldBody(F, bt, btW, bm1, idle, time, uBody, yawMax) {
  const swayF = F.bodyX * 46 + F.yaw * 0.55, rollF = F.roll * DEG * 0.12 + F.bodyX * 0.02;
  const swayT = (btW > 0 ? lerp(swayF, bt.shiftX * 58 * bm1 + F.yaw * 0.25, btW) : swayF) + (idle ? Math.sin(time * 0.0007) * 4 * uBody : 0);
  const rollT = btW > 0 ? lerp(rollF, bt.roll * bm1 + F.roll * DEG * 0.06, btW) : rollF;
  const twK = 0.1 * bm1 * 0.75;
  const twF = Math.sin((F.yaw / 30) * yawMax * DEG) * twK;
  const twMax = Math.abs(Math.sin(yawMax * DEG) * twK);
  const twT = btW > 0 ? lerp(twF, clamp(bt.yaw * twMax + twF * 0.25, -twMax, twMax), btW) : twF;
  return { swayT, rollT, twT, twMax };
}
function oldHip(F, bt, btW, idle, time, uBody, yawMax, legSway, hipStatic) {
  const hipF = F.bodyX * 34 + Math.sin((F.yaw / 30) * yawMax * DEG) * 70;
  return legSway * hipStatic * ((btW > 0 ? lerp(hipF, bt.shiftX * 72 + bt.yaw * 36, btW) : hipF) + (idle ? Math.sin(time * 0.0014) * 16 * uBody : 0));
}
function oldSpring(o, target, f, d, dt) {   // Cara menulis sebelum body spring (sx/sv)
  const om = TAU * f, nS = Math.max(1, Math.ceil(dt / 0.008)), hS = dt / nS;
  for (let i = 0; i < nS; i++) { o.sv += (om * om * (target - o.sx) - 2 * d * om * o.sv) * hS; o.sx += o.sv * hS; }
}

// Nomor acak dalam urutan tetap (periksa dengan input yang sama setiap kali)
let seed = 12345;
const rnd = (a, b) => { seed = (seed * 1103515245 + 12345) % 2147483648; return a + (b - a) * (seed / 2147483648); };
let same = 0, N = 400;
for (let i = 0; i < N; i++) {
  const F = { yaw: rnd(-30, 30), roll: rnd(-25, 25), bodyX: rnd(-1, 1) };
  const btW = i % 3 === 0 ? 0 : rnd(0, 1), bt = btW > 0 ? { shiftX: rnd(-1, 1), shiftY: rnd(-1, 1), roll: rnd(-0.3, 0.3), yaw: rnd(-1.5, 1.5), shL: rnd(0, 1), shR: rnd(0, 1) } : null;
  const a = [F, bt, btW, rnd(0, 1), i % 2 === 0, rnd(0, 1e6), rnd(0, 2.25), rnd(15, 40)];
  const x = bodyTargets(...a), y = oldBody(...a);
  const h1 = hipTarget(F, bt, btW, a[4], a[5], a[6], a[7], 1.2, 0.72), h2 = oldHip(F, bt, btW, a[4], a[5], a[6], a[7], 1.2, 0.72);
  if (['swayT', 'rollT', 'twT', 'twMax'].every((k) => Object.is(x[k], y[k])) && Object.is(h1, h2)) same++;
}
ok(same === N, `体のねらいの値・腰が、前の式とビット単位で同じ（${same} / ${N}）`);
let sameS = 0;
for (let i = 0; i < 200; i++) {
  const o1 = { sx: rnd(-50, 50), sv: rnd(-200, 200) }, o2 = { ...o1 }, T = rnd(-80, 80), dt = rnd(0.001, 0.1);
  spring(o1, 'sx', 'sv', T, TAU * 1.5, 0.62, dt); oldSpring(o2, T, 1.5, 0.62, dt);
  if (Object.is(o1.sx, o2.sx) && Object.is(o1.sv, o2.sv)) sameS++;
}
ok(sameS === 200, `ばねが、前の式とビット単位で同じ（${sameS} / 200）`);

// Arah/batas atas
const F0 = { yaw: 0, roll: 0, bodyX: 0 };
ok(bodyTargets({ ...F0, yaw: 20 }, null, 0, 1, false, 0, 1, 30).twT > 0, '右を向く（yaw +）と、ひねりも +');
ok(bodyTargets({ ...F0, yaw: -20 }, null, 0, 1, false, 0, 1, 30).twT < 0, '左を向く（yaw −）と、ひねりも −');
const lim = bodyTargets(F0, { shiftX: 0, shiftY: 0, roll: 0, yaw: 5, shL: 0, shR: 0 }, 1, 1, false, 0, 1, 30);
ok(Math.abs(lim.twT - lim.twMax) < 1e-12 && lim.twMax > 0, 'ボディトラッキングのひねりは、顔で横を向ききったときと同じ上限で止まる');
ok(bodyTargets({ ...F0, yaw: 10 }, undefined, 0, 1, true, 1234, 1, 30).swayT === bodyTargets({ ...F0, yaw: 10 }, null, 0, 1, true, 1234, 1, 30).swayT, '体を読まないとき（重み 0）は、bt を見ない');
const sh = shoulderTargets({ shL: 1, shR: 0.5 }, 1, 1);
ok(sh.shLT === 46 && sh.shRT === 23 && shoulderTargets(null, 0, 1).shLT === 0, '肩上げは、最大 46 画素・体を読まないときは 0');
ok(JSON.stringify(motionScale({ motionScale: { sway: 1.5, body: 0, bangs: 1 } })) === '{"sway":1.5,"body":1}' && JSON.stringify(motionScale({})) === '{"sway":1,"body":1}',
  'motionScale: 書いた正の数だけ使う（0・書かない は 1）');

// perilaku musim semi
const s = { x: 0, v: 0 }; let peak = 0;
for (let t = 0; t < 3; t += 1 / 60) { spring(s, 'x', 'v', 10, TAU * 1.5, 0.62, 1 / 60); peak = Math.max(peak, s.x); }
ok(peak > 10 && peak < 13 && Math.abs(s.x - 10) < 0.05, `ばねは、少し行きすぎて（いちばん上 ${peak.toFixed(2)}）、3 秒で、ねらいの値に落ち着く（${s.x.toFixed(3)}）`);

console.log(fail ? `NG ${fail} 個（${n} 項目）` : `全部 ok（${n} 項目）`);
process.exit(fail ? 1 : 0);
