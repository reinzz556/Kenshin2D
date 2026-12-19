# -*- coding: utf-8 -*-
"""keyshape.py（目・口のキーを取る）の共通の部分: コマの切り出し・位置合わせ・見本・ならし、と、指定（--lash-fill など）の値。
リファクタリング C5 で keyshape.py から分けた（式は前と同じ）。指定の値は、keyshape.py が、走らせる前に、このモジュールの名前へ入れる
（目・口のファイルは K.<名前> で読む）。使い方と指定の説明は keyshape.py の先頭"""
import sys, os, json
import numpy as np, cv2
from PIL import Image

CW, CH = 768, 512          # コマをそろえる大きさ（見本の範囲を、この大きさに置く）
LASH_FILL = 0              # まつげの帯に囲まれた穴を、帯に入れる面積の上限（--lash-fill。0 なら前と同じ）
DARK_STATIC = None         # 黒い輪郭線・耳の線（--dark-static。見本から作る。None なら前と同じ）
WHITE_SHADE = False        # 白目の上の、赤みのある灰色の影も、白目に入れる（--white-shade。False なら前と同じ）
WHITE_WARM = 16            # 白目と見なす、色味の幅（R と、G・B の小さい方の差が、これ未満。--white-warm。16 なら前と同じ）
LOWER_RIM = 0              # 白目の下のふちの線（下まぶたの線）の全体を、下まつげの絵（under）に入れる高さ（--lower-rim。0 なら前と同じ）
WHITE_BY_LASH = False      # 白目は、濃いまつげの帯の近くにある塊だけにする（--white-by-lash。False なら前と同じ）
WHITE_MIN = 150            # 白目と見なす明るさの下限（--white-min。150 なら前と同じ）
WHITE_DIFF = 14            # 白目と見なす、肌の色との差の下限（--white-diff。14 なら前と同じ）
RED_MARGIN = 28            # 赤茶の線と見なす、肌より暗い幅（--red-margin。28 なら前と同じ）
STATIC_MIN = 0             # 白目から離れた濃い塊のうち、これより小さい物は、動かない線にしない（--static-min。0 なら前と同じ）
STATIC_THICK = 15          # --dark-static で「細い動かない線（輪郭線・耳の線）」と見なす太さの上限（楕円カーネル径。--static-thick。15 なら前と同じ）
MOUTH_FILL = False         # 開いた口の、上の線 U と下の線 Lo の間をすべて不透明にする（白い歯が肌色と近く抜ける絵柄向け。--mouth-fill。False なら前と同じ）
SOFT_LINES = False         # 下まつげ・目尻の絵を、肌より暗いぶんだけ不透明にした、なめらかな絵にする（--soft-lines。False なら前と同じ）
LASH_RB = 30               # 濃いまつげと見なす、赤みの幅（R − B が、これ未満。--lash-rb。30 なら前と同じ）
MOUTH_JOIN = 0             # 口の、いちばん大きい塊と、横にこの画素以内で並ぶ塊も、同じ口に入れる（--mouth-join。0 なら前と同じ）
MOUTH_OPEN = set()         # 高さで決めずに「中が見える口」にするコマの名前（--mouth-open。空なら前と同じ = 高さ 34 より大きい口だけ）
LASH_LUM = 84              # 濃いまつげと見なす、明るさの上限（--lash-lum。84 なら前と同じ）
LASH_TOP = False           # 濃いまつげの塊は、コマの上のふちに触れていても残す（--lash-top。False なら前と同じ）
EDGE_FLOOR = 0.0          # --edge-floor: 帯の太さの下限（まん中の太さの割合。0 なら前と同じ）
NO_EDGE_ERODE = True      # 帯の太さのならしで、目頭・目尻の端の細さを内側へ広げない（初期値。--legacy-edge-erode で False = 前の両側 ±22 列の最小）
WHITE_Y = None            # 見本で、中心がこの高さ（0〜1。上が 0）より上にある白い塊は、白目と見なさない（--white-y。None なら前と同じ）
CREASE_DARK = False       # 黒い二重の線も取る（--crease-dark。False なら前と同じ）
CREASE_KEY = None         # 二重の線を取るコマ（--crease-key。None なら前と同じ = o50・o70・smileNarrow・o20 の順に、取れた最初のコマ）


