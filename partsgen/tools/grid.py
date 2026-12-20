# -*- coding: utf-8 -*-
"""grid.py <絵> <出力.png> <x0> <y0> <x1> <y1> <倍率> <目盛りの間隔> [membalik]

Perbesar rentang gambar yang ditentukan (x0, y0 hingga x1, y1) (perkecil jika perbesaran kurang dari 1) dan tuliskan dengan skala koordinat. Pada tahap 4, kotak untuk mata, alis, hidung, dan mulut,
Ini untuk membaca koordinat polyline yang menghilangkan garis luarnya. Gambar transparan ditumpangkan pada latar belakang abu-abu kehijauan.
  Contoh: grid.py 01_base_nohair_3x.png mata.png 1000 1400 2100 2000 2 50
Angka-angka pada skala ditulis tepat di sebelah kanan (garis vertikal) dan tepat di atas (garis horizontal) garis (garis di sebelah kiri dan di bawah angka adalah nilainya).
Koordinat dihitung sebagai ``sudut kiri atas potongan (x0, y0) + piksel layar pembesaran.'' Pembesaran dapat berupa angka desimal (misalnya 0,4 saat melihat area luas gambar 3x). Menambahkan flip akan membalik gambar ke kiri dan kanan sebelum dipotong."""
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


if len(sys.argv) < 9:
    sys.exit(__doc__)
src, out = sys.argv[1], sys.argv[2]
x0,y0,x1,y1 = [int(v) for v in sys.argv[3:7]]
k = float(sys.argv[7]); k = int(k) if k == int(k) else k      # Perbesarannya bisa berupa desimal (misalnya 0,4 saat melihat keseluruhan gambar sebanyak 3 kali).
step = int(sys.argv[8])
flip = len(sys.argv)>9 and sys.argv[9]=="flip"
img = imread(src)
if flip: img = img[:, ::-1]
c = img[y0:y1, x0:x1]
bg = np.full(c.shape[:2]+(3,), (120,160,120), np.float32)
a = c[...,3:4].astype(np.float32)/255 if c.shape[2]==4 else 1
c = (bg*(1-a) + c[...,:3]*a).astype(np.uint8)
c = cv2.resize(c, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC if k >= 1 else cv2.INTER_AREA)
for x in range((x0//step+1)*step, x1, step):
    X = int(round((x-x0)*k)); cv2.line(c,(X,0),(X,c.shape[0]),(0,160,0),1); cv2.putText(c,str(x),(X+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
for y in range((y0//step+1)*step, y1, step):
    Y = int(round((y-y0)*k)); cv2.line(c,(0,Y),(c.shape[1],Y),(0,160,0),1); cv2.putText(c,str(y),(2,Y-2),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
imwrite(out, c)
