# -*- coding: utf-8 -*-
# tahap build2.py: Bentuk kunci (gambar kunci mata dan mulut.key_eye_clean・key_mouth_no_teeth・key_mouth_alias・key_mouth_lighten・key_mouth_scale・key_mouth_adjust)
# build2.py dijalankan secara berurutan di lokasi bernama sama (global) dengan tahapan lainnya (tidak berjalan secara independen di sini).
# Awalnya baris 285-479 dari build2.py (dipisahkan tanpa mengubah gaya penulisan selama tahap 1 dari pemfaktoran ulang Tanpa Batas)

# ---------- Bentuk kunci (output dari keyshape.py. <作業フォルダ>/key). Mesin menghubungkan kunci dengan garis cacat.
# Mata: key/eye.json dan key/eye_<名前>.png (hanya bulu mata), key/eye_under.png (bulu mata bawah, garis sudut luar, garis ganda). Letakkan di area sampel mata di sisi kiri layar,
# Untuk mata di sisi kanan layar, putar sisi kiri dan kanan dan sejajarkan bagian tengah pupil. Garis (T, B, L) diubah menjadi koordinat model di akhir ekspor.
# Mulut: key/mouth.json dan key/mouth_<名前>.png
KEY_DIR = os.environ.get("KEY_DIR", "")
KEY_CLEAN_CHK_ = {}                      # Gambar konfirmasi key_eye_clean (sebelum dan sesudah dihapus)
KEY_EYE, KEY_EYE_IMG, KEY_EYE_POS, KEY_MOUTH, KEY_MOUTH_IMG = None, {}, None, None, {}
# key_eye_adjust di char.json: {"key name": {"sx": pembesaran horizontal, "sy": pembesaran vertikal, "dx": piksel, "dy": piksel}} (jika tidak ditulis, tidak = sama seperti sebelumnya).
# Hamparkan hanya gambar dan garis kunci tersebut pada key_eye_scale dan key_eye_dy, lalu kecilkan dan geser di sekitar bagian tengah pupil (3 kali piksel gambar). dx adalah + di sisi hidung (sisi sudut dalam) dan − di sisi luar.
#(Untuk mata di sisi kanan layar, belok kiri dan kanan dan itu akan berfungsi). dy adalah + di bawah. Bisa juga ditulis "lipatan", "bawah", dan "sudut" (gambar garis ganda, bulu mata bagian bawah, dan garis di sudut mata).
# Saat mata tertutup (tertutup/tersenyumTertutup) pada lembar yang digambar digambar lebih dekat ke sudut mata bagian dalam dan lebih besar dari mata terbuka, dan saat mata ditutup, mata tampak lebih dekat dan lebih besar (akuma)
def key_eye_adj_(nm_):
    a_ = (CHAR.get("key_eye_adjust") or {}).get(nm_)
    if not a_:
        return None
    return float(a_.get("sx", 1.0)), float(a_.get("sy", 1.0)), float(a_.get("dx", 0.0)), float(a_.get("dy", 0.0))
