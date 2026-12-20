# -*- coding: utf-8 -*-
"""align.py <基準の絵> <描かせた絵> [x0 y0 x1 y1 ...]

Ukur seberapa jauh gambar yang Anda gambar menyimpang dari gambar standar (dua gambar berukuran sama, misalnya: 00_base.png dan 01_base_nohair.png).
  x0 y0 x1 y1: Rentang perbandingan (piksel gambar; rentang di mana objek yang sama dipantulkan di kedua gambar, misalnya tubuh atau wajah). Anda dapat menulis sebanyak yang Anda suka, masing-masing 4.
  Contoh: align.py 00_base.png 01_base_nohair.png 380 700 640 900
Nilai keluaran: shift dx・dy (deviasi piksel; bidik dalam 0,5), resp (kepastian kecocokan; mendekati 1, lebih pasti), diff (perbedaan warna).
Jika Anda tidak menulis rentangnya, hanya distribusi ukuran dan opacity yang akan ditampilkan."""
import sys, os, numpy as np, cv2

for _f in (sys.stdout, sys.stderr):          # Outputnya adalah UTF-8 (jika kode karakter OS digunakan, tampilan akan berhenti dalam bahasa Jepang di Windows non-Jepang)
    try:
        _f.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def imread(p):
    """絵を読む（BGR または BGRA）。cv2.imread は、日本語を含むパスを読めないので、中身を読んでから解く"""
    a = cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_UNCHANGED)
    if a is None:
        sys.exit("絵を読めません: " + p)
    return a


def imwrite(p, img):
    ok, buf = cv2.imencode(os.path.splitext(p)[1] or ".png", img)
    if not ok:
        sys.exit("絵を書けません: " + p)
    buf.tofile(p)


if len(sys.argv) < 3 or (len(sys.argv) - 3) % 4:
    sys.exit(__doc__)
ref = imread(sys.argv[1]); gen = imread(sys.argv[2])
print("size", ref.shape, gen.shape)
a = gen[..., 3] if gen.shape[2] == 4 else None
if a is not None:
    print("alpha: 0=%.1f%% 255=%.1f%% semi=%.1f%%" % ((a == 0).mean()*100, (a == 255).mean()*100, ((a > 0) & (a < 255)).mean()*100))
    print("alpha hist", [int(((a >= lo) & (a < lo+32)).sum()) for lo in range(0, 256, 32)])
boxes = [int(v) for v in sys.argv[3:]]
g1 = cv2.cvtColor(ref[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32); g2 = cv2.cvtColor(gen[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32)
for i in range(0, len(boxes), 4):
    x0, y0, x1, y1 = boxes[i:i+4]
    (dx, dy), resp = cv2.phaseCorrelate(g1[y0:y1, x0:x1], g2[y0:y1, x0:x1], cv2.createHanningWindow((x1-x0, y1-y0), cv2.CV_32F))
    d = np.abs(ref[y0:y1, x0:x1, :3].astype(int) - gen[y0:y1, x0:x1, :3].astype(int)).max(-1)
    print("box", (x0, y0, x1, y1), "shift dx=%.2f dy=%.2f resp=%.2f  diff mean %.1f over30 %.1f%%" % (dx, dy, resp, d.mean(), (d > 30).mean()*100))
