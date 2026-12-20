# -*- coding: utf-8 -*-
# tahap build2.py: Penggantian bagian mata (gambar besar yang dipotong rapi, mata tertutup, mata tersenyum)
# build2.py dijalankan secara berurutan di lokasi bernama sama (global) dengan tahapan lainnya (tidak berjalan secara independen di sini).
# Awalnya baris 81 hingga 284 dari build2.py (dipisahkan pada tahap 1 dari refactoring Tanpa Batas tanpa mengubah gaya penulisan)

# ---------- Ganti bagian mata dengan "gambar besar dan rapi" (EYE_FRAME・IRIS_BASE)
# Bagian mata dipotong berwarna dari gambar tanpa rambut, tepi bawah bulu mata bagian atas bergerigi, tepi mata bersudut, dan sisi mata yang tersembunyi di balik bulu mata berpola palsu.
# Letakkan gambar salah satu mata yang diperbesar (bingkai mata tanpa pupil/hanya pupil), sejajarkan dengan posisi dan ukuran mata kiri dan kanan yang terdapat pada potongan.
# Bagian yang dipotong hanya digunakan untuk menentukan lokasi dan ukurannya.
def _place(pm, nw, nh, px0, py0):
    """乗算済み BGRA（float）を nw×nh に縮めて、全体のキャンバスの (px0, py0) に置く。色と不透明度を返す"""
    pm = cv2.resize(pm, (max(1, nw), max(1, nh)), interpolation=cv2.INTER_AREA)
    full = np.zeros((Hh, Ww, 4), np.float32)
    x0, y0 = max(0, px0), max(0, py0)
    x1, y1 = min(Ww, px0 + nw), min(Hh, py0 + nh)
    full[y0:y1, x0:x1] = pm[y0 - py0:y1 - py0, x0 - px0:x1 - px0]
    fa = full[..., 3] / 255
    return np.where(fa[..., None] > 1e-3, full[..., :3] / np.maximum(fa[..., None], 1e-3), 0), fa


def _premult(rgb, a):
    return np.dstack([rgb * a[..., None], a * 255]).astype(np.float32)


def _bbox(m):
    ys_, xs_ = np.where(m)
    return xs_.min(), xs_.max() + 1, ys_.min(), ys_.max() + 1


