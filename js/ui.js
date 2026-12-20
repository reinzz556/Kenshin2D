// 操作パネル（設定の表示と保存・表情のボタン・OBS 用の URL）。avatar.js から分けた（Unlimited のリファクタリングの段階 1。中身は変えていない）。
// env: avatar.js の値と関数（$・EX_KEYS・HAT_SWAY・IRIS_DIFF・KM_SHAPE・KM_SHAPE_INIT・KM_SHAPE_KEY・KM_SHAPE_KEYS・LAYERS・LS・MODEL_NAME・P_OF・ST・URLSET・USER・VIEW・act・actStop・blink・body・clamp・cur・diffW・ex・exFrom・eyeTune・keyMouth・lipNow・lipSet・model・parts・previewMotion・q・restMouth・startCamera・startMic・status・step・stopMic・target・tune・urlNum）、そのときの値（getter）: EXPR・EYE_TUNE・PARAMS・PHYS・PHYS_BY_LAYER・PHYS_SLIDERS・TUNE・USER_ITEMS
export function setupUI(env) {
  const { $, EX_KEYS, HAT_SWAY, IRIS_DIFF, KM_SHAPE, KM_SHAPE_INIT, KM_SHAPE_KEY, KM_SHAPE_KEYS, LAYERS, LS, MODEL_NAME, P_OF, ST, URLSET, USER, VIEW, act, actStop, blink, body, clamp, cur, diffW, ex, exFrom, eyeTune, keyMouth, lipNow, lipSet, model, parts, previewMotion, q, restMouth, startCamera, startMic, status, step, stopMic, target, tune, urlNum } = env;
  const LOC = {};   // このファイルの中だけで使う、そのときの値（前は、ほかのファイルと分け合う ST に置いていた。リファクタリング B5）
  // ---- UI --------------------------------------------------------------------
  function setExpr(name) {
    if (!env.EXPR[name]) return;
    if (name !== ST.exprName) {
      for (const k of EX_KEYS) exFrom[k] = env.EXPR[ST.exprName][k] || 0;
      ST.exprPrev = ST.exprName; ST.exprT0 = ST.nowT;
      // 瞳の絵が替わる表情は、まばたきの間に替える（開いたまま絵が溶けて替わるのを見せない）
      const irisSet = (e) => (e.diffs || []).filter((d) => IRIS_DIFF.test(d)).join();
      if (tune.exprLive > 0 && ST.mode !== 'manual' && irisSet(env.EXPR[name]) !== irisSet(env.EXPR[ST.exprName]) && !blink.steps) blink.next = ST.nowT;
    }
    ST.exprName = name;
    for (const b of document.querySelectorAll('#exprs button')) b.classList.toggle('on', b.dataset.name === name);
  }
  ST.lastLive = 'mouse';   // 手で止める前の動かし方（「止めるのをやめる」で戻る先）
  function setMode(m) {
    if (ST.mode === 'demo' && m !== 'demo') setExpr('通常');   // おまかせ（ひとり芝居）が出していた表情を、残さない
    ST.mode = m;
    if (m !== 'manual') ST.lastLive = m;
    for (const o of document.querySelectorAll('#dirs button')) o.classList.remove('on');
    ST.idle = !(m === 'manual' && LOC.fixed);
    for (const b of document.querySelectorAll('#modes button')) b.classList.toggle('on', b.dataset.mode === m);
    document.body.classList.toggle('mode-camera', m === 'camera');   // トラッキング・鏡映し・確認の小窓の切り替えは、カメラのときだけ出す
    document.body.classList.toggle('mode-manual', m === 'manual');   // 「止めるのをやめる」は、手で止めているときだけ出す
    if (m === 'camera') startCamera();   // 確認の小窓は、CSS で、カメラのときだけ出る（body.mode-camera.cam-live）
    else {
      status({ mouse: 'Menoleh ke arah kursor mouse', demo: 'Memutar adegan mandiri berulang kali (tanpa suara)', manual: 'Arah dan ekspresi dikunci dengan tangan (tekan "Cara menggerakkan" di atas untuk kembali)' }[m] || '');
    }
    if (m !== 'demo' && act.on) actStop();
    if (m === 'demo') act.t0 = null;
  }
  function buildSliders(root, list, store, onInput) {
    for (const p of list) {
      const l = document.createElement('label');
      l.className = 'sl';
      const step = p.step || (p.max - p.min) / 200;
      l.innerHTML = `<span>${p.label}</span><input type="range" min="${p.min}" max="${p.max}" step="${step}" value="${store[p.key]}"><span></span>`;
      const inp = l.children[1], val = l.children[2];
      const show = () => { val.textContent = p.fmt ? p.fmt(+inp.value) : (+inp.value).toFixed(p.max > 5 ? 0 : 2); };
      inp.addEventListener('input', () => { store[p.key] = +inp.value; show(); if (onInput) onInput(); });
      show();
      p.input = inp; p.show = show;
      root.appendChild(l);
    }
  }
  const pct = (v) => Math.round(v * 100) + '%';
  // ---- 操作パネルの「折りたたみの項目」（好みに合わせる・キャラを作る人向けと、その中の項目）。ふだんは閉じておき、開閉はブラウザに覚えさせる
  const SEC_KEY = 'keshin2d.ui.sections.v1';
  LOC.secOpen = {};
  try { LOC.secOpen = JSON.parse(localStorage.getItem(SEC_KEY) || '{}'); } catch (e) { /* 保存が使えない環境では全部閉じたまま */ }
  // （<details> は使わない。全部を閉じた状態で、ヘッドレス Chrome での撮影が固まった）
  function wireSection(d) {
    const set = (on) => d.classList.toggle('open', on);
    const byUrl = (q.get('open') || '').split(',').includes(d.dataset.sec);   // URL の open=prefs,export でも開ける（確認用）
    set(!!LOC.secOpen[d.dataset.sec] || byUrl);
    if (byUrl) for (let p = d.parentElement.closest('.sec'); p; p = p.parentElement.closest('.sec')) p.classList.add('open');   // 中の項目を開くときは、外側も開く
    d.querySelector('.sechead').addEventListener('click', () => {
      set(!d.classList.contains('open'));
      LOC.secOpen[d.dataset.sec] = d.classList.contains('open');
      try { localStorage.setItem(SEC_KEY, JSON.stringify(LOC.secOpen)); } catch (e) { /* 保存できなくても動作は続ける */ }
    });
  }
  for (const d of document.querySelectorAll('.sec')) wireSection(d);
  function uiSection(id, title) {
    const d = document.createElement('div'); d.className = 'sec'; d.dataset.sec = id;
    const hd = document.createElement('button'); hd.className = 'sechead'; hd.textContent = title; d.appendChild(hd);
    const body = document.createElement('div'); body.className = 'secbody'; d.appendChild(body);
    ($('#sections') || $('#ui')).appendChild(d);
    wireSection(d);
    return body;
  }
  const secManual = document.querySelector('.sec[data-sec="manual"]');
  buildSliders($('#sliders'), env.PARAMS, target, () => { if (ST.mode !== 'manual') setMode('manual'); });
  // 調整値はブラウザに保存する（次に開いたときも同じ値で動く）
  const TUNE_KEY = MODEL_NAME + '.tune.v1';
  try { const saved = JSON.parse(localStorage.getItem(TUNE_KEY) || '{}'); for (const t of env.TUNE) if (typeof saved[t.key] === 'number') tune[t.key] = clamp(saved[t.key], t.min, t.max); } catch (e) { /* 保存が使えない環境では既定値のまま */ }
  for (const t of env.TUNE) tune[t.key] = urlNum('tune', t.key, tune[t.key], t.min, t.max);   // URL の set=（OBS 用の URL）
  const saveTune = () => { try { localStorage.setItem(TUNE_KEY, JSON.stringify(tune)); } catch (e) { /* 保存できなくても動作は続ける */ } };
  const PREF_RESETS = [];   // 「好みを全部もとに戻す」が呼ぶ、項目ごとの戻し方
  // ---- 好みに合わせる: 動きの好み（揺れ・体・瞳）。キャラの初期の動きに対する割合で決める。値はモデルごとにブラウザへ保存する
  const USER_KEY = MODEL_NAME + '.user.v1';
  try {
    const saved = JSON.parse(localStorage.getItem(USER_KEY) || '{}');
    for (const u of env.USER_ITEMS) if (typeof saved[u.key] === 'number') USER[u.key] = clamp(saved[u.key], u.min, u.max);
    for (const p of env.PHYS) if (typeof (saved.phys || {})[p.id] === 'number') p.ug = clamp(saved.phys[p.id], 0, 2);
  } catch (e) { /* 保存が使えない環境では 100% のまま */ }
  for (const u of env.USER_ITEMS) USER[u.key] = urlNum('user', u.key, USER[u.key], u.min, u.max);
  for (const p of env.PHYS) p.ug = urlNum('uphys', p.id, p.ug, 0, 2);
  const saveUser = () => { try { const o = Object.assign({ phys: {} }, USER); for (const p of env.PHYS) o.phys[p.id] = p.ug; localStorage.setItem(USER_KEY, JSON.stringify(o)); } catch (e) { /* 保存できなくても動作は続ける */ } };
  {
    const root = $('#p_feel');
    root.insertAdjacentHTML('beforeend', '<h3>Selera gerakan</h3>');
    const PRESETS = [['Santai', { sway: 0.5, body: 0.6, puru: 0.6 }], ['Biasa', { sway: 1, body: 1, puru: 1 }], ['Lincah', { sway: 1.5, body: 1.4, puru: 1.4 }]];
    const row = document.createElement('div'); row.className = 'row'; row.id = 'presets'; row.style.marginBottom = '6px'; root.appendChild(row);
    const mark = () => { for (const b of row.querySelectorAll('button[data-i]')) b.classList.toggle('on', env.USER_ITEMS.every((u) => Math.abs(USER[u.key] - PRESETS[+b.dataset.i][1][u.key]) < 0.005)); };
    const setAll = (o) => { for (const u of env.USER_ITEMS) { USER[u.key] = o[u.key]; u.input.value = o[u.key]; u.show(); } saveUser(); mark(); };
    // 揺れ方の違いは、キャラが動いたときにしか見えない。まとめボタンを押したとき・つまみを離したときに、ためしの動き（左右に振って、うなずく）を入れる
    PRESETS.forEach(([name], i) => { const b = document.createElement('button'); b.textContent = name; b.dataset.i = i; b.addEventListener('click', () => { setAll(PRESETS[i][1]); previewMotion(); }); row.appendChild(b); });
    const pv = document.createElement('button'); pv.id = 'feelpreview'; pv.className = 'ghost'; pv.textContent = '▶ Coba gerakkan';
    pv.title = 'Menggelengkan kepala ke kiri dan kanan lalu mengangguk (untuk melihat beda ayunan. Saat cara gerak "Mouse")';
    pv.addEventListener('click', previewMotion); row.appendChild(pv);
    for (const u of env.USER_ITEMS) u.fmt = pct;
    buildSliders(root, env.USER_ITEMS, USER, () => { saveUser(); mark(); });
    for (const u of env.USER_ITEMS) u.input.addEventListener('change', previewMotion);   // つまみを離したとき
    const note = document.createElement('div'); note.className = 'hint'; note.textContent = '100% adalah gerakan awal karakter ini. Kalau nilainya diubah, wajah akan digoyang untuk mencoba (beda ayunan terlihat saat bergerak).';
    root.appendChild(note);
    mark();
    PREF_RESETS.push(() => setAll(PRESETS[1][1]));
    // このキャラの飾り（model.json の physics。キャラごとに、数も名前も違う）を、1 つずつ決められる。無いキャラには、この欄そのものを出さない
    if (env.PHYS.length) {
      const tg = document.createElement('button'); tg.id = 'physuser'; tg.className = 'ghost'; tg.style.marginTop = '4px';
      const box = document.createElement('div'); box.id = 'physuserbox'; box.style.display = 'none';
      const lists = env.PHYS.map((p) => ({ p, it: { key: 'ug', label: p.label || p.id, min: 0, max: 2, def: 1, step: 0.05, fmt: pct } }));
      for (const { p, it } of lists) { buildSliders(box, [it], p, saveUser); it.input.addEventListener('change', previewMotion); }
      let open = false;
      const show = () => { box.style.display = open ? '' : 'none'; tg.textContent = (open ? '▾ ' : '▸ ') + 'Atur per hiasan (' + env.PHYS.length + ' buah)'; };
      tg.addEventListener('click', () => { open = !open; show(); });
      root.appendChild(tg); root.appendChild(box); show();
      PREF_RESETS.push(() => { for (const { p, it } of lists) { p.ug = 1; it.input.value = 1; it.show(); } saveUser(); });
    }
  }
  // 9 方向ボタン。押すと、顔をその向きの「上限いっぱい」で止める（マウス追従などは止まる）。
  // 止めたまま下の上限スライダーを動かすと、その場で顔が変わるので、崩れない所まで下げて決められる
  {
    const root = $('#p_limits');
    root.insertAdjacentHTML('beforeend', '<h3>Batas arah</h3>');
    const note = document.createElement('div');
    note.textContent = 'Tekan tombol arah untuk mengunci wajah di batas penuh arah itu. Saat terkunci, geser batas di bawah untuk memilih posisi yang tidak rusak atau yang Anda suka.';
    note.className = 'hint'; note.style.cssText = 'margin:0 0 6px';
    root.appendChild(note);
    const grid = document.createElement('div');
    grid.id = 'dirs';
    grid.style.cssText = 'display:grid;grid-template-columns:repeat(3,52px);gap:4px;margin-bottom:8px';
    const DIRS = [['Kiri atas', -1, 1], ['Atas', 0, 1], ['Kanan atas', 1, 1], ['Kiri', -1, 0], ['Depan', 0, 0], ['Kanan', 1, 0], ['Kiri bawah', -1, -1], ['Bawah', 0, -1], ['Kanan bawah', 1, -1]];
    for (const [label, dx, dy] of DIRS) {
      const b = document.createElement('button');
      b.textContent = label;
      b.title = (dy > 0 ? 'Atas' : dy < 0 ? 'Bawah' : '') + (dx < 0 ? 'Kiri' : dx > 0 ? 'Kanan' : '') || 'Depan';
      b.style.cssText = 'padding:6px 0;text-align:center';
      b.addEventListener('click', () => {
        setMode('manual');
        const set = { yaw: dx * 30, pitch: dy * 25, roll: 0, bodyX: 0 };
        for (const pr of env.PARAMS) if (pr.key in set) { target[pr.key] = set[pr.key]; pr.input.value = set[pr.key]; pr.show(); }
        for (const o of grid.children) o.classList.toggle('on', o === b);
      });
      grid.appendChild(b);
    }
    root.appendChild(grid);
    const LIMITS = env.TUNE.slice(0, 4);   // 左右・上・下・かしげの上限
    buildSliders(root, LIMITS, tune, saveTune);
    const back = document.createElement('button');
    back.id = 'dirback'; back.textContent = 'Lepas kunci arah'; back.style.marginTop = '6px';
    back.title = 'Kembali ke cara gerak sebelum arah dikunci (mouse, dll.)';
    back.addEventListener('click', () => setMode(ST.lastLive));
    root.appendChild(back);
    PREF_RESETS.push(() => { for (const t of LIMITS) { tune[t.key] = t.def; t.input.value = t.def; t.show(); } saveTune(); });
  }
  buildSliders($('#tune'), env.TUNE.slice(4), tune, saveTune);   // 残りは「キャラを作る人向け」
  {
    const b = document.createElement('button');
    b.textContent = 'Kembalikan gerakan wajah & ayunan rambut ke nilai awal (termasuk batas arah)';
    b.style.marginTop = '6px';
    b.addEventListener('click', () => { for (const t of env.TUNE) { tune[t.key] = t.def; t.input.value = t.def; t.show(); } saveTune(); });
    $('#tune').appendChild(b);
  }
  // ---- 揺れ物（model.json の physics があるモデルだけ）。値はモデルごとにブラウザへ保存する（モデルの初期値が変わったら、前に保存した値は使わない。瞳の動きと同じ）。
  // 前は、初期値が変わっても、ブラウザに残った前の値が優先され、モデルを作り直しても、その人の画面では動きが変わらなかった
  LOC.physHash = 0; for (const ch of JSON.stringify(env.PHYS.map((s) => [s.id, s.type, s.def]))) LOC.physHash = (LOC.physHash * 31 + ch.charCodeAt(0)) >>> 0;
  const PHYS_KEY = MODEL_NAME + '.phys.v1.' + LOC.physHash.toString(36);
  if (env.PHYS.length) {
    try {
      const saved = JSON.parse(localStorage.getItem(PHYS_KEY) || '{}');
      for (const s of env.PHYS) for (const sl of env.PHYS_SLIDERS) { const v = (saved[s.id] || {})[sl.key]; if (typeof v === 'number') s[sl.key] = clamp(v, sl.min, sl.max); }
    } catch (e) { /* 保存が使えない環境では初期値のまま */ }
    for (const s of env.PHYS) for (const sl of env.PHYS_SLIDERS) { const v = ((URLSET.phys || {})[s.id] || {})[sl.key]; if (typeof v === 'number' && isFinite(v)) s[sl.key] = clamp(v, sl.min, sl.max); }   // URL の set=
    const physOut = () => { const o = {}; for (const s of env.PHYS) { o[s.id] = {}; for (const sl of env.PHYS_SLIDERS) o[s.id][sl.key] = Math.round(s[sl.key] * 100) / 100; } return o; };
    const savePhys = () => { try { localStorage.setItem(PHYS_KEY, JSON.stringify(physOut())); } catch (e) { /* 同上 */ } };
    model.physicsOut = physOut;
    const root = uiSection('physics', `Ayunan (${env.PHYS.length} buah)`);   // 1 つずつの名前（model.json の physics の label）は、下の各行に出す
    const lists = [];
    for (const s of env.PHYS) {
      const t = document.createElement('div'); t.textContent = s.label || s.id; t.style.cssText = 'margin-top:6px;color:#cfd3e0';
      root.appendChild(t);
      const list = env.PHYS_SLIDERS.map((sl) => Object.assign({}, sl));
      buildSliders(root, list, s, savePhys);
      lists.push([s, list]);
    }
    const b = document.createElement('button');
    b.textContent = 'Kembalikan ayunan ke nilai awal'; b.style.marginTop = '6px';
    b.addEventListener('click', () => { for (const [s, list] of lists) for (const sl of list) { s[sl.key] = s.def[sl.key]; sl.input.value = s[sl.key]; sl.show(); } savePhys(); });
    root.appendChild(b);
  }
  // ---- 瞳の動き。値はモデルごとにブラウザへ保存する（モデルの初期値が変わったら、前に保存した値は使わない）
  {
    let hsh = 0; for (const ch of JSON.stringify(env.EYE_TUNE.map((t) => t.def))) hsh = (hsh * 31 + ch.charCodeAt(0)) >>> 0;
    const EKEY = MODEL_NAME + '.eye.v1.' + hsh.toString(36);
    try { const saved = JSON.parse(localStorage.getItem(EKEY) || '{}'); for (const t of env.EYE_TUNE) if (typeof saved[t.key] === 'number') eyeTune[t.key] = clamp(saved[t.key], t.min, t.max); } catch (e) { /* 保存が使えない環境では初期値のまま */ }
    for (const t of env.EYE_TUNE) if (q.has(t.key)) eyeTune[t.key] = +q.get(t.key);
    for (const t of env.EYE_TUNE) eyeTune[t.key] = urlNum('eye', t.key, eyeTune[t.key], t.min, t.max);   // URL の set=
    const saveEye = () => { try { localStorage.setItem(EKEY, JSON.stringify(eyeTune)); } catch (e) { /* 同上 */ } };
    const root = uiSection('eye', 'Gerakan mata (pantul · kilau)');
    const note = document.createElement('div');
    note.textContent = 'Setelah berkedip, mata memantul pelan. Tekan "Berkedip sekarang" untuk segera melihatnya. Kalau diisi 0, gerakan itu hilang.';
    note.style.cssText = 'color:#9aa0b0;margin-bottom:6px';
    root.appendChild(note);
    const bb = document.createElement('button'); bb.id = 'blinkNow'; bb.textContent = 'Berkedip sekarang'; bb.style.marginBottom = '6px';
    bb.addEventListener('click', () => { if (ST.mode === 'manual' || ST.mode === 'camera') setMode('mouse'); if (!blink.steps) blink.next = 0; });
    root.appendChild(bb);
    buildSliders(root, env.EYE_TUNE, eyeTune, saveEye);
    const b = document.createElement('button');
    b.textContent = 'Kembalikan gerakan mata ke nilai awal'; b.style.marginTop = '6px';
    b.addEventListener('click', () => { for (const t of env.EYE_TUNE) { eyeTune[t.key] = t.def; t.input.value = t.def; t.show(); } saveEye(); });
    root.appendChild(b);
  }
  // ---- 母音の口の大きさ（好みに合わせる）。母音を選ぶと、その形のまま口が止まり、スライダーで形を決められる
  LOC.vowelsOut = null;   // 「OBS 用の URL」に入れる、母音の形（初期値と違う物だけ）
  // 口は、キーの形だけ（avatar.js が、keyMouth の無いモデルを開かない）。前は、式で描く口（mouthVector.style 2）のモデルだけに出していて、
  // mouthVector を外したあと、どのモデルにも出なくなっていた
  {
    const root = $('#vowels');
    root.insertAdjacentHTML('beforeend', '<h3>Ukuran mulut vokal</h3>');
    const note = document.createElement('div'); note.className = 'hint'; note.style.cssText = 'margin:0 0 6px';
    note.textContent = 'Tekan huruf vokal untuk menghentikan mulut di bentuk itu. Geser batas di bawah untuk menentukan bentuk terbuka paling lebar saat bersuara. Tekan lagi untuk melepas kunci.';
    root.appendChild(note);
    const JA = { a: 'a', i: 'i', u: 'u', e: 'e', o: 'o' };
    const row = document.createElement('div'); row.className = 'row'; row.id = 'vowelrow'; root.appendChild(row);
    const box = document.createElement('div'); box.style.marginTop = '6px'; root.appendChild(box);
    // 絵に掛ける足し（KM_SHAPE。開き・幅・上下の位置の 3 つ）のスライダー
    const S_KEYS = KM_SHAPE_KEYS, S_VAL = KM_SHAPE, S_INIT = KM_SHAPE_INIT, S_STORE = KM_SHAPE_KEY;
    const saveShapes = () => { try { localStorage.setItem(S_STORE, JSON.stringify(S_VAL)); } catch (e) { /* 保存できなくても動作は続ける */ } };
    const shapesOut = () => { const o = {}; for (const v of LS.VOWELS) { o[v] = {}; for (const k of S_KEYS) o[v][k.key] = Math.round(S_VAL[v][k.key] * 100) / 100; } return o; };
    model.keyMouthShapesOut = shapesOut;
    LOC.vowelsOut = () => { const o = {}; for (const v of LS.VOWELS) for (const k of S_KEYS) if (Math.abs(S_VAL[v][k.key] - S_INIT[v][k.key]) > 1e-6) (o[v] = o[v] || {})[k.key] = Math.round(S_VAL[v][k.key] * 1000) / 1000; return o; };
    const groups = {}, btns = {};
    const pick = (v) => {
      ST.shapeEdit = ST.shapeEdit === v ? '' : v;
      if (!ST.shapeEdit && !ST.micOn) restMouth();
      for (const k of LS.VOWELS) { const on = k === ST.shapeEdit; btns[k].classList.toggle('on', on); groups[k].el.style.display = on ? '' : 'none'; }
    };
    for (const v of LS.VOWELS) {
      const b = document.createElement('button'); b.textContent = JA[v]; b.addEventListener('click', () => pick(v)); row.appendChild(b); btns[v] = b;
      const el = document.createElement('div'); el.style.display = 'none'; box.appendChild(el);
      const list = S_KEYS.map((k) => Object.assign({}, k, k.key !== 'y' ? { fmt: pct } : {}));
      buildSliders(el, list, S_VAL[v], saveShapes);
      const resetOne = () => { for (const k of list) { S_VAL[v][k.key] = S_INIT[v][k.key]; k.input.value = S_VAL[v][k.key]; k.show(); } };
      const r = document.createElement('button'); r.textContent = 'Kembalikan "' + JA[v] + '" ke nilai awal'; r.style.marginTop = '4px';
      r.addEventListener('click', () => { resetOne(); saveShapes(); });
      el.appendChild(r);
      groups[v] = { el, resetOne };
    }
    PREF_RESETS.push(() => { for (const v of LS.VOWELS) groups[v].resetOne(); saveShapes(); });
    if (ST.shapeEdit) { const v = ST.shapeEdit; ST.shapeEdit = ''; if (btns[v]) pick(v); }
  }
  // ---- マイクの口パク（好みに合わせる）。値はブラウザに保存する（キャラではなく、話す人とマイクに付く値）
  {
    const root = $('#p_lip');
    root.insertAdjacentHTML('beforeend', '<h3>Gerak mulut mikrofon</h3>');
    const LIP_ITEMS = [
      { key: 'gain', label: 'Ukuran gerak mulut', min: 0.3, max: 3, def: 1, fmt: pct },
      { key: 'gate', label: 'Abaikan suara pelan', min: 0.002, max: 0.06, def: 0.012, fmt: (v) => v.toFixed(3) },
      { key: 'scale', label: 'Tinggi suara', min: 0.85, max: 1.5, def: 1.15 },
    ];
    buildSliders(root, LIP_ITEMS, lipSet, () => LS.saveSettings(lipSet));
    PREF_RESETS.push(() => { for (const k of LIP_ITEMS) { lipSet[k.key] = k.def; k.input.value = k.def; k.show(); } LS.saveSettings(lipSet); });
    const note = document.createElement('div'); note.className = 'hint';
    note.textContent = 'Kalau bentuk mulut tidak cocok dengan suara, tekan "Latih suara", lalu ikuti petunjuk: ucapkan "a", "i", ... panjang satu per satu.';
    root.appendChild(note);
    const JA = { a: 'a', i: 'i', u: 'u', e: 'e', o: 'o' };
    const row = document.createElement('div'); row.className = 'row'; row.style.marginTop = '6px';
    const info = document.createElement('div'); info.id = 'lipinfo'; info.className = 'hint'; info.style.minHeight = '1.5em';
    const showCal = () => { const c = lipSet.centers || {}; info.textContent = 'Suara terlatih: ' + (LS.VOWELS.filter((v) => c[v]).map((v) => JA[v]).join(' ') || 'belum ada (memakai nilai umum × "Tinggi suara")'); };
    // 声を覚えさせる: あ → お を、1 つずつ案内する（押してから言い始めるまでの間を取る）
    const wait = (ms) => new Promise((r) => setTimeout(r, ms));
    let busy = false;
    const learn = async (list, btn) => {
      if (busy) return;
      busy = true; btn.classList.add('on');
      try {
        if (!ST.lip) { $('#mic').checked = true; await startMic(); }
        if (!ST.lip) { info.textContent = 'Mikrofon tidak bisa dipakai. Periksa izin mikrofon di browser.'; return; }
        for (let i = 0; i < list.length; i++) {
          const v = list[i], cnt = list.length > 1 ? ' (' + (i + 1) + ' / ' + list.length + ')' : '';
          let r = null;
          for (let k = 0; k < 2 && !r && ST.lip; k++) {
            info.textContent = (k ? 'Tidak terdengar. Sekali lagi, ' : '') + 'ucapkan "' + JA[v] + '" panjang…' + cnt;
            await wait(700);
            if (ST.lip) r = await ST.lip.calibrate(v, 1300);
          }
          if (!r) { info.textContent = '"' + JA[v] + '" tidak terdengar. Coba lagi di tempat tenang.'; return; }
        }
        showCal();
      } finally { busy = false; btn.classList.remove('on'); }
    };
    const wiz = document.createElement('button'); wiz.id = 'lipwiz'; wiz.textContent = 'Latih suara';
    wiz.title = 'Merekam suara Anda 1 detik per huruf, berurutan dari "a" sampai "o"';
    wiz.addEventListener('click', () => learn(LS.VOWELS, wiz));
    row.appendChild(wiz);
    const row2 = document.createElement('div'); row2.className = 'row hint'; row2.style.gap = '2px';
    row2.appendChild(document.createTextNode('Ulangi satu saja:'));
    for (const v of LS.VOWELS) {
      const b = document.createElement('button'); b.textContent = JA[v]; b.className = 'ghost mini';
      b.title = 'Ulangi latihan "' + JA[v] + '" saja';
      b.addEventListener('click', () => learn([v], b));
      row2.appendChild(b);
    }
    const clr = document.createElement('button'); clr.textContent = 'Hapus ingatan'; clr.className = 'ghost';
    clr.addEventListener('click', () => { lipSet.centers = null; LS.saveSettings(lipSet); showCal(); });
    row.appendChild(clr);
    root.appendChild(row); root.appendChild(row2); root.appendChild(info); showCal();
    // 口のデモ（音は出さない）: 「口パクデモ」は、ふだんの画面に置く。「あいうえお」は、母音の口の大きさの所に置く
    const demos = $('#demos');
    const talk = document.createElement('button'); talk.id = 'talkdemo'; talk.textContent = 'Demo gerak mulut';
    talk.title = 'Menggerakkan mulut sesuai vokal kalimat (tanpa suara). Tekan lagi untuk berhenti';
    const showTalk = () => talk.classList.toggle('on', ST.talkDemo >= 0);
    talk.addEventListener('click', () => { if (ST.talkDemo >= 0) { ST.talkDemo = -1; if (!ST.micOn) restMouth(); } else ST.talkDemo = performance.now() / 1000; showTalk(); });
    demos.appendChild(talk); showTalk();
    const demo = document.createElement('button'); demo.id = 'aiueo'; demo.textContent = 'Ucapkan "a i u e o"';
    demo.title = 'Mengucapkan "a · i · u · e · o" berurutan 2 kali (tanpa suara)';
    demo.addEventListener('click', () => { ST.talkDemo = -1; showTalk(); ST.lipDemo = performance.now() / 1000; });
    const vr = $('#vowelrow');
    if (vr) { demo.className = 'ghost'; vr.appendChild(demo); } else demos.appendChild(demo);
  }
  // ---- 「好みを全部もとに戻す」（動きの好み・向きの上限・マイクの口パクの 3 本・母音の口の大きさ。覚えた声は、消さない）
  {
    const b = document.createElement('button'); b.id = 'prefreset'; b.className = 'wide'; b.textContent = 'Kembalikan semua selera ke nilai awal';
    b.title = 'Kembalikan selera gerakan, batas arah, gerak mulut mikrofon, dan ukuran mulut vokal ke nilai awal karakter ini (suara terlatih tidak dihapus)';
    b.style.marginTop = '14px';
    b.addEventListener('click', () => { for (const f of PREF_RESETS) f(); });
    $('#p_reset').appendChild(b);
  }
  // ---- 調整した値を、キャラの設定ファイル（partsgen/chars/<キャラ名>/char.json）へ入れる形で書き出す
  {
    const root = uiSection('export', 'Ekspor nilai penyesuaian saat ini (jadikan nilai awal)');
    const b = document.createElement('button');
    b.textContent = 'Ekspor nilai penyesuaian saat ini';
    // 文字の欄は、押されたときに初めて作る（最初から置くと、ヘッドレス Chrome での撮影が時々固まった）
    let ta = null;
    const makeTa = () => {
      ta = document.createElement('textarea');
      ta.readOnly = true; ta.rows = 9; ta.spellcheck = false; ta.style.cssText = 'width:100%;box-sizing:border-box;margin-top:6px;font:11px/1.4 Consolas,monospace;background:#1b1c22;color:#e8e8ea;border:1px solid #474a58;border-radius:6px';
      root.insertBefore(ta, msg);
    };
    const msg = document.createElement('div'); msg.style.cssText = 'color:#9aa0b0;margin-top:4px';
    b.addEventListener('click', () => {
      const r2 = (v) => Math.round(v * 100) / 100;
      // 口の形・口の幅は、「手で動かす」で決めた値。ほかの動かし方（おまかせ・カメラ）では、動いている最中の値（ほほえみの途中など）を拾わず、今の初期値を出す
      const pv = (k) => r2(ST.mode === 'manual' ? target[k] : P_OF[k].def);
      const o = { tune: {}, params: { mouthForm: pv('mouthForm'), mouthWidth: pv('mouthWidth') } };
      for (const t of env.TUNE) o.tune[t.key] = r2(tune[t.key]);
      if (LAYERS.some((L) => L.path === '頭/帽子') && !env.PHYS_BY_LAYER['帽子']) o.hat = { sway: r2(HAT_SWAY) };
      if (model.physicsOut) o.physics_tune = model.physicsOut();
      if (model.keyMouthShapesOut) o.keyMouthShapes = model.keyMouthShapesOut();
      o.eyeTune = {}; for (const t of env.EYE_TUNE) o.eyeTune[t.key] = r2(eyeTune[t.key]);
      if (!ta) makeTa();
      ta.value = JSON.stringify(o, null, 1); ta.select();
      const done = (ok) => { msg.textContent = (ok ? 'Sudah disalin.' : 'Pilih teks di bawah dan salin.') + ' Ganti item dengan nama yang sama di char.json (tune · params · hat · physics_tune · keyMouthShapes · eyeTune) lalu ekspor ulang model, maka nilai itu menjadi nilai awal. Bentuk dan lebar mulut mengikuti nilai slider saat Anda menggerakkannya dengan tangan; jika tidak, memakai nilai awal saat ini. Persen di "Selera gerakan" adalah selera pemakai, jadi tidak ikut.'; };
      done(false);   // 先に案内を出す（コピーの結果が返ってこない環境がある）
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(ta.value).then(() => done(true), () => done(false));
    });
    root.appendChild(b); root.appendChild(msg);
  }
  const EXPR_LABEL = {"通常": "Biasa", "にこ": "Senyum", "笑顔": "Tawa ceria", "照れ": "Malu", "怒り": "Marah", "びっくり": "Kaget", "困り": "Bingung", "ウインク": "Kedip", "ハート": "Hati", "キラキラ": "Berbinar", "ぐるぐる": "Pusing", "閉じ目": "Mata terpejam", "ジト目": "Tatapan datar", "蔑む": "Meremehkan", "青ざめ": "Pucat", "てへ": "Canda", "ぽかん": "Melongo", "にやり": "Menyeringai", "にしし": "Senyum lebar", "わーい": "Hore", "微笑": "Senyum lembut", "笑い": "Tertawa", "むぅ": "Cemberut", "闇": "Gelap", "ω": "Mulut ω"};
  const exprLabel = (n) => EXPR_LABEL[n] || n;
  // ---- 表情のボタン。よく使う物を上に並べ、残りは「ほかの表情」に入れる。上の物は、数字キー（1〜9・0）でも切り替えられる
  {
    // そのモデルに、要る絵がある表情だけを出す（キャラによって、瞳の差分（ハート・キラキラ・ぐるぐる）などが無いことがある。
    // 差分を使う表情は、その差分が 1 つも無ければ出さない。瞳を描き替える表情は、その瞳の絵が無ければ出さない）
    const haveDiff = new Set(parts.filter((p) => p.diff).map((p) => p.diff));
    const usable = (n) => { const d = env.EXPR[n].diffs || []; return !d.length || (d.some((x) => haveDiff.has(x)) && d.every((x) => !/ハート|しいたけ|ぐるぐる/.test(x) || haveDiff.has(x))); };
    const names = Object.keys(env.EXPR).filter(usable);
    const want = ['通常', 'にこ', '笑顔', '照れ', '怒り', 'びっくり', '困り', 'ウインク'].filter((n) => names.includes(n));
    const favs = want.length >= 5 ? want : names.slice(0, 8);   // その表情が無いモデル（前の作り方）では、先頭から 8 個
    const xr = $('#exprs'), fr = xr.querySelector('.favs'), mr = xr.querySelector('.more');
    const add = (name, root, key) => {
      const b = document.createElement('button');
      b.dataset.name = name; b.textContent = exprLabel(name);
      if (key !== undefined) { const k = document.createElement('kbd'); k.textContent = key; b.appendChild(k); b.title = 'Ganti juga dengan tombol angka ' + key; }
      b.addEventListener('click', () => setExpr(name));
      root.appendChild(b);
    };
    favs.forEach((n, i) => add(n, fr, i < 10 ? String((i + 1) % 10) : undefined));
    const rest = names.filter((n) => !favs.includes(n));
    for (const n of rest) add(n, mr);
    const tg = $('#exprtoggle'), OPEN_KEY = 'keshin2d.ui.exprs.v1';
    let open = false;
    try { open = localStorage.getItem(OPEN_KEY) === '1'; } catch (e) { /* 保存が使えない環境では閉じたまま */ }
    const show = () => { xr.classList.toggle('open', open); tg.textContent = open ? '▾ Tutup ekspresi lain' : '▸ Ekspresi lain (' + rest.length + ')'; };
    tg.addEventListener('click', () => { open = !open; try { localStorage.setItem(OPEN_KEY, open ? '1' : '0'); } catch (e) { /* 同上 */ } show(); });
    if (!rest.length) tg.parentElement.style.display = 'none';
    show();
  }
  { const nm = $('#modelname'); if (nm) nm.textContent = MODEL_NAME; }
  // モデルを選ぶ欄。models/index.json（{"models": [{"name": フォルダ名, "label": 表示名}, …]}）に 2 体以上あれば、名前の表示の代わりに出す。
  // tools/serve.py は、この一覧に、models/ の中にあるほかのモデル（自分で作った物）を足して返す。一覧が無い・読めないときは、名前の表示だけ。
  fetch('models/index.json').then((r) => (r.ok ? r.json() : null)).then((j) => {
    const sel = $('#modelsel'), nm = $('#modelname');
    const list = (j && Array.isArray(j.models) ? j.models : []).filter((m) => m && /^[A-Za-z0-9_\-]+$/.test(m.name || ''));
    if (!sel || !list.length) return;
    if (!list.some((m) => m.name === MODEL_NAME)) list.push({ name: MODEL_NAME });   // 一覧に無いモデルを開いているときも、選ばれた状態で出す
    if (list.length < 2) return;
    for (const m of list) { const o = document.createElement('option'); o.value = m.name; o.textContent = m.label || m.name; o.title = m.name; sel.appendChild(o); }
    sel.value = MODEL_NAME; sel.hidden = false; if (nm) nm.hidden = true;
    // 選んだら、そのモデルで開き直す。配置・表情・調整の指定は、モデルごとの物なので引き継がない（髪の表示と背景だけ引き継ぐ）
    sel.addEventListener('change', () => { const p = new URLSearchParams(); p.set('model', sel.value); for (const k of ['hair', 'bg']) if (q.has(k)) p.set(k, q.get(k)); location.search = p.toString(); });
  }).catch(() => { /* 一覧が無ければ、名前の表示だけ */ });
  // 「マウス」を押したら、表情も通常に戻す（いつでも、最初の状態へ戻れるように）
  // 「カメラ」を押したときは、トラッキングを顔だけに戻す（ほかの動かし方から切り替えたときだけ。カメラの最中にもう 1 回押しても、選んだ物はそのまま）
  const syncTrk = () => { for (const c of document.querySelectorAll('#trks input[data-trk]')) c.checked = !!ST.track[c.dataset.trk]; };
  for (const b of document.querySelectorAll('#modes button')) b.addEventListener('click', () => {
    if (b.dataset.mode === 'mouse') setExpr('通常');
    if (b.dataset.mode === 'camera' && ST.mode !== 'camera') { ST.resetTrack(); syncTrk(); }
    setMode(b.dataset.mode);
  });
  $('#mic').addEventListener('change', (e) => { if (e.target.checked) startMic(); else stopMic(); });
  { // マイクの音の大きさと、いま聞こえている母音（ふだんの画面）
    const bar = $('#micmeter i'), vw = $('#micvowel'), JA = { a: 'a', i: 'i', u: 'u', e: 'e', o: 'o' };
    let last = '';
    setInterval(() => {
      const w = ST.micOn ? Math.round(100 * clamp(Math.sqrt(lipNow.vol) * 1.8, 0, 1)) + '%' : '0';
      if (w !== last) { bar.style.width = w; last = w; }
      const t = ST.micOn ? (JA[lipNow.top] || '') : '';
      if (vw.textContent !== t) vw.textContent = t;
    }, 80);
  }
  $('#mirror').addEventListener('change', (e) => { ST.mirror = e.target.checked; });
  { // カメラの確認の小窓（右下。読み取った点と線だけ）: ✕ で消し、パネルの「カメラの確認を右下に出す」で出す。出すかどうかは、ブラウザに覚えさせる
    const PV_KEY = 'keshin2d.ui.camPreview.v1', box = $('#campvon');
    const setPv = (on, save) => {
      document.body.classList.toggle('campv-off', !on); box.checked = on;
      if (save) try { localStorage.setItem(PV_KEY, on ? '1' : '0'); } catch (e) { /* 保存できなくても動作は続ける */ }
    };
    let on = true;
    try { on = localStorage.getItem(PV_KEY) !== '0'; } catch (e) { /* 保存が使えない環境では出す */ }
    setPv(on, false);
    box.addEventListener('change', () => setPv(box.checked, true));
    $('#campv .cpvx').addEventListener('click', () => setPv(false, true));
  }
  // カメラで読み取る物（顔・体・手）。値の持ち方と読み込みは input/camera.js（ST.track・ST.setTrack）
  syncTrk();
  for (const c of document.querySelectorAll('#trks input[data-trk]')) c.addEventListener('change', () => ST.setTrack(c.dataset.trk, c.checked));
  // 「体の正面を合わせ直す」（「体」を入れているときだけ出る。input/camera.js の ST.recalibBody）
  $('#bodycal').addEventListener('click', () => { ST.recalibBody(); status('Menyelaraskan arah depan tubuh… (menghadap depan, tahan sebentar)'); });
  const BGS = ['room', 'dark', 'white', 'green', 'transparent'];
  const setBg = (v) => {
    if (!BGS.includes(v)) return;
    document.body.className = document.body.className.replace(/bg-\w+/, 'bg-' + v);
    for (const b of document.querySelectorAll('#bgs button')) b.classList.toggle('on', b.dataset.bg === v);
  };
  for (const b of document.querySelectorAll('#bgs button')) b.addEventListener('click', () => setBg(b.dataset.bg));
  setBg('room');
  // パネルを隠す・出す。隠したあとは、マウスを動かすと、隅に「出す」ボタンが出る（URL の ui=0 で開いたときは、出さない = 配信の画面に写らない）
  const toggleUi = () => document.body.classList.toggle('noui');
  $('#hide').addEventListener('click', toggleUi);
  $('#showui').addEventListener('click', toggleUi);
  {
    let t = 0;
    addEventListener('mousemove', () => {
      if (!document.body.classList.contains('noui')) return;
      document.body.classList.add('peek'); clearTimeout(t);
      t = setTimeout(() => document.body.classList.remove('peek'), 2500);
    });
  }
  addEventListener('keydown', (e) => {
    if (e.ctrlKey || e.altKey || e.metaKey) return;
    const el = e.target || {}, tag = el.tagName || '';
    if (tag === 'TEXTAREA' || tag === 'SELECT' || (tag === 'INPUT' && el.type !== 'range' && el.type !== 'checkbox')) return;   // 文字を打つ欄では、効かせない
    if (e.key === 'h' || e.key === 'H') { toggleUi(); return; }
    if (/^[0-9]$/.test(e.key)) { const b = document.querySelectorAll('#exprs .favs button')[(+e.key + 9) % 10]; if (b) setExpr(b.dataset.name); }   // 1〜9・0 = 上に並んだ表情
  });
  // ---- OBS 用の URL: 今の配置・動かし方と、調整した値（キャラの初期値と違う物だけ）を入れた URL を作る。
  // 調整した値はブラウザに覚えるだけなので、OBS のブラウザソース（別の保存場所）には、そのままでは引き継がれない
  $('#obsurl').addEventListener('click', () => {
    const r3 = (v) => Math.round(v * 1000) / 1000;
    const set = {};
    const put = (g, k, v) => { (set[g] = set[g] || {})[k] = r3(v); };
    for (const u of env.USER_ITEMS) if (Math.abs(USER[u.key] - u.def) > 1e-6) put('user', u.key, USER[u.key]);
    for (const t of env.TUNE) if (Math.abs(tune[t.key] - t.def) > 1e-6) put('tune', t.key, tune[t.key]);
    for (const t of env.EYE_TUNE) if (Math.abs(eyeTune[t.key] - t.def) > 1e-6) put('eye', t.key, eyeTune[t.key]);
    for (const s of env.PHYS) for (const sl of env.PHYS_SLIDERS) if (Math.abs(s[sl.key] - s.def[sl.key]) > 1e-6) { set.phys = set.phys || {}; (set.phys[s.id] = set.phys[s.id] || {})[sl.key] = r3(s[sl.key]); }
    for (const ph of env.PHYS) if (Math.abs(ph.ug - 1) > 1e-6) put('uphys', ph.id, ph.ug);
    if (LOC.vowelsOut) { const vo = LOC.vowelsOut(); if (Object.keys(vo).length) set.vowels = vo; }
    const p = new URLSearchParams();
    p.set('model', MODEL_NAME); p.set('ui', '0'); p.set('bg', 'transparent');
    if (!ST.showHair) p.set('hair', '0');
    if (ST.mode === 'camera' || ST.mode === 'demo') p.set('mode', ST.mode);
    p.set('cx', Math.round(VIEW.cx)); p.set('cy', Math.round(VIEW.cy)); p.set('zoom', r3(1060 / VIEW.half));
    if (Object.keys(set).length) p.set('set', JSON.stringify(set));
    const url = location.origin + location.pathname + '?' + p.toString();
    const msg = $('#obsmsg');
    let box = $('#obsbox');
    if (!box) {   // 文字の欄は、押されたときに初めて作る（最初から置くと、ヘッドレス Chrome での撮影が時々固まった）
      box = document.createElement('input'); box.id = 'obsbox'; box.type = 'text'; box.readOnly = true; box.spellcheck = false;
      box.style.cssText = 'width:100%;box-sizing:border-box;margin-top:6px;font:11px/1.4 Consolas,monospace;background:#1b1c22;color:#e8e8ea;border:1px solid #474a58;border-radius:6px;padding:4px 6px';
      msg.parentElement.insertBefore(box, msg);
    }
    box.value = url; box.select();
    const tail = 'Tempelkan ke URL sumber "Browser" di OBS. Biarkan jendela hitam (server) yang terbuka tetap terbuka. Kalau penyesuaian diubah, salin dan tempel ulang sekali lagi (latihan suara mikrofon tidak masuk ke URL).';
    const done = (ok) => { msg.textContent = (ok ? 'Sudah disalin.' : 'Pilih teks di atas dan salin.') + tail; };
    done(false);   // 先に案内を出す（コピーの結果が返ってこない環境がある）
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(url).then(() => done(true), () => done(false));
  });

  // URL で初期状態を指定できる。例: ?bg=transparent&ui=0&mode=camera / ?yaw=20&eyeR=0.3&exp=笑顔
  if (q.get('bg')) setBg(q.get('bg'));
  if (q.get('ui') === '0') document.body.classList.add('noui', 'pure');
  LOC.fixed = false;
  for (const p of env.PARAMS) {
    if (q.has(p.key)) { target[p.key] = cur[p.key] = clamp(+q.get(p.key), p.min, p.max); LOC.fixed = true; }
  }
  for (const t of env.TUNE) if (q.has(t.key)) tune[t.key] = +q.get(t.key);
  if (q.has('exp')) { LOC.fixed = true; }
  setMode(LOC.fixed ? 'manual' : ST.mode);
  setExpr(q.get('exp') || '通常');
  if (LOC.fixed) {   // 固定表示のときは、表情を最初から掛けきった状態にする（確認用の撮影で使う）
    const e = env.EXPR[ST.exprName];
    for (const k of EX_KEYS) ex[k] = e[k] || 0;
    ex.eyeMul = e.eyeMul ?? 1; ex.mouthWidth = e.mouthWidth ?? 1; ex.eyeMulR = e.eyeMulR ?? 1; ex.eyeMulL = e.eyeMulL ?? 1;
    for (const d of e.diffs || []) diffW[d] = 1;
  }
  return { secManual, setExpr, setMode };
}
