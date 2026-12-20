// URL の指定（?名前=値）を読む所と、指定の一覧（リファクタリング B1）。
// エンジンの各ファイルは、avatar.js から env の q として、ここで作った物を受け取る。q.has・q.get は URLSearchParams と同じ。
// q.num(名前) は、書いてあれば +値（数にならなければ NaN）、書いてなければ null（「q.num('x') ?? 初期値」と書く。前の
// 「q.has('x') ? +q.get('x') : 初期値」と同じ結果）。q.list(名前) は、書いてあれば , で分けた配列、書いてなければ null。
// 新しい指定を足したら、下の URL_OPTS にも足す（node partsgen/tools/urlopts_check.mjs が、エンジンの中の名前と、この表をつき合わせる）。
// 顔・体の値（yaw・pitch など）・調整のつまみ・目の調整の名前は、presets.js の PARAMS・TUNE・EYE_TUNE の key（この表には書かない）。

// [名前]: [型, 初期値（書かないとき）, 意味]。型: num（数）・str（文字）・flag（書けば効く。値は見ない）・list（, で分ける）・json
export const URL_OPTS = {
  // ふだん使う指定
  model: ['str', 'usagi', 'Nama model (models/<nama>/)'],
  mode: ['str', 'mouse', 'Cara gerak (mouse · camera · demo · manual)'],
  exp: ['str', '通常', 'Nama ekspresi. Kalau diisi, arah dan ekspresi dikunci (manual)'],
  bg: ['str', '', 'Latar (transparent · nama warna, dll.)'],
  ui: ['str', '', '0 untuk menyembunyikan panel kontrol'],
  hair: ['str', '', '0 untuk tidak menggambar rambut (untuk memeriksa wajah)'],
  set: ['json', '{}', 'Memberikan nilai penyesuaian sekaligus (dibuat oleh "Salin URL untuk OBS". Mengalahkan nilai yang disimpan browser)'],
  open: ['list', '', 'Bagian lipat yang dibuka (prefs · export, dll.)'],
  cx: ['num', 'model.view.cx か 1500', 'x di tengah layar (kalau diisi, pemusatan kamera berhenti)'],
  cy: ['num', 'model.view.cy か 1010', 'y di tengah layar'],
  zoom: ['num', 'model.view.zoom か 1', 'Faktor perbesaran'],
  // 確かめ・撮影の道具が使う指定
  seed: ['num', '(berbeda tiap kali)', 'Benih acak. Kalau diisi, urutannya tetap (js/rng.js)'],
  sim: ['num', '', 'Berhenti di gambar setelah dimajukan sekian detik sekaligus (untuk pengambilan gambar)'],
  mx: ['num', '', 'x mouse saat sim'],
  my: ['num', '', 'y mouse saat sim'],
  dir: ['num', '', 'Mulai dari keadaan tombol arah (0–8) ditekan'],
  bt: ['str', '', 'Pelacakan tubuh untuk pemeriksaan (seperti yaw:1,shL:1,roll:0.1)'],
  probe: ['flag', '', 'Menulis posisi garis kepala, dagu, dan mata ke judul halaman (probe.mjs)'],
  pgrid: ['flag', '', 'Bersama probe, tulis juga titik kisi di sekitar mata dan alis (eyeedge.py · verify_model.py)'],
  hideLayer: ['list', '', 'Nama layer yang tidak digambar'],
  vowel: ['str', '', 'Vokal yang bentuknya sedang diatur (berhenti di bentuk itu. a · i · u · e · o)'],
  talkdemo: ['flag', '', 'Memutar contoh gerak mulut'],
  lipdemo: ['flag', '', 'Memutar contoh vokal'],
  yawTest: ['flag', '', 'Menggelengkan wajah terus-menerus (untuk pemeriksaan)'],
  exprTest: ['str', '', 'Berganti ekspresi berurutan (untuk pemeriksaan)'],
  sway: ['num', '', 'Menghentikan ayunan rambut di nilai tetap (nilai sama juga masuk ke tuas penyesuaian "Kemudahan rambut berayun" TUNE.sway. Tumpang tindih dari sebelumnya)'],
  swayBy: ['num', '0', 'Ayunan atas-bawah saat sway'],
  swaySpread: ['num', '0', 'Selisih ayunan antar helai rambut'],
  puruT: ['num', '', 'Menghentikan pantulan mata pada detik tetap sejak tanda'],
  physPhi: ['num', '', 'Menghentikan benda berayun di nilai tetap'],
  physBy: ['num', '0', 'Ayunan atas-bawah saat physPhi'],
  pinLook: ['list', '', 'Arah mata papan (x,y)'],
  pinBlink: ['num', '', 'Tutupan mata papan (0–1)'],
  // 試しの値（モデルの値・エンジンの値を、URL で上書きして試す）
  lashOver: ['num', 'model.lashOver', 'Tonjolan bulu mata'],
  hairBend: ['num', '1', 'Kekuatan lengkung rambut'],
  hairWrap: ['num', 'model.hairWrap か 0', 'Lilitan helai belakang (0–1)'],
  hatSway: ['num', 'model.hat.sway か 0.25', 'Ayunan tepi topi'],
  hatDome: ['num', 'model.hatDome', 'Selain 0, sesuaikan topi dengan bulatan kepala'],
  hd_top: ['num', '0.12', 'Bulatan topi: puncak'], hd_brim: ['num', '1.0', 'Bulatan topi: tepi'],
  hd_upTop: ['num', '0.6', 'Bulatan topi: puncak saat menengadah'], hd_upBrim: ['num', '0.95', 'Bulatan topi: tepi saat menengadah'],
  hd_yawTop: ['num', '0.3', 'Bulatan topi: puncak saat menoleh'], hd_yawBrim: ['num', '0.78', 'Bulatan topi: tepi saat menoleh'],
  hd_p: ['num', '1.8', 'Bulatan topi: cara melengkung'], hd_at: ['num', '0.75', 'Bulatan topi: tinggi pengaruh'],
  fdA: ['num', '0.5', 'Kedalaman wajah a'], fdB: ['num', '0.72', 'Kedalaman wajah b'], fdK: ['num', '0.8', 'Kedalaman wajah k'],
  fdG: ['num', '0.14', 'Kedalaman wajah g'], fdS: ['num', '0.25', 'Kedalaman wajah s'],
  pTop: ['num', '0.0', 'Saat menengadah/menunduk: puncak'], pUpK: ['num', '1.3', 'Saat menengadah/menunduk: kekuatan atas'],
  pDownK: ['num', '1.35', 'Saat menengadah/menunduk: kekuatan bawah'], pChin: ['num', '0.35', 'Saat menengadah/menunduk: naiknya dagu'],
  tiltK: ['num', '0.6', 'Kekuatan kemiringan wajah'],
  mRound: ['num', '0.75', 'Kebulatan mulut'],
  eyeXz: ['num', '0.154', 'Kedalaman mata'],
  mLead: ['num', '0.077', 'Gerak maju mulut'],
};

export function makeUrlOpts(search) {
  const p = new URLSearchParams(search);
  return {
    has: (k) => p.has(k),
    get: (k) => p.get(k),
    num: (k) => (p.has(k) ? +p.get(k) : null),
    list: (k) => (p.has(k) ? p.get(k).split(',') : null),
  };
}
