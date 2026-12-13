# -*- coding: utf-8 -*-
"""base_calib.py <キャラ名> <モデル名> <作業フォルダ>   （pipeline.py calib <キャラ名> [モデル名] から呼ぶ）

基準画像（00_base / 01_base_nohair から作った目の枠・瞳・口の記録）と、書き出したモデル（models/<モデル名>）を、数字で照らし合わせる。
モデルも char.json も、何も変えない（読むだけ）。段階 6（PY model）のあとに走らせる。

  見る所（どれもモデルの画素。R = 画面左の目、L = 画面右の目）:
   1 目の高さと開き       目のシートの開いた目の上まぶた・下まぶた と、目の枠の絵（31 = 基準画像の目）の差。開きの比
   2 瞳とまぶた           ふだんの目で、瞳が上まぶた・下まぶたに、かかっているか（すき間が無いか）
   3 閉じた目の間         目を閉じたキーで、両目の目頭どうしの間が、開いた目より狭くならないか
   4 目頭の段             R・L の目頭の側で、開いた目の帯だけが細い列・閉じる向きの逆転・平らな列（多いと、まばたき・半目で、目頭で
                          まつげが「カクッ」と折れる。まばたきの軸 o70・o50・o20 は FIX）
   5 白目の目頭           開いた目の下まぶたが、目頭の側で、目の枠の絵より大きく上がっていないか（視線で瞳が肌の色で切れる）
   6 二重の線             開いた目・閉じた目で、二重の線が、まつげの帯の上に見えるか（帯の下に隠れていないか）
   7 口                   閉じた口の幅と、基準画像の口の幅。開いた口の幅 ÷ 閉じた口の幅。a・laugh・small の縦の開き。smile の高さ
   8 おでこ               前の土台（頭頂ベース）が、前髪のすき間から、おでこの肌の上に出ていないか
   9 顔の中の位置         瞳・口の、左右のまん中と、基準画像の記録からのずれ。閉じた口の高さ

  判定: OK・WARN（見て決める）・FIX（直す）。直し方の候補は、char.json に書く形で出す。結果は <作業フォルダ>/_check/calib.txt にも書く
"""
import sys, os, json
import numpy as np, cv2
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

char_name, model_name, work = sys.argv[1], sys.argv[2], sys.argv[3]
mdir = os.path.join(ROOT, "models", model_name)
M = json.load(open(os.path.join(mdir, "model.json"), encoding="utf-8"))
RAW = json.load(open(os.path.join(ROOT, "partsgen", "chars", char_name, "char.json"), encoding="utf-8"))
FIT = M.get("fit") or {"s": 1.0, "ox": 0, "oy": 0}
S = float(FIT["s"])
BY = {l["name"]: l for l in M["layers"]}
OUT = []


def say(level, item, text, fix=None):
    line = "[%-4s] %-10s %s" % (level, item, text)
    if fix:
        line += "\n         → " + fix
    OUT.append(line)
    print(line)


def alpha(name):
    """レイヤーの不透明度（0〜1）と、左上の位置。無ければ None"""
    l = BY.get(name)
    if not l:
        return None
    a = np.asarray(Image.open(os.path.join(mdir, "parts", l["src"])).convert("RGBA"))[..., 3].astype(np.float32) / 255
    return a, int(l["x"]), int(l["y"])


def arr(v):
    return np.array([np.nan if t is None else t for t in v], np.float32)


def m50(v):
    v = arr(v); q = len(v) // 4
    return float(np.nanmean(v[q:len(v) - q]))


def xspan(name, thr=0.5):
    r = alpha(name)
    if r is None:
        return None
    a, x0, _ = r
    xs = np.where((a > thr).any(0))[0]
    return (x0 + int(xs.min()), x0 + int(xs.max())) if len(xs) else None


KE = M.get("keyEye") or {}
CV = M.get("curves") or {}
KDY = float(RAW.get("key_eye_dy", 0))
REST = M.get("keyEyeRest")

