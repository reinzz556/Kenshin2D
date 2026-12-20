# -*- coding: utf-8 -*-
# tahap build2.py: Gambar tambahan (lapisan ekstra)
# build2.py dijalankan secara berurutan di lokasi bernama sama (global) dengan tahapan lainnya (tidak berjalan secara independen di sini).
# Awalnya baris 1262 hingga 1413 dari build2.py (dipisahkan pada tahap 1 dari refactoring Tanpa Batas tanpa mengubah gaya penulisan)

# ---------- Gambar tambahan seperti objek yang bergetar (lapisan tambahan char.json. Gambar dibuat oleh pipeline.py tempatkan sebagai <名前>_placed.png)
# {"nama": nama lapisan, "pekerjaan": nomor, "ganti": nama lapisan yang akan diganti, "jalur": jalur (sama dengan lapisan yang akan diganti jika dihilangkan)}
# Tempatkan item dengan penggantian yang sama sesuai urutan penulisannya (dari bawah ke atas) pada lapisan yang ingin Anda ganti. Jika satu gambar saja hilang, set tersebut tidak akan diganti.
EXTRAS = CHAR.get("extras") or {}
EXTRA_NAMES = set()


def clip_x_(a_, e_):
    """extras.layers の "clip_x": [x0, x1]（3 倍の絵の x。書かなければ切らない = 前と同じ）: その範囲の外を透明にする。
    1 枚に描かせた両脚を、体のまん中の線で、左右別々のレイヤー（脚左・脚右）に分ける。右だけ、左を返した絵（"mirror"）から取れば、左右対称になる"""
    cx_ = e_.get("clip_x")
    if not cx_:
        return a_
    a_ = a_.copy(); a_[:, :max(0, int(cx_[0]))] = 0; a_[:, max(0, int(cx_[1])):] = 0
    return a_

