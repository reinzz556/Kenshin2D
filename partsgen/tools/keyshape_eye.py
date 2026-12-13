# -*- coding: utf-8 -*-
"""keyshape.py（目・口のキーを取る）の、目: まつげ・白目・下まぶたの線・二重の線を分けて、キーの絵と線を作る（do_eye）。
リファクタリング C5 で keyshape.py から分けた（式は前と同じ。指定の値は K.<名前>）。使い方は keyshape.py の先頭"""
import sys, os, json
import numpy as np, cv2
from PIL import Image
import keyshape_common as K
from keyshape_common import CW, CH, NM, dark_static, cells, best_shift, load_ref, static_lines, align, soft_rgba, matte_rgba, smooth1, med1


# ---------------------------------------------------------------- 目
def eye_masks(c, skin_ref, static=None):
    """コマから、まつげ（濃い線: 上まつげ・二重・下まつげ・目のふちの線）と、白目を分ける。
    色で 3 つに分ける: 濃いまつげ（暗い紫〜黒）、赤茶の細い線（下まつげ・二重・目尻の線。顔の輪郭線・耳の線も同じ色）、白目。
    赤茶の線は、コマのふちに触れる塊（輪郭線・耳）を外す。濃いまつげは、目尻のはねが輪郭線に重なっていても、色で分かれるので残る"""
    diff = np.abs(c - skin_ref).max(2)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    mn = c.min(2)
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    skin_lum = float(0.3 * skin_ref[0] + 0.59 * skin_ref[1] + 0.11 * skin_ref[2])
    white0 = (mn > K.WHITE_MIN) & ((r - np.minimum(g, b)) < K.WHITE_WARM) & (diff > K.WHITE_DIFF)
    if K.WHITE_SHADE:
        # 影の灰色: 色の幅が小さく（肌は R と B の差が 60 くらい）、B が G より小さくない（紫がかっている）
        white0 = white0 | ((mn > 150) & ((c.max(2) - mn) < 30) & (b >= g - 4) & (diff > 14))
    lashdark = (lum < K.LASH_LUM) & ((r - b) < K.LASH_RB)        # 濃いまつげ（紫がかった黒）。輪郭線・耳の線は、暗くても赤茶（R が B より大きい）。赤茶がかった黒のまつげは --lash-rb
    red = (diff > 34) & ~white0 & ~lashdark & (lum < skin_lum - K.RED_MARGIN)
    if K.DARK_STATIC is not None:                         # 黒い輪郭線・耳の線は、まつげにも、赤茶の線にも入れない（--dark-static）
        lashdark = lashdark & ~K.DARK_STATIC
        red = red & ~K.DARK_STATIC

    def inner(mask, close=3, amin=30, top_ok=False):
        m = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((close, close), np.uint8))
        n, lab, st, cen = cv2.connectedComponentsWithStats(m, connectivity=8)
        keep = np.zeros((CH, CW), bool)
        for k in range(1, n):
            x, y, w, h, a = st[k]
            if a < amin or x <= 1 or x + w >= CW - 1 or y + h >= CH - 1 or (y <= 1 and not top_ok):
                continue
            if cen[k][1] > CH * 0.86 or cen[k][0] > CW * 0.93 or cen[k][1] < CH * 0.1:
                continue
            keep[lab == k] = True
        return keep & mask

    dk = inner(lashdark, amin=40, top_ok=K.LASH_TOP)
    if K.LASH_FILL:
        # 目尻のはねの中の、赤みのある暗い影は、濃いまつげの色の条件から外れて、帯の中の穴になる。帯に囲まれた小さな穴だけを、帯に入れる
        ff_ = dk.astype(np.uint8).copy(); m_ = np.zeros((CH + 2, CW + 2), np.uint8); cv2.floodFill(ff_, m_, (0, 0), 2)
        hn_, hlab_, hst_, _ = cv2.connectedComponentsWithStats((ff_ == 0).astype(np.uint8), connectivity=4)
        for k_ in range(1, hn_):
            if hst_[k_, 4] <= K.LASH_FILL:
                dk |= hlab_ == k_
    if K.DARK_STATIC is not None:
        # まつげは、いちばん大きい帯と、そこから 15 画素以内の塊だけ（眉のふちの細い線・もう片方の眉の端など、離れた切れ端を落とす）
        dn_, dl_, dst_, _ = cv2.connectedComponentsWithStats(dk.astype(np.uint8), connectivity=8)
        if dn_ > 1:
            bb_ = 1 + int(np.argmax(dst_[1:, 4]))
            near_ = cv2.dilate((dl_ == bb_).astype(np.uint8), np.ones((31, 31), np.uint8)) > 0
            dk0_ = dk
            dk = np.isin(dl_, [k_ for k_ in range(1, dn_) if k_ == bb_ or (near_ & (dl_ == k_)).any()])
            if K.CREASE_DARK:
                eye_masks.dark_off = dk0_ & ~dk           # 帯から離れて、まつげから外した黒い塊（黒い二重の線の候補。--crease-dark）
    if K.LASH_RB != 30 or K.LASH_LUM != 84:
        # --lash-rb・--lash-lum で、濃いまつげの色の幅を広げたとき: 帯に入らなかった暗い画素（下まぶたの線の濃い所・下まつげのとげの芯）は、
        # 赤茶の線として扱う。広げた色の幅には、下まぶたの線（例 (105,51,52)）も入る。帯から離れた塊は、上で、まつげから外されるので、
        # そのままだと、まつげにも、赤茶の線にも入らず、下まつげの絵（under）から、線の濃い所だけが抜ける
        red = red | (lashdark & ~dk & (diff > 34) & ~white0 & (lum < skin_lum - K.RED_MARGIN))
    rd = inner(red, amin=24)
    # 白目: いちばん大きい塊（鼻の光などの小さい白は外す）。穴は埋める
    wn, wlab, wst, wcen = cv2.connectedComponentsWithStats(cv2.morphologyEx(white0.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), connectivity=8)
    wmain = np.zeros((CH, CW), bool)
    eg_ = 12 if K.DARK_STATIC is not None else 1     # 目のまわりを広く切り出したコマでは、ふちの近くに背景の白い切れ端がある（白目の無いコマで、白目に選ばれた）
    cand = [k for k in range(1, wn) if wst[k, 4] >= 300 and wst[k, 0] > eg_ and wst[k, 0] + wst[k, 2] < CW - eg_ and wst[k, 1] > (eg_ if eg_ > 1 else -1) and wst[k, 1] + wst[k, 3] < CH - eg_ and wcen[k][0] < CW * 0.86]
    if K.WHITE_BY_LASH:
        # 白目は、まつげの帯のすぐ下にある。帯から離れた、色味のない明るい塊（灰色・白の眉）は、白目にしない（--white-by-lash）
        nd_ = cv2.dilate(dk.astype(np.uint8), np.ones((41, 41), np.uint8)) > 0
        cand = [k for k in cand if ((wlab == k) & nd_).any()]
    if cand:
        big = max(cand, key=lambda k: wst[k, 4])
        wmain = cv2.dilate((wlab == big).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        wmain &= ~dk
        ff = wmain.astype(np.uint8).copy(); m = np.zeros((CH + 2, CW + 2), np.uint8); cv2.floodFill(ff, m, (0, 0), 2)
        wmain = (ff != 2) & ~dk
    # 赤茶の線（下まつげ・目尻の線・二重の線）は、コマごとに、輪郭線とつながったり離れたりして、取れ方がそろわない。
    # キーの絵には入れず（濃いまつげだけにする）、開いた目のコマからだけ取り出して、別の 1 枚（under）にする:
    #   下まつげ・目尻の線 = 白目から 27 画素以内の赤茶 / 二重の線 = 上まつげの帯のすぐ上（白目の左右の範囲の中）の赤茶
    under = np.zeros((CH, CW), bool)
    if wmain.sum() > 300:
        nearw = cv2.dilate(wmain.astype(np.uint8), np.ones((55, 55), np.uint8)) > 0
        wx = np.where(wmain.any(0))[0]; wy = np.where(wmain.any(1))[0]
        above = np.zeros((CH, CW), bool)
        above[max(0, wy.min() - 150):wy.min() + 10, wx.min():min(CW, wx.max() + 50)] = True
        neard = cv2.dilate(dk.astype(np.uint8), np.ones((91, 91), np.uint8)) > 0
        under = red & ((nearw) | (above & neard)) & ~wmain & ~dk
        n, lab, st, cen = cv2.connectedComponentsWithStats(under.astype(np.uint8), connectivity=8)
        # 小さな切れ端は落とす（帯より上は、二重の線だけを残したいので、大きめの塊だけ）
        ymid = (wy.min() + wy.max()) / 2
        up = [k for k in range(1, n) if cen[k][1] < wy.min()]
        upbig = max(up, key=lambda k: st[k, 4]) if up else -1
        under = np.isin(lab, [k for k in range(1, n) if (k == upbig) or (k not in up and st[k, 4] >= 12)])
    if K.LOWER_RIM and wmain.sum() > 300:
        # 白目の下のふちの線（下まぶたの線）: 列ごとに、白目のいちばん下の画素のすぐ下 LOWER_RIM 画素のうち、肌よりはっきり暗い所（黒も赤茶も）。
        # 下まつげの絵（under）に入れる（開いた目のコマのぶんだけが、eye_under.png になる）。under は、下まぶたの線 L について動くので、
        # 笑って細めた目（下まぶたが上がって、瞳を切る）でも、瞳の下に線が付く
        darkish_ = (diff > 34) & ~white0 & (lum < skin_lum - K.RED_MARGIN)
        below_ = np.zeros((CH, CW), bool)
        for x_ in np.where(wmain.any(0))[0]:
            yb_ = int(np.where(wmain[:, x_])[0].max())
            below_[yb_ + 1:yb_ + 1 + K.LOWER_RIM, x_] = True
        rim_ = darkish_ & below_
        if K.DARK_STATIC is not None:
            rim_ &= ~K.DARK_STATIC
        rim_ = cv2.morphologyEx(rim_.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0      # 1 画素の点は入れない
        under = under | (rim_ & ~wmain)
        eye_masks.rim = rim_ & ~wmain                      # do_eye が、まつげの帯と重なる所（線の黒い所）も、下まつげの絵に残すために使う
    return dk & ~wmain, wmain, under, red & ~wmain


def split_corner(under, white):
    """under のうち、目尻・目頭の線（白目の左右の端の外側にあって、白目の下のふちより上にある所）。目を閉じると、まつげの帯に隠れる"""
    wx = np.where(white.any(0))[0]; wy = np.where(white.any(1))[0]
    w = wx.max() - wx.min(); h = wy.max() - wy.min()
    yy, xx = np.mgrid[0:CH, 0:CW]
    side = (xx < wx.min() + 0.07 * w) | (xx > wx.max() - 0.05 * w)
    corner = under & side & (yy < wy.max() - 0.18 * h) & (yy > wy.min() - 4)
    # 目尻の影（下まぶたの線の目尻側にある、太い くさび形）は、全体を、目尻の線の側へ入れる。上の「白目の端から 7%」で縦に切ると、くさびの右半分が
    # 下まつげの側に残り、目を閉じたとき、まつげの帯の下に、切り口のまっすぐな しみ として見えた。
    # 下まつげの線は細いので、太さで分ける（太い所のうち、目尻側のいちばん大きい塊 = くさび）。
    # 下まつげの側（keep）には、くさびの「ほほ側のふち」（下まぶたの線の続き）だけを残す。開いた目では、その上に、くさびを重ねて描くので、境目は出ない
    low = under & (yy > wy.min() + 0.25 * h)
    body = cv2.morphologyEx(low.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    body[:, int(wx.min() + 0.5 * w):] = 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(body, connectivity=8)
    keep = under & ~corner
    if n > 1:
        big = 1 + int(np.argmax(st[1:, 4]))
        if st[big, 4] >= 120:
            wedge = (cv2.dilate((lab == big).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) > 0) & under
            corner = corner | wedge
            # ほほ側のふち: 肌（赤茶でも白目でもない所）から 3.5 画素以内で、白目の下から 3 割の高さより下（閉じたまつげの帯より上へ、線が出ないように）
            skin = ~(under | white)
            near_skin = cv2.dilate(skin.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) > 0
            below_white = np.zeros((CH, CW), bool)                 # 白目より下（白目の列では、白目の下のふちより下）。くさびの、白目側のふちは残さない
            for x in range(CW):
                ys = np.where(white[:, x])[0]
                below_white[(ys.max() + 1 if len(ys) else int(wy.min() + 0.5 * h)):, x] = True
            keep = (under & ~corner) | (wedge & near_skin & below_white & (yy > wy.min() + 0.72 * h))
    return corner, keep


def crease_mask(lash, red, T, xa, xb, c=None, dark=None):
    """二重の線: まつげの帯の上のふち T より上にある赤茶の線（いちばん大きい塊と、まつげのはねで切れた続き）。無ければ None。
    dark（--crease-dark）: 帯から離れた黒い塊。帯の上のふちから 60 画素以内の物を、線の候補に足す（眉の下のふちを拾わないため、赤茶の 100 画素より狭い）"""
    m = np.zeros((CH, CW), bool)
    dm = np.zeros((CH, CW), bool)
    for x in range(max(0, xa - 60), min(CW, xb + 70)):
        i = min(max(x - xa, 0), len(T) - 1)
        y1 = int(T[i]) - 1 + (10 if x > xb else 0)
        y0 = max(0, y1 - 100)
        if y1 > y0:
            m[y0:y1, x] = red[y0:y1, x]
            if dark is not None:
                dm[max(0, y1 - 60):y1, x] = dark[max(0, y1 - 60):y1, x]
    m &= ~lash
    if c is not None:
        # まつげのはねのふち（黒と肌色が混じった、暗い赤茶）は、線に入れない。入れると、はねが線を横切る所に、小さな こぶ が残る。
        # 二重の線は、明るい赤〜ピンク（R が大きい）
        m &= c[..., 0] > 150
    m |= dm & ~lash
    n, lab, st, cen = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
    if n <= 1:
        return None
    big = 1 + int(np.argmax(st[1:, 4]))
    keep = lab == big
    near = cv2.dilate(keep.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 11))) > 0
    for i in range(1, n):
        if i != big and st[i, 4] >= 20 and (near & (lab == i)).any():
            keep |= lab == i
    return keep


def crease_rgba(c, keep):
    """二重の線の絵。まつげのはねが横切って切れている所は、線の色でつなぐ（線は、まつげの下に敷く。目を閉じると、はねが下がって、切れ目が見えてしまう）"""
    m = keep.astype(np.uint8)
    full = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (27, 5)))
    core = cv2.erode(m, np.ones((3, 3), np.uint8))
    if core.sum() < 20:
        core = m
    rgb = c.copy().astype(np.uint8)
    inp = cv2.inpaint(rgb, ((1 - core) * 255).astype(np.uint8), 4, cv2.INPAINT_TELEA)
    a = cv2.GaussianBlur(full.astype(np.float32), (0, 0), 0.9)
    a = np.clip((a - 0.25) / 0.5, 0, 1)
    return np.dstack([inp, (a * 255)]).astype(np.uint8), full > 0