def split_eye_frame(path):
    """瞳なしの目の枠を、白目・上まつげ（二重の線を含む）・下まつげに分ける。大きい絵のまま返す"""
    im = imread_rgba(path)
    if im is None or im.ndim != 3 or im.shape[2] != 4:
        raise SystemExit("目の枠の絵が読めないか、透過ではありません: " + path)
    a = im[..., 3].astype(np.float32) / 255
    rgb = im[..., :3].astype(np.float32)
    h_, w_ = a.shape
    _, S_, V_ = hsv_of(im[..., :3])
    cf = CHAR.get("eye_frame", {})
    k = max(3, int(round(w_ / 170)) | 1)                     # Meratakan lebar sesuai ukuran gambar
    W = (a > 0.5) & (V_ > cf.get("white_vmin", 0.55)) & (S_ < cf.get("white_smax", 0.30))
    W = largest(cv2.morphologyEx(W.astype(np.uint8), cv2.MORPH_OPEN, ell(k)))
    W = fill_holes(cv2.morphologyEx(W.astype(np.uint8), cv2.MORPH_CLOSE, ell(2 * k + 1)))
    Ws = soft(W, 1.0)
    line_a = a * (1 - Ws)
    # Warna garis: Piksel yang berbatasan dengan bagian putih mata dicampur dengan warna putih, jadi cat ulang dengan warna inti garis (agar tepi putih tipis tidak muncul di atas mata)
    core = (line_a > 0.97) & ~(cv2.dilate(W.astype(np.uint8), ell(k)) > 0)
    line_rgb = extend_fill(rgb, core, line_a > 0.02)
    # Atas dan bawah: Bulu mata atas berada di atas dan di bawah bagian tengah putih mata pada baris tersebut, dan bulu mata bawah berada di bawah (pisahkan sudut luar dalam dan luar mata dengan tinggi baris tepi).
    cols = np.where(W.any(0))[0]
    mid = np.zeros(w_, np.float32)
    for x in cols:
        r = np.where(W[:, x])[0]
        mid[x] = (r.min() + r.max()) / 2.0
    mid[:cols.min()] = mid[cols.min()]
    mid[cols.max() + 1:] = mid[cols.max()]
    mid = cv2.GaussianBlur(mid.reshape(1, -1), (0, 0), k).ravel()
    up = np.clip((mid[None, :] - np.arange(h_, dtype=np.float32)[:, None]) / 4.0 + 0.5, 0, 1)
    # Untuk karakter yang garis tebal melintasi batas antara atas dan bawah, seperti sudut mata, kedua lembaran menjadi tembus cahaya di tepinya, dan kulit menjadi garis tipis yang menjadi transparan.
    # Tumpang tindih bulu mata bagian bawah dengan eye_frame.seam_overlap (jumlah piksel dalam gambar besar) dan buat tepinya buram (defaultnya adalah 0 seperti sebelumnya)
    ov_ = float(cf.get("seam_overlap", 0))
    up_lo = np.clip((mid[None, :] - ov_ - np.arange(h_, dtype=np.float32)[:, None]) / 4.0 + 0.5, 0, 1) if ov_ else up
    up_a, lo_a = line_a * up, line_a * (1 - up_lo)
    # Hilangkan guratan-guratan sangat tipis yang tertinggal di sepanjang tepi bagian putih mata (sisakan hanya bagian yang garisnya tebal dan tepat di sebelahnya)
    def _solid(a_):
        keep = cv2.dilate(cv2.morphologyEx((a_ > 0.5).astype(np.uint8), cv2.MORPH_OPEN, ell(3)), ell(2 * k + 1)) > 0
        return a_ * keep
    up_a, lo_a = _solid(up_a), _solid(lo_a)
    # Untuk bagian putih mata, gerakkan sedikit ke bawah bulu mata bagian atas (sehingga bila bulu mata dan bagian putih mata digerakkan secara terpisah, kulit atau tepi mata tidak dapat terlihat melalui celah tersebut)
    thick = cv2.erode((up_a > 0.9).astype(np.uint8), ell(3)) > 0
    Wx = W | ((cv2.dilate(W.astype(np.uint8), ell(4 * k + 1)) > 0) & thick)
    Wx = (cv2.morphologyEx(Wx.astype(np.uint8), cv2.MORPH_CLOSE, ell(2 * k + 1)) > 0) & (a > 0.5)     # Isi celah antara bagian putih mata dan bagian yang lepas
    w_rgb = extend_fill(rgb, cv2.erode(W.astype(np.uint8), ell(k)) > 0, Wx)
    return dict(W=W, white=(w_rgb, np.maximum(soft(Wx, 1.0) * (Wx | W), Ws * a)), upper=(line_rgb, up_a), lower=(line_rgb, lo_a))


EYE_DX, EYE_DY = (float(CHAR["eye_shift"][0]), float(CHAR["eye_shift"][1])) if CHAR.get("eye_shift") else (0.0, 0.0)
CLEAN_EYES = bool(os.environ.get("EYE_FRAME"))
if CLEAN_EYES:
    fr_ = split_eye_frame(os.environ["EYE_FRAME"])
    gx0, gx1, gy0, gy1 = _bbox(fr_["W"])
    fh_, fw_ = fr_["W"].shape
    # Dari potongan bagian putih mata yang digunakan hanya tepi kiri dan kanan serta tepi bawah (tepi atas tidak bisa diandalkan karena ditambahkan di bawah bulu mata).
    # Perbesar vertikal dan horizontal sama, dan ukuran mata kiri dan kanan sama (perbesaran adalah rata-rata mata kiri dan kanan)
    tb_ = {s_: _bbox(L["20_eye_white_" + s_][1] > 0.5) for s_ in "LR"}
    sc_ = float(np.mean([(tb_[s_][1] - tb_[s_][0]) / float(gx1 - gx0) for s_ in "LR"])) * CHAR.get("eye_frame", {}).get("scale", 1.0)
    nw_, nh_ = int(round(fw_ * sc_)), int(round(fh_ * sc_))
    for s_ in "LR":
        tx0, tx1, ty0, ty1 = tb_[s_]
        tcx = (tx0 + tx1) / 2.0
        for key_, nm_ in (("white", "20_eye_white_"), ("upper", "22_lash_upper_"), ("lower", "23_lash_lower_")):
            r_, a_ = fr_[key_]
            pm_ = _premult(r_, a_)
            gcx = (gx0 + gx1) / 2.0
            if s_ == "R":                                              # Yang saya gambar adalah mata di sisi kiri layar. Gunakan mata di sisi kanan layar dengan memutarnya ke kiri dan ke kanan.
                pm_ = pm_[:, ::-1]
                gcx = fw_ - gcx
            sdx_ = EYE_DX if s_ == "L" else -EYE_DX
            L[nm_ + s_] = _place(pm_, nw_, nh_, int(round(tcx - gcx * sc_ + sdx_)), int(round(ty1 - gy1 * sc_ + EYE_DY)))
        L["24_eyelid_crease_" + s_] = (np.zeros((Hh, Ww, 3), np.float32), np.zeros((Hh, Ww), np.float32))   # Sertakan garis ganda pada bulu mata bagian atas
        print("eye frame %s scale %.3f" % (s_, sc_))