if os.environ.get("EXTRAS_DIR"):
    groups = {}
    for e_ in EXTRAS.get("layers", []):
        if e_.get("replace"):
            groups.setdefault(e_["replace"], []).append(e_)
    for rep_, es_ in groups.items():
        # Jika extras.jobs belum memiliki nomor tersebut (ketika "dump": true dan hanya sampel yang diekspor terlebih dahulu), diperlakukan seolah-olah tidak ada gambar (tidak berhenti)
        files_ = [os.path.join(os.environ["EXTRAS_DIR"], (EXTRAS.get("jobs", {}).get(e_["job"]) or {}).get("out", "_no_job_%s" % e_["job"]) + "_placed.png") for e_ in es_]
        names_ = [n_ for n_, *_ in spec]
        # "dump": Ekspor lapisan sebelum penggantian ke folder kerja dengan ukuran yang sama dengan gambar tiga kali (_orig_<番号>_3x.png).
        # Untuk membuat sampel. Gambar asli berisi benda-benda di lapisan lain (seperti gambar leher di badan), dan jika Anda menggunakannya sebagai sampel, gambar itu juga akan disertakan dalam gambar yang Anda gambar.
        for e_ in es_:
            if e_.get("dump") and rep_ in names_ and spec[names_.index(rep_)][2] is not None and e_["name"] not in EXTRA_NAMES:
                cv2.imwrite(os.path.join(os.environ["EXTRAS_DIR"], "_orig_%s_3x.png" % e_["job"]), rgba(*spec[names_.index(rep_)][2]))
                print("extras: %s を _orig_%s_3x.png に書き出しました（見本のもと）" % (rep_, e_["job"]))
        if rep_ not in names_ or not all(os.path.isfile(f_) for f_ in files_):
            print("extras: %s は置き換えません（絵が足りないか、レイヤーがありません）" % rep_)
            continue
        i_ = names_.index(rep_)
        path_ = spec[i_][1]
        new_ = []
        for e_, f_ in zip(es_, files_):
            r_, a_ = load(f_)
            a_[a_ < 0.03] = 0
            a_ = clip_x_(a_, e_)
            if rep_ == "シャツ":
                r_, a_ = cut_neck_slivers(r_, a_, e_["name"])  # Bahkan pada gambar yang badannya digambar ulang, masih ada potongan garis leher (neck_clean di char.json)
            new_.append((e_["name"], e_.get("path", path_), (r_, a_), False))
            EXTRA_NAMES.add(e_["name"])
        spec[i_:i_ + 1] = new_
        print("extras: %s -> %s" % (rep_, " ".join(n_ for n_, *_ in new_)))
    # "setelah": Tambahkan langsung di atas lapisan yang ditentukan tanpa menggantinya (hal-hal yang digambar secara terpisah, seperti ahoge, yang tidak disertakan dalam lapisan asli)
    # {"nama": nama lapisan, "pekerjaan": nomor, "setelah": nama lapisan ke lapisan di atasnya, "jalur": jalur (sama dengan lapisan jika dihilangkan),
    # "cut_from": [Nama lapisan...] (Potong bentuk gambar dari lapisan yang terdaftar. Misalnya, salinan ahoge yang tersisa di pangkal rambut. Saat Anda menggoyangkannya, Anda dapat melihat salinan tidak bergerak di bawah)}
    for e_ in EXTRAS.get("layers", []):
        if not e_.get("after"):
            continue
        f_ = os.path.join(os.environ["EXTRAS_DIR"], (EXTRAS.get("jobs", {}).get(e_["job"]) or {}).get("out", "_no_job_%s" % e_["job"]) + "_placed.png")
        names_ = [n_ for n_, *_ in spec]
        if e_["after"] not in names_ or not os.path.isfile(f_):
            print("extras: %s は足しません（絵が無いか、レイヤーがありません）" % e_["name"])
            continue
        i_ = names_.index(e_["after"])
        r_, a_ = load(f_)
        a_[a_ < 0.03] = 0
        a_ = clip_x_(a_, e_)
        for c_ in e_.get("cut_from", []):
            if c_ in names_ and spec[names_.index(c_)][2] is not None:
                j_ = names_.index(c_)
                cr_, ca_ = spec[j_][2]
                spec[j_] = spec[j_][:2] + ((cr_, ca_ * (1 - np.clip(soft(cv2.dilate((a_ > 0.3).astype(np.uint8), ell(9)), 1.5), 0, 1))),) + spec[j_][3:]
        # "behind": {"box": [x0, y0, x1, y1], "cut": [x0, y0, x1, y1]} (persentase bagian gambar yang buram di dalam kotak. Kalau tidak ditulis jangan dipisahkan = sama seperti sebelumnya).
        # Buatlah bagian gambar yang akan masuk ke dalam kotak menjadi layer terpisah "<名前> back" dan letakkan "tepat di bawah" layer "after". Dari lapisan asli (tepat di atas), hilangkan bagian yang akan dipotong.
        # Cincin yang melewati daun telinga (tindik): Jika Anda meletakkan ujung cincin di bawah telinga dan ujung depan di atas telinga, cincin akan terlihat melewati daun telinga. Saat Anda memasang seluruh cincin di telinga Anda,
        # Sebuah cincin muncul tersangkut di depan daun telinga (chiwa).
        # Potong hanya bagian kotak yang tersembunyi oleh lapisan "setelah" (telinga) (sama seperti kotak jika dihilangkan). Kalau kotaknya lebih lebar dari potongannya, bedanya
        # Gambar yang sama muncul di bagian belakang dan depan. Ketika saya memotong kedua bagian tersebut tepat di tempat yang dapat saya lihat, muncul garis tipis di jahitannya (karena kedua bagian tersebut diperbesar/diperkecil secara terpisah).
        if e_.get("behind"):
            ysb_, xsb_ = np.where(a_ > 0.5)
            if len(ysb_):
                bx0_, by0_, bw_, bh_ = int(xsb_.min()), int(ysb_.min()), int(xsb_.max() - xsb_.min() + 1), int(ysb_.max() - ysb_.min() + 1)
                bh_spec_ = e_["behind"] if isinstance(e_["behind"], dict) else {"box": e_["behind"]}

                def frac_mask_(f_):
                    m_ = np.zeros(a_.shape, bool)
                    m_[max(0, int(round(by0_ + float(f_[1]) * bh_))):int(round(by0_ + float(f_[3]) * bh_)), max(0, int(round(bx0_ + float(f_[0]) * bw_))):int(round(bx0_ + float(f_[2]) * bw_))] = True
                    return m_
                mb_ = frac_mask_(bh_spec_["box"])
                mc_ = frac_mask_(bh_spec_.get("cut", bh_spec_["box"])) & mb_
                spec.insert(i_, (e_["name"] + "奥", e_.get("path", spec[i_][1]), (r_, a_ * mb_), False))
                EXTRA_NAMES.add(e_["name"] + "奥")
                print("extras: %s の下に %s（%d 画素。手前から抜いた所 %d 画素）" % (e_["after"], e_["name"] + "奥", int((a_ * mb_ > 0.5).sum()), int((a_ * mc_ > 0.5).sum())))
                a_ = a_ * ~mc_
                i_ += 1
        spec.insert(i_ + 1, (e_["name"], e_.get("path", spec[i_][1]), (r_, a_), False))
        EXTRA_NAMES.add(e_["name"])
        print("extras: %s の上に %s" % (e_["after"], e_["name"]))
    # "sebelum": Tambahkan tepat di bawah lapisan yang ditentukan tanpa menggantinya (tidak melakukan apa pun jika tidak ditulis = sama seperti sebelumnya).
    # {"nama": Nama lapisan, "pekerjaan": Nomor, "sebelum": Nama lapisan di bawahnya, "jalur": Jalur (sama dengan lapisan itu jika dihilangkan)}
    # Ibarat sayap di punggung, letaknya lebih jauh ke belakang dibandingkan rambut belakang (“rambut punggung 2” paling bawah, tempatnya digantikan oleh lapisan/jumbai rambut pada tahap rambut).
    # Pergerakannya ditentukan oleh jalurnya (sayap adalah “tubuh bagian atas”. Jika tidak ditulis maka pergerakan kepala akan sama dengan rambut belakang). Jika Anda menulis hal yang sama sebelumnya beberapa kali, maka akan disusun sesuai urutan penulisannya (dari bawah ke atas).
    for e_ in EXTRAS.get("layers", []):
        if not e_.get("before") or e_.get("after"):
            continue
        f_ = os.path.join(os.environ["EXTRAS_DIR"], (EXTRAS.get("jobs", {}).get(e_["job"]) or {}).get("out", "_no_job_%s" % e_["job"]) + "_placed.png")
        names_ = [n_ for n_, *_ in spec]
        if e_["before"] not in names_ or not os.path.isfile(f_):
            print("extras: %s は足しません（絵が無いか、レイヤーがありません）" % e_["name"])
            continue
        i_ = names_.index(e_["before"])
        r_, a_ = load(f_)
        a_[a_ < 0.03] = 0
        a_ = clip_x_(a_, e_)
        spec.insert(i_, (e_["name"], e_.get("path", spec[i_][1]), (r_, a_), False))
        EXTRA_NAMES.add(e_["name"])
        print("extras: %s の下に %s" % (e_["before"], e_["name"]))

