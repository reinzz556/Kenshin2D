# -*- coding: utf-8 -*-
# layer_ops process "joint_split": Pisahkan lengan dan kaki menjadi dua lapisan pada sambungan
# Pelaksananya adalah build/s70_layer_ops.py (panggil dalam urutan layer_ops dari char.json). Berjalan di lokasi (global) dengan nama yang sama dengan tahapan lainnya (spec, CHAR, np, cv2, dll.).
# Sebelumnya ini adalah loop terluar dari s70_layer_ops.py (pada tahap 2 refactoring Unlimited, saya menjadikannya fungsi tanpa mengubah isinya. lanjutkan → kembali)

# ---------- Bagilah lengan dan kaki menjadi dua lapisan pada bagian joint ({"op": "joint_split", ...} dari layer_ops di char.json, joint_split pada tulisan sebelumnya. Kalau tidak ditulis jangan = sama seperti sebelumnya)
# [{"from": "Lengan kiri", "atas": "Lengan atas kiri", "bawah": "Lengan bawah kiri", "potong": [[x, y], ...] (gambar 3x. Garis putus-putus dari kiri ke kanan. Di luar tepi, tingginya tetap di tepi),
# "tumpang tindih": piksel, "bulu": piksel, "lower_front": false}]
# Atur bagian di atas polyline ke atas, dan bagian di bawah ke bawah. Di bagian bawah, gambar asli dibiarkan tumpang tindih di atas garis poligonal (kelonggaran penyisipan sambungan. Tersembunyi di balik bagian atas.
# Sekalipun sambungannya tertekuk, celahnya tidak akan terbuka). Urutan susunnya bawah di belakang, atas di depan (terbalik dengan menyetel lower_front: true). Keduanya akan ditempatkan di lokasi yang sama dengan layer aslinya.
# Untuk bagian kaki, potong sesuai garis pergantian warna di atas lutut, dan untuk bagian lengan, potong sesuai garis manset di siku lengan, dan ujung potongannya akan menjadi garis gambar aslinya (usagi)
def op_joint_split(js_, k_):
    names_ = [n_ for n_, *_ in spec]
    if js_["from"] not in names_ or spec[names_.index(js_["from"])][2] is None:
        print("joint_split: %s はありません" % js_["from"]); return
    i_ = names_.index(js_["from"]); it_ = spec[i_]
    r_, a_ = it_[2]
    pts_ = sorted([(float(x), float(y)) for x, y in js_["cut"]])
    cy_ = np.interp(np.arange(a_.shape[1], dtype=np.float32), [p[0] for p in pts_], [p[1] for p in pts_])[None, :]
    yy_ = np.arange(a_.shape[0], dtype=np.float32)[:, None]
    fe_ = max(1.0, float(js_.get("feather", 3)))
    up_a_ = a_ * np.clip((cy_ - yy_) / fe_ + 0.5, 0, 1)
    lo_a_ = a_ * np.clip((yy_ - (cy_ - float(js_.get("overlap", 100)))) / fe_ + 0.5, 0, 1)
    up_ = (js_["upper"],) + it_[1:2] + ((r_, up_a_),) + it_[3:]
    lo_ = (js_["lower"],) + it_[1:2] + ((r_.copy(), lo_a_),) + it_[3:]
    spec[i_:i_ + 1] = [up_, lo_] if js_.get("lower_front") else [lo_, up_]
    if js_["from"] in EXTRA_NAMES:                       # Benda yang dipisahkan dari gambar tambahan yang digambar dapat digunakan sebagai benda getar (ekstra.fisika)
        EXTRA_NAMES.update([js_["upper"], js_["lower"]])
    print("joint_split: %s -> %s（奥）・%s（手前）" % (js_["from"], *( (js_["upper"], js_["lower"]) if js_.get("lower_front") else (js_["lower"], js_["upper"]))))


LAYER_OP_FUNCS["joint_split"] = op_joint_split
