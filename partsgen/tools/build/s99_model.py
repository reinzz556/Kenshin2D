# -*- coding: utf-8 -*-
# tahap build2.py: ekspor model.json
# build2.py dijalankan secara berurutan di lokasi bernama sama (global) dengan tahapan lainnya (tidak berjalan secara independen di sini).
# Awalnya baris 2415-2593 dari build2.py (dipisahkan pada tahap 1 dari refactoring Tanpa Batas tanpa mengubah gaya penulisan)

MODEL = {"view": CHAR["view"]} if CHAR.get("view") else {}
MODEL["fit"] = {"s": round(float(S), 6), "ox": ox, "oy": oy}      # Koordinat gambar 3x → koordinat model (x' = ox + s・x). Digunakan oleh alat (fidscale.py) yang menyusun gambar pada skala yang sama dengan gambar referensi
MODEL.update({"size": [OW, max(6000, YMAX + 200)], "yMax": YMAX, "tune": TUNE, "params": PARAMS_DEF, "neck": {"complete": bool(os.environ.get("NECKDOWN") or os.environ.get("NECK_ONLY"))}, "layers": layers, "curves": curves})
# Cara menggerakan benda yang berayun (fisika mesin). Lewati hanya yang memiliki lapisan yang sama. Physics_tune adalah nilai yang diperoleh dari "Ekspor nilai penyesuaian saat ini" di layar
PHYS = []
LAYER_NAMES_ = {l_["name"] for l_ in layers}
LAYER_BY_ = {l_["name"]: l_ for l_ in layers}
FRONT_CLUMPS_ = [n_ for n_, m_ in LOCK_META.items() if m_.get("g") != "back"] if LOCK_META and CLUMP_ else []


def cover_clump_(ax, ay):
    """その点を覆う、いちばん上（あとに描く）の前の髪の房。無ければ None（エンジンは、頭の髪の面で動かす）"""
    best = None
    for l_ in layers:
        if l_["name"] in FRONT_CLUMPS_ and l_["name"] in alpha_of:
            a_, x0_, y0_ = alpha_of[l_["name"]]
            ix, iy = int(round(ax - x0_)), int(round(ay - y0_))
            if 0 <= iy < a_.shape[0] and 0 <= ix < a_.shape[1] and a_[max(0, iy - 3):iy + 4, max(0, ix - 3):ix + 4].max() > 0.5:
                best = l_["name"]
    return best


PHYS_PRESETS_ = json.load(open(os.path.join(STAGE_DIR, "physics_presets.json"), encoding="utf-8"))


def phys_preset_(p):
    """揺れ物の "preset": "<名前>"（physics_presets.json）を広げる。揺れ物に書いていない項目を、"preset" を書いた所へ、初期値の並びで入れる。
    書いた項目は、書いた値・書いた所のまま（書かなければ、前と同じ）。中の物（frame など）は、まるごと入れ替わる（一部だけは混ぜない）"""
    if "preset" not in p:
        return p
    pr = PHYS_PRESETS_.get(p["preset"])
    if pr is None or p["preset"].startswith("_"):
        sys.exit("extras.physics の %s: 揺れ物の初期値 %s はありません（あるのは %s）" % (p.get("id"), p["preset"], "・".join(k for k in PHYS_PRESETS_ if not k.startswith("_"))))
    out = {}
    for k, v in p.items():
        if k == "preset":
            out.update({k2: json.loads(json.dumps(v2)) for k2, v2 in pr.items() if k2 not in p})
        else:
            out[k] = v
    return out