# neck_fit di char.json: {"y": row, "x": [kiri, kanan]} (piksel gambar 3x; jika tidak ditulis jangan = sama seperti sebelumnya)
# Gambar leher diperluas dan dikontrak hanya secara horizontal, dan tepi kiri dan kanan garis tersebut (di luar garis luar) sejajar dengan tepi leher gambar referensi (01_base_nohair).
# Leher pada gambar (11) yang digambar dari leher ke bawah boleh digambar lebih tipis dari standar atau digeser ke samping (kurage02: Tepi kanan bagian dalam berukuran 35 hingga 42 piksel. Ujung dagu dari tengah leher.
# (Dagunya menonjol dari lehernya hanya ketika dia menoleh ke kanan.) y adalah garis yang hanya memperlihatkan leher di bawah dagu dan di atas kerah. x adalah tepi kiri dan kanan leher untuk baris tersebut pada gambar referensi.
# Pada gambar badan (baju) terdapat lubang berbentuk leher yang merupakan tempat leher dulu, jadi lebarkan lubang tersebut agar sesuai dengan bentuk leher yang melebar (tarik bagian samping leher pada bagian belakang kerah).
# Jangan menghilangkan beberapa piksel di bagian bawah leher (dekat garis tepi atas kerah depan).
nf_ = CHAR.get("neck_fit")
if nf_ and NECK_MASK is not None:
    names_ = [n_ for n_, *_ in spec]
    row_ = np.where(NECK_MASK[int(nf_["y"])])[0]
    if "首" in names_ and len(row_):
        x0_, x1_ = float(row_.min()), float(row_.max())
        t0_, t1_ = float(nf_["x"][0]), float(nf_["x"][1])
        sx_ = (t1_ - t0_) / max(x1_ - x0_, 1.0)
        M_ = np.float32([[sx_, 0, t0_ - sx_ * x0_], [0, 1, 0]])
        iN_ = names_.index("首")
        nr_, na_ = spec[iN_][2]
        wa_ = cv2.warpAffine(na_.astype(np.float32), M_, (Ww, Hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        wr_ = cv2.warpAffine(nr_.astype(np.float32), M_, (Ww, Hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        spec[iN_] = (spec[iN_][0], spec[iN_][1], (wr_, wa_)) + tuple(spec[iN_][3:])
        old_ = NECK_MASK
        NECK_MASK = cv2.warpAffine(old_.astype(np.uint8), M_, (Ww, Hh), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0) > 0
        # Memperbesar lubang badan: Tarik pita leher kiri dan kanan (dari sedikit ke dalam ujung depan hingga sedikit keluar dari ujung baru) dari gambar badan.
        # Tepi bawah obi harus diangkat keluar dari ketinggian tepi bawah lubang sebelumnya (garis tepi atas kerah depan).
        # Naik ke luar. Ketika saya menarik garis lurus, saya menghilangkan 8 piksel garis hitam di tepinya. neck_fit rise: 1 piksel Piksel yang akan dinaikkan setiap kali Anda keluar. Standarnya 0,5).
        # Jika ditarik keluar persis dengan bentuk leher yang terbentang, kulit yang terlihat pada celah kerah akan bergeser ke samping, sehingga akan tercipta lubang di kerah depan.
        cut_ = np.zeros((Hh, Ww), bool)
        rise_ = float(nf_.get("rise", 0.5))
        for side_, xe_, te_ in ((-1, x0_, t0_), (1, x1_, t1_)):
            bs_ = [int(np.where(old_[:, x_])[0].max()) for x_ in (int(round(xe_ - side_ * d_)) for d_ in range(6, 22, 3)) if old_[:, x_].any()]
            if not bs_:
                continue
            be_ = float(np.median(bs_))
            xa_, xb_ = sorted((int(round(xe_ - side_ * 5)), int(round(te_ + side_ * 3))))
            for x_ in range(max(xa_, 0), min(xb_, Ww - 1) + 1):
                c_ = np.where(NECK_MASK[:, int(np.clip(x_, min(t0_, t1_) + 2, max(t0_, t1_) - 2))])[0]
                if len(c_):
                    cut_[c_.min():max(int(be_ - 2 - rise_ * max(0.0, (x_ - xe_) * side_)), c_.min()), x_] = True
        n_cut_ = 0
        for i_ in range(len(spec)):
            if spec[i_][0] == "シャツ" and spec[i_][2] is not None:
                r_, a_ = spec[i_][2]
                n_cut_ += int((cut_ & (a_ > 0.5)).sum())
                spec[i_] = (spec[i_][0], spec[i_][1], (r_, a_ * (1 - soft(cut_, 0.8)))) + tuple(spec[i_][3:])
        print("neck_fit: 首を横へ %.3f 倍（%d〜%d → %d〜%d）。体の絵から抜いた画素 %d" % (sx_, x0_, x1_, t0_, t1_, n_cut_))
    else:
        print("neck_fit: しません（首のレイヤーが無いか、指定の行に、首がありません）")

# Tempatkan bagian belakang kerah di bawah leher (neck_clean di char.json. Buat setelah body image ditentukan).
# neck_back char.json: Gunakan hanya ini (perbaikan lain pada neck_clean adalah untuk gambar dengan garis tepi coklat kemerahan, dan tidak dapat digunakan untuk karakter dengan pakaian berwarna merah, kulit, atau krem.
# Untuk karakter dengan pita atau kerah yang melingkari bagian belakang leher, saat Anda memiringkan kepala, akan ada celah antara leher dan ujung potongan pita, sehingga latar belakang dan rambut belakang terlihat keluar.)
if (CHAR.get("neck_clean") or CHAR.get("neck_back")) and NECK_MASK is not None:
    names_ = [n_ for n_, *_ in spec]
    if "シャツ" in names_ and "首" in names_ and spec[names_.index("シャツ")][2] is not None:
        cb_ = collar_back(*spec[names_.index("シャツ")][2])
        if cb_ is not None:
            spec.insert(names_.index("首"), ("えり裏", "上半身", cb_, False))