# ---------- Kalibrasi otomatis (auto_calib di char.json. Jika tidak ditulis jangan = sama seperti sebelumnya)
# Ukur mata pada gambar standar (gambar bingkai mata 31/catatan murid) dan lembar yang Anda gambar (mata/mulut) untuk menentukan nilai yang telah Anda tulis dengan tangan.
# Jika Anda telah menulis sendiri item tersebut di char.json, gunakan nilai yang tertulis (tidak akan ditimpa secara otomatis). auto_calib: true untuk memotong semua item, {"eye_dy": false, ...} untuk memotong item itu saja.
# Item: eye_dy (tinggi mata key_eye_dy), eye_rest (bukaan mata normal key_eye_rest), tertutup (dx mata tertutup/sudut dalam mata menyipit key_eye_adjust),
# mulut (ukuran kunci mulut key_mouth_scale), lipatan (kecepatan pergerakan garis ganda keyEyeCreaseFollow). Nilai yang ditentukan adalah model_out.log dan _check/auto_calib.json
try:
    RAW_CHAR = json.load(open(os.environ["CHARCFG"], encoding="utf-8"))
except Exception:
    RAW_CHAR = {}
AUTO_LOG = {}


def auto_on_(item_):
    a_ = CHAR.get("auto_calib")
    if not a_:
        return False
    return a_.get(item_, True) is not False if isinstance(a_, dict) else True


def key_eye_open3_():
    """目のシートの開いた目の線を、3 倍の絵の座標にする関数と、画面左の目の瞳の中心。キーが無ければ None（s21_keyshape.py と同じ置き方）"""
    kd_ = os.environ.get("KEY_DIR", "")
    jp_ = os.path.join(kd_, "eye.json")
    mp_ = os.path.join(pdir, "manifest.json")
    if not kd_ or not os.path.isfile(jp_) or not os.path.isfile(mp_):
        return None
    ke_ = json.load(open(jp_))
    if "open" not in ke_.get("keys", {}):
        return None
    e_ = json.load(open(mp_, encoding="utf-8"))["notes"]["eye_L"]
    cxL_, cyL_ = e_["box"][0] + e_["iris_circle_in_box"][0] + EYE_DX, e_["box"][1] + e_["iris_circle_in_box"][1] + EYE_DY
    kb_ = [ke_["box"][0] + EYE_DX, ke_["box"][1] + EYE_DY, ke_["box"][2] + EYE_DX, ke_["box"][3] + EYE_DY]; kcw_, kch_ = ke_["canvas"]
    sxk_, syk_ = (kb_[2] - kb_[0]) / float(kcw_), (kb_[3] - kb_[1]) / float(kch_)
    ksc_ = CHAR.get("key_eye_scale", 1.0)
    ksx_, ksy_ = (float(ksc_[0]), float(ksc_[1])) if isinstance(ksc_, list) else (float(ksc_), float(ksc_))
    adj_ = (CHAR.get("key_eye_adjust") or {}).get("open") or {}
    ksx_, ksy_ = ksx_ * float(adj_.get("sx", 1.0)), ksy_ * float(adj_.get("sy", 1.0))
    adx_, ady_ = float(adj_.get("dx", 0.0)), float(adj_.get("dy", 0.0))
    ko_ = ke_["keys"]["open"]
    xs_ = np.arange(ko_["xa"], ko_["xb"] + 1, dtype=np.float32)
    def at_(name_, x3_):
        """3 倍の絵の列 x3_ での、線 name_（"T"・"B"・"L"）の高さ（3 倍の絵。key_eye_dy は入れない）"""
        kx_ = ((np.asarray(x3_, np.float32) - adx_ - cxL_) / ksx_ + cxL_ - kb_[0]) / sxk_ - 0.5
        v_ = np.interp(kx_, xs_, np.asarray(ko_[name_], np.float32))
        return cyL_ + (kb_[1] + v_ * syk_ - cyL_) * ksy_ + ady_
    return at_, cxL_, cyL_


