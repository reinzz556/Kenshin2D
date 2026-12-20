# -*- coding: utf-8 -*-
# layer_ops process "layer_cut_top": Hapus bagian atas layer
# Pelaksananya adalah build/s70_layer_ops.py (panggil dalam urutan layer_ops dari char.json). Berjalan di lokasi (global) dengan nama yang sama dengan tahapan lainnya (spec, CHAR, np, cv2, dll.).
# Sebelumnya merupakan loop terluar dari s85_layer_order.py (pada tahap 2 refactoring Unlimited, dibuat menjadi fungsi tanpa mengubah isinya. lanjutkan → kembali)

# ---------- Hapus bagian atas layer ({"op": "layer_cut_top", ...} dari layer_ops di char.json, layer_cut_top pada format sebelumnya. Jika tidak ditulis jangan = sama seperti sebelumnya)
# [{"layer": "outline base", "y": 3 kali gambar y, "feather": piksel}]: Jadikan area di atas ketinggian tersebut transparan (batasnya diburamkan dengan bulu).
# Saat aku melihat ke bawah, garis kulit di atas kepalaku yang selalu tersembunyi oleh rambutku, terlihat seperti garis merah dari atas rambut di atas kepalaku (usagi)
def op_layer_cut_top(ct_, k_):
    names_ = [n_ for n_, *_ in spec]
    if ct_["layer"] not in names_ or spec[names_.index(ct_["layer"])][2] is None:
        print("layer_cut_top: %s はありません" % ct_["layer"]); return
    j_ = names_.index(ct_["layer"])
    cr_, ca_ = spec[j_][2]
    ramp_ = np.clip((np.arange(ca_.shape[0], dtype=np.float32) - float(ct_["y"])) / max(1.0, float(ct_.get("feather", 20))), 0, 1)[:, None]
    spec[j_] = spec[j_][:2] + ((cr_, ca_ * ramp_),) + spec[j_][3:]
    print("layer_cut_top: %s の y %d より上を消した" % (ct_["layer"], ct_["y"]))


LAYER_OP_FUNCS["layer_cut_top"] = op_layer_cut_top
