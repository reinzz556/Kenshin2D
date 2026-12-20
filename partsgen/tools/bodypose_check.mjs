// Periksa di mana nilai dikeluarkan dari titik pelacakan tubuh (js/bodypose.js). Jangan gunakan kamera atau browser.
// Dengan menggunakan titik yang Anda buat (posisikan dengan sedikit menggerakkan tubuh Anda), periksa arah nilai (+/-), pertukaran pantulan cermin, perbedaan antara mengangkat dan meluruskan bahu, dan penanganan titik-titik yang tidak terlihat.
//   node partsgen/tools/bodypose_check.mjs
import { measurePose, averagePose, evalBodyPose, createBodyTracker } from '../../js/bodypose.js';

let fail = 0, n = 0;
const ok = (cond, msg) => { n++; if (!cond) { fail++; console.log('NG ' + msg); } else console.log('ok ' + msg); };
const near0 = (v) => Math.abs(v) < 0.05;

// Postur depan (koordinat gambar mentah kamera. 11 Bahu kiri orang tersebut berada di sebelah kanan gambar)
function pose(o = {}) {
  const lm = Array.from({ length: 33 }, () => ({ x: 0.5, y: 0.5, z: 0, visibility: 0.1 }));
  const P = (i, x, y, z = 0, v = 0.99) => { lm[i] = { x, y, z, visibility: v }; };
  P(0, 0.5, 0.25); P(7, 0.56, 0.28); P(8, 0.44, 0.28);
  P(11, 0.60, 0.50); P(12, 0.40, 0.50);
  for (const [i, k, d] of o.d || []) lm[i] = Object.assign({}, lm[i], { [k]: lm[i][k] + d });
  if (o.vis) for (const i of o.vis) lm[i] = Object.assign({}, lm[i], { visibility: 0.2 });
  return lm;
}
const base = averagePose([measurePose(pose()), measurePose(pose())]);
const ev = (o, mirror) => evalBodyPose(pose(o), null, base, mirror);

for (const mirror of [true, false]) {
  const sg = mirror ? 1 : -1, tag = mirror ? '鏡映し' : '鏡映しなし';
  const L = mirror ? 'shL' : 'shR', R = mirror ? 'shR' : 'shL';   // Sisi dimana bahu kiri orang tersebut dipantulkan
  let v = ev({ d: [[12, 'z', 0.08], [11, 'z', -0.08]] }, mirror);
  ok(v.yaw * sg > 0.3, `${tag}: 自分の右を向く → yaw ${sg > 0 ? '+' : '-'}（${v.yaw.toFixed(2)}）`);
  v = ev({ d: [[11, 'y', -0.03]] }, mirror);
  ok(v[L] > 0.3 && near0(v[R]), `${tag}: 左肩を上げる → ${L} +・${R} 0（${v[L].toFixed(2)}・${v[R].toFixed(2)}）`);
  v = ev({ d: [[12, 'y', -0.03]] }, mirror);
  ok(v[R] > 0.3 && near0(v[L]), `${tag}: 右肩を上げる → ${R} +・${L} 0（${v[R].toFixed(2)}・${v[L].toFixed(2)}）`);
  v = ev({ d: [[11, 'y', -0.03], [12, 'y', -0.03]] }, mirror);
  ok(v.shL > 0.3 && v.shR > 0.3, `${tag}: 両肩を上げる → shL・shR +（${v.shL.toFixed(2)}・${v.shR.toFixed(2)}）`);
  v = ev({ d: [[11, 'y', -0.04], [12, 'y', -0.04], [7, 'y', -0.04], [8, 'y', -0.04], [0, 'y', -0.04]] }, mirror);
  ok(v.shL < 0.25 && v.shR < 0.25 && v.shiftY < 0, `${tag}: 体ごと伸び上がる → 肩上げは小さく・shiftY -（${v.shL.toFixed(2)}・${v.shR.toFixed(2)}・${v.shiftY.toFixed(2)}）`);
  v = ev({ d: [[12, 'y', 0.02], [11, 'y', -0.02]] }, mirror);
  ok(v.roll * sg > 0.02, `${tag}: 自分の右へ傾く → roll ${sg > 0 ? '+' : '-'}（${v.roll.toFixed(3)}）`);
  v = ev({ d: [[11, 'x', -0.06], [12, 'x', -0.06]] }, mirror);
  ok(v.shiftX * sg > 0.2, `${tag}: 映像の左へ寄る（鏡映しでは画面の右）→ shiftX ${sg > 0 ? '+' : '-'}（${v.shiftX.toFixed(2)}）`);
  v = ev({}, mirror);
  ok(['yaw', 'shL', 'shR', 'roll', 'shiftX', 'shiftY'].every((k) => v[k] === 0), `${tag}: 基準の姿勢 → 全部 0`);
}
ok(measurePose(pose({ vis: [11] })) === null, '肩が見えない（visibility 0.2）→ 使わないコマ（null）');
ok(evalBodyPose(pose({ vis: [12] }), null, base, true) === null, '見えない肩で evalBodyPose → null（エラーにならない）');
ok(measurePose(null) === null && measurePose([]) === null, '点が無い → null');
{ // Tempat mengejar: Cocokkan standar dalam 10 frame, w 0 selama waktu tersebut. Setelah digabungkan, w menjadi 1. Jika Anda melupakannya, w akan turun setelah 0,25 detik.
  const bt = { w: 0, yaw: 0, shL: 0, shR: 0, roll: 0, shiftX: 0, shiftY: 0, calibrating: false };
  const tr = createBodyTracker(bt);
  tr.recalib();
  let t = 0;
  for (let i = 0; i < 9; i++) tr.update(pose(), null, true, (t += 33));
  ok(bt.calibrating && bt.w === 0, '基準を合わせている間（9 コマ）→ w 0');
  tr.update(pose(), null, true, (t += 33));
  ok(!bt.calibrating && tr.base, '10 コマで基準が決まる');
  for (let i = 0; i < 20; i++) tr.update(pose({ d: [[11, 'y', -0.03]] }), null, true, (t += 33));
  ok(bt.w > 0.99 && bt.shL > 0.3, `合わせたあと、w 1・左肩を上げると shL +（${bt.w.toFixed(2)}・${bt.shL.toFixed(2)}）`);
  tr.update(null, null, true, (t += 100)); tr.update(null, null, true, (t += 100));
  ok(bt.w > 0.99, '見失って 0.2 秒 → w そのまま');
  for (let i = 0; i < 10; i++) tr.update(null, null, true, (t += 100));
  ok(bt.w < 0.2, `見失って 1.2 秒 → w が下がる（${bt.w.toFixed(2)}）`);
  tr.reset();
  ok(bt.w === 0 && bt.shL === 0 && !bt.calibrating, 'reset → 全部 0');
}
console.log(fail ? `NG ${fail} 件（${n} 項目）` : `全部 ok（${n} 項目）`);
process.exit(fail ? 1 : 0);