if KEY_DIR and os.path.isfile(os.path.join(KEY_DIR, "eye.json")) and os.path.isfile(os.path.join(pdir, "manifest.json")):
    KEY_EYE = json.load(open(os.path.join(KEY_DIR, "eye.json")))
    kb_ = [KEY_EYE["box"][0] + EYE_DX, KEY_EYE["box"][1] + EYE_DY, KEY_EYE["box"][2] + EYE_DX, KEY_EYE["box"][3] + EYE_DY]
    KEY_EYE_BOX = kb_
    nt_ = json.load(open(os.path.join(pdir, "manifest.json"), encoding="utf-8"))["notes"]
    cxL_, cyL_ = nt_["eye_L"]["box"][0] + nt_["eye_L"]["iris_circle_in_box"][0] + EYE_DX, nt_["eye_L"]["box"][1] + nt_["eye_L"]["iris_circle_in_box"][1] + EYE_DY
    cxR_, cyR_ = nt_["eye_R"]["box"][2] - nt_["eye_R"]["iris_circle_in_box"][0] - EYE_DX, nt_["eye_R"]["box"][1] + nt_["eye_R"]["iris_circle_in_box"][1] + EYE_DY
    x0R_, dyR_ = int(round(cxR_ - (kb_[2] - cxL_))), int(round(cyR_ - cyL_))
    KEY_EYE_POS = (x0R_, dyR_)
    # Geser gambar kunci dan sejajarkan ke atas dan ke bawah (3 kali piksel gambar. key_eye_dy di char.json. Tekan + untuk pindah ke bawah). Mata pada lembar yang digambar sedikit berbeda tingginya dengan mata pada gambar referensi.
    # (kurage02: Kelopak mata atas dan bawah berukuran 6 hingga 10 piksel lebih tinggi dari standar). Gunakan fidscale.py untuk mengukur dan menentukan skala yang sama dengan gambar referensi.
    KDY_ = int(round(float(CHAR.get("key_eye_dy", 0))))
    # Kecilkan gambar kunci dan garis di sekeliling tengah pupil (key_eye_scale di char.json. Nomor 1 [horizontal, vertikal]. Jika tidak ditulis, 1 = sama seperti sebelumnya).
    # Ketika mata pada lembar yang digambar digambar lebih besar dari mata pada gambar standar (misalnya 1,15x secara horizontal dan 1,3x secara vertikal). Tentukan dengan mengukur dengan pembesaran mata fidscale.py
    KSC_ = CHAR.get("key_eye_scale", 1.0)
    KSX_, KSY_ = (float(KSC_[0]), float(KSC_[1])) if isinstance(KSC_, list) else (float(KSC_), float(KSC_))
    kw_, kh_ = kb_[2] - kb_[0], kb_[3] - kb_[1]
    kwS_, khS_ = int(round(kw_ * KSX_)), int(round(kh_ * KSY_))
    kxL_ = int(round(cxL_ - (cxL_ - kb_[0]) * KSX_)); kxR_ = int(round(cxR_ - (cxR_ - x0R_) * KSX_))
    kyL_ = int(round(cyL_ - (cyL_ - kb_[1]) * KSY_))
    if auto_on_("closed"):
        # auto_calib's close: Jika sudut dalam bulu mata kunci dengan mata tertutup/menyipit lebih menonjol ke arah sisi hidung dibandingkan dengan mata terbuka, geser ke luar sebanyak itu (dx dari key_eye_adjust).
        # Saat saya memejamkan mata, saat berkedip, atau karena malu, mata saya terlihat saling berdekatan (akuma: jarak antara sudut dalam mata saya lebih sempit 18 hingga 28 piksel). Jika kuncinya ditulis dalam char.json, jangan
        def kxmax_(nm_):
            fp_ = os.path.join(KEY_DIR, "eye_%s.png" % nm_)
            if not os.path.isfile(fp_):
                return None
            a_ = imread_rgba(fp_)[..., 3] > 128
            xs_ = np.where(a_.sum(0) >= 3)[0]
            return int(xs_.max()) if len(xs_) else None
        xo_ = kxmax_("open")
        radj_ = RAW_CHAR.get("key_eye_adjust") or {}
        def x3_(nm_, xk_):
            """シートの列 xk_ を、そのキーを置いたときの 3 倍の絵の x にする（key_eye_adjust の sx・dx も入れる）"""
            ad_ = (CHAR.get("key_eye_adjust") or {}).get(nm_) or {}
            return cxL_ + (kb_[0] + (xk_ + 0.5) * kw_ / float(KEY_EYE["canvas"][0]) - cxL_) * KSX_ * float(ad_.get("sx", 1.0)) + float(ad_.get("dx", 0.0))
        for nm_ in KEY_EYE["keys"]:
            # Jika dx kunci tersebut ditulis dalam char.json, jangan lakukan ini. Untuk kunci yang hanya ditulis sx dan sy (mata tertutup ditutup tangan), tentukan dx pada sudut dalam mata setelah ditutup.
            if nm_ == "open" or "dx" in (radj_.get(nm_) or {}) or xo_ is None:
                continue
            xk_ = kxmax_(nm_)
            if xk_ is None:
                continue
            ov_ = x3_(nm_, xk_) - x3_("open", xo_)
            if ov_ >= 8:
                adj_all_ = CHAR.get("key_eye_adjust") or {}
                adj_all_[nm_] = dict(adj_all_.get(nm_) or {}, dx=-int(round(ov_)))
                CHAR["key_eye_adjust"] = adj_all_
                AUTO_LOG.setdefault("key_eye_adjust", {})[nm_] = {"dx": -int(round(ov_))}
                print("auto_calib: key_eye_adjust.%s.dx = %d（目頭の端が、開いた目より %.0f 画素 鼻の側）" % (nm_, -int(round(ov_)), ov_))
    for nm_ in list(KEY_EYE["keys"]) + ["crease", "under", "corner"]:
        fp_ = os.path.join(KEY_DIR, "eye_%s.png" % nm_)
        if not os.path.isfile(fp_):
            continue
        v_ = imread_rgba(fp_)
        if nm_ == "crease" and CHAR.get("key_eye_crease_tint"):
            # key_eye_crease_tint di char.json: [R, G, B] (jika tidak ditulis jangan = sama seperti sebelumnya). Ubah warna bagian merah pada garis ganda menjadi warna ini (biarkan opacity apa adanya).
            # Digunakan ketika garis ganda pada lembar mata digambar dengan warna merah yang lebih gelap dibandingkan garis pada gambar standar (merah muda terang) (Karakter dalam pengembangan: kurochiwa: lembar 232,48,59, standar 245,171,169.
            # Satu garis merah terlihat jelas di atas mata). Penulisan warna dilakukan dengan mengukur garis ganda pada gambar referensi (01_base_nohair) menggunakan probe.py.
            # Jangan mengubah bagian gelap (coklat tua/hitam) garis di dekat sudut dalam mata: Mulai dari piksel dengan tingkat kemerahan (R - B) lebih besar dari 40, dan ubah ke warna tersebut pada 120 atau lebih besar.
            tc_ = np.array([float(t_) for t_ in CHAR["key_eye_crease_tint"]][::-1], np.float32)      # Gambar dalam urutan BGR
            c_ = v_[..., :3].astype(np.float32)
            wr_ = np.clip((c_[..., 2] - c_[..., 0] - 40.0) / 80.0, 0, 1)[..., None]
            v_ = v_.copy()
            v_[..., :3] = np.clip(c_ * (1 - wr_) + tc_ * wr_, 0, 255).astype(v_.dtype)
            print("key_eye_crease_tint: 二重の線の赤い所（%d 画素）を、RGB %s に" % (int(((wr_[..., 0] > 0.5) & (v_[..., 3] > 127)).sum()), [int(t_) for t_ in CHAR["key_eye_crease_tint"]]))
        kec_ = CHAR.get("key_eye_clean")
        if kec_ and (nm_ in (kec_.get("keys") or []) or any(er_.get("key") == nm_ for er_ in kec_.get("erase") or [])):
            # char.json key_eye_clean (jika tidak ditulis, jangan = sama seperti sebelumnya): Menghapus debu pada gambar kunci mata.
            # kunci: Dalam gambar ini, hapus semua kecuali massa terbesar (pita bulu mata, yang dihubungkan dengan menggembungkan piksel) (pengaburan garis luar wajah di luar sudut mata, dan garis tipis mengambang di bagian bawah)
            # hapus: [{"kunci": nama, "poli": [[x, y], ...] (koordinat gambar di lembar)}]: hapus area (▽ dan duri merah yang tergantung di bawah mata tertutup)
            v0_ = v_.copy(); v_ = v_.copy()
            if nm_ in (kec_.get("keys") or []):
                am_ = (v_[..., 3] > 20).astype(np.uint8)
                g_ = int(kec_.get("grow", 6))
                n2_, lb2_, st2_, _ = cv2.connectedComponentsWithStats(cv2.dilate(am_, ell(2 * g_ + 1)), connectivity=8)
                if n2_ > 2:
                    big2_ = 1 + int(np.argmax(st2_[1:, cv2.CC_STAT_AREA]))
                    v_[..., 3] = np.where(lb2_ == big2_, v_[..., 3], 0)
            for er_ in kec_.get("erase") or []:
                if er_.get("key") == nm_:
                    em_ = np.zeros(v_.shape[:2], np.uint8)
                    cv2.fillPoly(em_, [np.round(np.array(er_["poly"], np.float32)).astype(np.int32)], 255)
                    v_[..., 3] = np.where(em_ > 0, 0, v_[..., 3])
            KEY_CLEAN_CHK_[nm_] = (v0_, v_)
            print("key_eye_clean: %s から %d 画素を消した" % (nm_, int(((v0_[..., 3] > 20) & (v_[..., 3] <= 20)).sum())))
        pm_ = _premult(v_[..., :3].astype(np.float32), v_[..., 3].astype(np.float32) / 255)
        adj_ = key_eye_adj_(nm_)
        if adj_ is None:
            KEY_EYE_IMG[nm_] = {"L": _place(pm_, kwS_, khS_, kxL_, kyL_ + KDY_),
                                "R": _place(pm_[:, ::-1], kwS_, khS_, kxR_, kyL_ + dyR_ + KDY_)}
        else:
            asx_, asy_, adx_, ady_ = adj_
            ksx_, ksy_ = KSX_ * asx_, KSY_ * asy_
            kwA_, khA_ = int(round(kw_ * ksx_)), int(round(kh_ * ksy_))
            kxLA_ = int(round(cxL_ - (cxL_ - kb_[0]) * ksx_ + adx_)); kxRA_ = int(round(cxR_ - (cxR_ - x0R_) * ksx_ - adx_))
            kyLA_ = int(round(cyL_ - (cyL_ - kb_[1]) * ksy_ + ady_))
            KEY_EYE_IMG[nm_] = {"L": _place(pm_, kwA_, khA_, kxLA_, kyLA_ + KDY_),
                                "R": _place(pm_[:, ::-1], kwA_, khA_, kxRA_, kyLA_ + dyR_ + KDY_)}
            print("key_eye_adjust: %s を 横 %.3f・縦 %.3f 倍、dx %+.0f・dy %+.0f" % (nm_, asx_, asy_, adx_, ady_))
    print("key eye: box %s, keys %s, R at x %d dy %+d" % (kb_, " ".join(KEY_EYE["keys"]), x0R_, dyR_))
    if KEY_CLEAN_CHK_ and os.environ.get("EXTRAS_DIR"):
        # Gambar konfirmasi: Sebelum menghapus di sebelah kiri, setelah menghapus di sebelah kanan (latar belakang berwarna hijau)
        rows_ = []
        for nm_, (b0_, b1_) in KEY_CLEAN_CHK_.items():
            def on_k_(vv):
                al_ = vv[..., 3:4].astype(np.float32) / 255
                return vv[..., :3].astype(np.float32) * al_ + np.array([180, 230, 200], np.float32) * (1 - al_)
            r_ = np.clip(np.hstack([on_k_(b0_), np.full((b0_.shape[0], 8, 3), 255.0), on_k_(b1_)]), 0, 255).astype(np.uint8)
            cv2.putText(r_, nm_, (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 220), 2)
            rows_.append(r_)
        os.makedirs(os.path.join(os.environ["EXTRAS_DIR"], "_check"), exist_ok=True)
        cv2.imwrite(os.path.join(os.environ["EXTRAS_DIR"], "_check", "key_eye_clean.png"), np.clip(np.vstack(rows_), 0, 255).astype(np.uint8))