for p_ in [phys_preset_(q_) for q_ in EXTRAS.get("physics", [])]:
    # Objek ayunan dengan "dasar": true diteruskan ke model meskipun itu bukan lapisan tambahan yang digambar (meskipun itu adalah lapisan yang sudah ada, seperti rambut diikat, rambut belakang 1R, 1L, dll.). Kalau tidak ditulis sama saja seperti sebelumnya
    if not all(n_ in EXTRA_NAMES or (p_.get("base") and n_ in LAYER_NAMES_) for n_ in p_["layers"]):
        # Jangan diam-diam menjatuhkan benda gemetar yang tidak dapat dimasukkan ke dalamnya.
        miss_ = [n_ for n_ in p_["layers"] if n_ not in EXTRA_NAMES and n_ not in LAYER_NAMES_]
        if miss_:
            print("extras: 揺れ物 %s は入れません（レイヤー %s が、モデルにありません。extras.layers の絵が、まだ置かれていないか、名前が違います）" % (p_.get("id"), "・".join(miss_)))
        else:
            print("extras: 揺れ物 %s は入れません（レイヤー %s は、extras.layers で足した絵ではなく、元からあるレイヤーです。揺らすなら、この揺れ物に \"base\": true を付けます）"
                  % (p_.get("id"), "・".join(n_ for n_ in p_["layers"] if n_ not in EXTRA_NAMES)))
    if all(n_ in EXTRA_NAMES or (p_.get("base") and n_ in LAYER_NAMES_) for n_ in p_["layers"]):
        e_ = dict(p_, **(CHAR.get("physics_tune", {}).get(p_["id"], {})))
        if isinstance(e_.get("frame"), dict):
            # Papan padat (mesin makeFrame): ambil titik terlampir dari titik tumpu (proporsi di dalam kotak lapisan pertama), dan jika "ikuti": "otomatis" pilih berkas yang menutupi titik tersebut.
            fr_, l0_, pv_ = dict(e_["frame"]), LAYER_BY_[e_["layers"][0]], e_.get("pivot", [0.5, 0])
            if fr_.get("pin"):
                # "frame": {"pin": <レイヤーの名前>}: Berkendara di papan yang sama dengan hiasan (bunga, dll.) yang ditulis dengan pin tambahan (gunakan titik dan jumbai terlampir dari hiasan itu)
                print("frame: %s は、飾り %s の板に乗る" % (e_["id"], fr_["pin"]))
            else:
                if "anchor" not in fr_:
                    fr_["anchor"] = [round(l0_["x"] + pv_[0] * l0_["w"], 1), round(l0_["y"] + pv_[1] * l0_["h"], 1)]
                if fr_.get("follow") == "auto":
                    fr_["follow"] = cover_clump_(*fr_["anchor"])
                print("frame: %s 付いている点 %s 房 %s" % (e_["id"], fr_["anchor"], fr_.get("follow")))
            e_["frame"] = fr_
        PHYS.append(e_)
if PHYS:
    MODEL["physics"] = PHYS
if PIN_EYES_META:
    # Mata hiasan pin (model mesin.pinEyes). Dari sisi kiri −1・1
    for k2_, it2_ in enumerate(sorted(PIN_EYES_META, key=lambda e: e["center"][0])):
        it2_["side"] = -1 if k2_ == 0 else 1
        it2_["rx"], it2_["ry"] = PIN_EYES_CFG.get("rx", 14), PIN_EYES_CFG.get("ry", 8)
    MODEL["pinEyes"] = dict({k_: v_ for k_, v_ in PIN_EYES_CFG.items() if k_ not in ("pins", "rx", "ry")}, items=PIN_EYES_META)
if PIN_PIECES:
    MODEL["rigidPins"] = {n_: {"anchor": c_, "follow": cover_clump_(*c_)} for n_, c_ in PIN_PIECES.items()}
    # pin_frames (sama seperti sebelumnya jika tidak ditulis): Tambahkan/timpa cara papan bergerak untuk setiap pin, seperti {"hair ornamen 1": {"surf": "side", "z": 0.28, "zx": 0.65}}
    #(Peniti yang menonjol di bagian samping kepala. Di ujung rambut bagian samping kepala, perbedaan ukuran dan lilitannya ke belakang lemah jika melihat ke samping)
    for n_, fv_ in (CHAR.get("pin_frames") or {}).items():
        if n_ in MODEL["rigidPins"]:
            MODEL["rigidPins"][n_].update(fv_)
    print("rigidPins:", {n_: v_["follow"] for n_, v_ in MODEL["rigidPins"].items()})
