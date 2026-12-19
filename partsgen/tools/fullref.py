# -*- coding: utf-8 -*-
"""全身の基準画像（00f）を描かせるときの見本の絵と、渡す絵の見分け（pipe_draw.py・fidelity.py・genlib_check.py が使う）。

・余白つきの見本（pad_to）: 元の絵（src.png）が 2:3 でないとき（1:2 などの縦長）、元の絵を縮めずに 2:3 のキャンバスのまん中に置き、
  まわりを元の絵の背景の色（透過の絵なら透過）で埋める。Codex は 2:3（1024×1536）で描くので、1:2 の絵をそのまま渡すと、
  キャラを 2:3 に収めようとして、頭を大きく・脚を短く描き直してしまう（shiro で、6.6 → 8.4 → 6.6 頭身と行き来した）。
  見本を最初から 2:3 にして、キャラの位置・大きさはそのまま描かせる。char.json の "full_pad": false で、前と同じ（元の絵をそのまま渡す）。
・前に描いた絵の見分け（is_drawn）: 作業フォルダの絵が、道具が描かせた絵（今の絵か、_tries/ に退避した前の絵）と同じ中身か。
  draw・prep・try の --from-src（前に描いた絵を渡さず、元の絵から描き直す）と、「どの絵をもとに描かせたか」の表示に使う。
"""
import hashlib, os
import numpy as np
from PIL import Image

ASPECT = (2, 3)        # 00f のキャンバスの縦横比（1024×1536）
MARGIN = 0.03          # 余白つきの見本の、上下に足す余白（キャンバスの高さに対する割合。足の先・耳の先が、ふちに付かないように）
TOL = 0.02             # 縦横比が、これより近ければ 2:3 とみなす（余白を足さない）


def needs_pad(w, h, aspect=ASPECT, tol=TOL):
    """w×h の絵が、aspect の縦横比と違うか"""
    return abs((w / float(h)) / (aspect[0] / float(aspect[1])) - 1.0) > tol


def bg_color(im):
    """絵の背景の色（外周 4 画素の中央値）。透過の絵で、外周が透けていれば None（透過で埋める）"""
    a = np.asarray(im.convert("RGBA"))
    ring = np.concatenate([a[:4].reshape(-1, 4), a[-4:].reshape(-1, 4), a[:, :4].reshape(-1, 4), a[:, -4:].reshape(-1, 4)])
    if im.mode in ("RGBA", "LA", "P") and np.median(ring[:, 3]) < 128:
        return None
    return tuple(int(v) for v in np.median(ring[:, :3], axis=0))


def pad_to(im, aspect=ASPECT, margin=MARGIN):
    """im を縮めずに、aspect の縦横比のキャンバスのまん中に置く。返す: (絵, (左の余白, 上の余白))。
    上下には margin ぶんの余白を足し、残りは左右（横長の絵なら上下）を背景の色で埋める"""
    w, h = im.size
    H = int(round(h * (1 + 2 * margin)))
    W = int(round(H * aspect[0] / float(aspect[1])))
    if W < w:                                       # 横に広い絵: 横はそのまま、上下を足す
        W = w + 2 * int(round(w * margin))
        H = int(round(W * aspect[1] / float(aspect[0])))
    c = bg_color(im)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0) if c is None else c + (255,))
    ox, oy = (W - w) // 2, (H - h) // 2
    out.alpha_composite(im.convert("RGBA"), (ox, oy))
    return (out if c is None else out.convert("RGB")), (ox, oy)


def _digest(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def is_drawn(work, stem, outs):
    """作業フォルダの <stem>.png が、描かせた絵か（outs = 描かせる絵の名前の一覧。今の絵か、_tries/ に退避した前の絵と、同じ中身なら描いた絵）"""
    if stem in outs:
        return True
    p = os.path.join(work, stem + ".png")
    if not os.path.isfile(p):
        return False
    size = os.path.getsize(p)
    cands = [os.path.join(work, s + ".png") for s in outs]
    td = os.path.join(work, "_tries")
    if os.path.isdir(td):
        cands += [os.path.join(td, f) for f in os.listdir(td) if f.endswith(".png")]
    cands = [c for c in cands if os.path.isfile(c) and os.path.getsize(c) == size]
    if not cands:
        return False
    d = _digest(p)
    return any(_digest(c) == d for c in cands)