# ---------- 1 目の高さと開き
if "R" in KE and "open" in KE["R"] and "eyeR" in CV:
    for side in "RL":
        ko, cv = KE[side]["open"], CV["eye" + side]
        dT, dB = m50(ko["B"]) - m50(cv["U"]), m50(ko["L"]) - m50(cv["L"])
        oh = m50(arr(ko["L"]) - arr(ko["B"])); fh = m50(arr(cv["L"]) - arr(cv["U"]))
        ratio = oh / max(fh, 1)
        txt = "%s: 上まぶた %+.1f・下まぶた %+.1f（+ で下）、開き %.1f / %.1f = %.2f 倍" % (side, dT, dB, oh, fh, ratio)
        if abs(dB) >= 6:
            say("FIX", "1 目の高さ", txt, '"key_eye_dy": %d（今 %d。3 倍の絵の画素）' % (round(KDY - dB / S), round(KDY)))
        else:
            say("OK", "1 目の高さ", txt)
        if side == "R":
            if REST is not None and REST < 0.95 and ratio <= 1.06:
                say("FIX", "1 目の開き", "シートの開いた目は見開いていない（%.2f 倍）のに keyEyeRest %.2f（上まぶたが下がり、平らに見える）" % (ratio, REST), '"key_eye_rest" を消す')
            elif REST is None and ratio > 1.08:
                say("WARN", "1 目の開き", "シートの開いた目が見開いている（%.2f 倍）" % ratio, '"key_eye_rest": %.2f（目安 = 目の枠の開き ÷ シートの開き）' % max(0.8, min(0.96, fh / oh)))
else:
    say("WARN", "1 目の高さ", "キーの形の目（keyEye）が無い。段階 5c の key/ が出来ていない")

# ---------- 2 瞳とまぶた
ir = alpha("瞳ベースR")
if ir is not None and "R" in KE and "open" in KE["R"]:
    a, x0, y0 = ir
    cols = np.where((a > 0.5).any(0))[0]
    cx = x0 + int((cols.min() + cols.max()) / 2)
    rows = np.where(a[:, cx - x0] > 0.5)[0]
    itop, ibot = y0 + rows.min(), y0 + rows.max()
    cv = CV["eyeR"]; ko = KE["R"]["open"]
    i = int(round(cx - cv["xa"]))
    B, L = float(ko["B"][i]), float(ko["L"][i])
    if REST is not None and REST < 1:
        B = L - REST * (L - B)
    up, dn = B - itop, ibot - L
    w = (cols.max() - cols.min()) + 1
    txt = "瞳 %d〜%d（%d×%d、縦横 %.2f）、上まぶた %.1f・下まぶた %.1f → 上のかかり %+.1f・下のかかり %+.1f（− はすき間）" % (itop, ibot, w, ibot - itop + 1, (ibot - itop + 1) / float(w), B, L, up, dn)
    if up < -2 or dn < -2:
        fit_off = ("iris_scale" in RAW or "iris_dy" in RAW) and "iris_fit_lid" not in RAW
        say("WARN", "2 瞳", txt, "iris_fit_lid（初期値）が効いていない: char.json の iris_scale・iris_dy を消す" if fit_off else "iris_fit_lid の top_overlap・bot_overlap を上げる")
    else:
        say("OK", "2 瞳", txt)

# ---------- 3 閉じた目の間（両目の目頭どうしの間）
gaps = {}
for k in ("open", "closed", "smileClosed", "o20", "smileNarrow"):
    r_, l_ = xspan("目キー_%sR" % k), xspan("目キー_%sL" % k)
    if r_ and l_:
        gaps[k] = l_[0] - r_[1]