# char.json extras.pins: {"<レイヤーの名前>": {"follow": "auto", "anchor": [0.5, 0.5]}} (sama seperti sebelumnya jika tidak ditulis)
# Buatlah hiasan rambut tambahan yang digambar (badan yang tidak goyang, misalnya bunga) ke dalam pelat padat yang ditempelkan pada rumbai (Pin kaku mesin. Gerakannya sama seperti pin_split).
# Anchor adalah titik yang menempel (proporsi kotak pada layer tersebut. Jika tidak ditulis maka akan berada di tengah). follow adalah nama jumbai atau "auto" (jumbai depan atas yang menutupi titik).
# Untuk benda berayun (pita dan rantai) yang diikatkan pada hiasan yang sama, tuliskan "frame": {"pin": "<レイヤーの名前>"} pada extras.physics dan letakkan pada papan yang sama.
# Sebelumnya, semua aksesori rambut dipindahkan pada satu titik tetap di mesin, namun ketika saya menoleh ke samping, aksesori tersebut bergerak sekitar 40 piksel lebih lambat dari rambut yang saya pegang di tempatnya (alasnya tergelincir).
for n_, sp_ in (EXTRAS.get("pins") or {}).items():
    if n_ not in LAYER_BY_:
        print("extras.pins: %s は入れません（その名前のレイヤーが、モデルにありません）" % n_)
        continue
    l_, pv_ = LAYER_BY_[n_], sp_.get("anchor", [0.5, 0.5])
    a_ = [round(l_["x"] + pv_[0] * l_["w"], 1), round(l_["y"] + pv_[1] * l_["h"], 1)]
    fo_ = sp_.get("follow", "auto")
    MODEL.setdefault("rigidPins", {})[n_] = {"anchor": a_, "follow": cover_clump_(*a_) if fo_ == "auto" else fo_}
    print("extras.pins: %s 付いている点 %s 房 %s" % (n_, a_, MODEL["rigidPins"][n_]["follow"]))
if CHAR.get("talkDemo"):
    MODEL["talkDemo"] = CHAR["talkDemo"]            # Baris "Demo sinkronisasi bibir" (Hiragana)
if CHAR.get("mouthShapes"):
    MODEL["mouthShapes"] = CHAR["mouthShapes"]      # Bentuk mulut untuk setiap vokal (nilai ditentukan dan ditulis menggunakan "Bentuk Mulut Vokal" di layar)
if CHAR.get("body_ymax"):
    MODEL["bodyPivot"] = 2360                       # Titik tumpu gerak tubuh (gerakan tubuh bagian atas harus sama seperti sebelumnya, bahkan seluruh tubuh)
if CHAR.get("eyeTune"):
    MODEL["eyeTune"] = CHAR["eyeTune"]              # Gerakan mata (gemuk, basah, momentum pandangan. Nilai ditentukan dan ditulis berdasarkan “gerakan mata” di layar)
if LOCK_META and CLUMP_:
    MODEL["hairClumps"] = LOCK_META                 # Jenis ayunan, akar, dan ujung setiap jumbai (mesin membengkokkannya sepanjang sumbu ini tanpa mengubah panjangnya)
if LOCK_META and CLUMP_:
    CHAR["hair_rigid"] = list(CHAR.get("hair_rigid", [])) + ["前髪下地"]
if CHAR.get("hair_rigid"):
    MODEL["hairRigid"] = CHAR["hair_rigid"]        # Nama lapisan rambut yang bisa digerakkan sambil menempel di kepala (kepang, sanggul, dll. Kalau diayunkan terlihat menjuntai)
if CHAR.get("hat"):
    MODEL["hat"] = CHAR["hat"]          # Goyangan tepi topi ({"sway": pembesaran ayunan poni})
if [n_ for n_ in HAT_PARTS if n_ in LAYER_NAMES_]:
    MODEL["hatParts"] = [n_ for n_ in HAT_PARTS if n_ in LAYER_NAMES_]   # Lapisan dipisahkan dari topi (hat_parts di char.json). Mesin menentukan ketinggian kubah topi, dan jangkauan gabungannya.
