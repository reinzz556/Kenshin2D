# -*- coding: utf-8 -*-
# layer_ops process "hat_parts": Pisahkan bagian gambar topi ke dalam layer lain
# Pelaksananya adalah build/s70_layer_ops.py (panggil dalam urutan layer_ops dari char.json). Berjalan di lokasi (global) dengan nama yang sama dengan tahapan lainnya (spec, CHAR, np, cv2, dll.).
# Sebelumnya merupakan loop terluar dari s85_layer_order.py (pada tahap 2 refactoring Unlimited, dibuat menjadi fungsi tanpa mengubah isinya. lanjutkan → kembali)

# ---------- Pisahkan bagian gambar topi menjadi beberapa lapisan (hat_parts di char.json. Kalau tidak ditulis jangan dikerjakan = sama seperti sebelumnya)
# [{"nama": nama lapisan, "kotak": [x0, y0, x1, y1], "potong": [x0, y0, x1, y1]}, ...] (3x piksel gambar)
# Sekalipun itu benda keras yang sama, gunakan untuk hal yang berbeda tergantung di mana benda itu tumpang tindih dengan rambut Anda (headphone: tali pengikat dan perlengkapan logam di bagian atas kepala Anda berada di atas rambut Anda, penutup telinga berada di depan rambut bagian luar dan di belakang helaian rambut di sisi wajah Anda).
# Buatlah bagian yang masuk ke dalam kotak tersebut menjadi lapisan tersendiri (jalurnya sama dengan topi = mesin bergerak pada bidang yang sama dan dengan rumus yang sama. Sambungan tempat dipisahkan tidak akan bergeser) dan letakkan tepat di bawah topi.
# Dari topi, keluarkan bagian yang akan dipotong (sama seperti kotak jika dihilangkan). Jika kotaknya lebih lebar dari potongannya, perbedaannya adalah gambar yang sama akan ada di kedua lapisan.
# (Kedua potongan tersebut dipindahkan menggunakan jaring terpisah, jadi jika Anda memotongnya dengan tepat, mungkin ada celah tipis di jahitannya.) Urutan penumpukan ditentukan oleh layer_order di bawah.
# Berikan nama lapisan yang terbagi ke mesin sebagai hatParts (ketinggian kubah topi ditentukan oleh rentang gabungan dari semua lapisan yang terbagi)
HAT_PARTS = []


def op_hat_parts(hp_, k_):
    names_ = [n_ for n_, *_ in spec]
    if LAYER_NAMES["hat"] not in names_ or spec[names_.index(LAYER_NAMES["hat"])][2] is None:
        print("hat_parts: 帽子のレイヤーが無いので、%s は分けません" % hp_.get("name"))
        return
    i_ = names_.index(LAYER_NAMES["hat"])
    r_, a_ = spec[i_][2]

    def hat_box_(b_):
        m_ = np.zeros(a_.shape, bool)
        m_[max(0, int(b_[1])):max(0, int(b_[3])), max(0, int(b_[0])):max(0, int(b_[2]))] = True
        return m_
    mb_ = hat_box_(hp_["box"])
    mc_ = hat_box_(hp_.get("cut", hp_["box"])) & mb_
    if not (a_ * mb_ > 0.5).any():
        print("hat_parts: %s の box に、帽子の絵がありません（範囲を確かめます）" % hp_["name"])
        return
    spec.insert(i_, (hp_["name"], spec[i_][1], (r_, a_ * mb_), False))
    spec[i_ + 1] = spec[i_ + 1][:2] + ((r_, a_ * ~mc_),) + spec[i_ + 1][3:]
    HAT_PARTS.append(hp_["name"])
    print("hat_parts: 帽子から %s を分けた（%d 画素。帽子から抜いた所 %d 画素）" % (hp_["name"], int((a_ * mb_ > 0.5).sum()), int((a_ * mc_ > 0.5).sum())))


LAYER_OP_FUNCS["hat_parts"] = op_hat_parts