def mouth_no_teeth_(v_):
    """char.json の key_mouth_no_teeth: true（書かなければ、しない = 前と同じ）: 開いた口のキーの絵の、白い歯（と、歯の下の仕切りの線）を、
    口の中の色で塗りつぶす。唇の輪郭線（暗い線）は、そのまま。口の中が、ほとんど歯のキー（i・grin）は、上を口の奥の色、下を舌の色のぼかしにする。
    歯が見えないほうが、かわいい（usagi）。返す: 塗った絵（歯が無ければ、もとの絵そのもの）"""
    cfg_ = CHAR.get("key_mouth_no_teeth")
    cfg_ = cfg_ if isinstance(cfg_, dict) else {}
    b_, g_, r_ = [v_[..., c].astype(np.float32) for c in range(3)]
    a_ = v_[..., 3]
    op_ = (a_ > 128).astype(np.uint8)
    if not op_.any():
        return v_
    lum_ = 0.114 * b_ + 0.587 * g_ + 0.299 * r_
    # Garis tengah bibir: Dalam outline_w piksel dari tepi luar mulut pada area gelap (garis pemisah di bawah gigi ada di bagian dalam, jadi sisi yang akan diisi)
    dist_ = cv2.distanceTransform(op_, cv2.DIST_L2, 5)
    line_ = (lum_ < float(cfg_.get("line_lum", 120))) & (op_ > 0) & (dist_ <= float(cfg_.get("outline_w", 10)))
    interior_ = (cv2.erode(op_, ell(5)) > 0) & ~line_
    mx_, mn_ = np.maximum(np.maximum(b_, g_), r_), np.minimum(np.minimum(b_, g_), r_)
    teeth_ = interior_ & (mn_ > 180) & (mx_ - mn_ < 48)
    # Tumbuh gigi hanya gumpalan besar (saya mendapat bintik hitam di lidah saya saat melakukannya hingga titik kecil cahaya terang di lidah saya)
    nT_, lT_, sT_, _ = cv2.connectedComponentsWithStats(teeth_.astype(np.uint8), connectivity=8)
    if nT_ < 2:
        return v_
    amax_ = sT_[1:, cv2.CC_STAT_AREA].max()
    teeth_ = np.isin(lT_, [k for k in range(1, nT_) if sT_[k, cv2.CC_STAT_AREA] >= 0.12 * amax_])
    if teeth_.sum() < 30:
        return v_
    # Buat gigi menonjol agak ke bawah (isikan garis pemisah di bawah gigi dan olesan di pinggirnya)
    gd_ = int(cfg_.get("grow_down", 12))
    k_ = np.ones((gd_ + 4, 7), np.uint8)                       # gd_ piksel ke bawah, 3 piksel ke atas (cv2.dilate menyebar ke sisi berlawanan dari titik referensi)
    rep_ = fill_holes((cv2.dilate(teeth_.astype(np.uint8), k_, anchor=(3, gd_)) > 0) & interior_) & interior_
    ys_ = np.where(interior_.any(1))[0]
    ytop_, ybot_ = ys_.min(), ys_.max()
    inner_src_ = interior_ & ~rep_ & (np.arange(v_.shape[0])[:, None] < ytop_ + (ybot_ - ytop_) * 0.5) & (lum_ < 200)
    inner_ = np.median(v_[..., :3][inner_src_].astype(np.float32), axis=0) if inner_src_.sum() > 30 else np.array(cfg_.get("inner_rgb", [204, 78, 108])[::-1], np.float32)
    tongue_ = np.array(cfg_.get("tongue_rgb", [250, 155, 175])[::-1], np.float32)
    out_ = v_.copy().astype(np.float32)
    if teeth_.sum() / max(1.0, float(interior_.sum())) > 0.45:
        # Mulut hampir bergigi: Seluruh bagian dalam berubah dari warna bagian belakang mulut di atas hingga warna lidah di bawah 35%.
        fillm_ = interior_ | rep_
        t_ = np.clip((np.arange(v_.shape[0], dtype=np.float32)[:, None] - (ytop_ + 0.55 * (ybot_ - ytop_))) / max(1.0, 0.35 * (ybot_ - ytop_)), 0, 1)
        col_ = inner_[None, None, :] * (1 - t_[..., None]) + tongue_[None, None, :] * t_[..., None]
    else:
        fillm_ = rep_
        # Area tepat di bawah bibir atas sedikit lebih gelap (kedalaman)
        t_ = np.clip((np.arange(v_.shape[0], dtype=np.float32)[:, None] - ytop_) / max(1.0, 0.25 * (ybot_ - ytop_)), 0, 1)
        col_ = inner_[None, None, :] * (0.94 + 0.06 * t_[..., None])
    w_ = cv2.GaussianBlur(fillm_.astype(np.float32), (0, 0), 1.5) * interior_
    out_[..., :3] = out_[..., :3] * (1 - w_[..., None]) + col_ * w_[..., None]
    return np.clip(out_, 0, 255).astype(v_.dtype)


