# -*- coding: utf-8 -*-
# build2.py の段階: 重ねる層に分けた髪（hairlayers.py の hair_locks.json）を、レイヤーの並びへ入れる
# build2.py が、ほかの段階と同じ名前の場所（globals）で、順に実行する（ここだけで単独には動かない）。
# もとは build2.py の 1970〜2095 行目（Unlimited のリファクタリングの段階 1 で、書き方を変えずに分けた）

LOCK_META = {}
CLUMP_ = False      # 重ねる層の髪がある（s99_model.py が、房の揺れ方 hairClumps を書き出す）
if os.environ.get("HAIR_LOCKS") and os.path.isfile(os.environ["HAIR_LOCKS"]):
    man_ = json.load(open(os.environ["HAIR_LOCKS"], encoding="utf-8"))
    hd_ = os.path.dirname(os.environ["HAIR_LOCKS"])
    sp_ = lambda e_: Sparse(os.path.join(hd_, e_["file"]), e_["x"], e_["y"])
    names_ = [n_ for n_, *_ in spec]
    # front・back: 層（房）の一覧。front_base: 前の土台（頭に付けたまま）。back_cap: 後ろの土台（後頭部）。
    # 毛束 1 つ = レイヤー 1 枚の髪と、房で作る髪（hairlocks.py・hairclumps.py）の書き出しは、段階 4 で外した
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
            # char.json の hair_base_trim（format2 の初期値 {"keep": 0.25, "fade": 0.45, "reach": 0.12, "soft": 0.03}。書かない・null なら前と同じ）:
            # 前の土台（頭に付けたまま動かない、房の下の髪）の、止まっているときに房に完全に隠れている所を、房が揺れて見えても、ちぎれて見えないようにする。
            #  1. 消す: おでこの肌（止まっているとき見えている顔の肌）の近く（reach。顔の高さに対する割合）で、房の根元から遠い所（房の根元 0 〜 毛先 1 の
            #     keep までは残し、fade より先は消す）。房がずれると、房の下の土台が、おでこの上の、髪の色のすじに見えた（kuro）。
            #     頭の上・ツノの根元など、おでこから遠い所は消さない（下から、ツノの根元・後ろ髪の暗い所がのぞいた。akuma）
            #  2. ぼかす: 消す所の形と、土台にもとからある切り口（erase・hair_base_clip_gaps の跡）を、隠れている所だけ、なめらかに薄くする
            #     （soft。房のふちから、この幅で、だんだん効かせる）。硬い切り口が、大きく揺れたとき、ちぎれた跡に見えた（全部のキャラ）
            # 房のすき間から見えている所は、変えないので、止まった絵は変わらない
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
                # おでこの肌: 顔（輪郭ベース）のうち、止まっているとき、前の髪（房・土台）に隠れていない所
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
                ramp_ = np.clip(din_ / sft_, 0, 1)                      # 房のふち（見えている所との境）から、だんだん効かせる
                cut_ = cv2.GaussianBlur((1 - keep_) * allow_, (0, 0), 0.5 * sft_) * ramp_
                asf_ = cv2.GaussianBlur(fa_, (0, 0), 0.25 * sft_)        # もとからある切り口を、ぼかした形
                fa2_ = (fa_ * (1 - ramp_) + np.minimum(fa_, asf_) * ramp_) * (1 - cut_)
                h_, w_ = fb_.a.shape
                x0_, y0_ = max(fb_.x, 0), max(fb_.y, 0)
                x1_, y1_ = min(fb_.x + w_, Ww), min(fb_.y + h_, Hh)
                fb_.a = fb_.a.copy()
                fb_.a[y0_ - fb_.y:y1_ - fb_.y, x0_ - fb_.x:x1_ - fb_.x] = fa2_[y0_:y1_, x0_:x1_]
                #  3. 色を合わせる: 隠れている所の土台の色を、上にある房の色（ぼかした色）にする。土台に、上の房と違う色の髪が描かれていると
                #     （kuro: 金髪の房の下に、黒い髪）、房のすき間から、黒いすじがのぞいた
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
                sg2_ = 0.2 * sft_                                       # ぼかしは小さく（大きいと、色の違う房の境で、灰色ににじむ）
                cb_ = cv2.GaussianBlur(cc_, (0, 0), sg2_) / np.maximum(cv2.GaussianBlur(ca_, (0, 0), sg2_), 1e-4)[..., None]
                wc_ = np.clip(din_[y0_:y1_, x0_:x1_] / max(0.15 * sft_, 1.0), 0, 1)[..., None]   # 色は、房のふちのすぐ内側から合わせる（消す・ぼかすより狭い幅）
                fb_.rgb = fb_.rgb.copy()
                sub_ = fb_.rgb[y0_ - fb_.y:y1_ - fb_.y, x0_ - fb_.x:x1_ - fb_.x]
                sub_[:] = sub_ * (1 - wc_) + np.clip(cb_, 0, 255) * wc_
                del cov_, keep_, fa_, hid_, din_, ramp_, cut_, asf_, fa2_, allow_, cc_, ca_, cb_
            new_.append((man_["front_base"]["name"], "頭/前髪", fb_, False))
        new_ += [(e_["name"], "頭/前髪", f_, False) for e_, f_ in zip(man_["front"], fr_)]
        spec[i_:i_ + 4] = new_                                  # 前髪2・前髪6・前髪7・前髪1 を置き換える
        # 前髪の影は、前髪の毛束（毛先が目より上の束）を全部重ねた形から作り直す
        ba_ = np.zeros((Hh, Ww), np.float32)
        for e_, f_ in zip(man_["front"], fr_):
            if e_["g"] == "bangs":
                ba_ = np.maximum(ba_, f_.full_alpha())
        shad = cv2.GaussianBlur(cv2.warpAffine(ba_, np.float32([[1, 0, 0], [0, 1, 0.022 * Hf]]), (Ww, Hh)), (0, 0), 0.004 * Hf)
        names_ = [n_ for n_, *_ in spec]
        j_ = names_.index("前髪1影")
        spec[j_] = spec[j_][:2] + ((shadow_rgb, shad * 0.9),) + spec[j_][3:]
        # char.json の bang_shadow の "split": true（format2 の初期値。書かない・false なら前と同じ 1 枚）: 影を、前髪の房ごとのレイヤー（前髪影_<房の名前>）に分ける。
        # エンジンが、それぞれを、影を落としている房と同じ動きで動かす（1 枚のままだと、影は 1 つのばねで板のように動き、房どうしが離れると、
        # 房のすき間や、房の先の肌に、影だけが出てくる）。重なる所は、房ごとの影の濃さ（ぼかした形の 4 乗）で分け合う。
        # 止まっているときに、分ける前の 1 枚と同じ見た目になるよう、下から順に重ねた結果が、1 枚の影の濃さになる値にする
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
    # extras.layers の "under": 追加の絵を、房に置き換えたあとのレイヤー（前房08 など）の「すぐ下」へ移す（書かなければ、"after" で入れた場所のまま = 前と同じ）。
    # "after": "前髪1" で足した絵は、前の髪の房の全部より上に来る。アホ毛のように、髪の中から生えている物は、根元の切り口が、髪の上に乗って見える。
    # 根元を覆う房（つむじの巻き毛など）の名前を書いて、その下へ入れる。層の名前は、char.json の hair.front.layers の name（重なりは hair/layers/_layers_overlay.png）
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
            LOCK_META[e_["name"]]["wrap"] = float(e_["wrap"])   # 房ごとの hairWrap（hairlayers.py の層の "wrap"。書かなければ、モデルの hairWrap）
    # char.json の hair_clump_tune（書かなければ何もしない = 前と同じ）: 房ごとの揺れの調整。{"<レイヤー名>": {...}}
    #   amp: 曲がる大きさの倍率・strand: この房のばらつきの倍率（0〜1）・sync: true で、種類ごとに 1 つの「まん中の値」のばねを一緒に使う・wrap: 房ごとの hairWrap
    #   房ではないレイヤー（後頭部 = 長い後ろ髪の土台）も、g・root・tip（3 倍の絵の座標）を書けば、房として揺れる（頭に付けたままにしない）。
    #   長い後ろ髪の両側だけが大きく揺れて、まん中の後頭部との間が開いた（akuma）。後頭部を、両側と同じ高さの軸・同じばねで揺らす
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
    # 頭頂の肌を、後頭部の髪の絵で塗る（char.json の head_scalp: true。書かなければ前と同じ）。
    # 上下の回転では、手前の物ほど大きく動くので、下を向くと、前の髪の上の端が頭の肌より下へずれて、頭頂の肌が三日月形にのぞく
    # （帽子の無い、下向きの上限が大きいキャラで、下 25°で見つかった）。前の髪にいつも完全に隠れている所だけを塗るので、正面の見た目は変わらない
    if CHAR.get("head_scalp") and man_.get("front_base") and man_.get("back_cap"):
        names_ = [n_ for n_, *_ in spec]
        if "輪郭ベース" in names_:
            j_ = names_.index("輪郭ベース")
            hr_, ha_ = spec[j_][2]
            base_a_ = sp_(man_["front_base"]).full_alpha()
            cov_ = base_a_.copy()
            for e_ in man_["front"]:
                cov_ = np.maximum(cov_, sp_(e_).full_alpha())
            # 塗るのは、前髪の下地の所（頭頂）と、こめかみの上（眉のまん中の高さより上で、頭の左右の端寄り。斜め下で、頭の端の肌がのぞいた）。
            # 額と、目のまわりは塗らない（前髪・横髪のすき間から見えるのは、肌が正しい。耳の上端までにすると、目尻のすぐ上まで塗った）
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
