# -*- coding: utf-8 -*-
# layer_ops process "layer_order": Menyusun ulang susunan lapisan
# Pelaksananya adalah build/s70_layer_ops.py (panggil dalam urutan layer_ops dari char.json). Berjalan di lokasi (global) dengan nama yang sama dengan tahapan lainnya (spec, CHAR, np, cv2, dll.).
# Sebelumnya merupakan loop terluar dari s85_layer_order.py (pada tahap 2 refactoring Unlimited, dibuat menjadi fungsi tanpa mengubah isinya. lanjutkan → kembali)

# ---------- Menyusun ulang susunan susunan layer ({"op": "layer_order", ...} dari layer_ops di char.json, layer_order pada format sebelumnya. Jika tidak ditulis jangan = sama seperti sebelumnya)
# [{"name": Layer yang akan dipindahkan, "under": Lawan}, {"name": Layer yang akan dipindahkan, "over": Lawan}, ...] (Lakukan sesuai urutan yang tertulis. under = tepat di bawah lawan, over = tepat di atas lawan)
# Urutan penumpukan jumbai ditentukan oleh alat dan gambar. Hindari benda keras yang menembus rambut Anda (seperti pangkal poni tengah yang tergantung di atas pita headphone).
# Lihatlah gambar referensi yang tumpang tindih dan putuskan di sini. Nama rumpunnya bisa dilihat di hairClumps di model.json atau nama di layer di hair.front/back di char.json (yang tumpang tindih adalah hair/layers/_layers_overlay.png)
def op_layer_order(mv_, k_):
    names_ = [n_ for n_, *_ in spec]
    tgt_ = mv_.get("under") or mv_.get("over")
    if mv_.get("name") not in names_ or tgt_ not in names_ or mv_.get("name") == tgt_:
        print("layer_order: %s は動かしません（%s が、モデルにありません。名前を確かめます）" % (mv_.get("name"), " と ".join(n_ for n_ in (mv_.get("name"), tgt_) if n_ not in names_) or tgt_))
        return
    it_ = spec.pop(names_.index(mv_["name"]))
    j_ = [n_ for n_, *_ in spec].index(tgt_)
    spec.insert(j_ if mv_.get("under") else j_ + 1, it_)
    print("layer_order: %s を、%s のすぐ%sへ移しました" % (mv_["name"], tgt_, "下" if mv_.get("under") else "上"))


LAYER_OP_FUNCS["layer_order"] = op_layer_order