def dark_static(ref):
    """見本の中の、黒い動かない線（輪郭線・耳の線）。輪郭線を黒で描く絵柄では、輪郭線が「濃いまつげ」の色の条件に入り、
    目尻のはねと 1 つにつながって、コマのふちに触れる塊として外される（9 コマ中 7 コマで、線が取れなかった例がある）。
    濃い色のうち、細く（太い面を開いて残らない）、コマのふちに触れる線だけを取る。はねと交わる所は、太い面の一部なので残る"""
    r, g, b = ref[..., 0], ref[..., 1], ref[..., 2]
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    dk = ((lum < LASH_LUM) & ((r - b) < LASH_RB)).astype(np.uint8)
    core = cv2.morphologyEx(dk, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (STATIC_THICK, STATIC_THICK)))   # 輪郭線は、太さ 8〜10 画素（拡大率が高い絵柄は --static-thick）
    thin = dk & (1 - cv2.dilate(core, np.ones((3, 3), np.uint8)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(thin, connectivity=8)
    m = np.zeros((CH, CW), np.uint8)
    for k in range(1, n):
        x, y, w, h, a_ = st[k]
        if x <= 1 or y <= 1 or x + w >= CW - 1 or y + h >= CH - 1:
            m[lab == k] = 1
    m = cv2.dilate(m, np.ones((9, 9), np.uint8))           # 描かせたコマの輪郭線は、見本と数画素ずれる。はねの下に、輪郭線の短い切れ端が残った
    far = np.zeros((CH, CW), np.uint8)
    # 白目の近くに無い、濃い色の塊（眉・耳の中の線・鼻の影）も、動かない線。目のまわりを広く切り出すと、コマのふちに触れない塊として残り、
    # まぶたと一緒に動いてしまう（眉が、目のすぐ上にある絵柄）。白目の近くの塊（まつげの帯。輪郭線と交わっていても）は残す
    mn = ref.min(2)
    w0 = ((mn > 150) & ((r - np.minimum(g, b)) < WHITE_WARM)).astype(np.uint8)
    wn_, wl_, ws_, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(w0, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), connectivity=8)
    cand_ = [k for k in range(1, wn_) if ws_[k, 4] >= 300 and ws_[k, 0] > 1 and ws_[k, 0] + ws_[k, 2] < CW - 1 and ws_[k, 1] + ws_[k, 3] < CH - 1]
    if WHITE_Y is not None:                                # 白い眉を、白目と取りちがえない（取りちがえると、まつげの帯が「白目から離れた塊」になって、動かない線にされる）
        cand_ = [k for k in cand_ if ws_[k, 1] + ws_[k, 3] / 2.0 >= WHITE_Y * CH]
    if cand_:
        main_ = wl_ == max(cand_, key=lambda k: ws_[k, 4])
        near_ = cv2.dilate(main_.astype(np.uint8), np.ones((31, 31), np.uint8)) > 0
        dn_, dl_, dst_, _ = cv2.connectedComponentsWithStats(dk, connectivity=8)
        # 目の中（まつげの帯と、瞳のふちに囲まれた所）。見本には瞳が写っているので、瞳孔の黒い輪は「白目から離れた塊」になる。
        # それを動かない線にすると、閉じかけた目・笑って閉じた目で、下りてきたまつげの帯が、瞳孔のあった所で切れる（シートに瞳は無い）
        eye_ = np.zeros((CH, CW), bool)
        for k in range(1, dn_):
            if ((dl_ == k) & near_).any():
                eye_ |= dl_ == k
        eye_ &= ~(m > 0)                                   # 輪郭線・耳の線（はねと交わって、帯とつながっている）は除く
        ff_ = (eye_ | main_).astype(np.uint8); fm_ = np.zeros((CH + 2, CW + 2), np.uint8); cv2.floodFill(ff_, fm_, (0, 0), 2)
        inside_ = ff_ != 2
        iy_, ix_ = np.where(inside_)
        if len(ix_):
            # 目の中にある、ほかの白（瞳の向こう側の白目・瞳の光）のそばも、「白目の近く」（目頭側の、まつげの短い線が、帯から離れた塊になる）
            for k in cand_:
                cx_, cy_ = ws_[k, 0] + ws_[k, 2] / 2.0, ws_[k, 1] + ws_[k, 3] / 2.0
                if ix_.min() - 16 <= cx_ <= ix_.max() + 16 and iy_.min() - 16 <= cy_ <= iy_.max() + 16:
                    near_ |= cv2.dilate((wl_ == k).astype(np.uint8), np.ones((31, 31), np.uint8)) > 0
        for k in range(1, dn_):
            cm_ = dl_ == k
            if not (cm_ & near_).any() and (cm_ & ~inside_).any():
                if STATIC_MIN and dst_[k, 4] < STATIC_MIN:
                    continue                               # 小さな塊（はねのそばの短い毛・下まつげの点）は、動かない線にしない（--static-min）
                far[cm_] = 1
    return (m > 0) | (cv2.dilate(far, np.ones((13, 13), np.uint8)) > 0)  # 眉のふちの細い線も残らないように、広めに
NM = 33                    # 口の線の点の数


def cells(path, rows, cols):
    im = Image.open(path).convert("RGB"); w, h = im.size; cw, ch = w / cols, h / rows
    return [np.asarray(im.crop((round(c * cw), round(r * ch), round((c + 1) * cw), round((r + 1) * ch))).resize((CW, CH), Image.LANCZOS)).astype(np.float32)
            for r in range(rows) for c in range(cols)]


def best_shift(ref, cell, mask, R=22):
    """表情で変わらない所（mask）で、見本といちばん合うずれを探す。粗く探してから、細かく"""
    A = cv2.cvtColor(ref.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    B = cv2.cvtColor(cell.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    def score(dx, dy):
        return float(np.abs(A - np.roll(np.roll(B, dy, 0), dx, 1))[mask].mean())
    best = (1e9, 0, 0)
    for dy in range(-R, R + 1, 2):
        for dx in range(-R, R + 1, 2):
            s = score(dx, dy)
            if s < best[0]:
                best = (s, dx, dy)
    _, bx, by = best
    for dy in range(by - 2, by + 3):
        for dx in range(bx - 2, bx + 3):
            s = score(dx, dy)
            if s < best[0]:
                best = (s, dx, dy)
    return best


def load_ref(refjson, nohair):
    box = json.load(open(refjson))["box"]
    nb = Image.open(nohair).convert("RGBA")
    bg = Image.new("RGBA", nb.size, (255, 255, 255, 255)); bg.alpha_composite(nb)
    ref = np.asarray(bg.convert("RGB").crop(tuple(box)).resize((CW, CH), Image.LANCZOS)).astype(np.float32)
    return box, ref


def static_lines(ref, skin_ref, kind):
    """見本の中の、動かない線（輪郭線・耳・ほほの線・鼻）: 肌と違う色の塊のうち、ふちに触れるもの"""
    rnon = (np.abs(ref - skin_ref).max(2) > 34)
    lum = 0.3 * ref[..., 0] + 0.59 * ref[..., 1] + 0.11 * ref[..., 2]
    if kind == "eye":
        # 目尻のはねは、輪郭線や耳に重なる。濃いまつげの色（暗い紫〜黒）は、動かない線に入れない（赤茶の輪郭線・耳の線だけ）
        rnon &= lum > 80
    rn, rlab, rst, _ = cv2.connectedComponentsWithStats(rnon.astype(np.uint8), connectivity=8)
    static = np.zeros((CH, CW), np.uint8)
    for k in range(1, rn):
        x, y, w, h, a_ = rst[k]
        if x <= 1 or x + w >= CW - 1 or y + h >= CH - 1 or (kind == "mouth" and y <= 1):
            if kind == "eye" and x > CW * 0.12 and x + w < CW * 0.9 and y + h < CH - 1:
                continue                                   # コマの上のふちにだけ触れる、まん中の塊（眉など）は、ここでは外さない
            static[rlab == k] = 1
    return cv2.dilate(static, np.ones((9, 9), np.uint8))


def align(cs, ref, kind):
    st = np.zeros((CH, CW), bool)
    if kind == "eye":
        st[:, :int(CW * 0.16)] = True; st[int(CH * 0.62):, int(CW * 0.82):] = True
    else:
        st[int(CH * 0.45):, :int(CW * 0.22)] = True; st[int(CH * 0.45):, int(CW * 0.78):] = True; st[:int(CH * 0.14), int(CW * 0.4):int(CW * 0.6)] = True
    st[:8] = False; st[-8:] = False; st[:, :8] = False; st[:, -8:] = False
    skin_ref = np.median(ref.reshape(-1, 3), 0)
    out = []
    for c in cs:
        d, dx, dy = best_shift(ref, c, st)
        c = np.roll(np.roll(c, dy, 0), dx, 1)
        skin = np.median(c.reshape(-1, 3), 0)
        c = np.clip(c + (skin_ref - skin), 0, 255)
        out.append((c, dx, dy, skin - skin_ref))
    return out, skin_ref


def soft_rgba(c, mask, core_erode=2):
    """mask の所だけを残した透過の絵。ふちの画素は、肌や白目の色が混じっているので、色は内側の色を外へのばして使い、不透明度だけをなめらかにする"""
    m = mask.astype(np.uint8)
    core = cv2.erode(m, np.ones((2 * core_erode + 1, 2 * core_erode + 1), np.uint8))
    if core.sum() < 20:
        core = m
    rgb = c.copy().astype(np.uint8)
    # 内側の色を、外へのばす（近い core の色で埋める）
    inp = cv2.inpaint(rgb, ((1 - core) * 255).astype(np.uint8), 4, cv2.INPAINT_TELEA) if core.sum() < core.size else rgb
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.9)
    a = np.clip((a - 0.25) / 0.5, 0, 1)
    return np.dstack([inp, (a * 255)]).astype(np.uint8)


def matte_rgba(c, mask, skin_ref, block, grow=9, d0=5.0, d1=24.0):
    """mask（線と影の、おおよその形）のまわりを、肌より暗いぶんだけ不透明にした、透過の絵（--soft-lines）。
    色は、コマの色そのまま。不透明度 = （肌の明るさ − その画素の明るさ）を d0〜d1 で 0〜1 にした値 ×（mask を grow 画素 広げて、ふちをぼかした範囲）。
    線（肌より 50 ほど暗い）は不透明、淡い影（10〜20 暗い）は半透明、肌と同じ明るさの所は透明になる。形のふちは、しきい値の切り口ではなく、
    絵の濃淡のとおりに薄れる。block（白目・まつげの帯とそのふち）は、入れない"""
    m = cv2.dilate(mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1)))
    reg = np.clip((cv2.GaussianBlur(m.astype(np.float32), (0, 0), grow * 0.45) - 0.15) / 0.7, 0, 1)
    lum = 0.3 * c[..., 0] + 0.59 * c[..., 1] + 0.11 * c[..., 2]
    skin_lum = float(0.3 * skin_ref[0] + 0.59 * skin_ref[1] + 0.11 * skin_ref[2])
    a = np.clip((skin_lum - lum - d0) / (d1 - d0), 0, 1) * reg
    a[block] = 0
    a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 0.6)
    a[block] = 0
    return np.dstack([np.clip(c, 0, 255), a * 255]).astype(np.uint8)


def smooth1(v, sig=2.0):
    v = np.asarray(v, np.float32)
    k = max(1, int(sig * 3)); xs = np.arange(-k, k + 1); g = np.exp(-(xs / sig) ** 2 / 2); g /= g.sum()
    p = np.pad(v, k, mode="edge")
    return np.convolve(p, g, "valid")


def med1(v, k=5):
    v = np.asarray(v, np.float32); h = k // 2
    p = np.pad(v, h, mode="edge")
    return np.array([np.median(p[i:i + k]) for i in range(len(v))], np.float32)