if KEY_EYE and KEY_EYE_IMG:
    kb_ = KEY_EYE_BOX; kcw_, kch_ = KEY_EYE["canvas"]
    sxk_, syk_ = (kb_[2] - kb_[0]) / float(kcw_), (kb_[3] - kb_[1]) / float(kch_)
    KE_ = {}
    RNG_ = {}                                          # Kisaran x yang dicapai garis kunci (piksel model)
    for tom in "RL":                                   # R = sisi kiri layar (sebagai contoh), L = sisi kanan layar (kiri dan kanan dibalik)
        c_ = curves["eye" + tom]
        xs_ = np.arange(c_["xa"], c_["xb"] + 1)
        KE_[tom] = {}
        for nm_, k_ in KEY_EYE["keys"].items():
            kx_ = np.arange(k_["xa"], k_["xb"] + 1, dtype=np.float32)
            adj_ = key_eye_adj_(nm_)                     # key_eye_adjust(s21_keyshape.py). Kecilkan dan geser garis dengan jumlah yang sama seperti gambar.
            if adj_ is None:
                if tom == "R":
                    wx_, wdy_ = cxL_ + (kb_[0] + (kx_ + 0.5) * sxk_ - cxL_) * KSX_, 0.0
                else:
                    wx_, wdy_ = cxR_ + (KEY_EYE_POS[0] + (kb_[2] - kb_[0]) - (kx_ + 0.5) * sxk_ - cxR_) * KSX_, float(KEY_EYE_POS[1])
                ksy_ = KSY_
            else:
                asx_, asy_, adx_, ady_ = adj_
                ksx_, ksy_ = KSX_ * asx_, KSY_ * asy_
                if tom == "R":
                    wx_, wdy_ = cxL_ + (kb_[0] + (kx_ + 0.5) * sxk_ - cxL_) * ksx_ + adx_, ady_
                else:
                    wx_, wdy_ = cxR_ + (KEY_EYE_POS[0] + (kb_[2] - kb_[0]) - (kx_ + 0.5) * sxk_ - cxR_) * ksx_ - adx_, float(KEY_EYE_POS[1]) + ady_
            mx_ = ox + S * wx_
            od_ = np.argsort(mx_)
            conv_ = lambda arr: [round(float(t), 1) for t in np.interp(xs_, mx_[od_], (oy + S * (cyL_ + (kb_[1] + np.asarray(arr, np.float32) * syk_ - cyL_) * ksy_ + KDY_ + wdy_))[od_])]
            KE_[tom][nm_] = {"T": conv_(k_["T"]), "B": conv_(k_["B"]), "L": conv_(k_["L"]), "closed": bool(k_.get("closed"))}
            RNG_[(tom, nm_)] = (float(mx_.min()), float(mx_.max()), adj_)
            if nm_ == "open":
                # Beri tahu saja (jangan ubah awal): Banyaknya baris yang garis mata terbuka (tepi atas T, tepi bawah B) berlanjut mendatar dari sudut mata dalam dengan nilai yang sama.
                # (Bagian putih mata pada lembaran lebih pendek pada sudut mata bagian dalam dibandingkan gambar pada bingkai mata, dan memanjang hingga nilai tepi). Jika jumlahnya terlalu banyak, pita bulu mata bisa putus dan serpihan putihnya bisa muncul di sudut dalam mata.
                # (L di kuro: kolom 20). R sudut dalam = tepi kanan, L = tepi kiri. Metode penghitungan yang sama dengan "baris dalam ke-4" kalib PY
                To_, Bo_ = KE_[tom]["open"]["T"], KE_[tom]["open"]["B"]
                if tom == "L":
                    To_, Bo_ = To_[::-1], Bo_[::-1]
                fl_ = 1
                while fl_ < len(To_) and To_[-1 - fl_] == To_[-1] and Bo_[-1 - fl_] == Bo_[-1]:
                    fl_ += 1
                if fl_ >= 12:
                    print("  目のキー %s: 開いた目の線が、目頭の端から %d 列、平らに延びる（目頭を 7 倍に拡大して、折れ・白目のかけらを見る。"
                          "PY calib の「4 目頭の段」）" % (tom, fl_))
            if CHAR.get("key_eye_trim"):
                # Untuk kolom tanpa garis kunci (di luar bagian putih lembar), atur bukaan mata (L − B) ke 0 (char.json key_eye_trim: true; jika tidak ditulis, sama seperti sebelumnya).
                # Jika gambar bagian putih mata model (diambil dari gambar bingkai mata) lebih lebar ke arah sudut dalam dan sudut luar dibandingkan bagian putih lembaran, maka baris tanpa garis akan memanjang rata dengan nilai di tepinya.
                # Pita bulu mata menjadi lebih tipis dan lebih rendah pada titik tersebut, sehingga bagian putih mata tampak seperti potongan berwarna pucat di atas dan di luar pita (ada kasus dimana bulu mata dengan lebar sekitar 20cm dan tinggi 10cm muncul di sudut dalam mata)
                out_ = (xs_ < mx_.min()) | (xs_ > mx_.max())
                KE_[tom][nm_]["L"] = [b_ if o_ else l_ for b_, l_, o_ in zip(KE_[tom][nm_]["B"], KE_[tom][nm_]["L"], out_)]
            ksl_ = CHAR.get("key_eye_slope")
            if ksl_:
                # Beri batas atas kecepatan peningkatan bukaan mata (L − B) dari sudut luar dan dalam mata (key_eye_slope di char.json = model piksel per kolom; jika tidak ditulis, sama seperti sebelumnya).
                # Gunakan kunci yang dipotong lurus vertikal dari tepi putih mata (mata menatap: ada contoh bukaan 65 piksel dalam satu baris pada bayangan sudut luar mata) untuk menutup persegi putih mata yang menonjol di luar sudut luar mata dalam bentuk baji.
                # Jika angkanya 1, kedua ujung semua tombol (sama seperti sebelumnya). Jika ditulis seperti {"glare": {"outer": 3.5}}, yang ditampilkan hanya sudut luar, sudut dalam, dan kedua kunci tersebut.
                #(Apa yang Anda tulis di "default" akan berfungsi pada kunci yang tidak Anda tulis.) Jika Anda memotong ke sudut dalam mata terbuka dengan angka, saat Anda menggerakkan pandangan, pupil akan terpotong sesuai warna kulit Anda (usagi・akuma)
                if isinstance(ksl_, dict):
                    sd_ = ksl_.get(nm_, ksl_.get("default"))
                    sd_ = {"both": sd_} if isinstance(sd_, (int, float)) else (sd_ or {})
                else:
                    sd_ = {"both": ksl_}
                Bv_ = np.asarray(KE_[tom][nm_]["B"], np.float32); o_ = np.maximum(np.asarray(KE_[tom][nm_]["L"], np.float32) - Bv_, 0)
                o0_ = o_.copy()
                fwd_, bwd_ = range(len(o_)), range(len(o_) - 1, -1, -1)
                # Untuk mata kiri (kanan) pada layar, tepi kirinya merupakan sudut luar mata. Untuk mata kanan (L) pada layar, ujung kirinya merupakan sudut mata bagian dalam.
                sweeps_ = [("outer", fwd_), ("inner", bwd_)] if tom == "R" else [("inner", fwd_), ("outer", bwd_)]   # Mulai dari tepi kiri (urutan sama seperti sebelumnya)
                for side_, rng_ in sweeps_:
                    v_ = sd_.get(side_, sd_.get("both"))
                    if v_ is None:
                        continue
                    ms_ = float(v_); prev_ = 0.0                         # Bagian luar tepinya, buka 0 (tutup bagian putih mata pada sudut luar dan dalam mata)
                    for i_ in rng_:
                        if o_[i_] > prev_ + ms_:
                            o_[i_] = prev_ + ms_
                        prev_ = o_[i_]
                KE_[tom][nm_]["L"] = [round(float(b_ + v_), 1) for b_, v_ in zip(Bv_, o_)]
                cut_ = float((o0_ - o_).max()) if len(o_) else 0.0
                if nm_ == "open" and cut_ >= 10:
                    print("注意: key_eye_slope が、開いた目（%s）の白目を、最大 %.0f 画素 削りました。視線を動かすと、瞳が肌の色で切れます。"
                          "{\"glare\": {\"outer\": 3.5}} のように、キーと片側を指定します" % (tom, cut_))
    # Tombol digeser secara horizontal sebesar dx dari key_eye_adjust (juga ditambahkan dengan ditutupnya auto_calib): Kolom yang garisnya tidak mencapai tepi mata tetap rata dengan nilai tepinya.
    # (np.interp). Garis mata terbuka melengkung ke bawah pada sudut mata bagian dalam dan menjadi lebih tipis, sehingga gambar mata terbuka melebar ke atas pada sudut mata bagian dalam (akuma: kedipan tengah).
    # Saat aku setengah menutup mataku, sudut mataku mengarah ke atas. 20 hingga 45 piksel dalam 30 baris di depan sudut mata bagian dalam). Untuk kolom yang tidak dapat dijangkau, perpanjang dari nilai akhir sepanjang perubahan garis mata terbuka.
    # Gambar pada kunci itu tidak berubah karena tidak ada yang tergambar di atasnya. Jika tidak menulis dx (juga tidak menambahkan auto_calib), sama seperti sebelumnya
    for tom in "RL":
        if "open" not in KE_[tom]:
            continue
        cv_ = curves["eye" + tom]; xs_ = np.arange(cv_["xa"], cv_["xb"] + 1, dtype=np.float32)
        ko_ = {c_: np.asarray(KE_[tom]["open"][c_], np.float32) for c_ in "TBL"}
        for nm_, k_ in KE_[tom].items():
            lo_, hi_, adj_ = RNG_[(tom, nm_)]
            if nm_ == "open" or adj_ is None or not adj_[2]:
                continue
            v_ = {c_: np.asarray(k_[c_], np.float32) for c_ in "TBL"}
            ins_ = np.where((xs_ >= lo_) & (xs_ <= hi_))[0]
            if not len(ins_):
                continue
            n_ext_ = 0
            for e_, idx_ in ((int(ins_[-1]), np.arange(int(ins_[-1]) + 1, len(xs_))), (int(ins_[0]), np.arange(0, int(ins_[0])))):
                if not len(idx_):
                    continue
                n_ext_ += len(idx_)
                # Pindahkan tepi atas T sebanyak garis mata terbuka, dan jaga ketebalan pita (B - T) sama dengan ketebalan mata terbuka di baris akhir (kesamaan bentuk)
                th_o_ = ko_["B"] - ko_["T"]
                r_ = float(v_["B"][e_] - v_["T"][e_]) / max(float(th_o_[e_]), 1.0)
                v_["T"][idx_] = v_["T"][e_] + (ko_["T"][idx_] - ko_["T"][e_])
                v_["B"][idx_] = v_["T"][idx_] + np.maximum(th_o_[idx_] * r_, 2.0)
                if CHAR.get("key_eye_trim"):
                    v_["L"][idx_] = v_["B"][idx_]          # Kolom tanpa garis memiliki bukaan mata 0 (sama seperti key_eye_trim di atas)
                else:
                    v_["L"][idx_] = np.maximum(v_["L"][e_] + (ko_["L"][idx_] - ko_["L"][e_]), v_["B"][idx_])
            for c_ in "TBL":
                k_[c_] = [round(float(t_), 1) for t_ in v_[c_]]
            if n_ext_:
                print("目キー %s%s: 線の届かない %d 列を、開いた目の線に沿って延ばしました（key_eye_adjust の dx %+d）" % (nm_, tom, n_ext_, int(adj_[2])))
    MODEL["keyEye"] = KE_
    if "open" in KE_.get("R", {}) and "U" in curves.get("eyeR", {}):
        # Perbandingan tinggi dan bukaan mata terbuka pada lembar mata dan gambar bingkai mata (31. Posisi mata dan bukaan pada gambar referensi) (piksel model. Rata-rata 50% bagian tengah)
        cv_ = curves["eyeR"]; ko_ = KE_["R"]["open"]
        def m50_(v_):
            v_ = np.asarray(v_, np.float32); q_ = len(v_) // 4
            return float(np.mean(v_[q_:len(v_) - q_]))
        dT_ = m50_(ko_["B"]) - m50_(cv_["U"]); dB_ = m50_(ko_["L"]) - m50_(cv_["L"])
        oh_ = m50_(np.asarray(ko_["L"]) - np.asarray(ko_["B"])); fh_ = m50_(np.asarray(cv_["L"]) - np.asarray(cv_["U"]))
        print("目の高さ（シートの開いた目 − 目の枠の絵 31、モデルの画素。+ で下）: 上まぶた %+.1f・下まぶた %+.1f、開き %.1f / %.1f（%.2f 倍）" % (dT_, dB_, oh_, fh_, oh_ / max(fh_, 1)))
        if abs(dB_) >= 6:
            print("  → key_eye_dy を %+d にすると、目の枠の絵の高さに合う（3 倍の絵の画素。今 %+d）" % (int(round(float(CHAR.get("key_eye_dy", 0)) - dB_ / S)), int(round(float(CHAR.get("key_eye_dy", 0))))))
        if oh_ / max(fh_, 1) <= 1.06 and CHAR.get("key_eye_rest") is not None and float(CHAR["key_eye_rest"]) < 0.95:
            print("  注意: シートの開いた目は、見開いていません（%.2f 倍）。key_eye_rest %.2f は、上まぶたを下げすぎ、細めた目を混ぜて平らにします" % (oh_ / max(fh_, 1), float(CHAR["key_eye_rest"])))
    if (KEY_EYE.get("crease") or {}).get("key") in KEY_EYE["keys"] and "crease" in KEY_EYE_IMG:
        MODEL["keyEyeCrease"] = KEY_EYE["crease"]["key"]       # Nama bingkai yang garis gandanya (eye key_crease) telah dihapus. Mesin bergerak berdasarkan garis rangka tersebut.
        if auto_on_("crease") and "keyEyeCreaseFollow" not in RAW_CHAR and os.path.isfile(os.path.join(KEY_DIR, "eye_crease.png")):
            # lipatan di auto_calib: Garis ganda menentukan laju pergerakan (keyEyeCreaseFollow) yang terlihat pada pita saat mata dibuka (diukur dengan koordinat gambar pada lembar).
            # Pada 0,4 (default mesin), jika margin antara tepi atas pita mata terbuka dan tepi atas kurang dari 6 piksel pada model, margin menjadi sekitar 10 piksel (0,4 hingga 0,92)
            ck_ = KEY_EYE["crease"]["key"]; ko_, kc_ = KEY_EYE["keys"]["open"], KEY_EYE["keys"][ck_]
            ca_ = imread_rgba(os.path.join(KEY_DIR, "eye_crease.png"))[..., 3].astype(np.float32)
            A_, D_ = [], []
            for x_ in range(max(ko_["xa"], kc_["xa"]), min(ko_["xb"], kc_["xb"]) + 1):
                col_ = ca_[:, x_]
                if col_.sum() < 255:
                    continue
                yc_ = float((np.arange(len(col_)) * col_).sum() / col_.sum())
                to_, tc_ = ko_["T"][x_ - ko_["xa"]], kc_["T"][x_ - kc_["xa"]]
                A_.append(to_ - yc_); D_.append(to_ - tc_)
            if A_:
                pm_ = syk_ * KSY_ * S                                    # 1 piksel pada lembar = berapa piksel pada model
                A_, D_ = float(np.median(A_)), float(np.median(D_))
                g4_ = (A_ - D_ * 0.4) * pm_
                print("auto_calib: 二重の線の、開いた目での余裕（0.4 のとき）%+.1f（モデルの画素）" % g4_)
                if g4_ < 6 and D_ != 0:
                    f_ = round(max(0.4, min(0.92, (A_ - 10.0 / pm_) / D_)), 2)
                    MODEL["keyEyeCreaseFollow"] = f_; AUTO_LOG["keyEyeCreaseFollow"] = f_
                    print("auto_calib: keyEyeCreaseFollow = %.2f（開いた目で、帯の上に約 10 画素）" % f_)
    if CHAR.get("key_eye_rest") is not None:
        # Berapa persentase bingkai "mata terbuka" pada lembaran yang harus ditetapkan untuk bukaan mata normal (nilai bukaan 1)? Buatlah lebih kecil dari 1 ketika mata terbuka lembaran digambar lebih lebar dari gambar referensi.
        MODEL["keyEyeRest"] = float(CHAR["key_eye_rest"])
