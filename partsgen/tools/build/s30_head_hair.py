# -*- coding: utf-8 -*-
# tahap build2.py : Penggantian kepala, alis, telinga, poni, rambut samping, rambut belakang, mulut dan lidah
# build2.py dijalankan secara berurutan di lokasi bernama sama (global) dengan tahapan lainnya (tidak berjalan secara independen di sini).
# Awalnya baris 556 hingga 821 dari build2.py (dipisahkan pada tahap 1 dari refactoring Tanpa Batas tanpa mengubah gaya penulisan)

# ---------- Ganti kepala, alis, dan telinga dengan "gambar besar dan rapi" (HEAD, BROW, EAR). Idenya sama seperti mata, potongan hanya digunakan untuk menentukan lokasi dan ukuran.
if os.environ.get("HEAD"):
    # Gambar besar yang hanya berupa kepala (tanpa telinga, mata, alis, hidung, mulut, atau leher) dengan garis luar yang bersambung.
    # Kepala yang terpotong memiliki garis rusak di mana telinga terpotong, dan serpihan serta noda tetap ada.
    # Letakkan tepat pada “tepi kiri dan kanan, atas, dan dagu” kepala yang dipotong (pembesaran terpisah untuk arah vertikal dan horizontal, agar tidak mengubah posisi bagian wajah)
    v_ = imread_rgba(os.environ["HEAD"])
    if v_ is None or v_.ndim != 3 or v_.shape[2] != 4:
        raise SystemExit("頭の絵が読めないか、透過ではありません: " + os.environ["HEAD"])
    hm_ = largest(v_[..., 3] > 127)
    bx0, bx1, by0, by1 = _bbox(hm_)
    v_ = (v_.astype(np.float32) * hm_[..., None])[by0:by1, bx0:bx1]
    ox0, ox1, oy0, oy1 = _bbox(L["10_head"][1] > 0.5)
    # head_fit_pad di char.json: [kiri, atas, kanan, bawah] (3x piksel gambar; jika tidak 0 = sama seperti sebelumnya). Perluas area kepala yang dipotong sebanyak ini, lalu satukan kepala yang ditarik.
    # Pada pola di mana garis dagu digambar dengan warna hitam pekat dan disambungkan dengan bayangan leher, kepala yang dipotong berakhir di dalam garis rahang (di tepi kulit). Kepala yang digambar harus digambar di luar garis.
    # Karena pas di sana, dagu menjadi lebih pendek sesuai ketebalan garisnya (chiwa: 16 piksel. Panjang dari mulut hingga ujung dagu 10% lebih pendek). Bandingkan dan tentukan tinggi garis dagu dengan memperbesar wajah menggunakan fidscale.py
    hp_ = [int(round(float(t_))) for t_ in (CHAR.get("head_fit_pad") or [0, 0, 0, 0])]
    ox0, oy0, ox1, oy1 = ox0 - hp_[0], oy0 - hp_[1], ox1 + hp_[2], oy1 + hp_[3]
    or_, oa2 = L["10_head"]
    nr_, na_ = _place(_premult(v_[..., :3], v_[..., 3] / 255), int(ox1 - ox0), int(oy1 - oy0), int(ox0), int(oy0))
    if CHAR.get("head_fit_jaw"):
        # head_fit_jaw dari char.json: Sejajarkan posisi kiri dan kanan kepala yang ditarik ke ``tengah kiri dan kanan di sekitar dagu'' kepala yang dipotong (jika tidak ditentukan, paskan ke tepi kiri dan kanan = sama seperti sebelumnya).
        # Saat menggunting kepala, bagian yang dipotong telinga (tinggi pelipis) belum tentu lebar sisi kiri dan kanannya sama. Jika hanya satu sisi yang keluar, maka bagian tengah ujung kiri dan kanan akan keluar
        # Letaknya di tengah wajah, dan gambar kepala (simetris) ditempatkan di samping sehubungan dengan mata, hidung, dan mulut (chiwa: 14 piksel. Saat diputar ke samping, jarak antara mata di belakang dan garis tepi berbeda 21 piksel di sisi kiri dan kanan).
        # Daerah sekitar dagu (70-93% tinggi kepala) tidak terkena pemotongan telinga.
        def jaw_cx_(a_):
            ysj_ = np.where((a_ > 0.5).any(1))[0]
            tj_, bj_ = int(ysj_.min()), int(ysj_.max())
            rows_ = [np.where(a_[y_] > 0.5)[0] for y_ in range(int(tj_ + 0.70 * (bj_ - tj_)), int(tj_ + 0.93 * (bj_ - tj_)), 10)]
            return float(np.median([(r_.min() + r_.max()) / 2.0 for r_ in rows_ if len(r_)]))
        dxh_ = int(round(jaw_cx_(oa2) - jaw_cx_(na_)))
        if dxh_:
            nr_, na_ = _place(_premult(v_[..., :3], v_[..., 3] / 255), int(ox1 - ox0), int(oy1 - oy0), int(ox0) + dxh_, int(oy0))
        print("head_fit_jaw: 頭を横へ %+d 画素（あごのまん中に合わせた）" % dxh_)
    # Warna kulit yang lembut (kemerahan pada pipi, rona dari dahi hingga dagu) dikembalikan ke lukisan aslinya. Kepala yang saya gambar memiliki semburat kemerahan yang lebih terang dan muncul dalam posisi yang sedikit berbeda.
    # Hanya perbedaan kabur besar yang dipindahkan, sehingga bekas halus yang tertinggal pada potongan kepala tidak dipindahkan.
    both_ = (oa2 > 0.9) & (na_ > 0.9)
    if CHAR.get("head_tone_gain"):
        # head_tone_gain di char.json: Cocokkan warna kulit kepala yang digambar dengan warna kulit (nilai median) kepala yang dipotong, dengan satu faktor penskalaan untuk setiap warna (jika tidak ditulis, jangan = sama seperti sebelumnya).
        # head_tone: Gunakan ini ketika kulit kepala yang digambar sedikit merah muda atau kekuningan secara keseluruhan untuk karakter yang warnanya disetel ke 0 (tidak memindahkan nada warna dari satu tempat ke tempat lain. Lukisan sel).
        # Karena pembesaran, garis hitam tetap hitam. Perbedaan antar lokasi tidak berpindah, jadi tanda yang tertinggal pada potongan kepala juga tidak berpindah.
        sk_ = both_ & (or_.min(-1) > 150) & (nr_.min(-1) > 150)
        if int(sk_.sum()) > 1000:
            gn_ = np.median(or_[sk_], 0) / np.maximum(np.median(nr_[sk_], 0), 1.0)
            nr_ = np.clip(nr_ * gn_, 0, 255)
            print("head_tone_gain (BGR) %.3f %.3f %.3f" % tuple(float(t_) for t_ in gn_))
    sg_ = 0.018 * (oy1 - oy0)
    wb_ = cv2.GaussianBlur(both_.astype(np.float32), (0, 0), sg_)
    dl_ = cv2.GaussianBlur((or_ - nr_) * both_[..., None], (0, 0), sg_) / np.maximum(wb_[..., None], 1e-3)
    L["10_head"] = (np.clip(nr_ + dl_ * CHAR.get("head_tone", 1.0), 0, 255), na_)
    print("head scale %.3f %.3f" % ((ox1 - ox0) / float(v_.shape[1]), (oy1 - oy0) / float(v_.shape[0])))
