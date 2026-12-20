# -*- coding: utf-8 -*-
"""extras_refit.py <キャラ名> <番号> [--src ditempatkan gambar.png] [--out output.png] [--keep-chain x1]

Gambar tambahan (<名前>_placed.png) yang ditempatkan di `PY place` sama dengan gambar referensi (dari _ref_<番号>.json. 3 kali gambar),
Sejajarkan kembali dengan **Transformasi affine (hingga pertumbuhan dan kemiringan vertikal dan horizontal)**. place (extras.py) hanya mengatur pembesaran, rotasi, dan posisi.
Gambar yang digambar mungkin memiliki bentuk yang sedikit berbeda (misalnya, hiasan petir digambar dengan lebar yang lebih sempit dan tepinya digeser sebesar 40 piksel. Saat disejajarkan kembali, tumpang tindih bidang berubah dari 0,53 menjadi 0,72).

Cara mencocokkan: Pada kedua gambar, ambil sisi yang mendekati warna “terang dan bening” (bagi menjadi 6 warna dan hilangkan warna gelap dan abu-abu) pada kedua gambar.
Bandingkan hanya area sekitar (hingga 25 piksel ke arah luar) dari gambar yang ditempatkan (ECC). Saat membandingkan kekuatan garis luar, tidak cocok dengan garis rambut gambar referensi (korelasi 0,40).
Hasilnya hampir sama dengan hiasan petir yang ditentukan dengan tangan dan dicocokkan (overlap 0,993). Gambar referensi juga mencakup benda-benda di sekitarnya (rambut, rantai, dll), jadi
--keep-chain memungkinkan Anda mengecualikan area di sebelah kiri x (3 kali koordinat gambar) dari rentang perbandingan (misalnya rantai yang tergantung di tepi kiri sambaran petir, 200).
<名前>_placed.png asli dibiarkan di _tries/ folder kerja hanya sekali (tidak ditimpa untuk kedua kalinya). Gambar konfirmasi: _check/p_<番号>_refit.png (standar kiri, gambar gabungan tengah, bergantian kanan)"""
import sys, os, json, shutil, argparse
import numpy as np, cv2
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kenv
ap = argparse.ArgumentParser()
ap.add_argument("char"); ap.add_argument("job")
ap.add_argument("--src"); ap.add_argument("--out"); ap.add_argument("--keep-chain", type=float)
ap.add_argument("--work", help="キャラの作業フォルダ（PY に --work を付けて作ったとき）")
o = ap.parse_args()
work = o.work or kenv.char_work(o.char)     # Lokasi folder kerja adalah kenv.py
conf = json.load(open(os.path.join(HERE, "..", "chars", o.char, "char.json"), encoding="utf-8"))
job = conf["extras"]["jobs"][o.job]
ref_ = json.load(open(os.path.join(work, "_ref_%s.json" % o.job), encoding="utf-8"))
placed_p = os.path.join(work, job["out"] + "_placed.png")
src_p = o.src or placed_p
out_p = o.out or placed_p
pl = np.asarray(Image.open(src_p).convert("RGBA")).astype(np.float32)
rf = np.asarray(Image.open(os.path.join(work, ref_.get("from", "00_base") + "_3x.png")).convert("RGBA")).astype(np.float32)
H, W = pl.shape[:2]
ys, xs = np.nonzero(pl[..., 3] > 128)
pad = 40
x0, y0, x1, y1 = max(0, xs.min() - pad), max(0, ys.min() - pad), min(W, xs.max() + pad), min(H, ys.max() + pad)
P, R = pl[y0:y1, x0:x1], rf[y0:y1, x0:x1]


def lab_of(im):
    return cv2.cvtColor(np.clip(im[..., :3], 0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)


# Warna gambar yang "terang dan jernih" (dibagi menjadi 6 warna, menghilangkan warna gelap dan abu-abu). Warna gelap pada garis tepi dan bayangan dapat tertukar dengan rambut pada gambar referensi.
# (Jika dicocokkan berdasarkan kekuatan kontur, perbedaan tersebut disebabkan oleh garis rambut, dengan korelasi 0,40)
LP = lab_of(P)
sel = (P[..., 3] > 230).reshape(-1)
pix = LP.reshape(-1, 3)[sel]
if len(pix) > 20000:
    pix = pix[np.random.default_rng(0).choice(len(pix), 20000, replace=False)]
_, lab_k, cen = cv2.kmeans(pix, 6, None, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_MAX_ITER, 30, 1.0), 3, cv2.KMEANS_PP_CENTERS)
pal = [c for c in cen if c[0] > 90 and (np.hypot(c[1] - 128, c[2] - 128) > 25 or c[0] > 215)]
if not pal:
    pal = list(cen)
print("合わせる色（Lab）:", [tuple(int(v) for v in c) for c in pal])


def feat(im):
    L = lab_of(im)
    d = np.min(np.stack([((L - c) ** 2).sum(2) for c in pal]), 0)
    f = np.exp(-d / (2 * 18.0 ** 2)) * (im[..., 3] > 128)
    return cv2.GaussianBlur(f.astype(np.float32), (0, 0), 3)


fp, fr = feat(P), feat(R)
valid = cv2.dilate((P[..., 3] > 128).astype(np.uint8), np.ones((51, 51), np.uint8))
if o.keep_chain is not None:
    valid[:, :max(0, int(o.keep_chain - x0))] = 0
warp = np.eye(2, 3, dtype=np.float32)
cc, warp = cv2.findTransformECC(fr, fp, warp, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-6), valid, 5)
M = warp.copy()                           # Koordinat pemotongan → koordinat kanvas
M[0, 2] += x0 - (M[0, 0] * x0 + M[0, 1] * y0); M[1, 2] += y0 - (M[1, 0] * x0 + M[1, 1] * y0)
pm = pl.copy(); pm[..., :3] *= pm[..., 3:4] / 255
res = cv2.warpAffine(pm, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=0)
a = res[..., 3:4] / 255
res[..., :3] = np.where(a > 1e-4, res[..., :3] / np.maximum(a, 1e-4), 0)
if out_p == placed_p:
    os.makedirs(os.path.join(work, "_tries"), exist_ok=True)
    bak = os.path.join(work, "_tries", job["out"] + "_placed_before_refit.png")
    if not os.path.isfile(bak):
        shutil.copy(placed_p, bak)
Image.fromarray(np.clip(res, 0, 255).astype(np.uint8), "RGBA").save(out_p)
gr = lambda im: (im[..., :3] * (im[..., 3:4] / 255) + 90 * (1 - im[..., 3:4] / 255)).astype(np.uint8)
g1, g2 = gr(R), gr(np.clip(res[y0:y1, x0:x1], 0, 255))
ch = ((np.indices(g1.shape[:2]).sum(0) // 60) % 2 == 0)[..., None]
os.makedirs(os.path.join(work, "_check"), exist_ok=True)
chk = os.path.join(work, "_check", "p_%s_refit.png" % o.job)
Image.fromarray(np.hstack([g1, g2, np.where(ch, g1, g2)])).save(chk)
print("ECC 相関 %.3f  変換（縦横の伸び・傾き・ずれ）%s" % (cc, np.round(warp, 3).tolist()))
print("-> %s  確認画像 %s" % (out_p, chk))
