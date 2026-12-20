# -*- coding: utf-8 -*-
# tahap build2.py: Masukkan rambut yang dibagi menjadi beberapa lapisan yang tumpang tindih (hair_locks.json di hairlayers.py) ke dalam susunan lapisan
# build2.py dijalankan secara berurutan di lokasi bernama sama (global) dengan tahapan lainnya (tidak berjalan secara independen di sini).
# Awalnya baris 1970 hingga 2095 dari build2.py (dipisahkan dalam tahap 1 dari refactoring Tanpa Batas tanpa mengubah gaya penulisan)

LOCK_META = {}
CLUMP_ = False      # Ada lapisan rambut yang tumpang tindih (s99_model.py menuliskan hairClumps untuk mengetahui bagaimana gumpalan tersebut bergoyang)
if os.environ.get("HAIR_LOCKS") and os.path.isfile(os.environ["HAIR_LOCKS"]):
    man_ = json.load(open(os.environ["HAIR_LOCKS"], encoding="utf-8"))
    hd_ = os.path.dirname(os.environ["HAIR_LOCKS"])
    sp_ = lambda e_: Sparse(os.path.join(hd_, e_["file"]), e_["x"], e_["y"])
    names_ = [n_ for n_, *_ in spec]
    # depan/belakang: Daftar lapisan (jumbai). front_base: Basis depan (masih menempel di kepala). back_cap: Pangkalan belakang (tengkuk).
    # 1 rumpun rambut = 1 lapisan rambut dan ekspor rambut yang terbuat dari rumpun (hairlocks.py/hairclumps.py) telah dihapus pada langkah 4.
    CLUMP_ = bool(man_.get("front") or man_.get("back"))
    if man_.get("back"):
        new_ = []
        if man_.get("back_cap"):
            new_.append(("後頭部", "後ろ髪", sp_(man_["back_cap"]), False))
        new_ += [(e_["name"], "後ろ髪", sp_(e_), False) for e_ in man_["back"]]
        i_ = names_.index("後ろ髪2")
        spec[i_:i_ + 1] = new_
    if man_.get("front"):
        names_ = [n_ for n_, *_ in spec]
        i_ = names_.index("前髪2")
        fr_ = [sp_(e_) for e_ in man_["front"]]
        new_ = []
        if man_.get("front_base"):
            fb_ = sp_(man_["front_base"])
            # hair_base_trim dari char.json (nilai awal format2 {"keep": 0.25, "fade": 0.45, "reach": 0.12, "soft": 0.03}. Jika tidak ditulis/null, sama seperti sebelumnya):
            # Bagian pangkal depan (rambut di bawah rambut yang tidak bergerak saat menempel di kepala) yang tertutup seluruhnya oleh rambut ketika sedang istirahat, tidak boleh terlihat sobek meskipun rambut bergoyang.
            # 1. Erase : Dekat dengan kulit dahi (kulit wajah yang terlihat saat berdiri diam) (jangkauan; perbandingan tinggi wajah) dan jauh dari akar rambut (dari akar 0 sampai ujung 1 rambut).
            # (Simpan sisa sampai disimpan, hapus setelah pudar). Saat rambutnya digeser, pangkal di bawah rambut tampak seperti coretan warna rambut di dahi (kuro).
            # Jangan menghapus area yang jauh dari dahi, seperti bagian atas kepala dan pangkal tanduk (area gelap pada akar tanduk dan rambut punggung terlihat dari bawah.akuma)
            # 2. Blur: Tipiskan secara halus bentuk area yang akan dihapus dan potongan asli pada alasnya (tanda hapus/hair_base_clip_gaps) hanya pada area yang tersembunyi.
            # (lembut. Aplikasikan lebar ini secara bertahap dari tepi rumbai). Ketika bagian yang keras dipotong diguncang dengan keras, tampak seperti bekas sobek (semua karakter)
            # Bagian yang terlihat melalui celah jumbai tidak akan diubah, sehingga gambar yang dihentikan tidak akan berubah.
            HBT_ = CHAR.get("hair_base_trim")
            if isinstance(HBT_, dict):
                k0_, k1_ = float(HBT_.get("keep", 0.25)), float(HBT_.get("fade", 0.45))
                rch_, sft_ = float(HBT_.get("reach", 0.12)) * Hf, max(float(HBT_.get("soft", 0.03)) * Hf, 2.0)
                cov_ = np.zeros((Hh, Ww), np.float32)
                keep_ = np.zeros((Hh, Ww), np.float32)
                for e_, f_ in zip(man_["front"], fr_):
                    h_, w_ = f_.a.shape
                    x0_, y0_ = max(f_.x, 0), max(f_.y, 0)
                    x1_, y1_ = min(f_.x + w_, Ww), min(f_.y + h_, Hh)
                    if x1_ <= x0_ or y1_ <= y0_:
                        continue
                    ac_ = f_.a[y0_ - f_.y:y1_ - f_.y, x0_ - f_.x:x1_ - f_.x]
                    (rx_, ry_), (tx_, ty_) = e_["root"], e_["tip"]
                    ln_ = max(np.hypot(tx_ - rx_, ty_ - ry_), 1.0)
                    yy_, xx_ = np.mgrid[y0_:y1_, x0_:x1_].astype(np.float32)
                    t_ = ((xx_ - rx_) * (tx_ - rx_) + (yy_ - ry_) * (ty_ - ry_)) / (ln_ * ln_)
                    kk_ = np.clip((k1_ - t_) / max(k1_ - k0_, 1e-3), 0, 1) * (ac_ > 0.98)
                    keep_[y0_:y1_, x0_:x1_] = np.maximum(keep_[y0_:y1_, x0_:x1_], kk_)
                    cov_[y0_:y1_, x0_:x1_] = np.maximum(cov_[y0_:y1_, x0_:x1_], ac_)
                fa_ = fb_.full_alpha()
                # Kulit dahi : Bagian wajah (dasar kontur) yang tidak tersembunyi oleh rambut depan (jumbai/pangkal) dalam keadaan diam.
                nm_ = [n_ for n_, *_ in spec]
                ha_ = spec[nm_.index("輪郭ベース")][2][1] if "輪郭ベース" in nm_ and isinstance(spec[nm_.index("輪郭ベース")][2], tuple) else None
                if ha_ is not None:
                    skin_ = ((ha_ > 0.5) & (np.maximum(cov_, fa_) < 0.5)).astype(np.uint8)
                    dsk_ = cv2.distanceTransform(1 - skin_, cv2.DIST_L2, 5)
                    allow_ = np.clip((rch_ - dsk_) / max(0.4 * rch_, 1.0), 0, 1)
                else:
                    allow_ = np.ones((Hh, Ww), np.float32)
                hid_ = (cov_ > 0.98).astype(np.uint8)
                din_ = cv2.distanceTransform(hid_, cv2.DIST_L2, 5)
                ramp_ = np.clip(din_ / sft_, 0, 1)                      # Terapkan efek secara bertahap dari tepi rumbai (batas antara bagian yang terlihat)
                cut_ = cv2.GaussianBlur((1 - keep_) * allow_, (0, 0), 0.5 * sft_) * ramp_
                asf_ = cv2.GaussianBlur(fa_, (0, 0), 0.25 * sft_)        # Bentuk yang mengaburkan potongan aslinya
                fa2_ = (fa_ * (1 - ramp_) + np.minimum(fa_, asf_) * ramp_) * (1 - cut_)
                h_, w_ = fb_.a.shape
                x0_, y0_ = max(fb_.x, 0), max(fb_.y, 0)
                x1_, y1_ = min(fb_.x + w_, Ww), min(fb_.y + h_, Hh)
                fb_.a = fb_.a.copy()
                fb_.a[y0_ - fb_.y:y1_ - fb_.y, x0_ - fb_.x:x1_ - fb_.x] = fa2_[y0_:y1_, x0_:x1_]
                # 3. Cocokkan warna : Atur warna alas yang tersembunyi dengan warna rumbai di atas (warna buram). Bagian dasarnya memiliki warna rambut yang berbeda dari rambut di atas.
                # (kuro: rambut hitam di bawah rambut pirang) Garis hitam mengintip dari sela-sela rambut.
                cc_ = np.zeros((y1_ - y0_, x1_ - x0_, 3), np.float32)
                ca_ = np.zeros((y1_ - y0_, x1_ - x0_), np.float32)
                for f_ in fr_:
                    hh_, ww_ = f_.a.shape
                    gx0_, gy0_ = max(f_.x, x0_), max(f_.y, y0_)
                    gx1_, gy1_ = min(f_.x + ww_, x1_), min(f_.y + hh_, y1_)
                    if gx1_ <= gx0_ or gy1_ <= gy0_:
                        continue
                    a_ = f_.a[gy0_ - f_.y:gy1_ - f_.y, gx0_ - f_.x:gx1_ - f_.x][..., None]
                    sl_ = (slice(gy0_ - y0_, gy1_ - y0_), slice(gx0_ - x0_, gx1_ - x0_))
                    cc_[sl_] = cc_[sl_] * (1 - a_) + f_.rgb[gy0_ - f_.y:gy1_ - f_.y, gx0_ - f_.x:gx1_ - f_.x] * a_
                    ca_[sl_] = ca_[sl_] + a_[..., 0] * (1 - ca_[sl_])
                sg2_ = 0.2 * sft_                                       # Keburamannya kecil (jika besar, akan kabur menjadi abu-abu di tepi jumbai dengan warna berbeda)
                cb_ = cv2.GaussianBlur(cc_, (0, 0), sg2_) / np.maximum(cv2.GaussianBlur(ca_, (0, 0), sg2_), 1e-4)[..., None]
                wc_ = np.clip(din_[y0_:y1_, x0_:x1_] / max(0.15 * sft_, 1.0), 0, 1)[..., None]   # Cocokkan warna tepat di tepi rumbai (lebarnya lebih sempit daripada menghapus/memburamkan)
                fb_.rgb = fb_.rgb.copy()
                sub_ = fb_.rgb[y0_ - fb_.y:y1_ - fb_.y, x0_ - fb_.x:x1_ - fb_.x]
                sub_[:] = sub_ * (1 - wc_) + np.clip(cb_, 0, 255) * wc_
                del cov_, keep_, fa_, hid_, din_, ramp_, cut_, asf_, fa2_, allow_, cc_, ca_, cb_
            new_.append((man_["front_base"]["name"], "頭/前髪", fb_, False))
        new_ += [(e_["name"], "頭/前髪", f_, False) for e_, f_ in zip(man_["front"], fr_)]
        spec[i_:i_ + 4] = new_                                  # Ganti poni 2, poni 6, poni 7, poni 1
        # Bayangan poni dibuat ulang dengan menumpuk semua helai poni (helai rambut di atas mata).
        ba_ = np.zeros((Hh, Ww), np.float32)
        for e_, f_ in zip(man_["front"], fr_):
            if e_["g"] == "bangs":
                ba_ = np.maximum(ba_, f_.full_alpha())
        shad = cv2.GaussianBlur(cv2.warpAffine(ba_, np.float32([[1, 0, 0], [0, 1, 0.022 * Hf]]), (Ww, Hh)), (0, 0), 0.004 * Hf)
        names_ = [n_ for n_, *_ in spec]
        j_ = names_.index("前髪1影")
        spec[j_] = spec[j_][:2] + ((shadow_rgb, shad * 0.9),) + spec[j_][3:]
        # "split" bang_shadow di char.json: true (nilai awal format2. Jika tidak ditulis/salah, sama seperti sebelumnya): Bagilah bayangan menjadi beberapa lapisan untuk setiap jumbai poni (poni shadow_<房の名前>).
        # Mesin menggerakkan masing-masing berkas dengan gerakan yang sama seperti berkas berkas yang menghasilkan bayangan (jika dibiarkan, bayangan bergerak seperti pelat dengan pegas tunggal; seiring berkas berkas bergerak menjauh,
        # Hanya bayangan yang muncul di antara jumbai dan pada kulit di ujung jumbai). Jika tumpang tindih, maka dibagi berdasarkan kepadatan bayangan untuk setiap cluster (pangkat keempat dari bentuk buram).
        # Atur nilainya agar saat gambar dihentikan akan terlihat sama dengan gambar sebelumnya sebelum dipisahkan, sehingga hasil penumpukannya dari bawah akan menjadi kegelapan pada gambar tunggal tersebut.
        BSS_ = CHAR.get("bang_shadow") or {}
        bo_ = float(spec[j_][4].get("opacity", 0.75)) if len(spec[j_]) > 4 else 1.0
        if BSS_.get("split") and bo_ > 0:
            dy_, sg_ = 0.022 * Hf, 0.004 * Hf
            pad_ = int(np.ceil(dy_ + 4 * sg_)) + 2
            pcs_, den_ = [], np.zeros((Hh, Ww), np.float32)
            for e_, f_ in zip(man_["front"], fr_):
                if e_["g"] != "bangs":
                    continue
                h_, w_ = f_.a.shape
                x0_, y0_ = max(f_.x - pad_, 0), max(f_.y - pad_, 0)
                x1_, y1_ = min(f_.x + w_ + pad_, Ww), min(f_.y + h_ + pad_, Hh)
                if x1_ <= x0_ or y1_ <= y0_:
                    continue
                loc_ = np.zeros((y1_ - y0_, x1_ - x0_), np.float32)
                sx0_, sy0_ = max(f_.x, 0), max(f_.y, 0)
                sx1_, sy1_ = min(f_.x + w_, Ww), min(f_.y + h_, Hh)
                loc_[sy0_ - y0_:sy1_ - y0_, sx0_ - x0_:sx1_ - x0_] = f_.a[sy0_ - f_.y:sy1_ - f_.y, sx0_ - f_.x:sx1_ - f_.x]
                b_ = cv2.GaussianBlur(cv2.warpAffine(loc_, np.float32([[1, 0, 0], [0, 1, dy_]]), (loc_.shape[1], loc_.shape[0])), (0, 0), sg_)
                w4_ = b_ ** 4
                den_[y0_:y1_, x0_:x1_] += w4_
                pcs_.append((e_["name"], w4_, x0_, y0_))
            if pcs_:
                s09_, cum_, new_ = shad * 0.9, np.zeros((Hh, Ww), np.float32), []
                for nm_, w4_, x0_, y0_ in pcs_:
                    h_, w_ = w4_.shape
                    sl_ = (slice(y0_, y0_ + h_), slice(x0_, x0_ + w_))
                    d_ = den_[sl_]
                    wk_ = np.where(d_ > 0, w4_ / np.maximum(d_, 1e-20), 0).astype(np.float32)
                    a_prev_ = bo_ * s09_[sl_] * cum_[sl_]
                    cum_[sl_] += wk_
                    a_now_ = bo_ * s09_[sl_] * cum_[sl_]
                    pa_ = np.clip((a_now_ - a_prev_) / (bo_ * np.maximum(1 - a_prev_, 1e-6)), 0, 1).astype(np.float32)
                    if pa_.max() < 0.002:
                        continue
                    sp_s_ = Sparse.__new__(Sparse)
                    sp_s_.rgb = np.empty((h_, w_, 3), np.float32); sp_s_.rgb[:] = shadow_rgb[0, 0]
                    sp_s_.a, sp_s_.x, sp_s_.y = pa_, x0_, y0_
                    new_.append(("前髪影_" + nm_, spec[j_][1], sp_s_) + tuple(spec[j_][3:]))
                spec[j_:j_ + 1] = new_
                print("前髪の影を、房ごとの %d 枚に分けました（bang_shadow の split）" % len(new_))
    # "under" di extras.layers: Pindahkan gambar tambahan ke "tepat di bawah" layer setelah diganti dengan rumbai (misalnya rumbai anterior 08) (jika tidak ditulis, akan tetap berada di lokasi ditaruhnya "setelah" = sama seperti sebelumnya).
    # "after": Gambar yang ditambah dengan "poni 1" akan berada di atas semua helai rambut sebelumnya. Ketika rambut tumbuh dari dalam, seperti ahoge, ujung akar yang terpotong tampak berada di atas rambut.
    # Tuliskan nama berkas yang menutupi akar (seperti lingkaran) dan letakkan di bawahnya. Nama layer adalah nama hair.front.layers di char.json (tumpang tindihnya adalah hair/layers/_layers_overlay.png)
    for e_ in (CHAR.get("extras") or {}).get("layers", []):
        if e_.get("under"):
            names_ = [n_ for n_, *_ in spec]
            if e_["name"] in names_ and e_["under"] in names_:
                it_ = spec.pop(names_.index(e_["name"]))
                spec.insert([n_ for n_, *_ in spec].index(e_["under"]), it_)
                print("extras: %s を、%s のすぐ下へ移しました" % (e_["name"], e_["under"]))
            elif e_["name"] in names_:
                print("extras: %s の under（%s）は、モデルにありません（房の名前を確かめます）" % (e_["name"], e_["under"]))
    for e_ in man_.get("front", []) + man_.get("back", []):
        LOCK_META[e_["name"]] = {"g": e_["g"], "d": e_.get("d", 0), "shared": bool(e_.get("shared")),
                                 "root": [round(ox + S * e_["root"][0], 1), round(oy + S * e_["root"][1], 1)],
                                 "tip": [round(ox + S * e_["tip"][0], 1), round(oy + S * e_["tip"][1], 1)]}
        if isinstance(e_.get("wrap"), (int, float)):
            LOCK_META[e_["name"]]["wrap"] = float(e_["wrap"])   # hairWrap per jumbai (lapisan "bungkus" di hairlayers.py; jika tidak ditulis, hairWrap model)
    # hair_clump_tune di char.json (tidak melakukan apa pun jika tidak ditulis = sama seperti sebelumnya): Menyesuaikan guncangan setiap rumpun. {"<レイヤー名>": {...}}
    # amp: perbesaran ukuran lentur ・strand: perbesaran variasi untaian ini (0 hingga 1) ・sync: true untuk menggunakan satu pegas “nilai tengah” untuk setiap jenis secara bersamaan ・wrap: hairWrap untuk setiap helai
    # Lapisan yang bukan jumbai (bagian belakang kepala = pangkal rambut panjang punggung) juga bisa digoyang menjadi jumbai dengan menuliskan g, akar, ujung (3x koordinat gambar) (jangan dibiarkan menempel di kepala).
    # Hanya bagian samping rambut belakang yang panjang yang bergoyang, menyisakan celah antara bagian tengah dan belakang kepala (akuma). Goyangkan bagian belakang kepala Anda dengan pegas dan sumbu yang sama pada ketinggian yang sama di kedua sisi.
    for nm_, ct_ in (CHAR.get("hair_clump_tune") or {}).items():
        if not isinstance(ct_, dict):
            continue
        if nm_ not in LOCK_META:
            if not (ct_.get("g") and ct_.get("root") and ct_.get("tip")) or nm_ not in [n_ for n_, *_ in spec]:
                print("hair_clump_tune: %s は房ではなく、g・root・tip がそろっていないか、レイヤーがありません。飛ばします" % nm_)
                continue
            LOCK_META[nm_] = {"g": ct_["g"], "d": float(ct_.get("d", 0.0)), "shared": False}
        for pk_ in ("root", "tip"):
            if ct_.get(pk_):
                LOCK_META[nm_][pk_] = [round(ox + S * ct_[pk_][0], 1), round(oy + S * ct_[pk_][1], 1)]
        for fk_ in ("amp", "strand", "wrap"):
            if isinstance(ct_.get(fk_), (int, float)):
                LOCK_META[nm_][fk_] = float(ct_[fk_])
        if ct_.get("sync"):
            LOCK_META[nm_]["sync"] = True
        print("hair_clump_tune: %s %s" % (nm_, {k_: v_ for k_, v_ in LOCK_META[nm_].items() if k_ not in ("d", "shared")}))
    print("hair layers: front %d back %d" % (len(man_.get("front", [])), len(man_.get("back", []))))
    # Warnai kulit bagian atas kepala dengan rambut bagian belakang kepala (head_scalp di char.json: true; jika tidak ditulis sama seperti sebelumnya).
    # Saat diputar ke atas dan ke bawah, semakin dekat objek maka semakin banyak pula gerakannya, sehingga saat dilihat ke bawah, ujung atas rambut bagian depan bergeser ke bawah kulit kepala, dan kulit bagian atas kepala terlihat berbentuk bulan sabit.
    # (Karakter tanpa topi dan batas bawah yang besar, ditemukan pada 25° ke bawah). Saya hanya mengaplikasikannya pada area yang selalu tertutup seluruhnya oleh rambut depan saya, sehingga tampilan dari depan tidak berubah.
    if CHAR.get("head_scalp") and man_.get("front_base") and man_.get("back_cap"):
        names_ = [n_ for n_, *_ in spec]
        if "輪郭ベース" in names_:
            j_ = names_.index("輪郭ベース")
            hr_, ha_ = spec[j_][2]
            base_a_ = sp_(man_["front_base"]).full_alpha()
            cov_ = base_a_.copy()
            for e_ in man_["front"]:
                cov_ = np.maximum(cov_, sp_(e_).full_alpha())
            # Oleskan pada pangkal poni (bagian atas kepala) dan di atas pelipis (di atas tinggi tengah alis, dekat ujung kiri dan kanan kepala. Secara diagonal ke bawah, terlihat kulit di ujung kepala).
            # Jangan diaplikasikan di dahi dan sekitar mata (yang terlihat dari celah antara poni dan rambut samping adalah kulit yang benar. Saat saya mengaplikasikannya di bagian atas telinga, saya mengaplikasikannya tepat di atas sudut mata)
            hb_ = np.where((ha_ > 0.5).any(0))[0]
            cxh_, hw_ = (hb_.min() + hb_.max()) / 2.0, (hb_.max() - hb_.min()) / 2.0
            by_ = np.where((L["13_brow_L"][1] > 0.3).any(1))[0]
            ylim_ = (by_.min() + by_.max()) / 2.0 if len(by_) else 0
            side_ = (np.abs(np.arange(Ww, dtype=np.float32)[None, :] - cxh_) > 0.62 * hw_) & (np.arange(Hh)[:, None] < ylim_)
            m_ = ((base_a_ > 0.98) | side_) & (cov_ > 0.98) & (cv2.erode((ha_ > 0.99).astype(np.uint8), ell(13)) > 0)
            m_ = cv2.erode(m_.astype(np.uint8), ell(9)) > 0
            cap_ = sp_(man_["back_cap"])
            cr_ = np.zeros((Hh, Ww, 3), np.float32); ca_ = cap_.full_alpha()
            ch_, cw_ = cap_.a.shape
            x0_, y0_, x1_, y1_ = max(cap_.x, 0), max(cap_.y, 0), min(cap_.x + cw_, Ww), min(cap_.y + ch_, Hh)
            cr_[y0_:y1_, x0_:x1_] = cap_.rgb[y0_ - cap_.y:y1_ - cap_.y, x0_ - cap_.x:x1_ - cap_.x]
            fill_ = np.where(ca_[..., None] > 0.5, cr_, np.median(cr_[ca_ > 0.5], axis=0) if (ca_ > 0.5).any() else 0)
            k_ = cv2.GaussianBlur(m_.astype(np.float32), (0, 0), 4)[..., None]
            spec[j_] = spec[j_][:2] + ((hr_ * (1 - k_) + fill_ * k_, ha_),) + spec[j_][3:]
            print("head_scalp: 頭頂の肌を、後頭部の髪の色で塗った画素", int(m_.sum()))