# eye_marks di char.json: {"boxes": [[x0, y0, x1, y1], …]} (3x piksel gambar; jika tidak ditulis jangan = sama seperti sebelumnya).
# Pisahkan tanda tepat di bawah mata (garis diagonal, titik, dan tahi lalat di pipi) yang digambar pada gambar kepala ke dalam lapisan terpisah yang disebut "tanda di bawah mata" dan minta mesin memindahkannya bersama dengan mata (eyeAttach di model.json).
# Gambar di kepala (kulit) bergerak mengikuti garis luarnya. Mata bergerak secara independen dari kulit di dalam wajah (geser ke bawah saat melihat ke bawah, dan ke atas saat melihat ke atas). Jika Anda meninggalkan bekas di kulit,
# Saat Anda melihat ke bawah, matanya muncul dan menyembunyikan tandanya; ketika kamu melihat ke atas, tandanya tertinggal di sisi mulut (chiwa: tiga garis diagonal merah di bawah mata).
# Cantumkan hanya kulit dan tanda di area tersebut (jangan sertakan bulu mata, garis kontur, atau hidung). Tanda diekstraksi berdasarkan perbedaan warna dari warna kulit pada rentang tersebut (kulit diisi dengan menghapus tanda),
# Tepian yang tembus cahaya juga dihilangkan dengan mengurangi warna kulit (menyatu dengan warna kulit area pergerakannya. Tidak membawa warna kulit area asli di sekitar tanda).
EYE_MARKS = None
EM_ = CHAR.get("eye_marks") or {}
if EM_.get("boxes"):
    hr_, ha_ = L["10_head"]
    hr_ = hr_.copy()
    mk_r_, mk_a_ = np.zeros_like(hr_), np.zeros((Hh, Ww), np.float32)
    thr_, mg_ = float(EM_.get("thr", 14)), 16
    # "shift": [[dx, dy], …] (per rentang. 3 kali piksel gambar. Jika tidak menulis, jangan menggeser = sama seperti sebelumnya): Pindahkan tanda yang dibagi sebanyak ini.
    # Saat tanda kepala (36) digambar sedikit bergeser dari posisi gambar referensi (Karakter sedang dikembangkan kurochiwa: pipi tepat di bawah mata lebih tinggi 15 piksel dan tumpang tindih dengan kelopak mata bawah).
    # Ukur pusat gravitasi tanda menggunakan gambar referensi (01_base_nohair) dan lapisan kepala model, dan tuliskan perbedaannya. Mengubur jejak adalah tempat aslinya
    sh_all_ = EM_.get("shift") or []
    for bi_, bx_ in enumerate(EM_["boxes"]):
        x0_, y0_, x1_, y1_ = [int(round(float(t_))) for t_ in bx_]
        X0_, Y0_, X1_, Y1_ = max(x0_ - mg_, 0), max(y0_ - mg_, 0), min(x1_ + mg_, Ww), min(y1_ + mg_, Hh)      # Kulit disekitarnya digunakan untuk isian
        reg_, ra_ = hr_[Y0_:Y1_, X0_:X1_].copy(), ha_[Y0_:Y1_, X0_:X1_]
        inb_ = np.zeros(reg_.shape[:2], bool)
        inb_[y0_ - Y0_:y1_ - Y0_, x0_ - X0_:x1_ - X0_] = True
        ok_ = inb_ & (ra_ > 0.9)
        if int(ok_.sum()) < 50:
            print("eye_marks: 範囲 %s は、頭の絵の外です（とばします）" % bx_)
            continue
        skin0_ = np.median(reg_[ok_], 0)                                        # Sebagian besar jangkauannya adalah kulit
        m0_ = ok_ & (np.abs(reg_ - skin0_).max(-1) > thr_)
        if not m0_.any():
            print("eye_marks: 範囲 %s に、印が見つかりません（肌との色の差が %g より大きい画素が無い）" % (bx_, thr_))
            continue
        edge_ = m0_ & ~cv2.erode(inb_.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        if edge_.any():
            print("注意: eye_marks の範囲 %s のふちに、肌と違う色がかかっています（%d 画素）。印が切れているか、まつげ・輪郭線が入っています。範囲を直してください" % (bx_, int(edge_.sum())))
        mm_ = cv2.dilate(m0_.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))).astype(bool) & (ra_ > 0.5)
        fill_ = cv2.inpaint(np.clip(reg_, 0, 255).astype(np.uint8), mm_.astype(np.uint8), 7, cv2.INPAINT_TELEA).astype(np.float32)
        d_ = reg_ - fill_
        dn_ = np.sqrt((d_ ** 2).sum(-1))
        core_ = m0_ & (dn_ >= 0.6 * float(dn_[m0_].max()))
        lc_ = np.median(reg_[core_], 0)                                         # Warna inti segel
        v_ = lc_[None, None, :] - fill_
        al_ = np.clip((d_ * v_).sum(-1) / np.maximum((v_ ** 2).sum(-1), 1.0), 0, 1) * mm_
        col_ = np.where((al_ > 0.2)[..., None], np.clip(fill_ + d_ / np.maximum(al_, 0.2)[..., None], 0, 255), lc_[None, None, :])
        err_ = float(np.abs(al_[..., None] * col_ + (1 - al_[..., None]) * fill_ - reg_)[mm_].max())
        n_ = cv2.connectedComponents((al_ > 0.5).astype(np.uint8))[0] - 1
        hr_[Y0_:Y1_, X0_:X1_] = np.where(mm_[..., None], fill_, reg_)
        sh_ = sh_all_[bi_] if bi_ < len(sh_all_) and sh_all_[bi_] else None
        dxs_, dys_ = (int(round(float(sh_[0]))), int(round(float(sh_[1])))) if sh_ else (0, 0)
        if dxs_ or dys_:
            # Offset: Gunting area tujuan di luar gambar.
            tx0_, ty0_ = X0_ + dxs_, Y0_ + dys_
            cx0_, cy0_ = max(tx0_, 0), max(ty0_, 0)
            cx1_, cy1_ = min(tx0_ + (X1_ - X0_), Ww), min(ty0_ + (Y1_ - Y0_), Hh)
            sx0_, sy0_ = cx0_ - tx0_, cy0_ - ty0_
            sub_m_ = mm_[sy0_:sy0_ + cy1_ - cy0_, sx0_:sx0_ + cx1_ - cx0_]
            mk_r_[cy0_:cy1_, cx0_:cx1_] = np.where(sub_m_[..., None], col_[sy0_:sy0_ + cy1_ - cy0_, sx0_:sx0_ + cx1_ - cx0_], mk_r_[cy0_:cy1_, cx0_:cx1_])
            mk_a_[cy0_:cy1_, cx0_:cx1_] = np.maximum(mk_a_[cy0_:cy1_, cx0_:cx1_], (al_ * ra_)[sy0_:sy0_ + cy1_ - cy0_, sx0_:sx0_ + cx1_ - cx0_])
            print("eye_marks: 範囲 %s の印を、%+d,%+d ずらして置きました" % (bx_, dxs_, dys_))
        else:
            mk_r_[Y0_:Y1_, X0_:X1_] = np.where(mm_[..., None], col_, mk_r_[Y0_:Y1_, X0_:X1_])
            mk_a_[Y0_:Y1_, X0_:X1_] = np.maximum(mk_a_[Y0_:Y1_, X0_:X1_], al_ * ra_)
        print("eye_marks: 範囲 %s から、印 %d 個（%d 画素。芯の色 BGR %d,%d,%d）を分けました。重ね直した絵と、もとの頭の差は、最大 %.1f"
              % (bx_, n_, int((al_ > 0.5).sum()), lc_[0], lc_[1], lc_[2], err_))
    if mk_a_.max() > 0.5:
        L["10_head"] = (hr_, ha_)
        EYE_MARKS = (mk_r_, mk_a_)