if KEY_DIR and os.path.isfile(os.path.join(KEY_DIR, "mouth.json")):
    KEY_MOUTH = json.load(open(os.path.join(KEY_DIR, "mouth.json")))
    mb2_ = KEY_MOUTH["box"]
    if auto_on_("mouth") and "key_mouth_scale" not in RAW_CHAR and "closed" in KEY_MOUTH["keys"]:
        # auto_calib mulut: Menyesuaikan pembesaran agar sesuai dengan lebar mulut yang tertutup dengan lebar mulut pada gambar referensi (lebar mulut di face/manifest.json, diukur dari gambar tanpa rambut).
        # Gantung di semua kunci mulut (tingginya 1,05 kali. Mulut lembaran yang digambar sering kali digambar 1,2 hingga 1,3 kali lebih besar dari standar. usagi/akuma)
        try:
            mw_ = float(json.load(open(os.path.join(pdir, "manifest.json"), encoding="utf-8"))["notes"]["mouth"]["width"])
        except Exception:
            mw_ = 0.0
        kc_ = KEY_MOUTH["keys"]["closed"]
        kw3_ = (kc_["xb"] - kc_["xa"] + 1) * (mb2_[2] - mb2_[0]) / float(KEY_MOUTH["canvas"][0])
        if mw_ > 0 and kw3_ > 0:
            r_ = mw_ / kw3_
            print("auto_calib: 閉じた口の幅 %.0f、基準画像の口 %.0f（3 倍の絵。%.2f 倍）" % (kw3_, mw_, r_))
            if abs(r_ - 1) > 0.07:
                sc_ = [round(max(0.72, min(1.25, r_)), 2), round(max(0.75, min(1.25, r_ * 1.05)), 2)]
                CHAR["key_mouth_scale"] = {nm_: list(sc_) for nm_ in KEY_MOUTH["keys"]}
                AUTO_LOG["key_mouth_scale"] = sc_
                print("auto_calib: key_mouth_scale = %s（全部の口のキー）" % sc_)
    # key_mouth_scale di char.json: {"key name": faktor skala horizontal atau [lebar, tinggi]} (bila tidak ditulis 1 = sama seperti sebelumnya). Kontraksikan dan perluas gambar kunci dan garis secara horizontal, berpusat pada bagian tengah mulut.
    # Digunakan ketika "mulut tertutup" dari lembar yang digambar digambar lebih lebar dari mulut gambar referensi (tentukan lebarnya dengan membandingkan lebar dengan memperbesar mulut di fidscale.py).
    # Jika angkanya 1, jangan diubah tingginya (jangan gerakkan posisi mulut). Tinggi [Horizontal, Vertikal] dikurangi berdasarkan tinggi bibir atas tuts tersebut (rata-rata U) (posisi bibir atas tidak bergerak).
    # Untuk karakter yang mulutnya terlalu lebar, buatlah lebih kecil). Ukuran mulut yang terbuka juga dapat ditentukan oleh "ukuran mulut vokal" (keyMouthShapes) di layar.
    # key_mouth_adjust di char.json: {"key name": {"dx": piksel, "dy": piksel}} (3x piksel gambar. +dy ke bawah; jika tidak ditulis, 0 = sama seperti sebelumnya). Gambar dan garis kunci,
    # Geser semuanya (setelah key_mouth_scale). Ketika mulut ekspresi digambar di bawah atau di atas mulut tertutup pada lembar yang digambar (senyum kuro: bagian tengah garis berada 13 piksel di bawah).
    # "7 mulut" kalib PY memberikan pedoman untuk deviasi ketinggian mulut sistem tertutup dan dy.
    # key_mouth_alias di char.json: {"key name": "nama kunci gambar yang akan digunakan"} (jika tidak ditulis, kuncinya sendiri = sama seperti sebelumnya). Gunakan gambar dan garis kunci lain untuk gambar dan garis kunci tersebut.
    #(Daripada tertawa・i dengan sudut mulut membulat, gunakan e・kecil dengan sudut mulut membulat. Untuk pembesaran key_mouth_scale, gunakan nama kunci aslinya.)
    def km_src(nm_):
        s_ = (CHAR.get("key_mouth_alias") or {}).get(nm_, nm_)
        return s_ if s_ in KEY_MOUTH["keys"] else nm_

    def key_mouth_box(nm_):
        """そのキーの絵を置く (左, 上, 幅, 高さ)（3 倍の絵）"""
        sc_ = (CHAR.get("key_mouth_scale") or {}).get(nm_, 1.0)
        sx_, sy_ = (float(sc_[0]), float(sc_[1])) if isinstance(sc_, (list, tuple)) else (float(sc_), 1.0)
        bw_, bh_ = mb2_[2] - mb2_[0], mb2_[3] - mb2_[1]
        k_ = KEY_MOUTH["keys"][km_src(nm_)]
        x0_, nw_, y0_, nh_ = mb2_[0], bw_, mb2_[1], bh_
        if sx_ != 1.0:
            cx_ = mb2_[0] + (k_["xa"] + k_["xb"] + 1) / 2.0 * bw_ / float(KEY_MOUTH["canvas"][0])
            nw_ = int(round(bw_ * sx_)); x0_ = int(round(cx_ - (cx_ - mb2_[0]) * sx_))
        if sy_ != 1.0:
            uy_ = mb2_[1] + float(np.nanmean(np.array(k_["U"], np.float32))) * bh_ / float(KEY_MOUTH["canvas"][1])
            nh_ = int(round(bh_ * sy_)); y0_ = int(round(uy_ - (uy_ - mb2_[1]) * sy_))
        ad_ = (CHAR.get("key_mouth_adjust") or {}).get(nm_) or {}
        if ad_:
            x0_ += int(round(float(ad_.get("dx", 0)))); y0_ += int(round(float(ad_.get("dy", 0))))
        msh_ = CHAR.get("mouth_shift")
        if msh_:
            x0_ += int(round(float(msh_[0]))); y0_ += int(round(float(msh_[1])))
        return x0_, y0_, nw_, nh_
    KM_CHK_ = {}
    for nm_ in KEY_MOUTH["keys"]:
        v_ = imread_rgba(os.path.join(KEY_DIR, "mouth_%s.png" % km_src(nm_)))
        v0_ = v_
        if CHAR.get("key_mouth_no_teeth") and KEY_MOUTH["keys"][km_src(nm_)].get("open"):
            v_ = mouth_no_teeth_(v_)
        kl_ = CHAR.get("key_mouth_lighten")
        if kl_ and KEY_MOUTH["keys"][km_src(nm_)].get("open"):
            # key_mouth_lighten: {"lift": 0.45, "target": [R, G, B]} di char.json (jika tidak menulis, jangan = sama seperti sebelumnya). Hanya warna kemerahan hingga merah jambu di dalam mulut terbuka,
            # Pindahkan warna target dengan cara mengangkat dan membuatnya lebih tipis (dengan R lebih besar dari 145 dan R − B lebih besar dari 22. Biarkan garis ungu pada bibir apa adanya)
            f_ = v_[..., :3].astype(np.float32)
            w_ = (np.clip((f_[..., 2] - 145.0) / 35.0, 0, 1) * np.clip((f_[..., 2] - f_[..., 0] - 22.0) / 25.0, 0, 1) * float(kl_.get("lift", 0.45)))[..., None]
            tg_ = np.array(kl_.get("target", [255, 224, 232])[::-1], np.float32)[None, None, :]
            v_ = v_.copy(); v_[..., :3] = np.clip(f_ * (1 - w_) + tg_ * w_, 0, 255).astype(v_.dtype)
        if v_ is not v0_:
            KM_CHK_[nm_ if km_src(nm_) == nm_ else "%s (%s)" % (nm_, km_src(nm_))] = (imread_rgba(os.path.join(KEY_DIR, "mouth_%s.png" % nm_)), v_)
        pm_ = _premult(v_[..., :3].astype(np.float32), v_[..., 3].astype(np.float32) / 255)
        kx0_, ky0_, kbw_, kbh_ = key_mouth_box(nm_)
        KEY_MOUTH_IMG[nm_] = _place(pm_, kbw_, kbh_, kx0_, ky0_)
    if KM_CHK_ and os.environ.get("EXTRAS_DIR"):
        # Gambar konfirmasi: Kiri sebelum gigi dicabut, kanan setelahnya (latar belakang berwarna hijau. Hanya di sekitar mulut)
        rows_ = []
        for nm_, (b0_, b1_) in KM_CHK_.items():
            ys_, xs_ = np.where(b0_[..., 3] > 20)
            y0c_, y1c_, x0c_, x1c_ = max(0, ys_.min() - 12), ys_.max() + 13, max(0, xs_.min() - 12), xs_.max() + 13

            def on_m_(vv):
                c_ = vv[y0c_:y1c_, x0c_:x1c_]; al_ = c_[..., 3:4].astype(np.float32) / 255
                return c_[..., :3].astype(np.float32) * al_ + np.array([200, 230, 200], np.float32) * (1 - al_)
            r_ = np.clip(np.hstack([on_m_(b0_), np.full((y1c_ - y0c_, 8, 3), 255.0), on_m_(b1_)]), 0, 255).astype(np.uint8)
            r_ = cv2.copyMakeBorder(r_, 30, 4, 0, 900 - r_.shape[1] if r_.shape[1] < 900 else 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))
            cv2.putText(r_, nm_, (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 220), 2)
            rows_.append(r_)
        wmax_ = max(r_.shape[1] for r_ in rows_)
        rows_ = [cv2.copyMakeBorder(r_, 0, 0, 0, wmax_ - r_.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255)) for r_ in rows_]
        os.makedirs(os.path.join(os.environ["EXTRAS_DIR"], "_check"), exist_ok=True)
        cv2.imwrite(os.path.join(os.environ["EXTRAS_DIR"], "_check", "key_mouth_cute.png"), np.vstack(rows_))
    print("key mouth: box %s, keys %s" % (mb2_, " ".join(KEY_MOUTH["keys"])))
