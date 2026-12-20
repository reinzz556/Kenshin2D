# -*- coding: utf-8 -*-
# layer_ops process "skin_match": Cocokkan warna kulit layer dengan warna layer standar
# Pelaksananya adalah build/s70_layer_ops.py (panggil dalam urutan layer_ops dari char.json). Berjalan di lokasi (global) dengan nama yang sama dengan tahapan lainnya (spec, CHAR, np, cv2, dll.).
# Sebelumnya ini adalah loop terluar dari s70_layer_ops.py (pada tahap 2 refactoring Unlimited, saya menjadikannya fungsi tanpa mengubah isinya. lanjutkan → kembali)

# ---------- Cocokkan warna kulit layer yang ditentukan dengan warna layer standar (kulit wajah) (skin_match di char.json. Jika tidak ditulis jangan = sama seperti sebelumnya)
# [{"layers": ["Lengan Bawah Kiri", "Lengan Bawah Kanan"], "ref": "Berbasis Kontur", "kekuatan": 1.0, "rb_min": 5, "rg_min": 4, "lum_min": 165}]
# Hanya piksel kulit (bobot lunak dari tiga kondisi R − B, R − G, dan kecerahan) yang dibawa ke warna median kulit standar dengan mengalikan jarak dari putih (255) dengan faktor pembesaran.
# (Sorotan tidak terlihat putih, dan warna merah muda pucat pada ujung jari serta rasio kepadatan bayangan tetap dipertahankan.) Warna putih, biru muda, dan garis tepi lengan memiliki bobot 0, sehingga tidak berubah.
# Gambar konfirmasi: _check/skin_match.png di folder kerja (kiri: kulit wajah, tengah: sebelum perbaikan, kanan: setelah perbaikan)
def skin_med_(bgr_, a_, rb_min_, rg_min_, lum_min_):
    f_ = bgr_.astype(np.float32); b_, g_, r_ = f_[..., 0], f_[..., 1], f_[..., 2]
    lum_ = 0.114 * b_ + 0.587 * g_ + 0.299 * r_
    m_ = (a_ > 0.94) & (r_ > 170) & (r_ - b_ > rb_min_ + 5) & (r_ - g_ > rg_min_ + 4) & (lum_ > lum_min_ + 20)
    return (np.median(f_[m_], axis=0) if m_.sum() > 50 else None), m_


def op_skin_match(sm_, k_):
    names_ = [n_ for n_, *_ in spec]
    ref_n_ = sm_.get("ref", LAYER_NAMES["face"])
    if ref_n_ not in names_ or spec[names_.index(ref_n_)][2] is None:
        print("skin_match: 基準 %s がありません" % ref_n_); return
    rb_min_, rg_min_, lum_min_ = float(sm_.get("rb_min", 5)), float(sm_.get("rg_min", 4)), float(sm_.get("lum_min", 165))
    st_ = float(sm_.get("strength", 1.0))
    ref_bgr_, ref_m_ = skin_med_(*spec[names_.index(ref_n_)][2], rb_min_, rg_min_, lum_min_)
    if ref_bgr_ is None:
        print("skin_match: 基準 %s の肌が見つかりません" % ref_n_); return
    tiles_ = []
    for ln_ in sm_.get("layers") or []:
        if ln_ not in names_ or spec[names_.index(ln_)][2] is None:
            print("skin_match: %s はありません" % ln_); continue
        idx_ = names_.index(ln_); it_ = spec[idx_]
        bgr_, a_ = it_[2]
        src_bgr_, _ = skin_med_(bgr_, a_, rb_min_, rg_min_, lum_min_)
        if src_bgr_ is None:
            print("skin_match: %s に肌が見つかりません" % ln_); continue
        f_ = bgr_.astype(np.float32); b_, g_, r_ = f_[..., 0], f_[..., 1], f_[..., 2]
        lum_ = 0.114 * b_ + 0.587 * g_ + 0.299 * r_
        w_ = (np.clip((r_ - b_ - rb_min_) / 10.0, 0, 1) * np.clip((r_ - g_ - rg_min_) / 10.0, 0, 1) * np.clip((lum_ - lum_min_) / 30.0, 0, 1) * st_)[..., None]
        ratio_ = np.clip((255.0 - ref_bgr_) / np.maximum(255.0 - src_bgr_, 1.0), 0.45, 1.35)
        out_ = np.clip(f_ * (1 - w_) + (255.0 - (255.0 - f_) * ratio_[None, None, :]) * w_, 0, 255).astype(np.float32)
        spec[idx_] = it_[:2] + ((out_, a_),) + it_[3:]
        aft_, _ = skin_med_(out_, a_, rb_min_, rg_min_, lum_min_)
        print("skin_match: %s RGB %s -> %s（基準 %s）" % (ln_, src_bgr_[::-1].round(1).tolist(), (aft_[::-1].round(1).tolist() if aft_ is not None else None), ref_bgr_[::-1].round(1).tolist()))
        # Gambar konfirmasi: Di ​​sekitar area piksel kulit (tangan)
        ys_, xs_ = np.where(w_[..., 0] > 0.3)
        if len(xs_):
            cy_, cx_ = int(np.median(ys_)), int(np.median(xs_))
            y0_, x0_ = max(0, cy_ - 220), max(0, cx_ - 220)
            def tile_(rr, aa):
                c_ = rr[y0_:y0_ + 440, x0_:x0_ + 440]; al_ = aa[y0_:y0_ + 440, x0_:x0_ + 440, None]
                t_ = np.full((440, 440, 3), 128, np.float32); t_[:c_.shape[0], :c_.shape[1]] = c_ * al_ + 128 * (1 - al_)
                return t_
            tiles_.append(np.hstack([tile_(bgr_, a_), np.full((440, 10, 3), 255, np.float32), tile_(out_, a_)]))
    if tiles_ and check_on_():
        rb_, ra_ = spec[names_.index(ref_n_)][2]
        ys_, xs_ = np.where(ref_m_)
        cy_, cx_ = int(np.median(ys_)), int(np.median(xs_))
        face_ = np.full((440, 440, 3), 128, np.float32)
        c_ = rb_[max(0, cy_ - 220):cy_ + 220, max(0, cx_ - 220):cx_ + 220]; al_ = ra_[max(0, cy_ - 220):cy_ + 220, max(0, cx_ - 220):cx_ + 220, None]
        face_[:c_.shape[0], :c_.shape[1]] = c_ * al_ + 128 * (1 - al_)
        rows_ = [np.hstack([face_, np.full((440, 10, 3), 255, np.float32), t_]) for t_ in tiles_]
        save_check_("skin_match.png", np.vstack(rows_).astype(np.uint8))


LAYER_OP_FUNCS["skin_match"] = op_skin_match