if os.environ.get("BROW"):
    v_ = imread_rgba(os.environ["BROW"])
    if v_ is None or v_.ndim != 3 or v_.shape[2] != 4:
        raise SystemExit("眉の絵が読めないか、透過ではありません: " + os.environ["BROW"])
    bx0, bx1, by0, by1 = _bbox(v_[..., 3] > 127)
    v_ = v_[by0:by1, bx0:bx1].astype(np.float32)
    pmb = _premult(v_[..., :3], v_[..., 3] / 255)
    # Alis yang dipotong memiliki bagian tengah semi-transparan, dengan potongan-potongan tersebar di sekitar tepinya. Setelah menyambung bagian yang tipis, gunakan bagian yang paling tebal.
    def _brow_box(a_):
        m_ = cv2.morphologyEx((a_ > 0.2).astype(np.uint8), cv2.MORPH_CLOSE, ell(15))
        return _bbox(largest(cv2.morphologyEx(m_, cv2.MORPH_OPEN, ell(5))))
    bb_ = {s_: _brow_box(L["13_brow_" + s_][1]) for s_ in "LR"}
    sc_ = float(np.mean([bb_[s_][1] - bb_[s_][0] for s_ in "LR"])) * CHAR.get("brow_scale", 1.0) / float(v_.shape[1])
    nw_, nh_ = int(round(v_.shape[1] * sc_)), int(round(v_.shape[0] * sc_))
    bsh_ = CHAR.get("brow_shift")
    bdx_, bdy_ = (float(bsh_[0]), float(bsh_[1])) if bsh_ else (0.0, 0.0)
    for s_ in "LR":
        tx0, tx1, ty0, ty1 = bb_[s_]
        sdx_ = bdx_ if s_ == "L" else -bdx_
        L["13_brow_" + s_] = _place(pmb[:, ::-1] if s_ == "R" else pmb, nw_, nh_,
                                    int(round((tx0 + tx1) / 2.0 - nw_ / 2.0 + sdx_)), int(round((ty0 + ty1) / 2.0 - nh_ / 2.0 + bdy_)))
    print("brow scale %.3f size %dx%d" % (sc_, nw_, nh_))
