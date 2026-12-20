# -*- coding: utf-8 -*-
# tahap build2.py: bayangan poni, perbedaan ekspresi wajah, air mata dan keringat, perbedaan mata
# build2.py dijalankan secara berurutan di lokasi bernama sama (global) dengan tahapan lainnya (tidak berjalan secara independen di sini).
# Awalnya baris 1153-1261 dari build2.py (dipisahkan pada tahap 1 dari refactoring Tanpa Batas tanpa mengubah gaya penulisan)

# ---------- Bayangan poni (geser sedikit bentuk poni ke bawah untuk membuat bayangan yang jatuh pada kulit)
Hf = chin - head_top
bang_a = fr_a if SIDE_R is not None else fr_a * (yy < head_top + 0.62 * Hf)
shad = cv2.warpAffine(bang_a, np.float32([[1, 0, 0], [0, 1, 0.022 * Hf]]), (Ww, Hh))
shad = cv2.GaussianBlur(shad, (0, 0), 0.004 * Hf)
shadow_rgb = np.empty((Hh, Ww, 3), np.float32)
shadow_rgb[:] = (188, 170, 232)                     # BGR. merah muda sedikit lebih gelap dari kulit
# char.json bang_shadow: {"color": [R, G, B], "opacity": 0~1} (jika tidak ditulis, pink/0.75 = sama seperti sebelumnya).
# Kulitnya berwarna krem ​​​​kekuningan, dan dengan desain yang tidak menimbulkan bayangan rambut di wajahnya (cell painting), bayangan merah mudanya tampak seperti noda ungu pucat di sekitar matanya.
# Jika tidak ada bayangan pada gambar referensi, opacitynya 0. Jika ada, tuliskan warna bayangan yang akan diwarnai.
BS_ = CHAR.get("bang_shadow") or {}
if BS_.get("color"):
    shadow_rgb[:] = tuple(float(v_) for v_ in BS_["color"][::-1])
spec.insert([n_ for n_, *_ in spec].index("輪郭ベース") + 1, ("前髪1影", "頭/顔/輪郭/前髪影", (shadow_rgb, shad * 0.9), False, {"opacity": float(BS_.get("opacity", 0.75))}))
if EYE_MARKS is not None:
    # Tanda di bawah mata (eye_marks di char.json): Tepat di atas kulit dan di bawah bayangan poni. Karena berada di bawah bagian mata (bagian putih mata dan bulu mata), area yang menutupi mata akan tersembunyi.
    spec.insert([n_ for n_, *_ in spec].index("輪郭ベース") + 1, ("目の下の印", "頭/顔/印", EYE_MARKS, False))
# ---------- Perbedaan ekspresi (overlay pada wajah dengan perkalian. Mesin akan memotong bentuk wajah)
def eye_c(nm):
    ys_, xs_ = np.where(L[nm][1] > 0.5)
    return float(xs_.mean()), float(ys_.mean())
blush = np.zeros((Hh, Ww), np.float32)
lines = np.zeros((Hh, Ww), np.uint8)
for nm in ("21_iris_L", "21_iris_R"):
    ex_, ey_ = eye_c(nm)
    ccx, ccy = ex_, ey_ + 0.135 * Hf
    blush = np.maximum(blush, np.exp(-(((xx - ccx) / (0.105 * Hf)) ** 2 + ((yy - ccy) / (0.045 * Hf)) ** 2)))
    for k_ in range(-2, 3):                          # garis diagonal pendek
        x0_ = ccx + k_ * 0.028 * Hf
        cv2.line(lines, (int(x0_ + 0.012 * Hf), int(ccy - 0.022 * Hf)), (int(x0_ - 0.012 * Hf), int(ccy + 0.022 * Hf)), 255, max(2, int(0.0045 * Hf)), cv2.LINE_AA)
blush_rgb = np.empty((Hh, Ww, 3), np.float32); blush_rgb[:] = (170, 150, 255)
la = lines.astype(np.float32) / 255
if CHAR.get("blush_lines") is False:
    la = np.zeros_like(la)          # blush_lines: false di char.json untuk tidak menggambar garis pendek diagonal perona pipi (kemerahan di pipi) (jika tidak digambar, dengan garis = sama seperti sebelumnya)
blush_rgb = blush_rgb * (1 - la[..., None]) + np.array([140, 105, 240], np.float32) * la[..., None]
spec.append(("赤面", "表情差分", (blush_rgb, np.clip(blush * 0.85 + la * 0.6, 0, 1)), True, {"opacity": 0.7, "blend": "multiply"}))
headm = soft(L["10_head"][1] > 0.3, 2.0)
# Konstruksi yang sama dengan PSD yang telah dibagi sebelumnya (model pertama): menggantung dengan jelas dari dahi hingga bawah mata, menghilang di bawah hidung (memudar antara 56% dan 84% tinggi wajah)
def shade_layer(name, bgr, y_full=0.56, y_end=0.84, opacity=0.6):
    t_ = (yy - head_top) / float(Hf)
    g_ = np.clip((y_end - t_) / (y_end - y_full), 0, 1)
    g_ = g_ * g_ * (3 - 2 * g_)
    c_ = np.empty((Hh, Ww, 3), np.float32); c_[:] = bgr
    spec.append((name, "表情差分", (c_, (g_ * headm).astype(np.float32)), True, {"opacity": opacity, "blend": "multiply"}))
sh_ = CHAR.get("shade", {})
shade_layer("青ざめ", sh_.get("pale", (170, 110, 90)))            # BGR. bayangan kebiruan
shade_layer("黒", sh_.get("dark", (35, 22, 28)))                  # bayangan gelap yang jatuh di sekitar mata
shade_layer("蔑む", sh_.get("scorn", (150, 105, 120)), 0.50, 0.80)  # bayangan dari dahi ke mata

