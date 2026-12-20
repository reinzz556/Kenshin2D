# -*- coding: utf-8 -*-
"""placecolor.py <キャラ名> <番号> --warna R,G,B [--tol 28]

Cocokkan gambar tambahan (nomor pekerjaan tambahan) dengan objek yang sama pada gambar asli (3x gambar) menggunakan **permukaan warna yang hanya ada untuk objek tersebut** (misalnya merah muda di dalam telinga hewan, hiasan biru muda),
Menghasilkan nilai yang ditempatkan tangan (extras.jobs.<番号>.place of char.json). Jangan menulis ulang gambarnya (beri saja nilainya).

Penyelarasan otomatis `PY place` (korespondensi/bentuk titik) tidak akan berfungsi dengan baik untuk gambar dengan sedikit pola atau untuk objek yang sebagian tersembunyi dalam gambar aslinya (pangkal telinga tersembunyi oleh rambut).
Terkadang perbesarannya terlalu kecil (dengan kecocokan 0,85, perbesarannya menjadi 7% lebih kecil), atau hilang sama sekali (perbesarannya 0,15).
`extras_refit.py` (diselaraskan kembali dengan affine) juga terkadang meregang 20% ​​secara horizontal jika terdapat objek dengan warna serupa (rambut putih) di sekitarnya.
Permukaan berwarna yang khas pada benda tersebut dapat diambil bentuknya sama baik lukisan asli maupun lukisan, sehingga perbesaran dan posisinya ditentukan oleh luas dan pusat gravitasi.

Nilai keluaran:
  tempat [perbesaran, kiri, atas] perbesaran = akar kuadrat perbandingan luas. Posisi = sejajarkan pusat gravitasi permukaan
  place4 [perbesaran horizontal, perbesaran vertikal, kiri, atas] Rasio lebar/tinggi kotak di permukaan. Jika rasio aspek gambar yang digambar berbeda dari gambar aslinya sebesar beberapa poin persentase.
  Untuk masing-masing, tumpang tindih (IoU) dengan bidang gambar aslinya juga ditampilkan. Tulis tumpang tindih yang lebih besar di char.json dan PY tempat <キャラ名> <番号>.

--color mengukur dan menulis warna sisi gambar asli tersebut menggunakan probe.py. --tol adalah batas atas selisih R, G, dan B dari warna tersebut (28 jika tidak ditulis)."""
import sys, os, json, argparse
import numpy as np, cv2
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kenv

ap = argparse.ArgumentParser()
ap.add_argument("char"); ap.add_argument("job")
ap.add_argument("--color", required=True, help="その物だけにある色 R,G,B")
ap.add_argument("--tol", type=float, default=28.0)
ap.add_argument("--work", help="キャラの作業フォルダ（PY に --work を付けて作ったとき）")
o = ap.parse_args()
work = o.work or kenv.char_work(o.char)
conf = json.load(open(os.path.join(HERE, "..", "chars", o.char, "char.json"), encoding="utf-8"))
job = conf["extras"]["jobs"][o.job]
ref = json.load(open(os.path.join(work, "_ref_%s.json" % o.job), encoding="utf-8"))
x0, y0, x1, y1 = ref["box"]
col = np.array([float(v) for v in o.color.split(",")], np.float32)


def face(im):
    """その色の面のうち、いちばん大きい塊（マスク・箱・重心・面積）"""
    d = np.abs(im[..., :3].astype(np.float32) - col).max(2)
    m = ((im[..., 3] > 128) & (d <= o.tol)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    k, lab, st, cen = cv2.connectedComponentsWithStats(m, connectivity=8)
    if k <= 1:
        sys.exit("その色の面が見つかりません: %s（--tol を広げるか、--color を測り直す）" % o.color)
    big = 1 + int(np.argmax(st[1:, 4]))
    return lab == big, st[big], cen[big]


d = np.asarray(Image.open(os.path.join(work, job["out"] + ".png")).convert("RGBA"))
b = np.asarray(Image.open(os.path.join(work, ref.get("from", "00_base") + "_3x.png")).convert("RGBA"))[y0:y1, x0:x1]
md, sd, cd = face(d)
mb, sb, cb = face(b)


def iou(A):
    w = cv2.warpAffine(md.astype(np.uint8), A, (b.shape[1], b.shape[0]), flags=cv2.INTER_NEAREST) > 0
    return float((w & mb).sum()) / max(1.0, float((w | mb).sum()))


s = float(np.sqrt(sb[4] / sd[4]))
A1 = np.float32([[s, 0, cb[0] - s * cd[0]], [0, s, cb[1] - s * cd[1]]])
sx, sy = sb[2] / sd[2], sb[3] / sd[3]
bxc, byc = sb[0] + sb[2] / 2.0, sb[1] + sb[3] / 2.0
dxc, dyc = sd[0] + sd[2] / 2.0, sd[1] + sd[3] / 2.0
A2 = np.float32([[sx, 0, bxc - sx * dxc], [0, sy, byc - sy * dyc]])
print("番号 %s  色 %s ±%g  面: 描かせた絵 %d 画素（箱 %d×%d）・もとの絵 %d 画素（箱 %d×%d）" % (o.job, o.color, o.tol, sd[4], sd[2], sd[3], sb[4], sb[2], sb[3]))
print("place  %s  重なり %.3f" % (json.dumps([round(s, 4), round(float(x0 + A1[0, 2]), 1), round(float(y0 + A1[1, 2]), 1)]), iou(A1)))
print("place4 %s  重なり %.3f（横 %.4f・縦 %.4f。比の差 %.1f%%）" % (json.dumps([round(float(sx), 4), round(float(sy), 4), round(float(x0 + A2[0, 2]), 1), round(float(y0 + A2[1, 2]), 1)]), iou(A2), sx, sy, 100.0 * abs(sx / sy - 1)))
