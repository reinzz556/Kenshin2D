# -*- coding: utf-8 -*-
# layer_ops process "layer_inpaint": mengisi bagian dalam elips (atau poligon) layer dengan warna di sekitarnya
# Pelaksananya adalah build/s70_layer_ops.py (panggil dalam urutan layer_ops dari char.json). Berjalan di lokasi (global) dengan nama yang sama dengan tahapan lainnya (spec, CHAR, np, cv2, dll.).
# Sebelumnya ini adalah loop terluar dari s70_layer_ops.py (pada tahap 2 refactoring Unlimited, saya menjadikannya fungsi tanpa mengubah isinya. lanjutkan → kembali)

# ---------- Isi dengan mulus bagian dalam elips (atau poligon) layer dari warna-warna cerah di sekitarnya ({"op": "layer_inpaint", ...} dari layer_ops char.json, layer_inpaint pada cara penulisan sebelumnya. Jika tidak ditulis jangan = sama seperti sebelumnya)
# [{"layer": "pita dada", "oval": [x0, y0, x1, y1] (3x gambar) atau "poli": [[x, y], ...], "iters": 90, "ring_lum_min": 180}]
# Tetapkan warna area terang di sekitarnya (lebih terang dari ring_lum_min, jangan gunakan garis luar) sebagai nilai pertama, dan ulangi rata-rata nilai di sekitarnya (metode pengisian Laplace).
# Saya menghapus bagian depan bros kelinci di bagian dada (garis setengah jadi dan luntur ungu) agar tidak berwajah (usagi). Gambar konfirmasi: _check/inpaint_<番号>.png di folder kerja
# Dapat juga digunakan untuk rambut layer (rambut terbagi menjadi rambut/lapisan). Dalam hal ini, tuliskan setelah {"op": "hair"} dari layer_ops. Koordinat keduanya 3x gambar
# Butir-butir yang efektif hanya jika ditulis (jika tidak tertulis, isi dengan cara yang sama seperti sebelumnya):
# "keep_dark": Kecerahan... Area yang lebih gelap dari ini (garis luar) tidak diisi, dan tidak digunakan sebagai dasar warna isian (area transparan juga tidak digunakan). Saat menghapus garis yang melintasi garis luar
# "axis": "y" ... Isi hanya warna atas dan bawah saja (jangan mengaburkan garis rambut vertikal). Saat menghapus garis horizontal
# "use_lum_min": Kecerahan...Hanya warna yang lebih terang dari ini yang digunakan di luar area yang akan diisi (semua area yang akan diisi akan diisi meskipun gelap).
# Saat mengisi bayangan dan jahitan hitam dengan kulit di sekitarnya (garis luar yang hitam tidak akan luntur). Pita hitam di sekitar leher/baji Kuro di bawah kerah
# Menghapus garis alis transparan yang tergambar di poni (poni Akuma di sebelah kanan)
def op_layer_inpaint(ip_, ii_):
    names_ = [n_ for n_, *_ in spec]
    if ip_["layer"] not in names_ or spec[names_.index(ip_["layer"])][2] is None:
        print("layer_inpaint: %s はありません" % ip_["layer"]); return
    j_ = names_.index(ip_["layer"])
    sp_ = spec[j_][2] if isinstance(spec[j_][2], Sparse) else None
    if sp_ is not None:                  # Lapisan rambut: isi gambar potongan (kiri atas sp_.x, sp_.y)
        cr_, ca_ = sp_.rgb, sp_.a
        ox_, oy_ = sp_.x, sp_.y
    else:
        cr_, ca_ = spec[j_][2]
        ox_ = oy_ = 0
    h_, w_ = ca_.shape[:2]
    if ip_.get("oval"):
        x0_, y0_, x1_, y1_ = [float(v) for v in ip_["oval"]]
        x0_, x1_, y0_, y1_ = x0_ - ox_, x1_ - ox_, y0_ - oy_, y1_ - oy_
        cx_, cy_, rx_, ry_ = (x0_ + x1_) / 2, (y0_ + y1_) / 2, max(1.0, (x1_ - x0_) / 2), max(1.0, (y1_ - y0_) / 2)
        yy_, xx_ = np.mgrid[0:h_, 0:w_]
        mk_ = ((((xx_ - cx_) / rx_) ** 2 + ((yy_ - cy_) / ry_) ** 2) <= 1.0) & (ca_ > 0.5)
    else:
        m8_ = np.zeros((h_, w_), np.uint8)
        cv2.fillPoly(m8_, [np.round(np.array(ip_["poly"], np.float32) - np.float32([ox_, oy_])).astype(np.int32)], 255)
        mk_ = (m8_ > 0) & (ca_ > 0.5)
    f_ = cr_.astype(np.float32)
    lum_ = 0.114 * f_[..., 0] + 0.587 * f_[..., 1] + 0.299 * f_[..., 2]
    kd_ = ip_.get("keep_dark")
    if kd_ is not None:
        mk_ = mk_ & (lum_ >= float(kd_))
    ring_ = (cv2.dilate(mk_.astype(np.uint8), ell(9)) > 0) & ~mk_ & (ca_ > 0.9) & (lum_ > float(ip_.get("ring_lum_min", 180)))
    if not mk_.any() or not ring_.any():
        print("layer_inpaint: %s の範囲・まわりの色が取れません" % ip_["layer"]); return
    ys_, xs_ = np.where(mk_)
    by0_, by1_, bx0_, bx1_ = max(0, ys_.min() - 12), min(h_, ys_.max() + 13), max(0, xs_.min() - 12), min(w_, xs_.max() + 13)
    sub_ = f_[by0_:by1_, bx0_:bx1_].copy(); msub_ = mk_[by0_:by1_, bx0_:bx1_]
    sub_[msub_] = np.median(f_[ring_], axis=0)
    if kd_ is None and ip_.get("axis") != "y" and ip_.get("use_lum_min") is None:
        for _ in range(int(ip_.get("iters", 90))):
            nb_ = (np.roll(sub_, 1, 0) + np.roll(sub_, -1, 0) + np.roll(sub_, 1, 1) + np.roll(sub_, -1, 1)) * 0.25
            sub_[msub_] = nb_[msub_]
    else:
        # Isi dengan rata-rata warna yang tersedia saja (area pengisian dan area di luarnya yang buram dan lebih terang dari garis luarnya)
        lsub_ = lum_[by0_:by1_, bx0_:bx1_]
        thr_ = ip_["use_lum_min"] if ip_.get("use_lum_min") is not None else (kd_ if kd_ is not None else -1)
        use_ = msub_ | ((ca_[by0_:by1_, bx0_:bx1_] > 0.9) & (lsub_ >= float(thr_)))
        wt_ = use_.astype(np.float32)
        dirs_ = [(1, 0), (-1, 0)] if ip_.get("axis") == "y" else [(1, 0), (-1, 0), (1, 1), (-1, 1)]
        for _ in range(int(ip_.get("iters", 90))):
            num_ = sum(np.roll(sub_ * wt_[..., None], d_, a_) for d_, a_ in dirs_)
            den_ = sum(np.roll(wt_, d_, a_) for d_, a_ in dirs_)
            ok_ = msub_ & (den_ > 0)
            sub_[ok_] = num_[ok_] / den_[ok_][:, None]
    out_ = f_.copy(); out_[by0_:by1_, bx0_:bx1_] = sub_
    if sp_ is not None:
        sp_.rgb = out_
    else:
        spec[j_] = spec[j_][:2] + ((out_, ca_),) + spec[j_][3:]
    if check_on_():
        def on_i_(rr):
            al_ = ca_[by0_ - 30:by1_ + 30, bx0_ - 30:bx1_ + 30, None]
            return rr[by0_ - 30:by1_ + 30, bx0_ - 30:bx1_ + 30] * al_ + 128 * (1 - al_)
        sh_ = np.hstack([on_i_(f_), np.full((by1_ - by0_ + 60, 8, 3), 255.0), on_i_(out_)])
        save_check_("inpaint_%d.png" % ii_, cv2.resize(np.clip(sh_, 0, 255).astype(np.uint8), None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC))
    print("layer_inpaint: %s の %d 画素を、まわりの色で埋めた" % (ip_["layer"], int(mk_.sum())))


LAYER_OP_FUNCS["layer_inpaint"] = op_layer_inpaint