elif CHAR.get("brow_shift"):
    bdx_, bdy_ = float(CHAR["brow_shift"][0]), float(CHAR["brow_shift"][1])
    for s_ in "LR":
        sdx_ = bdx_ if s_ == "L" else -bdx_
        Mt_ = np.float32([[1, 0, sdx_], [0, 1, bdy_]])
        br_, ba_ = L["13_brow_" + s_]
        L["13_brow_" + s_] = (cv2.warpAffine(br_, Mt_, (Ww, Hh)), cv2.warpAffine(ba_, Mt_, (Ww, Hh)))
if CHAR.get("mouth_shift"):
    mdx_, mdy_ = float(CHAR["mouth_shift"][0]), float(CHAR["mouth_shift"][1])
    Mt_ = np.float32([[1, 0, mdx_], [0, 1, mdy_]])
    for mn_ in ("14_mouth_line", "17_lip"):
        if mn_ in L:
            mr_, ma_ = L[mn_]
            L[mn_] = (cv2.warpAffine(mr_, Mt_, (Ww, Hh)), cv2.warpAffine(ma_, Mt_, (Ww, Hh)))
if os.environ.get("EAR"):
    # Ini adalah gambar di mana satu telinga (telinga di sisi kiri layar) digambar besar ke sisi tempat alasnya tersembunyi di belakang kepala. Tempatkan sehingga sejajar dengan "tepi luar, tepi atas, dan tepi bawah" telinga yang dipotong.
    # Gunakan telinga di sisi kanan layar dengan memutarnya ke kiri dan ke kanan. Ukuran kiri dan kanan sama (tinggi rata-rata)
    v_ = imread_rgba(os.environ["EAR"])
    if v_ is None or v_.ndim != 3 or v_.shape[2] != 4:
        raise SystemExit("耳の絵が読めないか、透過ではありません: " + os.environ["EAR"])
    bx0, bx1, by0, by1 = _bbox(v_[..., 3] > 127)
    v_ = v_[by0:by1, bx0:bx1].astype(np.float32)
    pme = _premult(v_[..., :3], v_[..., 3] / 255)
    hx0, hx1, _, _ = _bbox(L["10_head"][1] > 0.5)
    hcx = (hx0 + hx1) // 2
    oa_ = L["11_ears"][1] > 0.5
    eb_ = [_bbox(oa_ & ((xx < hcx) if i_ == 0 else (xx >= hcx))) for i_ in (0, 1)]
    sc_ = float(np.mean([b_[3] - b_[2] for b_ in eb_])) * CHAR.get("ear_scale", 1.0) / float(v_.shape[0])
    nw_, nh_ = int(round(v_.shape[1] * sc_)), int(round(v_.shape[0] * sc_))
    er_, ea_ = np.zeros((Hh, Ww, 3), np.float32), np.zeros((Hh, Ww), np.float32)
    for i_, (ox0, ox1, oy0, oy1) in enumerate(eb_):
        r_, a_ = _place(pme if i_ == 0 else pme[:, ::-1], nw_, nh_, int(ox0) if i_ == 0 else int(ox1 - nw_), int(round((oy0 + oy1) / 2.0 - nh_ / 2.0)))
        take = a_ > ea_
        er_[take] = r_[take]
        ea_ = np.maximum(ea_, a_)
    L["11_ears"] = (er_, ea_)
    print("ear scale %.3f size %dx%d" % (sc_, nw_, nh_))