# ---------- Air mata/keringat (Gambar yang hanya objeknya saja yang digambar secara transparan. Bergerak mengikuti permukaan kulit)
if TEARS_EYE:      # Air mata diambil dengan perbesaran salah satu mata (alat diletakkan pada posisi mata kiri dan kanan). Jangan gunakan air mata (20), yang digambar sejajar dengan gambar keseluruhan, karena akan menjadi tidak sejajar.
    tr_ = np.where((TEARS_EYE["L"][1] >= TEARS_EYE["R"][1])[..., None], TEARS_EYE["L"][0], TEARS_EYE["R"][0])
    ta_ = np.maximum(TEARS_EYE["L"][1], TEARS_EYE["R"][1])
    sh_ = CHAR.get("tears_shift")
    if sh_:
        Mt = np.float32([[1, 0, sh_[0]], [0, 1, sh_[1]]])
        tr_, ta_ = cv2.warpAffine(tr_, Mt, (Ww, Hh)), cv2.warpAffine(ta_, Mt, (Ww, Hh))
    spec.append(("涙", "表情差分", (tr_, ta_), True))
for env_, nm_ in (("TEARS", "涙"), ("SWEAT", "汗")):
    if env_ == "TEARS" and TEARS_EYE:
        continue
    if os.environ.get(env_):
        r_, a_ = load(os.environ[env_])
        a_[a_ < 0.03] = 0
        # Singkirkan kotoran kecil selain tetesannya
        n_, lab_, st_, _ = cv2.connectedComponentsWithStats((a_ > 0.1).astype(np.uint8))
        a_ = a_ * (cv2.dilate(np.isin(lab_, [i for i in range(1, n_) if st_[i, cv2.CC_STAT_AREA] >= 300]).astype(np.uint8), ell(5)) > 0)
        # Koreksi bila posisi gambar menyimpang dari petunjuk (tears_shift/sweat_shift di char.json. [x, y], piksel dalam 3x gambar)
        sh_ = CHAR.get(env_.lower() + "_shift")
        if sh_:
            Mt = np.float32([[1, 0, sh_[0]], [0, 1, sh_[1]]])
            r_, a_ = cv2.warpAffine(r_, Mt, (Ww, Hh)), cv2.warpAffine(a_, Mt, (Ww, Hh))
        spec.append((nm_, "表情差分", (r_, a_), True))

# ---------- Perbedaan mata (hati, shiitake, lingkaran, kegelapan). Tempatkan ``gambar dengan satu pupil besar'' sejajar dengan posisi dan ukuran pupil kiri dan kanan.
# Untuk bentuk luar dan tepi mata, gunakan yang sama dengan mata aslinya (walaupun rasio aspek gambar yang digambar sedikit berbeda, ukuran dan garis luar mata tidak akan berubah).
def iris_variant(path, nm):
    v = imread_rgba(path)
    if v is None or v.ndim != 3 or v.shape[2] != 4:
        raise SystemExit("瞳の差分の絵が読めないか、透過ではありません: " + path)
    va = v[..., 3].astype(np.float32) / 255
    ys_, xs_ = np.where(va > 0.5)
    v = v[ys_.min():ys_.max() + 1, xs_.min():xs_.max() + 1].astype(np.float32)
    ch_, cw_ = v.shape[:2]
    irgb, ia = L[nm]
    ys_, xs_ = np.where(ia > 0.5)
    tx0, tx1, ty0, ty1 = xs_.min(), xs_.max() + 1, ys_.min(), ys_.max() + 1
    s_ = max((tx1 - tx0) / float(cw_), (ty1 - ty0) / float(ch_)) * 1.02     # Cukup besar untuk menutupi mata sepenuhnya
    nw, nh = int(round(cw_ * s_)), int(round(ch_ * s_))
    pm = np.dstack([v[..., :3] * (v[..., 3:] / 255), v[..., 3]])
    pm = cv2.resize(pm, (nw, nh), interpolation=cv2.INTER_AREA)
    px0, py0 = int(round((tx0 + tx1) / 2 - nw / 2)), int(round((ty0 + ty1) / 2 - nh / 2))
    full = np.zeros((Hh, Ww, 4), np.float32)
    sx0, sy0 = max(0, -px0), max(0, -py0)
    full[max(0, py0):py0 + nh, max(0, px0):px0 + nw] = pm[sy0:, sx0:][:Hh - max(0, py0), :Ww - max(0, px0)]
    fa = full[..., 3] / 255
    frgb = np.where(fa[..., None] > 1e-3, full[..., :3] / np.maximum(fa[..., None], 1e-3), 0)
    frgb = extend_fill(frgb, fa > 0.5, ia > 0.02)
    # Ratakan bagian tepinya kembali ke bentuk mata aslinya
    d_ = cv2.distanceTransform((ia > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    rim = np.clip(1 - d_ / (0.07 * (tx1 - tx0)), 0, 1)[..., None]
    rim = rim * rim * (3 - 2 * rim)
    return frgb * (1 - rim) + irgb * rim, ia.copy()

for env_, nm_ in (("IRIS_HEART", "ハート"), ("IRIS_STAR", "しいたけ"), ("IRIS_SWIRL", "ぐるぐる"), ("IRIS_DARK", "闇")):
    if os.environ.get(env_):
        for tom, mine in (("R", "L"), ("L", "R")):
            spec.append((nm_ + tom, "表情差分", iris_variant(os.environ[env_], "21_iris_" + mine), True))
