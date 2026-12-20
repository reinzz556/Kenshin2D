# -*- coding: utf-8 -*-
# layer_ops process "underlay": Rentangkan batang tubuh di bawah lengan
# Pelaksananya adalah build/s70_layer_ops.py (panggil dalam urutan layer_ops dari char.json). Berjalan di lokasi (global) dengan nama yang sama dengan tahapan lainnya (spec, CHAR, np, cv2, dll.).
# Sebelumnya ini adalah loop terluar dari s70_layer_ops.py (pada tahap 2 refactoring Unlimited, saya menjadikannya fungsi tanpa mengubah isinya. lanjutkan → kembali)

# ---------- Rentangkan batang tubuh di bawah lengan ({"op": "underlay", ...} dari layer_ops di char.json, underlay dengan cara penulisan sebelumnya. Tidak melakukan apa pun jika tidak ditulis)
# [{"layer": "torso", "under": ["arm left", "arm right"], "reach": 0.5}]: Memperluas warna batang tubuh (warna sedikit di dalam tepi) secara horizontal dari tepi luar batang tubuh ke tepi bagian dalam lengan hingga mencapai lebar lengan (0.5 = tengah jika tidak ditulis), baris demi baris.
# Saat Anda mengayunkan lengan dan menjauhkannya dari badan, Anda dapat melihat warna pakaian Anda alih-alih latar belakang di celah antara sisi tubuh Anda (jangan sampai ke luar lengan. Saat lengan Anda diayunkan ke dalam, lengan tidak akan menonjol)
def op_underlay(ul_, k_):
    names_ = [n_ for n_, *_ in spec]
    if ul_["layer"] not in names_ or spec[names_.index(ul_["layer"])][2] is None:
        print("underlay: %s はありません" % ul_["layer"]); return
    i_ = names_.index(ul_["layer"]); r0_, a0_ = spec[i_][2]; r0_ = r0_.copy(); a0_ = a0_.copy()
    to_ = a0_ > 0.5
    txs_ = np.where(to_.any(0))[0]; tcx_ = (txs_.min() + txs_.max()) / 2.0
    n_fill_ = 0
    for an_ in ul_.get("under", []):
        if an_ not in names_ or spec[names_.index(an_)][2] is None:
            continue
        aa_ = spec[names_.index(an_)][2][1][:a0_.shape[0]] > 0.5
        axs_ = np.where(aa_.any(0))[0]
        left_ = (axs_.min() + axs_.max()) / 2.0 < tcx_
        # max_gap (semua garis jika tidak ditulis): Jangan memanjangkan garis yang jarak tepi luar batang tubuh dan tepi dalam lengan lebih jauh dari piksel ini.
        #(Ketika saya memanjangkannya ke garis di bawah ketiak di mana latar belakang terlihat dari awal, ketika lengan diayunkan, sebuah pelat berwarna batang tubuh muncul di sebelah pinggang).
        # max_ext: Batas atas panjang yang akan diperpanjang (dalam piksel). y_max: Jangan memanjangkan garis di bawah ketinggian ini (y pada gambar 3x) (di sebelah ikat pinggang. Saat lengan diayun, pelat warna ikat pinggang dan
        # (Garis di ujung blus tampak seperti garis horizontal.) Fade: Dari bagian bawah garis yang akan diperpanjang, gerakkan ke atas sebanyak piksel ini untuk mempersempit panjang yang akan diperpanjang (tidak dapat dipotong secara horizontal)
        gap_ = ul_.get("max_gap"); ext_ = ul_.get("max_ext"); fade_ = int(ul_.get("fade", 0)); ymax_ = ul_.get("y_max")
        rows_ = []
        for y_ in np.where(aa_.any(1) & to_.any(1))[0]:
            if ymax_ is not None and y_ > ymax_:
                continue
            if ul_.get("y_min") is not None and y_ < ul_["y_min"]:
                continue                                     # y_min: Jangan melebihi ketinggian ini (tepi di atas bahu)
            xa_ = np.where(aa_[y_])[0]; xt_ = np.where(to_[y_])[0]
            if gap_ is not None and (xt_.min() - xa_.max() if left_ else xa_.min() - xt_.max()) > gap_:
                continue
            if left_:
                edge_ = xt_.min(); mid_ = int(xa_.max() - float(ul_.get("reach", 0.5)) * (xa_.max() - xa_.min())); src_ = min(edge_ + int(ul_.get("inset", 14)), xt_.max())
            else:
                edge_ = xt_.max(); mid_ = int(xa_.min() + float(ul_.get("reach", 0.5)) * (xa_.max() - xa_.min())); src_ = max(edge_ - int(ul_.get("inset", 14)), xt_.min())
            rows_.append((y_, edge_, mid_, src_))
        ylast_ = rows_[-1][0] if rows_ else 0
        for y_, edge_, mid_, src_ in rows_:
            n_ = (edge_ - mid_) if left_ else (mid_ - edge_ - 1)
            if ext_ is not None:
                n_ = min(n_, int(ext_))
            if fade_ > 0 and y_ > ylast_ - fade_:
                n_ = int(n_ * (ylast_ - y_) / float(fade_))
            if n_ <= 0:
                continue
            if left_:
                r0_[y_, edge_ - n_:edge_] = r0_[y_, src_]; a0_[y_, edge_ - n_:edge_] = 1.0
            else:
                r0_[y_, edge_ + 1:edge_ + 1 + n_] = r0_[y_, src_]; a0_[y_, edge_ + 1:edge_ + 1 + n_] = 1.0
            n_fill_ += n_
    r0_ = np.where((a0_ > 0.5)[..., None] & ~to_[..., None], cv2.GaussianBlur(r0_, (0, 0), 2.0), r0_)
    if ul_.get("as_layer"):
        # as_layer: Nama (jika tidak tertulis, memanjangkan batang tubuh itu sendiri): Buat hanya bagian yang diregangkan sebagai lapisan terpisah dan letakkan tepat di bawah lengan.
        #(Saat lengan berada di belakang batang tubuh. Jika batang tubuh itu sendiri direntangkan, bagian yang terentang akan menutupi lengan.)
        add_ = (a0_ > 0.5) & ~to_
        arms_ = [names_.index(an_) for an_ in ul_.get("under", []) if an_ in names_]
        spec.insert(min(arms_) if arms_ else i_, (ul_["as_layer"], spec[i_][1], (r0_, add_.astype(np.float32)), False))
    else:
        spec[i_] = spec[i_][:2] + ((r0_, a0_),) + spec[i_][3:]
    print("underlay: %s を、%s の下へ延ばした（%d 画素）" % (ul_["layer"], "・".join(ul_.get("under", [])), n_fill_))


LAYER_OP_FUNCS["underlay"] = op_underlay