if "open" in gaps:
    adj = RAW.get("key_eye_adjust") or {}
    for k, g in gaps.items():
        if k == "open":
            continue
        d = gaps["open"] - g
        txt = "%-11s 目頭どうしの間 %d（開いた目 %d より %d %s）" % (k, g, gaps["open"], abs(d), "狭い" if d > 0 else "広い")
        if d >= 16:
            dx = -round(d / 2.0 / S) + float((adj.get(k) or {}).get("dx", 0))
            say("WARN", "3 閉じた目", txt, '"key_eye_adjust": {"%s": {"dx": %d}}（片目ずつ外へ。sx も合わせて縮めてよい）' % (k, dx))
        else:
            say("OK", "3 閉じた目", txt)

# ---------- 4 目頭の段（R の目頭 = 右の端、L の目頭 = 左の端。目頭の側を右の端にそろえて測る）
# 開いた目の帯が、目頭だけ不自然に細い（または、目頭の先が細く二股）と、まばたきの途中・半目・keyEyeRest < 1 のふだんの目で、
# 開いた目の絵が、目頭で上へ引き伸ばされて、まつげが「カクッ」と折れる（kuro: o70 で 25 列・閉じる向きの逆転 4.4 画素）。
#   太さの比  = (そのキーの帯の太さ ÷ そのキーのまん中の太さ) ÷ (開いた目の帯の太さ ÷ 開いた目のまん中の太さ)。目頭の側 3 割で、1.4 以上の列を数える
#   逆転      = まん中では上のふちが閉じる向き（下）へ動くのに、目頭の側で上へ動く量
#   平らな列  = 開いた目の線が、目頭の端から、同じ値のまま続く列（シートの目が、目の枠より目頭の側で短い）
# まばたきの軸（o70・o50・o20）だけを FIX にする（列 15 以上・逆転 3.5 以上。WARN は列 8・逆転 2）。smileNarrow は目の形が変わるので WARN まで
# （列 15 から。akuma の笑顔の細目は 8・11 列で、折れて見えない）。jito・glare は目頭の形が違う絵なので測らない
KINK_HINT = "keyshape.py eye で目のキーを取り直す（目頭のふちを削らないのが初期値。まだ折れるなら、末尾に --edge-floor 0.45〜0.6）"
for side in "RL":
    if side not in KE or "open" not in KE[side]:
        continue
    f_ = (lambda v: v) if side == "R" else (lambda v: v[::-1])
    ko = KE[side]["open"]
    To, Bo = f_(arr(ko["T"])), f_(arr(ko["B"]))
    tho = Bo - To; n = len(tho)
    mo = float(np.nanmedian(tho[n // 4:3 * n // 4]))
    flat = 1
    while flat < n and To[n - 1 - flat] == To[-1] and Bo[n - 1 - flat] == Bo[-1]:
        flat += 1
    txt = "%s: 開いた目の線が、目頭の端から平らな列 %d" % (side, flat)
    if flat >= 12:
        say("WARN", "4 目頭の段", txt, "シートの目が、目の枠（31）より目頭の側で短い。目頭を 7 倍に拡大して、折れ・白目のかけらを見る（key_eye_trim: true）")
    else:
        say("OK", "4 目頭の段", txt)
    inner = slice(int(0.7 * n), n)
    ro = tho[inner] / max(mo, 1.0)
    for k in ("o70", "o50", "o20", "smileNarrow"):
        if k not in KE[side]:
            continue
        kk = KE[side][k]
        Tk, Bk = f_(arr(kk["T"])), f_(arr(kk["B"]))
        thk = Bk - Tk
        mk = float(np.nanmedian(thk[n // 4:3 * n // 4]))
        rk = thk[inner] / max(mk, 1.0)
        nr = rk / np.maximum(ro, 0.05)
        cnt = int(np.sum((rk >= 0.5) & (nr >= 1.4)))
        dT = Tk - To
        dmid = float(np.nanmedian(dT[n // 4:3 * n // 4]))
        rev = max(0.0, -float(np.nanmin(dT[inner]))) if dmid > 4.0 else 0.0
        txt = "%s %-11s 目頭の側 3 割で、開いた目の帯だけが細い列 %d（太さの比 1.4 倍以上。最大 %.2f）・閉じる向きの逆転 %.1f 画素" % (side, k, cnt, float(np.nanmax(nr)), rev)
        blink = k != "smileNarrow"
        if blink and (cnt >= 15 or rev >= 3.5):
            say("FIX", "4 目頭の段", txt, KINK_HINT)
        elif cnt >= (8 if blink else 15) or rev >= 2.0:
            say("WARN", "4 目頭の段", txt, KINK_HINT)
        else:
            say("OK", "4 目頭の段", txt)
    # 目頭の手前での、上まつげの上のふちの段（そのキーの線 − 開いた目の線 が、目頭の端より手前で、どれだけ大きいか）。
    # 大きいと、まばたきの途中・半目で、開いた目の絵が、目頭で上へ引き伸ばされて、先がはねる（akuma: 段 34〜45 画素。目頭まで届かない線を、
    # 端の値のまま平らに延ばしていた）。平らな列を除いた、その手前 35 列で測る
    e_ = n - flat + 1
    for k in ("o70", "o50", "o20", "smileNarrow"):
        if k not in KE[side]:
            continue
        kk = KE[side][k]
        Tk, Bk = f_(arr(kk["T"])), f_(arr(kk["B"]))
        dT = Tk - To
        cliff = float(np.nanmax(dT[max(0, e_ - 35):e_]) - dT[e_ - 1])
        thr = float((Bk[-1] - Tk[-1]) / max(1.0, Bo[-1] - To[-1]))
        txt = "%s %-11s 目頭の手前 35 列での、上のふちの段 %.1f・目頭の端の帯の太さ（開いた目の何倍か）%.2f" % (side, k, cliff, thr)
        if cliff >= 30:
            say("WARN", "4 目頭の段", txt, "そのキーの線が目頭まで届いているか見る（key_eye_adjust の dx で外へずらしたキーは、書き出しが、開いた目の線に沿って延ばす）")
        else:
            say("OK", "4 目頭の段", txt)

# ---------- 5 白目の目頭（R の目頭 = 右の端 25%）
if "R" in KE and "open" in KE["R"]:
    ko, cv = KE["R"]["open"], CV["eyeR"]
    n = len(ko["L"]); lo = int(0.75 * n)
    up = float(np.nanmax(arr(cv["L"])[lo:] - arr(ko["L"])[lo:]))
    txt = "開いた目の下まぶたが、目頭の側で、目の枠の絵より 最大 %.1f 上（+ で上）" % up
    if up >= 10:
        sl = RAW.get("key_eye_slope")
        say("FIX" if isinstance(sl, (int, float)) else "WARN", "5 白目", txt,
            '"key_eye_slope" を、キーと片側の指定にする（{"glare": {"outer": 3.5}}）' if isinstance(sl, (int, float)) else "視線を左右に振って、瞳が肌の色で切れないか見る（gazeX=±1）")
    else:
        say("OK", "5 白目", txt)

# ---------- 6 二重の線
cr = alpha("目キー_creaseR")
ck = M.get("keyEyeCrease")
if cr is not None and ck and "R" in KE and ck in KE["R"]:
    a, x0, y0 = cr
    f = float(M.get("keyEyeCreaseFollow", 0.4))
    xa = CV["eyeR"]["xa"]
    yc, To, Tc, Tk = [], [], [], {"closed": [], "smileClosed": []}
    for c in range(a.shape[1]):
        col = a[:, c]
        if col.sum() < 1:
            continue
        x = x0 + c; i = x - xa
        if not (0 <= i < len(KE["R"]["open"]["T"])):
            continue
        yc.append(y0 + float((np.arange(len(col)) * col).sum() / col.sum()))
        To.append(KE["R"]["open"]["T"][i]); Tc.append(KE["R"][ck]["T"][i])
        for k in Tk:
            Tk[k].append(KE["R"][k]["T"][i] if k in KE["R"] else np.nan)
    yc, To, Tc = arr(yc), arr(To), arr(Tc)
    clear = lambda T: float(np.nanmedian(T - (yc + (T - Tc) * f)))
    co = clear(To)
    cs = {k: clear(arr(v)) for k, v in Tk.items() if np.isfinite(arr(v)).any()}
    wcr = xspan("目キー_creaseR"); wop = xspan("目キー_openR")
    cover = (wcr[1] - wcr[0]) / float(max(1, wop[1] - wop[0])) if wcr and wop else 0
    txt = "線は %s から・動く割合 %.2f: 帯の上のふちより上に、開いた目 %+.1f、%s（線の幅は、開いた目の %.0f%%）" % (
        ck, f, co, "・".join("%s %+.1f" % (k, v) for k, v in cs.items()), 100 * cover)
    if co < 3:
        tgt = 10.0
        fs = float(np.nanmedian(To - yc) - tgt) / float(np.nanmedian(To - Tc)) if np.nanmedian(To - Tc) != 0 else 0.4
        say("FIX", "6 二重の線", txt + "。開いた目で、帯の下に隠れる", '"keyEyeCreaseFollow": %.2f（開いた目で、帯の上に約 10 画素）' % max(0.4, min(0.92, fs)))
    else:
        say("OK", "6 二重の線", txt)

# ---------- 7 口
# 表情のスタイル（char.json の "style"）。cool は、閉じた口が小さく、開いた口は 1.25〜1.55 倍の横長が正しい形。
# 書かない・cute は、前と同じ判定（kuro: 1.1 倍の WARN を消そうとして、横だけ 0.63 倍に縮め、口が正三角形 ▽ に見えた）
IS_COOL = RAW.get("style") == "cool"
WIDE_MAX = 1.65 if IS_COOL else 1.1
mn = None
try:
    mn = json.load(open(os.path.join(work, "face", "manifest.json"), encoding="utf-8"))
    mn = mn.get("notes", mn)
except Exception:
    pass
wc = xspan("口キー_closed")
if wc and mn and mn.get("mouth"):
    wb = float(mn["mouth"]["width"]) * S
    wk = float(wc[1] - wc[0] + 1)
    r = wk / wb
    txt = "閉じた口の幅 %.0f、基準画像の口 %.0f（%.2f 倍）" % (wk, wb, r)
    if r < 0.9 or r > 1.1:
        say("WARN", "7 口", txt, "key_mouth_scale を、全部の口のキーで %.2f 倍にする（今の値に掛ける）" % (1.0 / r))
    else:
        say("OK", "7 口", txt)
    for k in ("a", "e", "laugh", "i"):
        w_ = xspan("口キー_" + k)
        if w_:
            rk = (w_[1] - w_[0] + 1) / wk
            if not IS_COOL:
                say("WARN" if rk > 1.1 else "OK", "7 口", "%-6s の幅 ÷ 閉じた口 = %.2f%s" % (k, rk, "（開いた口が、閉じた口より広い。カートゥーン風に見える）" if rk > 1.1 else ""))
            else:   # cool: 横長の口が正しい。横だけ縮めて、正三角形 ▽ にしない
                say("WARN" if rk > WIDE_MAX else "OK", "7 口", "%-6s の幅 ÷ 閉じた口 = %.2f（cool の目安 1.25〜1.55 倍・%.2f まで）%s" % (
                    k, rk, WIDE_MAX, "。広すぎる" if rk > WIDE_MAX else ""), "key_mouth_scale の横を、縦と同じだけ縮める（横だけ縮めない）" if rk > WIDE_MAX else None)
# 縦の開きと、笑った口の高さ（model.json の keyMouth の線から。kuro で、口パク・カメラの口が小さく、微笑の口が下へ落ちて見えた）
KMk = (M.get("keyMouth") or {}).get("keys") or {}
if "closed" in KMk:
    qc = KMk["closed"]
    w0 = float(qc["xb"] - qc["xa"])
    cl_mid = (np.array(qc["U"], np.float32) + np.array(qc["Lo"], np.float32)) / 2
    # 開いた口の、まん中の縦の開き ÷ 閉じた口の幅（usagi・akuma: a 0.54・0.48、laugh 0.61・0.52、small 0.35・0.28。kuro の最初の口: 0.27・0.32・0.17）
    for k, lim in (("a", 0.35), ("laugh", 0.40), ("small", 0.20)):
        q = KMk.get(k)
        if not q:
            continue
        U_, L_ = np.array(q["U"], np.float32), np.array(q["Lo"], np.float32)
        c_ = len(U_) // 2
        g_ = float((L_ - U_)[max(0, c_ - 2):c_ + 3].max()) / max(w0, 1)
        if g_ < lim:
            say("WARN", "7 口", "%-6s の縦の開き ÷ 閉じた口の幅 = %.2f（%.2f 未満。口パク・カメラで、口が開いて見えにくい）" % (k, g_, lim),
                "口シートを、縦に大きく開いた口で描き直す。すぐ試すなら key_mouth_scale の縦（[横, 縦] の縦。上唇を軸に伸びる）")
        else:
            say("OK", "7 口", "%-6s の縦の開き ÷ 閉じた口の幅 = %.2f" % (k, g_))
    if IS_COOL:
        # cool だけ: 開いた口が縦長・正三角形 ▽ 寄りでないか（幅 ÷ まん中の縦の開き。kuro: a 2.77・laugh 2.96）、
        # カメラでいちばん大きく開く laugh が、a より浅くないか（kuro の v2 の口で起きた）
        gap = {}
        for k in ("a", "laugh"):
            q = KMk.get(k)
            if not q:
                continue
            U_, L_ = np.array(q["U"], np.float32), np.array(q["Lo"], np.float32)
            c_ = len(U_) // 2
            gap[k] = float((L_ - U_)[max(0, c_ - 2):c_ + 3].max())
            wh = float(q["xb"] - q["xa"]) / max(gap[k], 1e-3)
            if wh < 2.2:
                say("WARN", "7 口", "%-6s の幅 ÷ 縦の開き = %.2f（2.2 未満。cool の口が、縦長・正三角形 ▽ 寄りに見える）" % (k, wh),
                    "口シートを、横幅を広げた舟形で描き直す。key_mouth_scale で、横だけ縮めていないか（[横, 縦] で 横 < 縦 にしない）")
            else:
                say("OK", "7 口", "%-6s の幅 ÷ 縦の開き = %.2f（cool の横長の口）" % (k, wh))
        if "a" in gap and "laugh" in gap:
            if gap["laugh"] < gap["a"] * 0.95:
                say("WARN", "7 口", "laugh の縦の開き %.1f が、a の %.1f より浅い（カメラでいちばん大きく開けた口が、「あ」より小さく見える）" % (gap["laugh"], gap["a"]),
                    "key_mouth_scale の laugh の縦を上げる（例 [横, 1.45]）か、口シートを描き直す")
            else:
                say("OK", "7 口", "laugh の縦の開き %.1f ≧ a の %.1f × 0.95" % (gap["laugh"], gap["a"]))
    # 笑った閉じた口（smile）: 線全体の高さが、閉じた口より下へずれていないか（閉じた口の幅の 0.06 倍まで）。
    # 口角を上げずに、まん中だけ下へたわませて描かれると、口全体が下へ落ちて見える
    q = KMk.get("smile")
    if q and not q.get("open"):
        sm_mid = (np.array(q["U"], np.float32) + np.array(q["Lo"], np.float32)) / 2
        d_ = float(sm_mid.mean() - cl_mid.mean())
        ends_ = float((sm_mid[0] + sm_mid[-1]) / 2 - (cl_mid[0] + cl_mid[-1]) / 2)
        txt = "smile の高さ: 線の平均が閉じた口より %+.1f（下が +）、口角 %+.1f" % (d_, ends_)
        if d_ > 0.06 * w0:
            say("WARN", "7 口", txt + "（口全体が下へ落ちて見える）",
                'key_mouth_adjust: {"smile": {"dy": %d}}（3 倍の絵の画素。撮って見て決める）。描き直すなら、線のまん中を閉じた口の高さのまま、口角を上げる' % int(round(-d_ / S)))
        else:
            say("OK", "7 口", txt)

# ---------- 8 おでこ
base = alpha("頭頂ベース"); skin = alpha("輪郭ベース")
if base is not None and skin is not None:
    sz = M.get("size") or [3000, 3000]
    W_, H_ = (int(sz[0]), int(sz[1])) if isinstance(sz, list) else (int(sz.get("w", 3000)), int(sz.get("h", 3000)))
    def canvas(r):
        c = np.zeros((H_, W_), np.float32)
        a, x0, y0 = r
        h, w = a.shape
        ys, xs = max(0, y0), max(0, x0)
        c[ys:min(H_, y0 + h), xs:min(W_, x0 + w)] = a[ys - y0:min(H_, y0 + h) - y0, xs - x0:min(W_, x0 + w) - x0]
        return c
    bA, sA = canvas(base), canvas(skin)
    cov = np.zeros_like(bA)
    for l in M["layers"]:
        if l["path"] == BY["頭頂ベース"]["path"] and l["name"] != "頭頂ベース":
            cov = np.maximum(cov, canvas(alpha(l["name"])))
    btop = min((alpha(n)[2] + int(np.where((alpha(n)[0] > 0.5).any(1))[0].min()) for n in ("眉毛R", "眉毛L") if alpha(n) is not None), default=0)
    ymin = max(0, btop - 120)
    m_ = (bA > 0.1) & (sA > 0.5) & (cov < 0.5)
    m_[:ymin] = False
    # おでこの肌（髪に覆われず、見えている肌）のすぐ上（60 画素以内）に出ている所だけ（こめかみの、髪どうしのすき間は数えない。そこは髪の色で正しい）
    vis_ = ((sA > 0.5) & (cov < 0.5) & (bA < 0.1)).astype(np.uint8)
    near_ = cv2.dilate(vis_, np.ones((61, 1), np.uint8), anchor=(0, 0)) > 0          # 下へ 60 画素までの見えている肌を、上へ広げる
    m_ &= near_
    px = int(m_.sum())
    if px:
        # 確認の絵: 出ている所を赤で（出ている所のまわりを切り出す）
        ys_, xs_ = np.where(m_)
        y0_, y1_, x0_, x1_ = max(0, ys_.min() - 150), min(H_, ys_.max() + 150), max(0, xs_.min() - 150), min(W_, xs_.max() + 150)
        v_ = np.dstack([sA * 230 + (1 - sA) * 120, sA * 200 + (1 - sA) * 120, sA * 190 + (1 - sA) * 120])
        v_ = v_ * (1 - cov[..., None] * 0.6) + np.array([150, 130, 220]) * cov[..., None] * 0.6
        v_[m_] = (v_[m_] * 0.3 + np.array([255, 0, 0]) * 0.7)
        os.makedirs(os.path.join(work, "_check"), exist_ok=True)
        Image.fromarray(np.clip(v_[y0_:y1_, x0_:x1_], 0, 255).astype(np.uint8)).save(os.path.join(work, "_check", "calib_forehead.png"))
    txt = "前髪のすき間から、おでこの肌の上に出ている土台 %d 画素（眉の上 120 画素より下・見えている肌のすぐ上。赤で _check/calib_forehead.png）" % px
    if px > 100:
        say("FIX", "8 おでこ", txt, '"hair_base_clip_gaps" を確かめる（HD locks をやり直す・margin を増やす。土台に erase を書いたなら "clip_gaps": true）')
    else:
        say("OK", "8 おでこ", txt)

# ---------- 9 顔の中の位置
fc = CV.get("face", {}).get("cx")
cen = {}
for side, nm in (("R", "瞳ベースR"), ("L", "瞳ベースL")):
    r = alpha(nm)
    if r is not None:
        a, x0, y0 = r
        ys, xs = np.where(a > 0.5)
        cen[side] = (x0 + float(xs.mean()), y0 + float(ys.mean()))
if mn and len(cen) == 2:
    for side, key in (("R", "eye_L"), ("L", "eye_R")):          # 記録の eye_L は画面左 = モデルの R
        e = mn.get(key)
        if not e:
            continue
        bx, ci = e["box"], e["iris_circle_in_box"]
        bxm = (bx[0] + ci[0]) if key == "eye_L" else (bx[2] - ci[0])
        bxm, bym = FIT["ox"] + S * bxm, FIT["oy"] + S * (bx[1] + ci[1])
        dx, dy = cen[side][0] - bxm, cen[side][1] - bym
        say("WARN" if abs(dx) > 8 else "OK", "9 位置", "瞳%s の中心: 基準画像の記録から 横 %+.1f（縦 %+.1f は参考。目の高さ・瞳をまぶたに合わせると動く）" % (side, dx, dy))
    mid = (cen["R"][0] + cen["L"][0]) / 2
    if fc is not None:
        say("WARN" if abs(mid - fc) > 8 else "OK", "9 位置", "両目のまん中 %.1f・顔のまん中 %.1f（%+.1f）" % (mid, fc, mid - fc))
    if wc:
        mc = (wc[0] + wc[1]) / 2
        say("WARN" if abs(mc - mid) > 8 else "OK", "9 位置", "閉じた口のまん中 %.1f・両目のまん中 %.1f（%+.1f）" % (mc, mid, mc - mid))
# 閉じた口の高さ（基準画像の記録の口のまん中と、閉じた口のキーの、上下の端のまん中）。key_mouth_adjust の closed の dy（3 倍の絵の画素）で
# わざと動かした分は除いて見る（kuro: dy −18 で上へ）。書き出しの、口のキーの置き場所がずれていないかを見る
if mn and mn.get("mouth") and "口キー_closed" in BY:
    r = alpha("口キー_closed")
    if r is not None:
        a, x0, y0 = r
        ys = np.where(a.max(axis=1) > 0.5)[0]
        if len(ys):
            cy = y0 + (ys[0] + ys[-1]) / 2.0
            by_ = FIT["oy"] + S * float(mn["mouth"]["center"][1])
            adj = float(((RAW.get("key_mouth_adjust") or {}).get("closed") or {}).get("dy") or 0) * S
            d_ = cy - by_ - adj
            txt = "閉じた口の高さ: 基準画像の記録から 縦 %+.1f（下が +%s）" % (cy - by_, "。key_mouth_adjust の closed の dy で動かした %+.1f を除くと %+.1f" % (adj, d_) if adj else "")
            say("WARN" if abs(d_) > 10 else "OK", "9 位置", txt,
                'key_mouth_adjust: {"closed": {"dy": %d}}（3 倍の絵の画素。ほかの口のキーも同じだけ。撮って見て決める）' % int(round(-d_ / S)) if abs(d_) > 10 else None)

os.makedirs(os.path.join(work, "_check"), exist_ok=True)
p = os.path.join(work, "_check", "calib.txt")
open(p, "w", encoding="utf-8", newline="\n").write("基準画像とモデルの照らし合わせ（%s / models/%s）\n\n" % (char_name, model_name) + "\n".join(OUT) + "\n")
n_fix = sum(1 for l in OUT if l.startswith("[FIX"))
n_warn = sum(1 for l in OUT if l.startswith("[WARN"))
print("\nFIX %d・WARN %d。結果: %s" % (n_fix, n_warn, p))