if KEY_MOUTH and KEY_MOUTH_IMG:
    mb2_ = KEY_MOUTH["box"]; kcw_, kch_ = KEY_MOUTH["canvas"]
    syk_ = (mb2_[3] - mb2_[1]) / float(kch_)
    kmb_ = {nm_: key_mouth_box(nm_) for nm_ in KEY_MOUTH["keys"]}            # Tepi kiri, tepi atas, lebar, dan tinggi untuk setiap tombol (key_mouth_scale)
    MODEL["keyMouth"] = {"keys": {nm_: {"xa": round(ox + S * (kmb_[nm_][0] + k_["xa"] * kmb_[nm_][2] / float(kcw_)), 1),
                                        "xb": round(ox + S * (kmb_[nm_][0] + (k_["xb"] + 1) * kmb_[nm_][2] / float(kcw_)), 1),
                                        "U": [round(float(oy + S * (kmb_[nm_][1] + v_ * kmb_[nm_][3] / float(kch_))), 1) for v_ in k_["U"]],
                                        "Lo": [round(float(oy + S * (kmb_[nm_][1] + v_ * kmb_[nm_][3] / float(kch_))), 1) for v_ in k_["Lo"]], "open": bool(k_["open"])}
                                  for nm_, k_ in ((n_, KEY_MOUTH["keys"][km_src(n_)]) for n_ in KEY_MOUTH["keys"])}}   # key_mouth_alias: Garis tersebut juga merupakan bagian dari kunci gambar yang digunakan
