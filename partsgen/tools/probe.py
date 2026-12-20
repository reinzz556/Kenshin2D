# -*- coding: utf-8 -*-
"""probe.py <絵> <名前=x,y> ...

Menghitung warna (nilai median) 7 x 7 piksel di sekitar titik tertentu dalam gambar. Pada tahap 4, sebelum menentukan kondisi warna (char.json),
Ini untuk mengukur warna kulit karakter, bayangan leher, pakaian, bagian putih mata, pupil, bulu mata, alis, dan rambut.

  Contoh: probe.py 01_base_nohair_3x.png Kulit=1550,1700 Pakaian=1450,2600 Mata=1260,2000 Alis=1240,1578

Nilai keluaran dan item char.json terkait:
  R-G Saya memiliki kulit yang besar (sekitar 30), dan pakaian berwarna putih hingga krem ​​berukuran kecil (sekitar 15). Saat pakaian melewati kondisi kulit, atur tone_rg_min ke nilai di antaranya.
  H (rona) Mata → iris_hue, alis → alis_hue
  S・V Selisih antara bagian putih mata (S mendekati 0) dan kulit (S sekitar 0,15). white_smax dari eye_open_simple
  Jika jumlah area buram di A adalah 254 ("nilai median area buram" di baris pertama atau A untuk setiap titik), masukkan alpha_full: 250 di char.json."""
import sys, colorsys
import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
im = np.asarray(Image.open(sys.argv[1]).convert("RGBA"))
_op = im[..., 3][im[..., 3] > 128]
# Meskipun nilai maksimum gambar yang diperbesar adalah 255, sebagian besar area buram mungkin bernilai 254 (hanya sebagian kecil yang menjadi 255 karena buram akibat pembesaran). Hitung juga nilai mediannya
print("大きさ %dx%d  不透明度の最大 %d  不透明な所の中央値 %d" % (im.shape[1], im.shape[0], int(im[..., 3].max()), int(np.median(_op)) if _op.size else 0))
for arg in sys.argv[2:]:
    name, xy = arg.split("=")
    x, y = [int(v) for v in xy.split(",")]
    r, g, b, a = [int(v) for v in np.median(im[max(0, y - 3):y + 4, max(0, x - 3):x + 4].reshape(-1, 4), 0)]
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    print("%-10s (%4d,%4d)  RGB %3d %3d %3d  A %3d  R-G %4d  H %3.0f  S %.2f  V %.2f" % (name, x, y, r, g, b, a, r - g, h * 360, s, v))
