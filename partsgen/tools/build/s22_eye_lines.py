# -*- coding: utf-8 -*-
# tahap build2.py: Hapus piksel yang ditimpa dengan warna kulit dari lapisan garis mata
# build2.py dijalankan secara berurutan di lokasi bernama sama (global) dengan tahapan lainnya (tidak berjalan secara independen di sini).
# Awalnya baris 480-555 dari build2.py (dipisahkan tanpa mengubah gaya penulisan selama tahap 1 dari pemfaktoran ulang Tanpa Batas)

# ---------- Hapus piksel yang "baru saja ditimpa dengan warna kulit" dari lapisan garis mata (karena terlihat seperti segitiga warna kulit saat mata tertutup atau tersenyum)
for s_ in ("" if CLEAN_EYES else "LR"):
    cover_all = np.zeros((Hh, Ww), np.float32)
    wp_rgb = np.zeros((Hh, Ww, 3), np.float32)      # "Piksel bagian putih mata" disembunyikan di bagian garis. Kembali ke bagian putih mata
    wp_a = np.zeros((Hh, Ww), np.float32)
    for k in ("22_lash_upper", "23_lash_lower", "24_eyelid_crease"):
        rgb_, a_ = L["%s_%s" % (k, s_)]
        solid_ = np.zeros((Hh, Ww), bool)
        if k == "22_lash_upper" and CHAR.get('lash_solid'):
            # Buat bagian dalam badan bulu mata bagian atas buram, pertahankan warna aslinya. Kilauan di dalam bulu mata (warna mirip mata, titik putih)
            # Mencegah tembus cahaya atau lubang akibat penilaian seperti “Saya bisa menjelaskannya dengan mata” atau “Saya hanya menimpanya dengan kulit”
            # Satu-satunya yang melindungi adalah "bagian warna bulu mata gelap" dan kilap kecil yang mengelilinginya (warna kulit di antara duri tidak terlindungi)
            Vn_ = Nrgb.max(-1) / 255.0
            body_l = fill_holes(cv2.morphologyEx(((a_ > 0.5) & (Vn_ < 0.7)).astype(np.uint8), cv2.MORPH_CLOSE, ell(5)))
            solid_ = cv2.erode(body_l.astype(np.uint8), ell(CHAR['lash_solid'])) > 0
            rgb_ = np.where(solid_[..., None], Nrgb, rgb_)
            a_ = np.where(solid_, 1.0, a_).astype(np.float32)
        Hl, Sl, Vl = hsv_of(np.clip(rgb_, 0, 255).astype(np.uint8))
        cover = (Vl > 0.75) & (Sl < 0.5) & (a_ > 0) & ~solid_
        # Di antara piksel terang, piksel yang berwarna kulit "hanya ditimpa oleh kulit", dan piksel yang berwarna keputihan adalah "bagian putih mata".
        light_ = (Vl > 0.75) & (Sl < 0.5) & (a_ > 0) & ~solid_
        skin_ = light_ & skinlike_mask(rgb_)
        white_ = light_ & ~skin_ & (Sl < 0.2)
        cover_all = np.maximum(cover_all, a_ * skin_)
        take_ = white_ & (a_ > wp_a)
        wp_rgb[take_] = rgb_[take_]
        wp_a[take_] = a_[take_]
        # Saya juga menghilangkan potongan ungu yang menyelinap dari tepi mata saya.
        ih_ = CHAR.get('lash_iris_bits')          # [Batas bawah rona, batas atas, batas bawah kecerahan]. Untuk karakter yang bulu matanya berwarna ungu, atur bulu mata ke kisaran yang tidak menghapusnya.
        if ih_:
            # Karakter yang bulu matanya memiliki warna yang mirip dengan matanya (ungu kilap): Jangan menghapus bagian dalam bulu mata, hanya warna mata pada bagian tepi dan luarnya saja.
            inner_ = (cv2.erode((a_ > 0.5).astype(np.uint8), ell(CHAR.get('lash_keep_inner', 13))) > 0) | solid_
            purple = (Hl > ih_[0]) & (Hl < ih_[1]) & (Sl > 0.25) & (Vl > ih_[2]) & ~inner_
        else:
            purple = (Hl > 255) & (Hl < 325) & (Sl > 0.3) & (Vl > 0.25)
        a_ = a_ * ~cover * ~purple
        # jatuhkan potongan-potongan kecil
        n_, lab_, st_, _ = cv2.connectedComponentsWithStats((a_ > 0.2).astype(np.uint8))
        keep_ = np.isin(lab_, [i for i in range(1, n_) if st_[i, cv2.CC_STAT_AREA] >= 120])
        a_ = a_ * (cv2.dilate(keep_.astype(np.uint8), ell(3)) > 0)
        L["%s_%s" % (k, s_)] = (rgb_, a_)
    # Area yang perlu ditimpa = Area di mana bagian putih mata dan penambahan pupilnya memanjang ke luar garis. Jangan perlihatkan bagian putih matamu di sana
    wr, wa_ = L["20_eye_white_" + s_]
    wa_ = wa_ * (1 - np.clip(cv2.dilate(cover_all, ell(3)), 0, 1))
    # Kembalikan piksel warna putih ke bagian putih mata (bagian putih mata di sudut dalam mata hilang, dan saat Anda menoleh ke samping, Anda dapat melihat warna kulitnya)
    wp_a = wp_a * (cv2.morphologyEx((wp_a > 0.3).astype(np.uint8), cv2.MORPH_OPEN, ell(5)) > 0)
    wr = wr * (1 - wp_a[..., None]) + wp_rgb * wp_a[..., None]
    wa_ = np.maximum(wa_, wp_a)
    # Menghaluskan bagian tepi bagian putih mata (terlihat goyangan saat menggerakkan mata)
    wm = cv2.morphologyEx((wa_ > 0.5).astype(np.uint8), cv2.MORPH_CLOSE, ell(9))
    wm = cv2.morphologyEx(wm, cv2.MORPH_OPEN, ell(9))
    wm = cv2.GaussianBlur(wm.astype(np.float32), (0, 0), 3) > 0.5
    wm = largest(wm)                                   # Jangan melihat titik-titik kecil dan jauh sebagai putih.
    wfill = extend_fill(wr, wa_ > 0.5, wm)
    # Bagian putih matanya yang cerah berwarna merah muda, dan di sudut dalam matanya, sulit membedakannya dari kulitnya.
    # Biarkan bayangan (area gelap) pada kelopak mata atas dan warnai area terang saja menjadi putih
    mx_ = wfill.max(-1)
    k_ = (np.clip((mx_ - 205) / 30.0, 0, 1) * 0.85)[..., None]
    wfill = wfill * (1 - k_) + np.array([252, 249, 250], np.float32) * k_
    L["20_eye_white_" + s_] = (wfill, soft(wm, 1.2))
