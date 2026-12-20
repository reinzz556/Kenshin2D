# -*- coding: utf-8 -*-
# layer_ops memproses "sclera_soft": memadukan batas antara bagian putih mata dan kulit dengan warna kulit
# Pelaksananya adalah build/s70_layer_ops.py (panggil dalam urutan layer_ops dari char.json). Berjalan di lokasi (global) dengan nama yang sama dengan tahapan lainnya (spec, CHAR, np, cv2, dll.).
# Sebelumnya adalah if terluar dari s70_layer_ops.py (pada tahap 2 Unlimited refactoring, saya menjadikannya fungsi tanpa mengubah isinya. lanjutkan → kembali)

# ---------- Padukan batas antara bagian putih mata dan kulit dengan warna kulit ({"op": "sclera_soft", ...} dari layer_ops di char.json, sclera_soft pada format sebelumnya. Jika tidak ditulis jangan = sama seperti sebelumnya)
# {"tint_px": 15, "strength": 0.72, "blur": 2.5, "top_keep": 0.25, "ref": "contour-based"} ("skin_rgb": [R, G, B] dapat digunakan untuk menentukan warna kulit)
# Warna: Tint_px piksel di dalam dari tepi mata putih, menggunakan kurva kuadrat agar sesuai dengan warna kulit (opacity tidak berubah, sehingga potongan mata dalam bentuk putih mata tidak akan transparan bahkan di bagian tepinya).
# Opacity: Buramkan tepinya dengan Gaussian blur by blur yang simetris (pada 0,5 tidak bergerak, sehingga garis kelopak mata lid_curves dan kedipan tidak bergeser).
# Baik area di atas bagian putih mata (di atas ketinggian top_keep) maupun area gelap (bayangan kelopak mata atas) tidak berubah. Gambar tidak memiliki garis luar di sudut mata, dan bagian putih mata terpotong.
# Itu terlihat jelas di kulit (usagi)
def op_sclera_soft(ss_, k_):
    names_ = [n_ for n_, *_ in spec]
    if ss_.get("skin_rgb"):
        skin_bgr_ = np.array(ss_["skin_rgb"][::-1], np.float32)
    else:
        ref_n_ = ss_.get("ref", LAYER_NAMES["face"])
        skin_bgr_ = None
        if ref_n_ in names_ and spec[names_.index(ref_n_)][2] is not None:
            rb_, ra_ = spec[names_.index(ref_n_)][2]
            rf_ = rb_.astype(np.float32)
            rm_ = (ra_ > 0.94) & (rf_[..., 2] > 200) & (rf_[..., 2] - rf_[..., 0] > 10) & (rf_[..., 2] - rf_[..., 1] > 8)
            skin_bgr_ = np.median(rf_[rm_], axis=0) if rm_.sum() > 50 else None
        if skin_bgr_ is None:
            skin_bgr_ = np.array([232.0, 229.0, 253.0], np.float32)
    tint_px_, strength_ = float(ss_.get("tint_px", 15)), float(ss_.get("strength", 0.72))
    blur_s_, top_k_ = float(ss_.get("blur", 2.5)), float(ss_.get("top_keep", 0.25))
    for wn_ in ss_.get("layers", LAYER_NAMES["sclera"]):
        if wn_ not in names_ or spec[names_.index(wn_)][2] is None:
            print("sclera_soft: %s はありません" % wn_); continue
        idx_ = names_.index(wn_); it_ = spec[idx_]
        bgr_, a_ = it_[2]
        f_ = bgr_.astype(np.float32)
        m_ = (a_ > 0.5).astype(np.uint8)
        ys_ = np.where(m_.any(1))[0]
        if not len(ys_):
            continue
        y0_, y1_ = ys_.min(), ys_.max()
        dist_ = cv2.distanceTransform(m_, cv2.DIST_L2, 5)
        yn_ = (np.arange(a_.shape[0], dtype=np.float32)[:, None] - y0_) / max(1.0, float(y1_ - y0_))
        lum_ = 0.114 * f_[..., 0] + 0.587 * f_[..., 1] + 0.299 * f_[..., 2]
        wz_ = np.clip((yn_ - top_k_) / 0.18, 0.0, 1.0) * np.clip((lum_ - 220.0) / 20.0, 0.0, 1.0)
        t_ = (np.clip(1.0 - dist_ / max(1.0, tint_px_), 0.0, 1.0) ** 2) * strength_ * wz_
        out_f_ = f_ * (1.0 - t_[..., None]) + skin_bgr_[None, None, :] * t_[..., None]
        out_f_ = np.where((a_ > 0.1)[..., None], out_f_, skin_bgr_[None, None, :])     # Agar area yang buram dan menyebar tidak menjadi gelap.
        out_a_ = a_
        if blur_s_ > 0:
            ab_ = cv2.GaussianBlur(a_.astype(np.float32), (0, 0), blur_s_)
            wd_ = np.clip(cv2.dilate(wz_.astype(np.float32), ell(15)), 0, 1)
            out_a_ = a_ * (1.0 - wd_) + ab_ * wd_
        spec[idx_] = it_[:2] + ((np.clip(out_f_, 0, 255).astype(np.float32), np.clip(out_a_, 0, 1).astype(np.float32)),) + it_[3:]
        print("sclera_soft: %s の白目のふちを、肌の色 RGB %s へなじませた（tint_px %.0f・blur %.1f）" % (wn_, skin_bgr_[::-1].round(1).tolist(), tint_px_, blur_s_))


LAYER_OP_FUNCS["sclera_soft"] = op_sclera_soft
