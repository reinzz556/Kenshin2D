# -*- coding: utf-8 -*-
# layer_ops process "layer_peel": Pisahkan bagian bawah layer menjadi layer lain di belakang berdasarkan area warna
# Pelaksananya adalah build/s70_layer_ops.py (panggil dalam urutan layer_ops dari char.json). Berjalan di lokasi (global) dengan nama yang sama dengan tahapan lainnya (spec, CHAR, np, cv2, dll.).
# Sebelumnya ini adalah loop terluar dari s70_layer_ops.py (pada tahap 2 refactoring Unlimited, saya menjadikannya fungsi tanpa mengubah isinya. lanjutkan → kembali)

# ---------- Bagilah bagian bawah layer menjadi layer dalam lainnya berdasarkan area warna ({"op": "layer_peel", ...} dari layer_ops di char.json, layer_peel pada sintaks sebelumnya. Jika tidak ditulis, jangan = sama seperti sebelumnya)
# [{"from": "rok", "nama": "rok", "y_min": gambar 3x y, "gr_max": 6, "lum_min": 150, "line_r": 5, "fill_up": piksel, "fill_feather": piksel}]
# Bagilah area di bawah y_min menjadi area terisi yang dipisahkan oleh garis luar (garis gelap), dan atur warna (nilai median) area tersebut menjadi ``G − R kurang dari gr_max (bukan biru) dan kecerahannya lebih dari lum_min''.
# Hapus area tersebut (rok putih dan bayangan ungu muda di lipatannya). Untuk garis kontur, ekstrak garis yang hanya menyentuh area yang akan diekstraksi, dan garis yang juga menyentuh area kiri (garis berjumbai biru).
# Tinggalkan garis bergelombang di ujung depan. Tempatkan item yang dihapus tepat di bawah (di belakang) layer aslinya. fill_up: Dari tepi atas objek yang diekstraksi, kolom demi kolom,
# Perluas warna sedikit di bawahnya ke atas (walaupun warnanya bergoyang dan tepi depan terangkat, latar belakang tidak akan terlihat di celahnya). Hanya bagian dalam garis luar lapisan asli yang diperpanjang.
# Gambar konfirmasi: _check/peel_<番号>.png di folder kerja (kiri: yang tersisa, kanan: yang dikeluarkan)
def op_layer_peel(pl_, k_):
    names_ = [n_ for n_, *_ in spec]
    if pl_["from"] not in names_ or spec[names_.index(pl_["from"])][2] is None:
        print("layer_peel: %s はありません" % pl_["from"]); return
    i_ = names_.index(pl_["from"]); it_ = spec[i_]
    r_, a_ = it_[2]
    rgb_ = r_.astype(np.float32)
    op_ = a_ > 0.5
    lum_ = rgb_ @ np.array([0.114, 0.587, 0.299], np.float32)          # Gambar berada pada urutan B, G, dan R (cv2)
    below_ = np.zeros(op_.shape, bool); below_[int(pl_["y_min"]):] = True
    dark_ = op_ & (lum_ < float(pl_.get("line_lum", 150)))
    n_, lab_ = cv2.connectedComponents((op_ & ~dark_ & below_).astype(np.uint8), connectivity=4)
    take_ = np.zeros(op_.shape, bool); keep_ = np.zeros(op_.shape, bool)
    gr_ = rgb_[..., 1] - rgb_[..., 2]
    for k_ in range(1, n_):
        m_ = lab_ == k_
        if m_.sum() < 30:
            continue
        if np.median(gr_[m_]) <= float(pl_.get("gr_max", 6)) and np.median(lum_[m_]) >= float(pl_.get("lum_min", 150)):
            take_ |= m_
        else:
            keep_ |= m_
    keep_ |= op_ & ~dark_ & ~below_
    # Apa yang harus ditinggalkan: Area yang akan ditinggalkan, garis luar yang membatasinya (dalam piksel line_r; garis bergelombang di bagian bawah embel-embel biru tebal, jadi buatlah lebar), dan pendarahan di sekitar tepinya.
    # Item yang akan diekstraksi: Segala sesuatu di bawah y_min yang tidak tertinggal (area yang akan diekstraksi, garis besarnya, pendarahan di tepi luar)
    lr_ = int(pl_.get("line_r", 16))
    stay_ = keep_ | (dark_ & (cv2.dilate(keep_.astype(np.uint8), ell(2 * lr_ + 1)) > 0))
    stay_ = stay_ | ((cv2.dilate(stay_.astype(np.uint8), ell(9)) > 0) & ~take_ & ~op_)
    pm_ = (below_ & (a_ > 0.003) & ~stay_).astype(np.float32)
    pa_ = a_ * pm_
    sa_ = a_ * (1 - pm_)
    pr_ = r_.copy()
    fu_ = int(pl_.get("fill_up", 0))
    if fu_ > 0:
        # Untuk setiap baris, ambil warna sedikit di bawah tepi atas (hanya di area terang), ratakan warna secara horizontal, dan rentangkan ke atas (jika Anda memanjangkan warna setiap baris, menjadi garis vertikal)
        inside_ = cv2.erode(op_.astype(np.uint8), ell(9)) > 0
        fe_ = max(1.0, float(pl_.get("fill_feather", 20)))
        W_ = a_.shape[1]; top_ = np.full(W_, -1, np.int32); col_ = np.zeros((W_, 3), np.float32); wt_ = np.zeros(W_, np.float32)
        for x_ in np.where(take_.any(0))[0]:
            ys_ = np.where(take_[:, x_])[0]; y0_ = int(ys_.min()); top_[x_] = y0_
            band_ = ys_[(ys_ < y0_ + 60)]
            br_ = band_[lum_[band_, x_] > np.percentile(lum_[band_, x_], 40)] if len(band_) else band_
            if len(br_):
                col_[x_] = rgb_[br_, x_].mean(0); wt_[x_] = 1
        k1_ = cv2.getGaussianKernel(161, 40).ravel()
        smc_ = np.stack([np.convolve(col_[:, c] * wt_, k1_, 'same') for c in range(3)], 1) / np.maximum(np.convolve(wt_, k1_, 'same'), 1e-3)[:, None]
        for x_ in np.where(top_ >= 0)[0]:
            y0_ = int(top_[x_])
            yb_ = int(np.where(take_[:, x_])[0].max())
            for y_ in range(max(0, y0_ - fu_), yb_):
                if y_ >= y0_ + 4 and not (op_[y_, x_] and pa_[y_, x_] < 0.5):
                    continue                                    # Di bawah tepi atas, hanya isi lubang di belakang yang ingin Anda tinggalkan (garis bergelombang, dll.)
                if not inside_[y_, x_] or pa_[y_, x_] > 0.99:
                    continue
                w_ = min(1.0, (y_ - (y0_ - fu_)) / fe_)
                if w_ > pa_[y_, x_]:
                    pr_[y_, x_] = smc_[x_]; pa_[y_, x_] = w_
    spec[i_] = it_[:2] + ((r_, sa_),) + it_[3:]
    spec.insert(i_, (pl_["name"],) + it_[1:2] + ((pr_, pa_),) + it_[3:])
    if pl_["from"] in EXTRA_NAMES:
        EXTRA_NAMES.add(pl_["name"])
    if check_on_():
        ys_, xs_ = np.where((a_ > 0.02) & below_)
        if len(xs_):
            bx_ = (max(0, xs_.min() - 40), max(0, ys_.min() - fu_ - 60), min(a_.shape[1], xs_.max() + 40), min(a_.shape[0], ys_.max() + 40))
            def on_g_(rr, aa):
                return (rr[bx_[1]:bx_[3], bx_[0]:bx_[2]] * aa[bx_[1]:bx_[3], bx_[0]:bx_[2], None] + 128 * (1 - aa[bx_[1]:bx_[3], bx_[0]:bx_[2], None])).astype(np.uint8)
            sh_ = np.hstack([on_g_(r_, sa_), np.full((bx_[3] - bx_[1], 20, 3), 255, np.uint8), on_g_(pr_, pa_)])
            save_check_("peel_%d.png" % k_, sh_)
    print("layer_peel: %s から %s を、すぐ下（奥）へ分けた（%d 画素）" % (pl_["from"], pl_["name"], int((pm_ > 0).sum())))


LAYER_OP_FUNCS["layer_peel"] = op_layer_peel