else:
    # ---------- Menambah warna pada sisi telinga yang tersembunyi di belakang kepala agar menjadi warna kulit yang halus
    er, ea = L["11_ears"]
    He, Se, Ve = hsv_of(np.clip(er, 0, 255).astype(np.uint8))
    ed_ = CHAR.get('ear_dark', [0.4, 0.45])           # [Batas atas kecerahan, batas atas saturasi]
    darkbit = cv2.dilate(((Ve < ed_[0]) & (Se < ed_[1]) & (ea > 0.2)).astype(np.uint8), ell(7)) > 0   # Potongan bulu mata menempel di telinga
    # Tanpa menghapus pecahannya, isi dengan warna telinga di sekitarnya (biarkan bentuknya). Buang hanya bagian yang jauh dari bagian utama telinga.
    er = extend_fill(er, (ea > 0.5) & ~darkbit, darkbit & (ea > 0.2))
    body_ = cv2.morphologyEx(((ea > 0.5) & ~darkbit).astype(np.uint8), cv2.MORPH_OPEN, ell(15))
    ea = ea * (cv2.dilate(body_, ell(21)) > 0)
    # Warnai bagian samping yang akan tersembunyi di belakang kepala dengan warna kulit telinga yang terang, lalu pudarkan ke dalam (agar tidak terlihat seperti papan berwarna gelap).
    hidm = (L["10_head"][1] > 0.9) & (ea > 0.02)
    vis_ = (ea > 0.5) & ~hidm
    He, Se, Ve = hsv_of(np.clip(er, 0, 255).astype(np.uint8))
    skinc = np.median(er[vis_ & (Ve > 0.9)], axis=0) if (vis_ & (Ve > 0.9)).any() else np.array([225, 215, 250], np.float32)
    dv = cv2.distanceTransform((~vis_).astype(np.uint8), cv2.DIST_L2, 5)
    fade = np.clip(1 - dv / 28.0, 0, 1)
    er2 = er.copy()
    er2[hidm] = skinc
    L["11_ears"] = (er2, np.where(hidm, ea * fade, ea))

