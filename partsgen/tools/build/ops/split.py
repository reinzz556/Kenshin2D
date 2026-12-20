# -*- coding: utf-8 -*-
# layer_ops proses "split": Pisahkan objek yang bergetar dari lapisan
# Pelaksananya adalah build/s70_layer_ops.py (panggil dalam urutan layer_ops dari char.json). Berjalan di lokasi (global) dengan nama yang sama dengan tahapan lainnya (spec, CHAR, np, cv2, dll.).
# Sebelumnya ini adalah loop terluar dari s70_layer_ops.py (pada tahap 2 refactoring Unlimited, saya menjadikannya fungsi tanpa mengubah isinya. lanjutkan → kembali)

# ---------- Pisahkan objek yang bergetar dari layer ({"op": "split", ...} dari layer_ops di char.json, pisahkan pada tulisan sebelumnya. Jika tidak ditulis, tidak melakukan apa pun = sama seperti sebelumnya)
# [{"name": nama layer baru, "from": [nama layer yang akan diekstraksi... (urutan dari bawah ke atas)], "poly": [[x, y], …] (koordinat gambar 3x; bentuk luar objek termasuk bagian yang tersembunyi),
# "cover": [[[x, y], …], …] (benda di depan objek = lengan, tangan, dll.; biarkan pada lapisan di atas dari), "bawah": letakkan tepat di bawah lapisan ini}]
# Dalam poli, ekstrak area warna non-kulit (biru pada rok, putih pada rok) dan garis kontur yang menyentuhnya dari area isian yang dipisahkan oleh garis tepi.
# (Kulit di paha Anda akan tetap ada). Area yang tersembunyi di bawah penutup akan terisi dengan warna sekitarnya (walaupun terguncang dan bergeser, lubangnya tidak akan terlihat).
# Hapus area yang diekstraksi dari lapisan dari. Rentangkan tepi atas kaki sedikit ke atas (meskipun ujungnya berayun, potongannya tidak akan terlihat)
def op_split(sp_, k_):
    names_ = [n_ for n_, *_ in spec]
    srcs_ = [n_ for n_ in sp_["from"] if n_ in names_ and spec[names_.index(n_)][2] is not None]
    if not srcs_ or (sp_.get("under") or sp_.get("over")) not in names_:
        print("split: %s は作りません（レイヤーがありません）" % sp_["name"]); return
    Hs_ = max(spec[names_.index(n_)][2][1].shape[0] for n_ in srcs_)
    crgb_ = np.zeros((Hs_, Ww, 3), np.float32); ca_ = np.zeros((Hs_, Ww), np.float32)
    for n_ in srcs_:                                                        # tumpukan dari bawah ke atas
        r0_, a0_ = spec[names_.index(n_)][2]
        h0_ = a0_.shape[0]
        crgb_[:h0_] = crgb_[:h0_] * (1 - a0_[..., None]) + r0_ * a0_[..., None]
        ca_[:h0_] = ca_[:h0_] + a0_ * (1 - ca_[:h0_])
    S_ = np.zeros((Hs_, Ww), np.uint8); cv2.fillPoly(S_, [np.int32(np.round(np.array(sp_["poly"], np.float32)))], 1)
    O_ = np.zeros((Hs_, Ww), np.uint8); OS_ = np.zeros((Hs_, Ww), np.uint8)
    for c_ in sp_.get("cover", []):
        # Poligon (bagian bukan biru = bagian putih lengan, kulit tangan kiri di depan) atau {"poli": poligon, "hanya": "kulit"} (hanya sebagian warna kulit = tangan. Bagian bawah rok bagian bawah berwarna putih ada di sisi yang akan dilepas)
        if isinstance(c_, dict):
            cv2.fillPoly(OS_ if c_.get("only") == "skin" else O_, [np.int32(np.round(np.array(c_["poly"], np.float32)))], 1)
        else:
            cv2.fillPoly(O_, [np.int32(np.round(np.array(c_, np.float32)))], 1)
    op_ = ca_ > 0.5
    lum_ = crgb_ @ np.array([0.114, 0.587, 0.299], np.float32)               # BGR
    dark_ = op_ & (lum_ < np.percentile(lum_[op_ & (S_ > 0)], 5) + 35)
    dark_ = cv2.dilate(dark_.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    n__, lab_ = cv2.connectedComponents((op_ & ~dark_ & ((S_ > 0) | (O_ > 0) | (OS_ > 0))).astype(np.uint8), connectivity=4)
    keepr_ = np.zeros((Hs_, Ww), bool); nonb_ = np.zeros((Hs_, Ww), bool); skin__ = np.zeros((Hs_, Ww), bool); skinbig_ = np.zeros((Hs_, Ww), bool)
    for j_ in range(1, n__):
        m_ = lab_ == j_
        b_, g_, r_ = [float(crgb_[..., k_][m_].mean()) for k_ in range(3)]
        if sp_.get("color") == "blue":
            if b_ - r_ > 40 or (sp_.get("white") and min(b_, g_, r_) > 200):   # Biru (pita). putih: Kalau benar, bagian putihnya (hiasan di tengahnya) juga
                keepr_ |= m_
            else:
                skin__ |= m_
            continue
        if not (r_ - b_ > 12):                                              # Bukan kulit (warna kemerahan)
            keepr_ |= m_
        else:
            skin__ |= m_
            if m_.sum() >= 300:
                skinbig_ |= m_
        if not (b_ - r_ > 40):                                              # Bukan biru (lengan putih, kulit di tangan)
            nonb_ |= m_
    # penutup: Area tidak berwarna biru (lengan/tangan) pada poligon dan garis kontur yang menyentuhnya. Warna biru pada rok diekstraksi dari poligon penutup.
    cov_ = (O_ > 0) & (nonb_ | (dark_ & (cv2.dilate(nonb_.astype(np.uint8), ell(21)) > 0)))
    cov_ |= (OS_ > 0) & (skin__ | (dark_ & (cv2.dilate(skin__.astype(np.uint8), ell(13)) > 0)))
    line_ = dark_ & (cv2.dilate(keepr_.astype(np.uint8), ell(21)) > 0) & (S_ > 0)
    keep_ = (keepr_ | line_) & (S_ > 0) & ~cov_
    # Piksel tepi (tepi satu piksel di luar garis tembus/kontur) juga dihilangkan (jika dibiarkan, garis tipis akan tetap berada di lokasi aslinya saat gambar diguncang). Sisakan area kulit yang luas (paha)
    keep_ |= (cv2.dilate(keep_.astype(np.uint8), ell(17)) > 0) & (ca_ > 0) & (S_ > 0) & ~cov_ & ~(cv2.dilate(skinbig_.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
    if check_on_():
        # Untuk konfirmasi: Gambar dengan bagian yang akan diambil (merah), bagian yang dibiarkan di depan (biru), dan garis luar (garis kuning) ditumpangkan pada gambar asli (_check/split_<番号>.png di folder kerja)
        vis_ = np.clip(crgb_ * ca_[..., None] + 255 * (1 - ca_[..., None]), 0, 255).astype(np.uint8)
        vis_[keep_] = (vis_[keep_] * 0.5 + np.array([0, 0, 255]) * 0.5).astype(np.uint8)
        vis_[cov_] = (vis_[cov_] * 0.5 + np.array([255, 0, 0]) * 0.5).astype(np.uint8)
        cv2.polylines(vis_, [np.int32(np.round(np.array(sp_["poly"], np.float32)))], True, (0, 220, 255), 6)
        save_check_("split_%d.png" % k_, cv2.resize(vis_, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA))
    # gambar diambil
    sk_rgb_ = crgb_.copy(); sk_a_ = ca_ * keep_
    # Isi area yang tersembunyi di bawah penutup (di bawah lengan/tangan) dengan warna sekitarnya.
    # Hanya garis besar objek sebenarnya (fill_poly, jika tidak poli) yang diisi. Bahkan jika Anda mengambil poli lebar-lebar untuk mengambil garis tepinya, itu tidak akan memenuhi bagian luar tangan.
    SF_ = S_
    if sp_.get("fill_poly"):
        SF_ = np.zeros((Hs_, Ww), np.uint8); cv2.fillPoly(SF_, [np.int32(np.round(np.array(sp_["fill_poly"], np.float32)))], 1)
    fill_ = (SF_ > 0) & cov_
    if fill_.any():
        ys_, xs_ = np.where(fill_ | keep_)
        y0_, y1_, x0_, x1_ = ys_.min(), ys_.max() + 1, xs_.min(), xs_.max() + 1
        sub_ = np.clip(sk_rgb_[y0_:y1_, x0_:x1_] * keep_[y0_:y1_, x0_:x1_, None], 0, 255).astype(np.uint8)
        msk_ = ((~keep_[y0_:y1_, x0_:x1_]) & fill_[y0_:y1_, x0_:x1_]).astype(np.uint8)
        sm_ = 0.25
        small_ = cv2.resize(sub_, None, fx=sm_, fy=sm_, interpolation=cv2.INTER_AREA)
        # Warna isian diambil hanya dari warna yang dikeluarkan (simpan) (daerah luar simpan berwarna hitam, sehingga termasuk juga pada sisi isian)
        kp_ = cv2.resize(keep_[y0_:y1_, x0_:x1_].astype(np.uint8), (small_.shape[1], small_.shape[0]), interpolation=cv2.INTER_AREA)
        smsk_ = (cv2.erode(kp_, np.ones((3, 3), np.uint8)) == 0).astype(np.uint8)
        inp_ = cv2.inpaint(small_, smsk_, 6, cv2.INPAINT_TELEA)
        inp_ = cv2.resize(inp_, (x1_ - x0_, y1_ - y0_), interpolation=cv2.INTER_LINEAR).astype(np.float32)
        mm_ = msk_ > 0
        sk_rgb_[y0_:y1_, x0_:x1_][mm_] = inp_[mm_]
        sk_a_[y0_:y1_, x0_:x1_][mm_] = 1.0
        # Buatlah outline pada tepi luar area yang diisi (sisi poligon) (sehingga ketika bergoyang dan keluar dari bawah selongsong, tidak terlihat seperti permukaan tanpa garis)
        edge_ = (SF_ > 0) & ~(cv2.erode(SF_, ell(9)) > 0) & fill_
        if edge_.any():
            lc_ = np.median(crgb_[dark_ & keep_], axis=0) if (dark_ & keep_).any() else np.array([120, 60, 80], np.float32)
            sk_rgb_[edge_] = lc_; sk_a_[edge_] = 1.0
    # Hapus dari lapisan. Untuk bagian kaki (bagian berwarna kulit), panjangkan ujung atas di bawah bagian yang Anda ambil.
    for n_ in srcs_:
        i_ = names_.index(n_)
        r0_, a0_ = spec[i_][2]
        h0_ = a0_.shape[0]
        a1_ = a0_ * (1 - keep_[:h0_])
        if n_ in (sp_.get("clear") or []):
            # clear: [nama layer] (tidak terhapus kecuali tertulis): menghapus semua yang ada pada layer itu kecuali bagian yang tertinggal di depan (sampul)
            #(Sehingga garis luar benda yang anda keluarkan yang belum terhapuskan tidak akan tersisa sebagai garis tipis ketika diguncang)
            a1_ = a1_ * (1 - ((S_[:h0_] > 0) & ~cov_[:h0_]))
        if sp_.get("fill_src"):
            # fill_src:true (Jika tidak ditulis, area yang diekstraksi menjadi transparan): Mengisi area yang diekstraksi dengan warna di sekitarnya dan membiarkannya buram.
            # (Benda yang memiliki pakaian di bawahnya, seperti pita di bagian dada atau lengan. Saat diguncang dan digeser, Anda dapat melihat warna pakaiannya, bukan lubangnya.)
            hole_ = (cv2.dilate(keep_[:h0_].astype(np.uint8), ell(5)) > 0) & (a0_ > 0.5)
            if hole_.any():
                ys_, xs_ = np.where(hole_)
                y0_, y1_, x0_, x1_ = max(0, ys_.min() - 30), min(h0_, ys_.max() + 30), max(0, xs_.min() - 30), min(Ww, xs_.max() + 30)
                sub8_ = np.clip(r0_[y0_:y1_, x0_:x1_], 0, 255).astype(np.uint8)
                # Warna dihilangkan hanya pada area terang pada pakaian (jika Anda memanjangkan warna gelap pada garis atau bayangan, akan terlihat seperti noda)
                lm_ = r0_[y0_:y1_, x0_:x1_] @ np.array([0.114, 0.587, 0.299], np.float32)
                okc_ = (a0_[y0_:y1_, x0_:x1_] > 0.5) & ~hole_[y0_:y1_, x0_:x1_]
                thr_ = np.percentile(lm_[okc_], 40) if okc_.any() else 0
                bad_ = (hole_[y0_:y1_, x0_:x1_] | (a0_[y0_:y1_, x0_:x1_] <= 0.5) | (lm_ < thr_)).astype(np.uint8)
                bad_ = (cv2.dilate(bad_, np.ones((3, 3), np.uint8)) | hole_[y0_:y1_, x0_:x1_]).astype(np.uint8)
                f_ = 0.5
                sm8_ = cv2.resize(sub8_, None, fx=f_, fy=f_, interpolation=cv2.INTER_AREA)
                smb_ = (cv2.resize(bad_, (sm8_.shape[1], sm8_.shape[0]), interpolation=cv2.INTER_NEAREST) > 0).astype(np.uint8)
                inp_ = cv2.resize(cv2.inpaint(sm8_, smb_, 9, cv2.INPAINT_TELEA), (x1_ - x0_, y1_ - y0_), interpolation=cv2.INTER_LINEAR).astype(np.float32)
                mm_ = hole_[y0_:y1_, x0_:x1_]
                r0_ = r0_.copy(); r0_[y0_:y1_, x0_:x1_][mm_] = inp_[mm_]
                a1_ = a0_.copy()
        if sp_.get("extend") == n_:
            # Paha: Perluas warna kulit ke atas hanya pada baris yang memiliki kulit tepat di bawahnya (hingga extend_px piksel. Jika tidak ditulis, 80)
            skin_ = (a0_ > 0.5) & ~keep_[:h0_] & (r0_[..., 2] - r0_[..., 0] > 12)
            ext_ = np.zeros_like(skin_)
            for d_ in range(1, int(sp_.get("extend_px", 80)) + 1):
                ext_[:-d_] |= skin_[d_:] & keep_[:h0_ - d_]
            ext_ &= keep_[:h0_]
            # Garis luar benda (rok) yang dikeluarkan, yang tersisa di tepi atas paha, juga dicat dengan warna kulit (bila hemline diangkat tampak seperti garis melintasi paha)
            lm0_ = r0_ @ np.array([0.114, 0.587, 0.299], np.float32)
            near_ = (cv2.dilate(skin_.astype(np.uint8), ell(15)) > 0) & ~skin_ & (a0_ > 0.3) & (S_[:h0_] > 0) & ~cov_[:h0_]
            ext_ |= near_ & (lm0_ < np.percentile(lm0_[skin_], 20)) if skin_.any() else near_
            if ext_.any():
                sub8_ = np.clip(r0_, 0, 255).astype(np.uint8)
                ys_, xs_ = np.where(ext_)
                y0_, y1_, x0_, x1_ = max(0, ys_.min() - 20), min(h0_, ys_.max() + 60), xs_.min(), xs_.max() + 1
                # Agar warnanya lebih luas, untuk setiap baris, salin tepi atas kulit tepat di bawah (warna bayangan di bawah tepinya) ke atas.
                #(Saat saya mengisi kulit di sekitarnya, bayangan di bawah keliman menghilang dan warna kulit paha menjadi lebih halus dan cerah.)
                r0_ = r0_.copy()
                skok_ = skin_ & (a1_ > 0.5) & ~ext_
                for cx_ in np.unique(xs_):
                    col_ = np.where(ext_[:, cx_])[0]
                    below_ = np.where(skok_[col_.max():, cx_])[0]
                    if not len(below_):
                        continue
                    ys0_ = col_.max() + below_[0]
                    src_ = r0_[min(h0_ - 1, ys0_ + 6), cx_].copy()
                    r0_[col_, cx_] = src_
                    a1_[col_, cx_] = 1.0
                r0_[y0_:y1_, x0_:x1_] = np.where(ext_[y0_:y1_, x0_:x1_, None], cv2.GaussianBlur(r0_[y0_:y1_, x0_:x1_], (0, 0), 1.5), r0_[y0_:y1_, x0_:x1_])
        spec[i_] = spec[i_][:2] + ((r0_, a1_),) + spec[i_][3:]
    if sp_.get("drop"):
        # drop: true (jika tidak ditulis, jadikan item yang diambil sebagai lapisan): buang item yang diambil (hapus saja dari lapisan dari).
        # Bila ada bagian yang digambar terpisah (seperti rok), saya hapus bagian yang sama seperti yang terlihat pada gambar kaki)
        print("split: %s を %s から消した（drop）" % (sp_["name"], "・".join(srcs_)))
        return
    path_ = spec[names_.index(srcs_[-1])][1]
    spec.insert(names_.index(sp_["under"]) if sp_.get("under") else names_.index(sp_["over"]) + 1, (sp_["name"], sp_.get("path", path_), (sk_rgb_, sk_a_), False))
    print("split: %s を %s から取り出した（%s %s）" % (sp_["name"], "・".join(srcs_), sp_.get("under") or sp_.get("over"), "のすぐ下" if sp_.get("under") else "のすぐ上"))


LAYER_OP_FUNCS["split"] = op_split