def auto_eye_calib_():
    """auto_calib の eye_dy・eye_rest: シートの開いた目と、目の枠の絵（31）の白目を、まん中の 5 割の列で比べる（PY calib と同じ測り方）"""
    if not CHAR.get("auto_calib") or not CLEAN_EYES or "20_eye_white_L" not in L:
        return
    r_ = key_eye_open3_()
    if r_ is None:
        return
    at_, cxL_, cyL_ = r_
    wa_ = L["20_eye_white_L"][1] > 0.5
    cols_ = np.where(wa_.any(0))[0]
    q_ = len(cols_) // 4
    cols_ = cols_[q_:len(cols_) - q_]
    wU_ = np.array([np.where(wa_[:, c])[0].min() for c in cols_], np.float32)
    wL_ = np.array([np.where(wa_[:, c])[0].max() + 1 for c in cols_], np.float32)
    kB_, kL_ = at_("B", cols_), at_("L", cols_)
    kdy0_ = float(CHAR.get("key_eye_dy", 0))
    dB_ = float(np.mean(kL_ + kdy0_ - wL_))
    oh_, fh_ = float(np.mean(kL_ - kB_)), float(np.mean(wL_ - wU_))
    print("auto_calib: 目のシートの開いた目 − 目の枠の絵（3 倍の絵）: 下まぶた %+.1f、開き %.1f / %.1f（%.2f 倍）" % (dB_, oh_, fh_, oh_ / max(fh_, 1)))
    if auto_on_("eye_dy") and "key_eye_dy" not in RAW_CHAR and abs(dB_) >= 3:
        v_ = int(round(max(-35.0, min(35.0, kdy0_ - dB_))))
        CHAR["key_eye_dy"] = v_; AUTO_LOG["key_eye_dy"] = v_
        print("auto_calib: key_eye_dy = %d（下まぶたを、目の枠の絵の高さに合わせる）" % v_)
    if auto_on_("eye_rest") and "key_eye_rest" not in RAW_CHAR and oh_ / max(fh_, 1) > 1.07:
        v_ = round(max(0.8, min(0.96, fh_ / oh_)), 2)
        CHAR["key_eye_rest"] = v_; AUTO_LOG["key_eye_rest"] = v_
        print("auto_calib: key_eye_rest = %.2f（シートの開いた目が、%.2f 倍 見開いている）" % (v_, oh_ / fh_))


auto_eye_calib_()