# ---------- Poni dan rambut samping: Perbedaan antara "03 (tanpa rambut + rambut depan)" dan tanpa rambut
A, aA = load(f03)
A8 = np.clip(A, 0, 255).astype(np.uint8)
diff = np.abs(A - Nrgb).max(-1)
Hc, Sc, Vc = hsv_of(A8)
hm = (aA > 0.5) & ((aN < 0.5) | (diff > 22))
hm = cv2.morphologyEx(hm.astype(np.uint8), cv2.MORPH_OPEN, ell(3)) > 0
thick = cv2.morphologyEx(hm.astype(np.uint8), cv2.MORPH_OPEN, ell(11))
near_thick = cv2.dilate(thick, ell(25)) > 0
# Warna rambut = merah muda cerah. Garis rambut = berwarna ungu kemerahan tua, letaknya tepat di sebelah warna rambut.
# (Warna merah muda pucat pada telinga dan kulit, hitam pada bulu mata dan pakaian, serta perbedaan penggambaran ulang garis luar tidak termasuk pada rambut)
pinkish = (Hc > 290) & (Hc < 355) & (Sc > 0.38) & (Vc > 0.3)
fillpx = cv2.morphologyEx((hm & pinkish).astype(np.uint8), cv2.MORPH_OPEN, ell(5))
near_fill = cv2.dilate(fillpx, ell(13)) > 0
hairline = (Vc < 0.6) & (Sc > 0.3) & (Hc > 295) & (Hc < 358) & near_fill
hm &= pinkish | hairline | (aN < 0.5)
eyes = (L["20_eye_white_L"][1] > 0.3) | (L["20_eye_white_R"][1] > 0.3)
hm &= ~(cv2.dilate(eyes.astype(np.uint8), ell(5)) > 0)
# Di atas telinga, buat hanya rambut berwarna merah muda tua dan garis tepat di sebelahnya (jangan mengambil bayangan telinga atau garis luar telinga)
earm = cv2.dilate((L["11_ears"][1] > 0.3).astype(np.uint8), ell(9)) > 0
strong = cv2.morphologyEx((pinkish & (Sc > 0.5)).astype(np.uint8), cv2.MORPH_OPEN, ell(7))
hm &= ~earm | (strong > 0) | (hairline & (cv2.dilate(strong, ell(9)) > 0))
hm = cv2.morphologyEx(hm.astype(np.uint8), cv2.MORPH_OPEN, ell(3)) > 0
holes = fill_holes(hm) & ~hm & (aA > 0.5)
n, lab, st, _ = cv2.connectedComponentsWithStats(holes.astype(np.uint8))
hm |= np.isin(lab, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] < 90000])
# Rambut hanya pada bagian yang terhubung dengan gumpalan terbesar (rambut di kepala). Hapus kelebihan warna merah muda dari pakaian
hm = largest(cv2.morphologyEx(hm.astype(np.uint8), cv2.MORPH_CLOSE, ell(9))) & hm
# Hapus kumis tipis yang terlalu banyak diambil (sisakan hanya area dengan ketebalan 5px atau lebih dan sekitarnya)
hm &= cv2.dilate(cv2.morphologyEx(hm.astype(np.uint8), cv2.MORPH_OPEN, ell(5)), ell(11)) > 0
front_a = soft(hm, 0.9) * aA
front_a[cv2.erode(hm.astype(np.uint8), ell(3)) > 0] = aA[cv2.erode(hm.astype(np.uint8), ell(3)) > 0]
L["front"] = (A, front_a)
# Jika Anda memiliki "gambar dengan hanya poni yang digambar secara transparan", gunakan gambar tersebut alih-alih gambar yang diambil dari perbedaannya (tepinya indah)
if os.environ.get("FRONT_ONLY"):
    F_, aF_ = load(os.environ["FRONT_ONLY"])
    aF_[aF_ < 0.03] = 0
    L["front"] = (F_, aF_)