# eyeLineClip : true untuk menggambar bulu mata bagian bawah, garis sudut luar, dan garis ganda hanya di dalam outline wajah (karakter yang mata belakangnya melintasi outline. Jika tidak digambar akan sama seperti sebelumnya)
# diffAttach: {"tears": "eye", "sweat": "eye"}, perbedaan ekspresi wajah dibuat bergerak sama seperti mata (tetesan air mata/keringat digambar tepat di bawah mata. Kalau tidak digambar, di sisi kulit)
# browTune: {"minAngle": -0.25, "pinchOnNeg": 1.0, "pinchX": 14, "pinchY": 7} (Gaya keren. Jangan membuat alis menjadi persegi, tetapi ubah alis menjadi persegi. Kalau tidak ditulis sama seperti sebelumnya)
# motionScale: Perbesaran besaran goyangan {"sway": rambut dan dekorasi, "body": gerakan tubuh, "poni"/"side": poni/rambut samping saja (sama seperti goyangan jika tidak ditulis)} (Mesin akan menerapkannya sesuai keinginan pengguna. Jika tidak ditulis, 1 = sama seperti sebelumnya)
# style: Gaya wajah (seperti "keren". Masukkan model.json hanya saat ditulis. Mesin menggunakannya untuk memilih skrip untuk demo otomatis.)
# hairWrap: Kekuatan menggerakkan rambut di belakang sebagai massa yang mengelilingi kepala dengan tetap mempertahankan bentuknya (0 banding 1. HAIR_WRAP mesin. Karakter dengan jumbai besar mencuat di sisi kepala)
# bodyTurn3d・legCurve・hipLean・hipStatic・mouseRoll・headSpring・bodyY・legIK: Body twist, pusat gravitasi kaki, kemiringan leher, pelacakan kepala (item dengan nama yang sama di mesin. Jika tidak ditulis, sama seperti sebelumnya)
for k_ in ("browAmp", "browTint", "browTune", "lashOver", "lidShadow", "expr", "exprHide", "pinAttach", "mouthKeySharp", "keyMouthShapes", "noseAxis", "hairWrap", "diffAttach", "eyeLineClip", "hatDome",
           "bodyTurn3d", "legCurve", "hipLean", "hipStatic", "mouseRoll", "headSpring", "bodyY", "legIK", "keyEyeUnderFade", "keyMouthSmile", "camMouth", "exprAlt", "format", "keyEyeCreaseFollow", "keyEyeCreaseSmooth", "puruCamSync", "style", "motionScale"):
    if CHAR.get(k_) is not None:
        MODEL[k_] = CHAR[k_]                        # Besar kecilnya pergerakan alis, penambahan/penimpaan ekspresi wajah setiap karakter. pinAttach : Gerakan hiasan rambut (“kulit” = sepanjang permukaan kepala)
