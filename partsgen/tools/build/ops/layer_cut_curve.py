# -*- coding: utf-8 -*-
# layer_ops process "layer_cut_curve": Hapus layer di atas polyline dan gambar garis luar di ujung potongan
# Pelaksananya adalah build/s70_layer_ops.py (panggil dalam urutan layer_ops dari char.json). Berjalan di lokasi (global) dengan nama yang sama dengan tahapan lainnya (spec, CHAR, np, cv2, dll.).
# Sebelumnya ini adalah loop terluar dari s70_layer_ops.py (pada tahap 2 refactoring Unlimited, saya menjadikannya fungsi tanpa mengubah isinya. lanjutkan → kembali)

# ---------- Hapus layer di atas polyline dan buat outline pada ujung potongan bagian yang terlihat ({"op": "layer_cut_curve", ...} dari layer_ops di char.json, layer_cut_curve pada tulisan sebelumnya. Kalau tidak ditulis jangan = sama seperti sebelumnya)
# [{"layer": "lengan atas kiri", "pts": [[x, y], ...] (3x gambar, dari kiri ke kanan), "feather": 1.5, "line_x": [x0, x1], "line_width": 9, "line_color": [R, G, B], "side": "below"}]
# side : "di bawah" menghapus area di bawah polyline (jika tidak ditulis, menghapus area di atas = sama seperti sebelumnya)
# Membuat hanya rentang x dari garis poligon menjadi transparan. Gambar ulang outline tepat di bawah potongan pada bagian line_x (jika Anda tidak menulis line_color,
# warna garis gelap pada lapisan di sekitar awal polyline). Gambar tambahan di pangkal bahu lengan yang saya gambar sekarang menjadi gunung putih di atas garis bahu batang tubuh.
# Itu menonjol, menciptakan langkah (usagi) di garis atas lengan dan sudut bahu batang tubuh. Gambar konfirmasi: _check/cut_curve_<番号>.png di folder kerja
def op_layer_cut_curve(cc_, ci_):
    names_ = [n_ for n_, *_ in spec]
    if cc_["layer"] not in names_ or spec[names_.index(cc_["layer"])][2] is None:
        print("layer_cut_curve: %s はありません" % cc_["layer"]); return
    j_ = names_.index(cc_["layer"])
    cr_, ca_ = spec[j_][2]
    pts_ = sorted([(float(x), float(y)) for x, y in cc_["pts"]])
    h_, w_ = ca_.shape[:2]
    xs_ = np.arange(w_, dtype=np.float32)
    cy_ = np.interp(xs_, [p_[0] for p_ in pts_], [p_[1] for p_ in pts_])
    yy_ = np.arange(h_, dtype=np.float32)[:, None]
    in_x_ = (xs_ >= pts_[0][0]) & (xs_ <= pts_[-1][0])
    fe_ = max(0.5, float(cc_.get("feather", 1.5)))
    keep_ = np.where(in_x_[None, :], np.clip((yy_ - cy_[None, :]) / fe_ + 0.5, 0.0, 1.0), 1.0)
    if cc_.get("side") == "below":
        # "side": "di bawah" (jika tidak ditulis, "di atas" = sama seperti sebelumnya): Hapus di bawah polyline. Pada gambar badan (baju), hapus bagian paha di bawah ujung baju.
        # Kaki-kakinya hanya keluar dari gambar kaki (di belakang keliman) yang digambar terpisah (karena paha dipotong rata di tepi bawah gambar badan dan menjadi jahitan. akuma)
        keep_ = np.where(in_x_[None, :], np.clip((cy_[None, :] - yy_) / fe_ + 0.5, 0.0, 1.0), 1.0)
    na_ = (ca_ * keep_).astype(np.float32)
    nr_ = cr_.astype(np.float32).copy()
    if cc_.get("line_x") and float(cc_.get("line_width", 0)) > 0:
        lx0_, lx1_ = float(cc_["line_x"][0]), float(cc_["line_x"][1])
        lw_ = int(round(float(cc_["line_width"])))
        if cc_.get("line_color"):
            lc_ = np.array(cc_["line_color"][::-1], np.float32)          # R・G・B → B・G・R
        else:
            px_, py_ = int(pts_[0][0]), int(np.interp(pts_[0][0], [p_[0] for p_ in pts_], [p_[1] for p_ in pts_]))
            win_ = cr_[max(0, py_ - 30):py_ + 30, max(0, px_ - 40):px_ + 10].astype(np.float32); wa_ = ca_[max(0, py_ - 30):py_ + 30, max(0, px_ - 40):px_ + 10]
            lum_ = win_ @ np.array([0.114, 0.587, 0.299], np.float32)
            dk_ = (lum_ < 110) & (wa_ > 0.9)
            lc_ = np.median(win_[dk_], axis=0) if dk_.sum() > 20 else np.array([142, 52, 102], np.float32)
        sx_ = np.linspace(lx0_, lx1_, max(8, int(lx1_ - lx0_) // 2))
        sy_ = np.interp(sx_, [p_[0] for p_ in pts_], [p_[1] for p_ in pts_]) + lw_ * 0.5
        lm_ = np.zeros((h_, w_), np.uint8)
        cv2.polylines(lm_, [np.round(np.stack([sx_, sy_], 1) * 4).astype(np.int32)], False, 255, thickness=lw_, lineType=cv2.LINE_AA, shift=2)
        la_ = (lm_.astype(np.float32) / 255.0) * np.clip(na_ * 2.0, 0.0, 1.0)
        nr_ = nr_ * (1.0 - la_[..., None]) + lc_[None, None, :] * la_[..., None]
    spec[j_] = spec[j_][:2] + ((nr_, na_),) + spec[j_][3:]
    if check_on_():
        bx_ = (int(max(0, pts_[0][0] - 60)), int(max(0, min(p_[1] for p_ in pts_) - 90)), int(min(w_, pts_[-1][0] + 40)), int(min(h_, max(p_[1] for p_ in pts_) + 90)))

        def on_g2_(rr, aa):
            return (rr[bx_[1]:bx_[3], bx_[0]:bx_[2]] * aa[bx_[1]:bx_[3], bx_[0]:bx_[2], None] + 128 * (1 - aa[bx_[1]:bx_[3], bx_[0]:bx_[2], None]))
        sh_ = np.hstack([on_g2_(cr_.astype(np.float32), ca_), np.full((bx_[3] - bx_[1], 8, 3), 255.0), on_g2_(nr_, na_)])
        save_check_("cut_curve_%d.png" % ci_, cv2.resize(np.clip(sh_, 0, 255).astype(np.uint8), None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC))
    print("layer_cut_curve: %s を折れ線で整えた（x %.0f〜%.0f）" % (cc_["layer"], pts_[0][0], pts_[-1][0]))


LAYER_OP_FUNCS["layer_cut_curve"] = op_layer_cut_curve