# Tempatkan rambut samping yang jatuh di bahu Anda (di bawah dagu) dalam lapisan terpisah dan biarkan lebih berayun daripada poni Anda.
ys = np.where((L["10_head"][1] > 0.5).any(1))[0]
head_top, chin = int(ys.min()), int(ys.max())
cut = chin - int(0.10 * (chin - head_top))
wgt = np.clip((yy - cut) / 40.0, 0, 1).astype(np.float32)

# ---------- Rambut belakang/kuncir kembar: Gunakan gambar yang dihasilkan apa adanya
B4, a4 = load(f04)
a4[a4 < 0.03] = 0
L["back"] = (B4, a4)
T5, a5 = load(f05) if f05 != 'none' else (np.zeros((Hh, Ww, 3), np.float32), np.zeros((Hh, Ww), np.float32))
a5[a5 < 0.03] = 0
cxm = float(np.median([(np.where(r > 0.5)[0].min() + np.where(r > 0.5)[0].max()) / 2
                       for r in L["10_head"][1][head_top + 50:chin - 50:20]]))
L["tail_R"] = (T5, a5 * (xx < cxm))        # R = kiri layar (kanan dilihat dari karakter)
L["tail_L"] = (T5, a5 * (xx >= cxm))

# ---------- Mulut dan lidah: Dari "06 (Gambar dengan mulut terbuka)"
if f06 == 'none':          # Tidak ada gambar mulut terbuka (mulut digambar dengan vektor). Tempatkan lapisan kosong karena mesin mencari berdasarkan nama
    L['mouth_in'] = L['tongue'] = (np.zeros((Hh, Ww, 3), np.float32), np.zeros((Hh, Ww), np.float32))
    mo = tongue = np.zeros((Hh, Ww), bool); dy = 0