if KEY_EYE and CHAR.get("key_eye_trim"):
    # key_eye_trim di char.json: true (jika tidak ditulis jangan = sama seperti sebelumnya). Guntinglah gambar bagian putih mata pada area kiri dan kanan bagian putih mata (baris yang ada garis kuncinya) pada lembar mata.
    # Gambar bagian putih mata diambil dari gambar bingkai mata, jadi mungkin lebih lebar ke arah sudut dalam dan sudut luar mata dibandingkan bagian putih mata pada lembarannya. Bagian lebarnya tidak mempunyai garis kunci (memanjang rata dengan nilai ujungnya),
    # Pita bulu mata menjadi lebih tipis dan lebih rendah pada titik tersebut, sehingga bagian putih mata tampak seperti potongan berwarna pucat di atas dan di luar pita (ada kasus dimana bulu mata dengan lebar sekitar 20cm dan tinggi 10cm muncul di sudut dalam mata)
    sxk_ = (kb_[2] - kb_[0]) / float(KEY_EYE["canvas"][0])
    ka_, kz_ = min(k_["xa"] for k_ in KEY_EYE["keys"].values()), max(k_["xb"] for k_ in KEY_EYE["keys"].values()) + 1
    xs_ = np.arange(Ww, dtype=np.float32) + 0.5
    for s_ in "LR":                                    # L = sisi kiri layar (sebagai contoh), R = sisi kanan layar (kiri dan kanan dibalik)
        if s_ == "L":
            e0_, e1_ = [cxL_ + (kb_[0] + t_ * sxk_ - cxL_) * KSX_ for t_ in (ka_, kz_)]
        else:
            e0_, e1_ = sorted(cxR_ + (KEY_EYE_POS[0] + (kb_[2] - kb_[0]) - t_ * sxk_ - cxR_) * KSX_ for t_ in (ka_, kz_))
        wr_, wa_ = L["20_eye_white_" + s_]
        b0_ = _bbox(wa_ > 0.5)
        L["20_eye_white_" + s_] = (wr_, wa_ * np.clip(np.minimum(xs_ - e0_, e1_ - xs_) / 2.0 + 0.5, 0, 1)[None, :])
        print("key_eye_trim: 白目 %s の左右 %d〜%d を、シートの白目の範囲 %.0f〜%.0f で切る" % (s_, b0_[0], b0_[1], e0_, e1_))