def iris_fit_lid_(circ_, nw0_, nh0_):
    """瞳を、目のシートの開いた目の、上まぶた（帯の下のふち B）と下まぶた（L）に、くっつける大きさと高さ（3 倍の絵の画素）。
    char.json の iris_fit_lid（"format": 2 の初期値 {"top_overlap": 4, "bot_overlap": 4, "max_aspect": 1.18, "min_scale": 1.0}。null で、しない）。
    瞳の大きさと高さは、目の枠の絵（31）から決めていたので、実際に描く目のシートのまぶたとずれ、瞳の下に白目のすき間が出た（akuma: 6〜9 画素）。
    瞳を置く前に決めるので、表情の瞳（ハート・キラキラ…）と瞳の光も、同じ大きさ・高さになる。
    char.json に iris_scale か iris_dy を自分で書いたキャラ（usagi）は、iris_fit_lid も書かない限り、しない（前と同じ）。返す: None か {"nw", "nh", "cy": {"L", "R"}}"""
    opt_ = CHAR.get("iris_fit_lid")
    if not opt_:
        return None
    try:
        raw_ = json.load(open(os.environ["CHARCFG"], encoding="utf-8"))
    except Exception:
        raw_ = {}
    if ("iris_scale" in raw_ or "iris_dy" in raw_) and "iris_fit_lid" not in raw_:
        print("iris_fit_lid: しない（char.json に iris_scale・iris_dy が書いてある）")
        return None
    opt_ = opt_ if isinstance(opt_, dict) else {}
    kd_ = os.environ.get("KEY_DIR", "")
    jp_ = os.path.join(kd_, "eye.json")
    if not kd_ or not os.path.isfile(jp_):
        return None
    ke_ = json.load(open(jp_))
    if "open" not in ke_.get("keys", {}):
        return None
    kb_ = [ke_["box"][0] + EYE_DX, ke_["box"][1] + EYE_DY, ke_["box"][2] + EYE_DX, ke_["box"][3] + EYE_DY]; kcw_, kch_ = ke_["canvas"]
    sxk_, syk_ = (kb_[2] - kb_[0]) / float(kcw_), (kb_[3] - kb_[1]) / float(kch_)
    ksc_ = CHAR.get("key_eye_scale", 1.0)
    ksx_, ksy_ = (float(ksc_[0]), float(ksc_[1])) if isinstance(ksc_, list) else (float(ksc_), float(ksc_))
    adj_ = (CHAR.get("key_eye_adjust") or {}).get("open") or {}
    ksx_, ksy_ = ksx_ * float(adj_.get("sx", 1.0)), ksy_ * float(adj_.get("sy", 1.0))
    kdy_ = int(round(float(CHAR.get("key_eye_dy", 0)))) + float(adj_.get("dy", 0.0))
    ko_ = ke_["keys"]["open"]
    cxL_, cyL_ = circ_["L"][0], circ_["L"][1]
    # Barisan tengah pupil (mata di sisi kiri layar. Gambar utama diperkecil di sekitar tengah pupil: Sama seperti s21_keyshape.py)
    kx_ = ((cxL_ - float(adj_.get("dx", 0.0)) - cxL_) / ksx_ + cxL_ - kb_[0]) / sxk_ - 0.5
    xs_ = np.arange(ko_["xa"], ko_["xb"] + 1, dtype=np.float32)
    toy_ = lambda v: cyL_ + (kb_[1] + float(np.interp(kx_, xs_, np.asarray(v, np.float32))) * syk_ - cyL_) * ksy_ + kdy_
    Bo_, Lo_ = toy_(ko_["B"]), toy_(ko_["L"])
    rest_ = CHAR.get("key_eye_rest")
    if rest_ is not None and float(rest_) < 1:
        Bo_ = Lo_ - float(rest_) * (Lo_ - Bo_)              # Pembukaan mata normal (kurang lebih. Tingkatkan pembukaan hingga waktu istirahat)
    tov_, bov_ = float(opt_.get("top_overlap", 4)), float(opt_.get("bot_overlap", 4))
    if opt_.get("mode") == "match_base" and CLEAN_EYES and "22_lash_upper_L" in L and "20_eye_white_L" in L:
        # mode "match_base": Buatlah sejauh mana pupil yang tersembunyi oleh kelopak mata sama dengan mata pada gambar referensi (lingkaran catatan pupil, tepi bawah bulu mata atas dan tepi bawah bagian putih mata)
        #(Mata Sanpaku, mata kecil, pola yang sebagian besar menyembunyikan bagian atas. Jika tidak ditulis, "touch_lids" = terapkan hanya top_overlap dan bot_overlap pada kelopak mata atas dan bawah)
        c_ = int(round(cxL_)); rad_ = float(circ_["L"][2])
        ua_ = np.where(L["22_lash_upper_L"][1][:, c_] > 0.5)[0]; wa_ = np.where(L["20_eye_white_L"][1][:, c_] > 0.5)[0]
        if len(ua_) and len(wa_):
            tov_ = max(-30.0, min(60.0, float(ua_.max() + 1) - (cyL_ - rad_)))
            bov_ = max(-30.0, min(60.0, (cyL_ + rad_) - float(wa_.max() + 1)))
            print("iris_fit_lid: match_base（基準画像の瞳は、上まぶたに %.1f・下まぶたに %.1f かかる）" % (tov_, bov_))
    top_ = Bo_ - tov_; bot_ = Lo_ + bov_
    th_ = bot_ - top_
    nh_ = int(round(max(nh0_ * float(opt_.get("min_scale", 1.0)), th_)))
    nw_ = int(round(max(nw0_, nh_ / float(opt_.get("max_aspect", 1.18)))))
    cy_ = (top_ + bot_) / 2.0
    out_ = {"nw": nw_, "nh": nh_, "cy": {"L": cy_, "R": cy_ + (circ_["R"][1] - cyL_)}}
    print("iris_fit_lid: 上まぶた B %.1f・下まぶた L %.1f（3 倍の絵）→ 瞳 %.1f〜%.1f、大きさ %dx%d → %dx%d（縦横 %.2f）"
          % (Bo_, Lo_, cy_ - nh_ / 2.0, cy_ + nh_ / 2.0, nw0_, nh0_, nw_, nh_, nh_ / float(nw_)))
    return out_


