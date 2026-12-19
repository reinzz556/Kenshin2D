# -*- coding: utf-8 -*-
"""keyshape.py（目・口のキーを取る）の、口: 口の塊を取り出して、キーの絵と線を作る（do_mouth）。
リファクタリング C5 で keyshape.py から分けた（式は前と同じ。指定の値は K.<名前>）。使い方は keyshape.py の先頭"""
import sys, os, json
import numpy as np, cv2
from PIL import Image
import keyshape_common as K
from keyshape_common import CW, CH, NM, dark_static, cells, best_shift, load_ref, static_lines, align, soft_rgba, matte_rgba, smooth1, med1


# ---------------------------------------------------------------- 口
def mouth_mask(c, skin_ref, static):
    diff = np.abs(c - skin_ref).max(2)
    non = (diff > 34).astype(np.uint8)
    non = cv2.morphologyEx(non, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    non[static > 0] = 0
    n, lab, st, cen = cv2.connectedComponentsWithStats(non, connectivity=8)
    keep = np.zeros((CH, CW), np.uint8)
    for k in range(1, n):
        x, y, w, h, a = st[k]
        if a < 60 or x <= 1 or x + w >= CW - 1 or y + h >= CH - 1 or y <= 1:
            continue
        if not (CW * 0.22 < cen[k][0] < CW * 0.78 and CH * 0.14 < cen[k][1] < CH * 0.76):
            continue
        keep[lab == k] = 1
    line = keep.copy()
    ff = keep.copy(); m = np.zeros((CH + 2, CW + 2), np.uint8); cv2.floodFill(ff, m, (0, 0), 2)
    keep = ((ff != 2) | (keep == 1))
    inside = keep & (line == 0)                          # 線に囲まれた内側（口の中）
    return keep, int(inside.sum())


def do_mouth(work, sheet, grid, names, refjson, nohair):
    rows, cols = [int(v) for v in grid.split("x")]
    box, ref = load_ref(refjson, nohair)
    cs, skin_ref = align(cells(sheet, rows, cols), ref, "mouth")
    static = static_lines(ref, skin_ref, "mouth")
    out = os.path.join(work, "key"); os.makedirs(out, exist_ok=True)
    jp = os.path.join(out, "mouth.json")
    data = json.load(open(jp)) if os.path.isfile(jp) else {"canvas": [CW, CH], "box": box, "keys": {}}
    data["box"] = box
    tiles = []
    for (c, dx, dy, dskin), name in zip(cs, names):
        g = np.zeros((CH, CW, 3), np.float32); g[:] = (60, 200, 90)
        if name == "-":
            tiles.append(np.hstack([c.astype(np.uint8), g.astype(np.uint8)])); continue
        m, inside = mouth_mask(c, skin_ref, static)
        if m.sum() < 80:
            print("%s: 口が取れません" % name); tiles.append(np.hstack([c.astype(np.uint8), g.astype(np.uint8)])); continue
        # 色のある所のうち、肌にごく近い薄い色（口の下の唇のつや）は、線と離れていれば落とす: いちばん大きい塊と、その幅の中の塊だけ
        n, lab, st, cen = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
        big = 1 + int(np.argmax(st[1:, 4]))
        m = lab == big
        if K.MOUTH_JOIN:
            # 閉じた口の線が、まん中で切れている絵柄（左右 2 本の線）は、いちばん大きい塊だけだと、片側の線しか取れない（--mouth-join）。
            # いちばん大きい塊と、横に MOUTH_JOIN 画素以内で並び、高さが重なる塊も、同じ口に入れる
            bx0, by0, bw, bh = st[big][:4]
            for k in range(1, n):
                if k == big or st[k][4] < 60:
                    continue
                x, y, w, h = st[k][:4]
                gap = max(bx0 - (x + w), x - (bx0 + bw), 0)
                if gap <= K.MOUTH_JOIN and y < by0 + bh + K.MOUTH_JOIN and y + h > by0 - K.MOUTH_JOIN:
                    m = m | (lab == k)
        xsm = np.where(m.any(0))[0]
        xa, xb = int(xsm.min()), int(xsm.max())
        if K.MOUTH_JOIN:
            # 切れ目の列（線の無い列）は、両側の線の高さを、まっすぐつなぐ
            cols = np.arange(xa, xb + 1); has = m[:, xa:xb + 1].any(0)
            U0 = np.array([np.where(m[:, x])[0].min() if h_ else np.nan for x, h_ in zip(cols, has)], np.float32)
            L0 = np.array([np.where(m[:, x])[0].max() + 1 if h_ else np.nan for x, h_ in zip(cols, has)], np.float32)
            U = np.interp(cols, cols[has], U0[has]).astype(np.float32)
            Lo = np.interp(cols, cols[has], L0[has]).astype(np.float32)
        else:
            U = np.array([np.where(m[:, x])[0].min() for x in range(xa, xb + 1)], np.float32)
            Lo = np.array([np.where(m[:, x])[0].max() + 1 for x in range(xa, xb + 1)], np.float32)
        U, Lo = smooth1(med1(U, 3), 1.2), smooth1(med1(Lo, 3), 1.2)
        uu = np.linspace(0, len(U) - 1, NM)
        Us, Ls = np.interp(uu, np.arange(len(U)), U), np.interp(uu, np.arange(len(Lo)), Lo)
        is_open = float((Ls - Us).max()) > 34          # 線だけの口は、高さ（線の太さ）が 10〜16
        if name in K.MOUTH_OPEN:
            is_open = True                             # --mouth-open: 浅くても、口の中が見える口（kuro の「う」30・small 33）
        if K.MOUTH_FILL and is_open:
            # 肌が白に近く、薄い上下の唇の線に横方向の途切れがあると、floodFill が歯の所へ抜けて欠ける。
            # 水平に閉じた輪郭で内側を埋め、もとの口マスクと合わせて輪郭のシャープさを保ったまま歯・口内を完全に不透明にする
            bridged_ = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 65), np.uint8))
            ff_ = bridged_.copy(); fm_ = np.zeros((CH + 2, CW + 2), np.uint8); cv2.floodFill(ff_, fm_, (0, 0), 2)
            m = m | (ff_ != 2)
            cols = np.arange(xa, xb + 1)
            U = np.array([np.where(m[:, x])[0].min() for x in cols], np.float32)
            Lo = np.array([np.where(m[:, x])[0].max() + 1 for x in cols], np.float32)
            U, Lo = smooth1(med1(U, 3), 1.2), smooth1(med1(Lo, 3), 1.2)
            Us, Ls = np.interp(uu, np.arange(len(U)), U), np.interp(uu, np.arange(len(Lo)), Lo)
        rgba = soft_rgba(c, m, core_erode=1)
        Image.fromarray(rgba, "RGBA").save(os.path.join(out, "mouth_%s.png" % name))
        data["keys"][name] = {"xa": xa, "xb": xb, "U": [round(float(v), 2) for v in Us], "Lo": [round(float(v), 2) for v in Ls], "open": bool(is_open)}
        al = rgba[..., 3:4] / 255.0
        v = (rgba[..., :3] * al + g * (1 - al)).astype(np.uint8).copy()
        for i in range(NM):
            x = int(round(xa + (xb - xa) * i / (NM - 1)))
            for arr, col in ((Us, (255, 255, 0)), (Ls, (0, 120, 255))):
                y = int(round(arr[i]))
                if 0 <= y < CH:
                    cv2.circle(v, (x, y), 2, col, -1)
        cv2.putText(v, name + (" open" if is_open else ""), (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
        tiles.append(np.hstack([c.astype(np.uint8), v]))
        print("%-10s ずれ dx %+d dy %+d  肌の差 %+.0f %+.0f %+.0f  幅 %d  高さ %.0f  口の中 %d %s" % (name, dx, dy, *dskin, xb - xa, float((Ls - Us).max()), inside, "開" if is_open else "線"))
    json.dump(data, open(jp, "w"))
    chk = np.vstack(tiles)
    p = os.path.join(out, "_mouth_check_%s.png" % os.path.splitext(os.path.basename(sheet))[0])
    Image.fromarray(chk).save(p); print(p)
