# -*- coding: utf-8 -*-
"""Bedakan antara gambar contoh dan gambar yang akan diberikan saat menggambar gambar referensi (00f) seluruh tubuh (digunakan oleh pipe_draw.py, fidelity.py, dan genlib_check.py).

・Contoh dengan margin (pad_to): Jika gambar asli (src.png) bukan 2:3 (potret seperti 1:2), letakkan gambar asli di tengah kanvas 2:3 tanpa mengecilkannya,
  Isi area sekitar dengan warna background gambar aslinya (transparan jika gambar transparan). Codex digambar pada 2:3 (1024 x 1536), jadi jika Anda meneruskan gambar 1:2 apa adanya,
  Dalam upaya untuk menyesuaikan karakter ke dalam rasio 2:3, saya akhirnya menggambar ulang kepala untuk membuatnya lebih besar dan kaki lebih pendek (saya bolak-balik dari 6,6 ke 8,4 ke 6,6 di Shiro).
  Atur sampelnya menjadi 2:3 dari awal, dan mintalah siswa menggambar posisi dan ukuran karakter sebagaimana adanya. "full_pad" di char.json: false, sama seperti sebelumnya (lewati gambar aslinya apa adanya).
- Membedakan gambar yang digambar sebelumnya (is_drawn): Apakah gambar di folder kerja sama dengan gambar yang digambar oleh alat (gambar saat ini atau gambar sebelumnya disimpan ke _tries/)?
  Digunakan untuk --from-src (menggambar ulang dari gambar asli tanpa melewati gambar yang digambar sebelumnya) untuk menggambar, mempersiapkan, dan mencoba, dan untuk menampilkan "gambar mana yang digambar berdasarkan"."""
import hashlib, os
import numpy as np
from PIL import Image

ASPECT = (2, 3)        # Rasio aspek kanvas 00f (1024×1536)
MARGIN = 0.03          # Margin ditambahkan ke bagian atas dan bawah sampel dengan margin (rasio dengan tinggi kanvas. Pastikan ujung kaki dan telinga Anda tidak menyentuh tepinya)
TOL = 0.02             # Jika rasio aspeknya lebih dekat dari ini, maka akan dianggap 2:3 (tanpa menambahkan margin)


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
    if W < w:                                       # Gambar lebar horizontal: biarkan horizontal apa adanya, tambahkan bagian atas dan bawah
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