if os.environ.get("IRIS_BASE"):
    v_ = imread_rgba(os.environ["IRIS_BASE"])
    if v_ is None or v_.ndim != 3 or v_.shape[2] != 4:
        raise SystemExit("瞳の絵が読めないか、透過ではありません: " + os.environ["IRIS_BASE"])
    bx0, bx1, by0, by1 = _bbox(v_[..., 3] > 127)
    v_ = v_[by0:by1, bx0:bx1].astype(np.float32)
    pmv = _premult(v_[..., :3], v_[..., 3] / 255)
    # Mata pada lukisan aslinya berbentuk lingkaran besar yang tersembunyi oleh bulu mata di bagian atas dan kelopak mata bawah di bagian bawah. Sebuah lingkaran diterapkan pada tepi yang terlihat saat memotong
    # Sejajarkan dengan pusat dan radius (iris_circle_in_box di face/manifest.json). Buatlah ukuran sisi kiri dan kanan sama (jari-jari adalah rata-rata sisi kiri dan kanan)
    man_ = json.load(open(os.path.join(pdir, "manifest.json"), encoding="utf-8")) if os.path.isfile(os.path.join(pdir, "manifest.json")) else {}
    man_ = man_.get("notes", man_)
    circ_ = {}
    for s_ in "LR":
        e_ = man_.get("eye_" + s_)
        if e_:
            cx_, cy_, r_ = e_["iris_circle_in_box"]; bx_ = e_["box"]
            sdx_ = EYE_DX if s_ == "L" else -EYE_DX
            circ_[s_] = (((bx_[2] - cx_) if s_ == "R" else (bx_[0] + cx_)) + sdx_, bx_[1] + cy_ + EYE_DY, r_)   # Mata pada sisi kanan layar diukur dengan memutar sisi kiri dan kanan gambar.
        else:                                         # Bila tidak ada catatan: lebar pupil yang dipotong dan garis terlebar
            tx0, tx1, ty0, ty1 = _bbox(L["21_iris_" + s_][1] > 0.5)
            sdx_ = EYE_DX if s_ == "L" else -EYE_DX
            circ_[s_] = ((tx0 + tx1) / 2.0 + sdx_, ty0 + int(np.argmax((L["21_iris_" + s_][1][ty0:ty1] > 0.5).sum(1))) + EYE_DY, (tx1 - tx0) / 2.0)
    # iris_scale di char.json: Jika angkanya 1, perbesarannya sama baik dalam arah vertikal maupun horizontal (sama seperti sebelumnya). Jika [horizontal, vertikal], atur perbesaran horizontal dan vertikal secara terpisah
    # (Pupil pada salinan bersih berbentuk bulat, dan pupil pada gambar referensi berbentuk oval memanjang vertikal, dengan bagian atas tersembunyi oleh bulu mata dan bagian bawah disembunyikan oleh kelopak mata bawah. usagi)
    isc_ = CHAR.get("iris_scale", 1.0)
    isx_, isy_ = (float(isc_[0]), float(isc_[1])) if isinstance(isc_, (list, tuple)) else (1.0, 1.0)
    sc_ = 2 * float(np.mean([circ_[s_][2] for s_ in "LR"])) * (1.0 if isinstance(isc_, (list, tuple)) else isc_) / float(v_.shape[1])
    nw_, nh_ = int(round(v_.shape[1] * sc_ * isx_)), int(round(v_.shape[0] * sc_ * isy_))
    fit_ = iris_fit_lid_(circ_, nw_, nh_)
    if fit_:
        nw_, nh_ = fit_["nw"], fit_["nh"]
    for s_ in "LR":
        cyi = circ_[s_][1]
        if CLEAN_EYES:
            # Untuk tinggi badan, letakkan bagian tengah pupil di tengah rentang tempat mata terbuka (dari tepi bawah bulu mata atas hingga kelopak mata bawah).
            # Bagian tengah lingkaran yang dipasang cenderung bergeser secara vertikal karena tepi yang terlihat hanyalah busur kiri dan kanan (pada Ubur-ubur, radiusnya 0,22 di atas pupil).
            col_ = np.where(L["20_eye_white_" + s_][1][:, int(round(circ_[s_][0]))] > 0.5)[0]
            if len(col_):
                cyi = (col_.min() + col_.max()) / 2.0 + 3
        cyi += CHAR.get("iris_dy", 0)
        if fit_:
            cyi = fit_["cy"][s_]
        circ_[s_] = (circ_[s_][0], cyi, circ_[s_][2])
        # iris_mirror di char.json : Pupil di sisi kanan layar adalah gambar dengan sisi kiri dan kanan terbalik (jika tidak ditulis, sisi kiri dan kanan searah = sama seperti sebelumnya).
        # Gunakan dengan pola di mana pupil dan cahaya bergerak dari tengah pupil ke sisi hidung (pupil kiri dan kanan merupakan bayangan cermin). Jika mata tetap pada arah yang sama, hanya mata di sisi kanan layar yang tampak melihat ke luar.
        # Jangan menggunakannya untuk gambar yang cahayanya berada pada sisi yang sama (sisi sumber cahaya) untuk pupil kiri dan kanan.
        pm_ = pmv[:, ::-1] if (s_ == "R" and CHAR.get("iris_mirror")) else pmv
        L["21_iris_" + s_] = _place(pm_, nw_, nh_, int(round(circ_[s_][0] - nw_ / 2.0)), int(round(cyi - nh_ / 2.0)))
    print("iris scale %.3f size %dx%d centers" % (sc_, nw_, nh_), [tuple(round(float(t), 1) for t in circ_[s_]) for s_ in "LR"])
    if CHAR.get("iris_hl_split"):
        # Dengan iris_hl_split: true di char.json, ekstrak cahaya mata (mendekati putih, dengan sedikit warna) dari gambar mata dan jadikan itu layer "Sorot 1".
        # (Kalau tidak ditulis, cahayanya tetap di gambar mata = sama seperti sebelumnya). Mesin mendorong cahaya ke bawah ke bagian bawah kelopak mata bawah menggunakan hlFollow di model.json.
        # Pada pola di mana cahaya digambar di tepi atas pupil, cahaya tersembunyi di balik kelopak mata dan mata tampak menakutkan (usagi) dengan senyuman (mata juling) atau mengedipkan mata.
        hs_ = CHAR["iris_hl_split"] if isinstance(CHAR["iris_hl_split"], dict) else {}
        lum_min_, sat_max_ = float(hs_.get("lum", 225)), float(hs_.get("sat", 0.2))
        for s_ in "LR":
            irgb_, ia_ = L["21_iris_" + s_]
            mx_, mn_ = irgb_.max(2), irgb_.min(2)
            lum_ = irgb_ @ np.array([0.299, 0.587, 0.114], np.float32)
            hm_ = ((lum_ > lum_min_) & ((mx_ - mn_) / np.maximum(mx_, 1) < sat_max_) & (ia_ > 0.5)).astype(np.uint8)
            iy_ = np.where((ia_ > 0.5).any(1))[0]
            hm_[int((iy_.min() + iy_.max()) / 2):] = 0          # Hanya cahaya di bagian atas mata saja (pantulan di bagian bawah akan tertinggal pada gambar mata)
            hm_ = cv2.morphologyEx(hm_, cv2.MORPH_OPEN, ell(3))
            ha_ = np.clip(cv2.GaussianBlur(cv2.dilate(hm_, ell(3)).astype(np.float32), (0, 0), 1.0), 0, 1) * ia_
            # Isi area yang dihilangkan cahayanya dengan warna sekitar mata (sehingga saat cahaya digeser ke bawah, tidak ada lubang putih yang tertinggal pada mata)
            fill_ = cv2.inpaint(np.clip(irgb_, 0, 255).astype(np.uint8), cv2.dilate(hm_, ell(7)), 6, cv2.INPAINT_TELEA).astype(np.float32)
            L["hl_" + s_] = (irgb_.copy(), ha_)
            L["21_iris_" + s_] = (fill_, ia_)
            print("iris highlight %s: %d px" % (s_, int(hm_.sum())))

