// 揺れ物（js/physics/）の単体の確かめ。ブラウザは使わない（リファクタリング B3）。
//   node partsgen/tools/physics_check.mjs
// 1. どの種類も、同じ形（def・cell・attach・shift。step・init・force は、あれば関数）を持つ
// 2. しっぽ（tail）は、attach を書かないとき、変形も、ばねも「体」として扱う（前は、変形は頭・ばねは体で、食いちがっていた）
// 3. どの種類も、はじいたあと、5 秒で、止まる向きへ戻る（数が NaN にならない）
// 4. ?physPhi= で、どの種類も、決まった角度で止まる
import { setupPhysics, TYPES } from '../../js/physics/index.js';

let fail = 0, n = 0;
const ok = (cond, msg) => { n++; if (!cond) { fail++; console.log('NG ' + msg); } else console.log('ok ' + msg); };
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;
const sstep = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

const NAMES = ['jelly', 'cloth', 'pendulum', 'rigid', 'sprout', 'skirt', 'arm', 'tail'];
ok(JSON.stringify(Object.keys(TYPES).sort()) === JSON.stringify([...NAMES].sort()), '種類は 8 つ（' + Object.keys(TYPES).join('・') + '）');
for (const t of NAMES) {
  const T = TYPES[t] || {};
  const shape = T.def && typeof T.def.k === 'number' && typeof T.def.c === 'number' && typeof T.def.max === 'number' && typeof T.cell === 'number' && typeof T.attach === 'string' && typeof T.shift === 'function'
    && ['step', 'init', 'force'].every((k) => T[k] === undefined || typeof T[k] === 'function');
  ok(shape, `${t}: def・cell・attach・shift がある`);
}

// 作った env（頭・体の動きは、わかりやすい平行移動にする）
function make(spec, qs = {}) {
  const ST = { exprName: '通常', headVX: 0, idle: false };
  const body = { sway: 0, hip: 0, breath: 0, by: 0, roll: 0, tw: 0 };
  const byName = { L: { x: 1400, y: 600, w: 200, h: 400 } };
  const env = {
    DEG: Math.PI / 180, HX: 1500, SHELL: { hat: {} }, SKIN: {}, USER: { sway: 1, body: 1 }, MSC: { sway: 1, body: 1 }, body, byName, clamp, lerp, sstep, forcedSway: null,
    bodyT: (x, y, o) => { o[0] = x + body.sway; o[1] = y; },                   // 体: body.sway だけ横へ
    surfMap: (S, x, y, o) => { o[0] = x; o[1] = y; }, hairPose: (x, y, o) => { o[0] += 1000; }, headPose: () => {},   // 頭: 1000 横へ（体と見分けるため）
    makeFrame: () => ({ apply: (x, y, o) => { o[0] = x; o[1] = y; } }), pinFrame: () => null, pose: { sr: 0, cr: 1 },
    model: { physics: [Object.assign({ id: 'x', layers: ['L'], pivot: [0.5, 0.05] }, spec)] },
    q: { num: (k) => (k in qs ? +qs[k] : null), has: (k) => k in qs, get: (k) => (k in qs ? String(qs[k]) : null), list: () => null },
    get exprName() { return ST.exprName; }, get headVX() { return ST.headVX; }, get idle() { return ST.idle; }, get pin() { return { apply: (x, y, o) => { o[0] = x; o[1] = y; } }; },
  };
  const P = setupPhysics(env);
  return { P, body, s: P.PHYS[0], part: P.physPart(byName.L, P.PHYS[0]) };
}

// 2. しっぽの付き方
{
  const { P, body, part } = make({ type: 'tail' });
  const o = [0, 0];
  part.deform(1500, 800, o); const x0 = o[0];
  body.sway = 30; part.deform(1500, 800, o);
  ok(Math.abs(o[0] - x0 - 30) < 1e-9, 'しっぽ（attach を書かない）: 変形は、体について動く（頭の動きではない）');
  // ばねも体: 体が横へ動くと揺れ、頭の速さ（headVX）だけでは揺れない
  const a = make({ type: 'tail' }), b = make({ type: 'tail' });
  for (let i = 0; i < 30; i++) { a.body.sway = i * 2; a.P.stepPhys(1 / 60, 0, 0, 0, i * 16.7); b.P.stepPhys(1 / 60, 300, 0, 0, i * 16.7); }
  ok(Math.abs(a.s.phi) > 1e-4 && Math.abs(b.s.phi) < 1e-9, `しっぽ（attach を書かない）: ばねは、体の動きで揺れる（${a.s.phi.toExponential(2)}）。頭の動きでは揺れない（${b.s.phi.toExponential(2)}）`);
  void P;
}

// 3. はじいて、戻る（頭と体の両方を、はじめの 3 コマで動かす。スカート・しっぽは、体の動きで揺れる）
for (const t of NAMES) {
  const { P, s, body } = make({ type: t, attach: t === 'tail' ? undefined : 'hat' });
  let nan = false, peak = 0;
  for (let i = 0; i < 300; i++) {
    body.sway = Math.min(i, 3) * 40;
    P.stepPhys(1 / 60, i < 3 ? 2500 : 0, i < 3 ? 900 : 0, 0, i * 16.7);
    if (![s.phi, s.phi2, s.by].every(Number.isFinite)) nan = true;
    peak = Math.max(peak, Math.abs(s.phi));
  }
  ok(!nan && peak > 1e-4 && Math.abs(s.phi) < peak * 0.05 + 1e-4, `${t}: はじくと揺れて（いちばん大きく ${peak.toFixed(4)}）、5 秒で戻る（${s.phi.toFixed(5)}）`);
}

// 4. 決まった角度で止める
for (const t of NAMES) {
  const { P, s, part } = make({ type: t }, { physPhi: -0.12, physBy: 0.02 });
  P.stepPhys(1 / 60, 500, 0, 0, 0);
  const o = [0, 0]; part.deform(1500, 900, o);
  ok(s.phi === -0.12 && s.phi2 === -0.12 && s.by === 0.02 && o.every(Number.isFinite), `${t}: ?physPhi=-0.12 で止まる`);
}

console.log(fail ? `NG ${fail} 個（${n} 項目）` : `全部 ok（${n} 項目）`);
process.exit(fail ? 1 : 0);