if CHAR.get("iris_hl_split"):
    MODEL["hlFollow"] = float(CHAR.get("hl_follow", 1.0))   # Kekuatan untuk menekan cahaya dari mata ke bagian bawah kelopak mata atas (Mesin. 0 hingga 1)
if EYE_MARKS is not None and "目の下の印" in LAYER_NAMES_:
    MODEL["eyeAttach"] = ["目の下の印"]             # Mesin akan membuat lapisan ini bergerak dengan cara yang sama seperti mata (hanya menggambar di dalam garis luar wajah)
json.dump(MODEL,
          open(os.path.join(out, "model.json"), "w", encoding="utf-8"), ensure_ascii=False)
f = curves["face"]
print("head ratio (height / half width) %.3f" % ((chin - head_top) * S / max(f["R"])))
print("scale %.4f offset %d,%d  head_top %d chin %d cx %.1f" % (S, ox, oy, head_top, chin, cxm))
print("face y0", f["y0"], "rows", len(f["R"]), "Rmax", max(f["R"]), "cx", f["cx"])
print("iris", curves["eyeR"]["iris"], curves["eyeL"]["iris"], "brow", curves["browR"], curves["browL"],
      "mouth y", round(float(np.mean(curves["mouth"]["Y"])), 1), "x", curves["mouth"]["xa"], curves["mouth"]["xb"])
print("hair px", int(hm.sum()), "mouth open px", int(mo.sum()), "tongue px", int(tongue.sum()), "dy", dy)
for l in layers:
    print(l["name"], l["path"], l["x"], l["y"], l["w"], l["h"])
if AUTO_LOG and os.environ.get("EXTRAS_DIR"):
    # Nilai ditentukan oleh auto_calib (hanya yang tidak tertulis di char.json). Saat memutuskan secara manual, salin nilai ini ke char.json dan perbaiki.
    os.makedirs(os.path.join(os.environ["EXTRAS_DIR"], "_check"), exist_ok=True)
    json.dump(AUTO_LOG, open(os.path.join(os.environ["EXTRAS_DIR"], "_check", "auto_calib.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