# ---------- Letakkan gambar yang digambar pada salah satu mata yang membesar (mata tertutup, mata tertutup tersenyum, sobek pada salah satu mata) pada posisi mata kiri dan kanan.
# Sampel (_eyec_ref.png) merupakan potongan area sekitar mata di sisi kiri layar dengan perbandingan 3 horizontal dan 2 vertikal. Gambar yang saya buat digambar di atas kanvas yang sama dan dengan posisi yang sama.
# Kecilkan ke dalam rentang potongan (_eyec_ref.json) dan letakkan, dan untuk mata di sisi kanan layar, putar ke kiri dan kanan dan sejajarkan bagian tengah pupil.
def eye_canvas(env_name):
    path = os.environ.get(env_name)
    jp = os.path.join(os.environ.get("EXTRAS_DIR", ""), "_eyec_ref.json")
    mp = os.path.join(pdir, "manifest.json")
    if not path or not os.path.isfile(jp) or not os.path.isfile(mp):
        return None
    v = imread_rgba(path)
    if v is None or v.ndim != 3 or v.shape[2] != 4:
        raise SystemExit("絵が読めないか、透過ではありません: " + path)
    ref = json.load(open(jp))
    x0, y0, x1, y1 = ref["box"]
    cxL, cyL = ref["center"]
    eR = json.load(open(mp, encoding="utf-8"))["notes"]["eye_R"]
    cxR, cyR = eR["box"][2] - eR["iris_circle_in_box"][0], eR["box"][1] + eR["iris_circle_in_box"][1]     # Mata pada sisi kanan layar diukur dengan memutar sisi kiri dan kanan gambar.
    pm = _premult(v[..., :3].astype(np.float32), v[..., 3].astype(np.float32) / 255)
    nw, nh = x1 - x0, y1 - y0
    out = {"L": _place(pm, nw, nh, int(round(x0 + EYE_DX)), int(round(y0 + EYE_DY)))}
    out["R"] = _place(pm[:, ::-1], nw, nh, int(round(cxR - (x1 - cxL) - EYE_DX)), int(round(y0 + (cyR - cyL) + EYE_DY)))
    for s_ in "LR":                                       # Singkirkan kotoran kecil yang tertinggal dari sabuk
        r_, a_ = out[s_]
        n_, lab_, st_, _ = cv2.connectedComponentsWithStats((a_ > 0.1).astype(np.uint8))
        keep_ = np.isin(lab_, [i for i in range(1, n_) if st_[i, cv2.CC_STAT_AREA] >= 60])
        out[s_] = (r_, a_ * (cv2.dilate(keep_.astype(np.uint8), ell(3)) > 0))
    print("eye canvas %s -> box %s, R center %.1f %.1f" % (env_name, ref["box"], cxR, cyR))
    return out


TEARS_EYE = eye_canvas("TEARS_EYE")
# Mata tertutup (32 dan 34), bingkai di tengah lembar selisih, dan bingkai mulut (metode sebelumnya) dihilangkan pada langkah 4. Mata dan mulut adalah bentuk kunci (s21_keyshape.py)