def eye_lines(lash, white, xr=None):
    """列ごとの、上まつげの帯の上のふち T・下のふち B・下まぶたの線 L（白目の下のふち）。xr = (xa, xb) を渡すと、その範囲で出す"""
    has_white = white.sum() > 300
    T = np.full(CW, np.nan, np.float32); B = T.copy(); Lw = T.copy()
    # 上まつげの帯 = まつげの塊のうち、いちばん大きいもの
    n, lab, st, cen = cv2.connectedComponentsWithStats(lash.astype(np.uint8), connectivity=8)
    if n <= 1:
        return None
    big = 1 + int(np.argmax(st[1:, 4]))
    band = lab == big
    if has_white:
        cols = np.where(white.any(0))[0]
        for x in cols:
            ys = np.where(white[:, x])[0]
            b, l = ys.min(), ys.max() + 1
            # 白目のすぐ上の、まつげの続き（1〜3 画素のすき間は許す）
            y = b - 1; gap = 0; top = None
            while y >= 0 and gap <= 4:
                if lash[y, x]:
                    top = y; gap = 0
                else:
                    gap += 1
                y -= 1
            if top is None:
                continue
            T[x], B[x], Lw[x] = top, b, l
    else:
        for x in np.where(band.any(0))[0]:
            ys = np.where(band[:, x])[0]
            # その列の、いちばん太い連続
            runs = np.split(ys, np.where(np.diff(ys) > 2)[0] + 1)
            r = max(runs, key=len)
            T[x], B[x] = r.min(), r.max() + 1
            Lw[x] = B[x]
    ok = np.where(~np.isnan(T))[0]
    if len(ok) < 20:
        return None
    xa, xb = (int(ok.min()), int(ok.max())) if xr is None else xr
    xs = np.arange(xa, xb + 1)
    def fill(v):
        o = np.where(~np.isnan(v))[0]
        return np.interp(xs, o, v[o])           # 範囲の外は、端の値
    T2, B2, L2 = fill(T), fill(B), fill(Lw)
    if has_white:
        # 白目の無い列（目頭・目尻の外）は、上下のまぶたが合わさる所。B と L を、白目の端の列の高さのまん中へ寄せる
        wx = np.where(white.any(0))[0]
        for i, x in enumerate(xs):
            if x < wx.min() or x > wx.max():
                e = wx.min() if x < wx.min() else wx.max()
                mid = (B[e] + Lw[e]) / 2 if not np.isnan(B[e]) else B2[i]
                B2[i] = L2[i] = mid
                T2[i] = min(T2[i], mid - 2)
    B2, L2 = smooth1(med1(B2), 2.5), smooth1(med1(L2), 2.5)
    # 帯の上のふちは、上へ出る毛（はね）を除いた、帯の本体のふち。太さを、左右 ±22 列の最小でならしてから、B から引く
    th = np.maximum(B2 - T2, 2)
    k = 22; p = np.pad(th, k, mode="edge")
    th_min = np.array([p[i:i + 2 * k + 1].min() for i in range(len(th))], np.float32)
    if K.NO_EDGE_ERODE:
        # 初期値（前の --no-edge-erode）: 両側 ±22 列の最小は、目頭・目尻の端の細さ（2 画素）を、内側 22 列まで広げ、そこで帯の上のふち T が
        # B まで落ちる（akuma: 開いた目の目頭の手前で、帯の太さが 26 → 1.3 に崩れた。細めた目のキーは 28 のまま）。
        # 目を細めると、その列だけ帯の動きが無くなり、まつげの先が取り残されて、目頭で「カクッ」と折れ、縦の筋になった。
        # 端の側（両端の 3 割）は、まん中の側だけを見る片側の最小にする（はね = まん中の太さの山は、これまでどおり削る）
        n_ = len(th); mid_ = n_ // 2
        th_in = np.array([th[i:min(n_, i + k + 1)].min() if i < mid_ else th[max(0, i - k):i + 1].min() for i in range(n_)], np.float32)
        u_ = np.linspace(0.0, 1.0, n_, dtype=np.float32)
        w_ = np.clip((np.abs(u_ - 0.5) - 0.18) / 0.14, 0.0, 1.0)
        th = th_min * (1.0 - w_) + np.maximum(th_min, th_in) * w_
        if K.EDGE_FLOOR > 0:
            # --edge-floor <割合>: 帯の太さを、まん中の太さのこの割合より細くしない（端の 5% だけ、半分まで下げる）。
            # 開いた目の絵は、目頭の端で急に細く終わるので、端の 10 列ほどは、帯の上のふち T が下のふち B に張り付き、
            # まばたきの途中で、目頭の先が取り残されて小さく折れた（akuma。--no-edge-erode のあとに残った約 8 画素）
            core_ = float(np.median(th[n_ // 4: 3 * n_ // 4]))
            e_ = np.clip(np.minimum(u_, 1.0 - u_) / 0.05, 0.0, 1.0)
            th = np.maximum(th, K.EDGE_FLOOR * core_ * (0.5 + 0.5 * e_))
    else:
        th = th_min
    T2 = B2 - smooth1(th, 6.0)
    B2 = np.maximum(B2, T2 + 2); L2 = np.maximum(L2, B2)
    return xa, xb, T2, B2, L2


def eye_diag(out, data):
    """確かめの数字を出す（出力のファイルは変えない）。
    閉じた目の目頭のせり出し: 開いた目のまつげの目頭の端（画面左の目の、右の端）より、閉じた目のまつげが、鼻の側へ出ていないか
    （出ていると、目を閉じたとき、目と目が近く見える。char.json の key_eye_adjust で、dx・sx を直す）。
    二重の線の、開いた目での余裕: エンジンは、二重の線を、帯の動きの keyEyeCreaseFollow（書かなければ 0.4）だけ動かす。
    開いた目で、線が、帯の上のふち T より上に見えるか（負なら、帯の下に隠れる）"""
    keys = data.get("keys", {})
    def xmax(n):
        p_ = os.path.join(out, "eye_%s.png" % n)
        if not os.path.isfile(p_):
            return None
        a_ = np.asarray(Image.open(p_).convert("RGBA"))[..., 3] > 128
        xs_ = np.where(a_.any(0))[0]
        return int(xs_.max()) if len(xs_) else None
    xo = xmax("open") if "open" in keys else None
    if xo is not None:
        for n in ("closed", "smileClosed", "o20", "smileNarrow", "shut"):
            xk = xmax(n) if n in keys else None
            if xk is None:
                continue
            d_ = xk - xo
            print("目頭の端: %-11s %+d（開いた目より、鼻の側へ + 画素）%s" % (n, d_, "  注意: 閉じると目と目が近く見える。char.json の key_eye_adjust（dx・sx）を検討" if d_ >= 12 else ""))
    if "open" in keys:
        # 目頭の段: 開いた目の帯だけが、目頭の側（右の 30%）で細いか。細いと、まばたきの途中・半目・keyEyeRest < 1 のふだんの目で、
        # 開いた目の絵が目頭で上へ引き伸ばされ、まつげの先が取り残されて「カクッ」と折れる・縦の筋になる。
        #   太さの比 = (そのキーの帯の太さ ÷ そのキーのまん中の太さ) ÷ (開いた目の帯の太さ ÷ 開いた目のまん中の太さ)。1.4 以上の列を数える
        #   逆転     = まん中では上のふちが閉じる向き（下）へ動くのに、目頭の側で上へ動く量（画素）
        # base_calib.py（PY calib）の「4 目頭の段」と同じ数え方（あちらは書き出したモデルで測り、o70・o50・o20 は 15 列・3.5 画素で FIX）
        ko = keys["open"]
        def col_(k_, x):
            i_ = x - k_["xa"]
            t_, b_ = k_["T"][i_], k_["B"][i_]
            return (np.nan, np.nan) if t_ is None or b_ is None else (float(t_), float(b_))
        def mid_th(k_):
            th_ = np.array([np.nan if (t_ is None or b_ is None) else b_ - t_ for t_, b_ in zip(k_["T"], k_["B"])], np.float32)
            return float(np.nanmedian(th_[len(th_) // 4: 3 * len(th_) // 4])), th_
        mo_, tho = mid_th(ko)
        half_ = 0.5 * mo_
        for n in ("o70", "o50", "o20", "smileNarrow", "jito"):
            if n not in keys:
                continue
            kn = keys[n]
            mk_, _ = mid_th(kn)
            x0_, x1_ = max(ko["xa"], kn["xa"]), min(ko["xb"], kn["xb"])
            xi_ = range(int(x1_ - 0.3 * (x1_ - x0_)), x1_ + 1)
            cnt_ = 0; nmax_ = 0.0; cnt2_ = 0; dTi_ = []
            for x in xi_:
                to_, bo_ = col_(ko, x); tk_, bk_ = col_(kn, x)
                if np.isnan(to_) or np.isnan(tk_):
                    continue
                if (bo_ - to_) < half_ and (bk_ - tk_) >= half_:
                    cnt_ += 1
                rk_ = (bk_ - tk_) / max(mk_, 1.0); ro_ = (bo_ - to_) / max(mo_, 1.0)
                nr_ = rk_ / max(ro_, 0.05)
                nmax_ = max(nmax_, nr_)
                if rk_ >= 0.5 and nr_ >= 1.4:
                    cnt2_ += 1
                dTi_.append(tk_ - to_)
            dTm_ = [col_(kn, x)[0] - col_(ko, x)[0] for x in range(int(x0_ + 0.25 * (x1_ - x0_)), int(x0_ + 0.75 * (x1_ - x0_)) + 1)]
            dmid_ = float(np.nanmedian(dTm_)) if dTm_ else 0.0
            rev_ = max(0.0, -float(np.nanmin(dTi_))) if dTi_ and dmid_ > 4.0 else 0.0
            note_ = ""
            if n != "jito" and (cnt2_ >= 15 or (n != "smileNarrow" and rev_ >= 3.5)):
                note_ = ("  注意: 目を細めると、目頭でまつげが折れる。末尾に --edge-floor 0.45（まだ折れるなら 0.55〜0.6）を付けて取り直す" if K.NO_EDGE_ERODE
                         else "  注意: 目を細めると、目頭でまつげが折れる。--legacy-edge-erode を外して取り直す")
            print("目頭の段: %-11s 開いた目の帯だけが細い列 %d・太さの比 1.4 倍以上の列 %d（最大 %.2f）・閉じる向きの逆転 %.1f%s"
                  % (n, cnt_, cnt2_, nmax_, rev_, note_))
    ck = (data.get("crease") or {}).get("key")
    cp_ = os.path.join(out, "eye_crease.png")
    if ck in keys and "open" in keys and os.path.isfile(cp_):
        a_ = np.asarray(Image.open(cp_).convert("RGBA"))[..., 3].astype(np.float32)
        ko, kc = keys["open"], keys[ck]
        res_ = {f: [] for f in (0.4, 0.85)}
        for x in range(max(ko["xa"], kc["xa"]), min(ko["xb"], kc["xb"]) + 1, 2):
            col = a_[:, x]
            if col.sum() < 255:
                continue
            yc = float((np.arange(len(col)) * col).sum() / col.sum())
            to, tc = ko["T"][x - ko["xa"]], kc["T"][x - kc["xa"]]
            if to is None or tc is None:
                continue
            for f in res_:
                res_[f].append(to - (yc + (to - tc) * f))
        if res_[0.4]:
            m4, m85 = float(np.median(res_[0.4])), float(np.median(res_[0.85]))
            print("二重の線（%s から）の、開いた目での余裕（帯の上のふちより上が +）: 0.4 で %+.1f、0.85 で %+.1f%s" % (ck, m4, m85,
                  "  注意: 0.4 では、開いた目で、二重の線が帯に隠れる。char.json に \"keyEyeCreaseFollow\": 0.85〜0.9 を検討" if m4 <= 3 else ""))


def do_eye(work, sheet, grid, names, refjson, nohair):
    rows, cols = [int(v) for v in grid.split("x")]
    box, ref = load_ref(refjson, nohair)
    cs, skin_ref = align(cells(sheet, rows, cols), ref, "eye")
    static = static_lines(ref, skin_ref, "eye")
    if K.DARK_STATIC is not None:
        K.DARK_STATIC = dark_static(ref)
    out = os.path.join(work, "key"); os.makedirs(out, exist_ok=True)
    jp = os.path.join(out, "eye.json")
    data = json.load(open(jp)) if os.path.isfile(jp) else {"canvas": [CW, CH], "box": box, "keys": {}}
    data["box"] = box
    res = []
    for (c, dx, dy, dskin), name in zip(cs, names):
        eye_masks.rim = None
        eye_masks.dark_off = None
        lash, white, under, red = eye_masks(c, skin_ref, static)
        res.append([name, c, lash, white, dx, dy, dskin, under, red, eye_masks.rim, eye_masks.dark_off])
    # 列の範囲は、開いた目（open）の白目の範囲。このシートに open が無ければ、前に処理したシートの値
    xr = tuple(data.get("xr") or ()) or None
    for name, c, lash, white, *_ in res:
        if name == "open":
            wx = np.where(white.any(0))[0]
            xr = (int(wx.min()), int(wx.max())); data["xr"] = list(xr)
    if xr is None:
        sys.exit("open のコマがありません（列の範囲が決まりません）")
    # まつげの帯の目頭側の先は、濃い紫から赤茶へ変わっていく。濃い色だけで切ると、先がぎざぎざにちぎれるので、
    # 帯に接している赤茶（14 画素以内）は、帯に入れる。目尻のはね（白目の左端より外）のまわりは、輪郭線が近いので広げない
    xx = np.mgrid[0:CH, 0:CW][1]
    for r_ in res:
        grow = cv2.dilate(r_[2].astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (29, 29))) > 0
        add = r_[8] & grow & (xx > xr[0] + 0.6 * (xr[1] - xr[0]))
        r_[2] = r_[2] | add
        if K.LASH_FILL:
            # 赤茶を足したあとに、帯の中に残った小さな穴も、帯に入れる（--lash-fill）。帯の目頭側が、黒から暗い赤茶へ変わる絵柄では、
            # 足す範囲の境目（白目の幅の 6 割）の左に、足されなかった暗い赤茶が、帯の中の四角い穴として残る
            ff_ = r_[2].astype(np.uint8).copy(); m_ = np.zeros((CH + 2, CW + 2), np.uint8); cv2.floodFill(ff_, m_, (0, 0), 2)
            hn_, hlab_, hst_, _ = cv2.connectedComponentsWithStats((ff_ == 0).astype(np.uint8), connectivity=4)
            for k_ in range(1, hn_):
                if hst_[k_, 4] <= K.LASH_FILL:
                    r_[2] = r_[2] | (hlab_ == k_)
        r_[7] = r_[7] & ~r_[2]
        if r_[9] is not None:
            # 下まぶたの線（--lower-rim）は、まつげの帯に入った黒い所も、下まつげの絵に残す（開いた目では、同じ線を 2 枚で描くことになるが、
            # どちらも下まぶたの線 L について動くので、重なる。笑って細めた目など、別のキーの絵に替わっても、線の全体が残る）
            r_[7] = r_[7] | r_[9]
    LN = {r_[0]: eye_lines(r_[2], r_[3], xr) for r_ in res if r_[0] != "-"}
    # 二重の線は、半目のコマから取る（まつげの帯が下がって、線が、端から端まで 1 本で見えている）。開いた目のコマでは、線の左半分が
    # まつげのはねに切られて別の塊になり、右の 4 割しか取れなかった（目を閉じると、短い切れ端だけが、まぶたに浮いて見えた）。
    # エンジンは、この 1 本を、まつげの下に敷いて、帯の動きの 4 割だけ動かす（開いた目では、左半分が、まつげの下に隠れる）
    crease_view = None
    for nm_ in ((K.CREASE_KEY,) if K.CREASE_KEY else ("o50", "o70", "smileNarrow", "o20")):
        r_ = next((r2_ for r2_ in res if r2_[0] == nm_), None)
        if r_ is None or LN.get(nm_) is None:
            continue
        xa_, xb_, T_ = LN[nm_][0], LN[nm_][1], LN[nm_][2]
        keep = crease_mask(r_[2], r_[8], T_, xa_, xb_, r_[1], r_[10] if K.CREASE_DARK else None)
        if keep is None:
            continue
        kx = np.where(keep.any(0))[0]
        if kx.max() - kx.min() < 0.6 * (xr[1] - xr[0]):
            continue
        rgba_c, full_c = crease_rgba(r_[1], keep)
        if K.SOFT_LINES:
            # 二重の線も、線のまわりを、肌より暗いぶんだけ不透明にした絵にする（まぶたの淡い影が、線から、なだらかに薄れる）。
            # まつげのはねが横切る所（帯と、そのふち）だけは、上の「線の色でつないだ絵」を使う（つながないと、目を閉じたとき、切れ目が見える）
            lz_ = cv2.dilate(r_[2].astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
            mt_ = matte_rgba(r_[1], keep, skin_ref, lz_, grow=6)
            ao_ = np.where(lz_, rgba_c[..., 3], 0)
            use_ = ao_ > mt_[..., 3]
            mt_[use_] = rgba_c[use_]
            rgba_c = mt_
        Image.fromarray(rgba_c, "RGBA").save(os.path.join(out, "eye_crease.png"))
        data["crease"] = {"key": nm_}
        crease_view = (nm_, rgba_c)
        print("二重の線: %s のコマから（x %d〜%d）" % (nm_, kx.min(), kx.max()))
        break
    tiles = []
    for name, c, lash, white, dx, dy, dskin, under, red, _rim, _doff in res:
        g = np.zeros((CH, CW, 3), np.float32); g[:] = (60, 200, 90)
        if name == "-":
            tiles.append(np.hstack([c.astype(np.uint8), g.astype(np.uint8)])); continue
        ln = LN.get(name)
        if ln is None:
            print("%s: 線が取れません" % name); tiles.append(np.hstack([c.astype(np.uint8), g.astype(np.uint8)])); continue
        xa, xb, T, B, L = ln
        if K.CREASE_DARK and data.get("crease"):
            # 黒い二重の線を別の 1 枚にしたときは、まつげの絵から、帯の上のふちより上に浮いている、帯と離れた塊（二重の線の切れ端）を外す
            Tc_ = np.interp(np.arange(CW), np.arange(xa, xb + 1), T)
            ln_n, ln_lab, ln_st, _ = cv2.connectedComponentsWithStats(lash.astype(np.uint8), connectivity=8)
            if ln_n > 2:
                ln_big = 1 + int(np.argmax(ln_st[1:, 4]))
                for k_ in range(1, ln_n):
                    x_, y_, w_, h_, _a = ln_st[k_]
                    if k_ != ln_big and y_ + h_ - 1 < Tc_[x_:x_ + w_].min() + 2:
                        lash = lash & (ln_lab != k_)
        rgba = soft_rgba(c, lash)
        Image.fromarray(rgba, "RGBA").save(os.path.join(out, "eye_%s.png" % name))
        if name == "open":                               # 開いた目の白目（確認用。モデルの白目は 31 の絵）と、赤茶の線（下まつげ・目尻の線・二重の線）
            Image.fromarray(soft_rgba(c, white), "RGBA").save(os.path.join(out, "eye_white_open.png"))
            if data.get("crease"):                       # 二重の線を別の 1 枚（eye_crease.png）にしたときは、ここからは外す（帯の上のふちより上の赤茶）
                yy_, xx_ = np.mgrid[0:CH, 0:CW]
                Tl = np.interp(np.arange(CW), np.arange(xa, xb + 1), T) + np.where(np.arange(CW) > xb, 10, 0)
                under = under & (yy_ >= Tl[None, :])
            corner, keep_u = split_corner(under, white)
            if K.SOFT_LINES:
                # 白目は、細い切れ端（目尻の影の中の、明るい筋が、白目に入った物）を落としてから、外す（落とさないと、目尻の絵に、その形の穴が開く）
                wh_ = cv2.morphologyEx(white.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))) > 0
                blk_ = wh_ | (cv2.dilate(lash.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
                if data.get("crease"):                   # 二重の線は、別の 1 枚（eye_crease.png）。帯の上のふちより上は、ここには入れない
                    blk_ = blk_ | (yy_ < Tl[None, :])
                Image.fromarray(matte_rgba(c, keep_u, skin_ref, blk_), "RGBA").save(os.path.join(out, "eye_under.png"))
                Image.fromarray(matte_rgba(c, corner, skin_ref, blk_), "RGBA").save(os.path.join(out, "eye_corner.png"))
                rgba_u = matte_rgba(c, under, skin_ref, blk_)
            else:
                Image.fromarray(soft_rgba(c, keep_u, core_erode=1), "RGBA").save(os.path.join(out, "eye_under.png"))
                Image.fromarray(soft_rgba(c, corner, core_erode=1), "RGBA").save(os.path.join(out, "eye_corner.png"))
                rgba_u = soft_rgba(c, under, core_erode=1)
        data["keys"][name] = {"xa": xa, "xb": xb, "T": [round(float(v), 2) for v in T], "B": [round(float(v), 2) for v in B], "L": [round(float(v), 2) for v in L],
                              "closed": bool(white.sum() <= 300)}
        al = rgba[..., 3:4] / 255.0
        v = (rgba[..., :3] * al + g * (1 - al)).astype(np.uint8).copy()
        if name == "open":
            au = rgba_u[..., 3:4] / 255.0
            v = (rgba_u[..., :3] * au + v * (1 - au)).astype(np.uint8)
        if crease_view and crease_view[0] == name:       # 二重の線を取ったコマには、取った線を重ねて見せる
            au = crease_view[1][..., 3:4] / 255.0
            v = (crease_view[1][..., :3] * au + v * (1 - au)).astype(np.uint8)
        v[white] = (v[white] * 0.4 + np.array([255, 255, 255]) * 0.6).astype(np.uint8)
        for i, x in enumerate(range(xa, xb + 1)):
            for arr, col in ((T, (255, 60, 60)), (B, (255, 220, 0)), (L, (0, 120, 255))):
                y = int(round(arr[i]))
                if 0 <= y < CH:
                    v[y, x] = col
        cv2.putText(v, name, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
        tiles.append(np.hstack([c.astype(np.uint8), v]))
        print("%-12s ずれ dx %+d dy %+d  肌の差 %+.0f %+.0f %+.0f  開き（まん中） %.1f  帯の太さ %.1f  白目 %d" % (name, dx, dy, *dskin, float((L - B)[len(B) // 2]), float((B - T)[len(B) // 2]), int(white.sum())))
    json.dump(data, open(jp, "w"))
    eye_diag(out, data)
    chk = np.vstack(tiles)
    p = os.path.join(out, "_eye_check_%s.png" % os.path.splitext(os.path.basename(sheet))[0])
    Image.fromarray(chk).save(p); print(p)