else:
    M, aM = load(f06)
    ml = L["14_mouth_line"][1]
    mys, mxs = np.where(ml > 0.5)
    mcx, mcy, mw = (mxs.min() + mxs.max()) / 2, float(np.median(mys)), mxs.max() - mxs.min()
    bx0, bx1 = int(mcx - mw * 1.1), int(mcx + mw * 1.1)
    by0, by1 = int(mcy - mw * 0.75), int(mcy + mw * 1.25)
    box = np.zeros((Hh, Ww), bool)
    box[by0:by1, bx0:bx1] = True
    M8 = np.clip(M, 0, 255).astype(np.uint8)
    Hm_, Sm_, Vm_ = hsv_of(M8)
    dm = np.abs(M - Nrgb).max(-1)
    mo = box & (dm > 30) & ~skinlike_mask(M)
    mo = fill_holes(largest(cv2.morphologyEx(mo.astype(np.uint8), cv2.MORPH_CLOSE, ell(15))))
    mo = cv2.morphologyEx(mo.astype(np.uint8), cv2.MORPH_OPEN, ell(7)) > 0
    tongue = mo & (Vm_ > 0.72) & (Sm_ > 0.22) & (Sm_ < 0.75) & (yy > np.where(mo.any(1))[0].mean())
    tongue = fill_holes(largest(cv2.morphologyEx(tongue.astype(np.uint8), cv2.MORPH_OPEN, ell(9))))
    tg = cv2.dilate(tongue.astype(np.uint8), ell(9))
    inner8 = cv2.inpaint(M8, (tg & mo).astype(np.uint8) * 255, 7, cv2.INPAINT_TELEA)
    top_mo = int(np.where(mo.any(1))[0].min())
    dy = int(mcy - 14 - top_mo)                      # Dekatkan bagian atas mulut Anda yang terbuka tepat di atas garis mulut Anda yang tertutup.
    Ms = np.float32([[1, 0, 0], [0, 1, dy]])
    def shift(img):
        return cv2.warpAffine(img, Ms, (Ww, Hh))
    L["mouth_in"] = (shift(inner8.astype(np.float32)), shift(soft(mo, 1.0)))
    L["tongue"] = (shift(M), shift(soft(tongue, 1.0)))
