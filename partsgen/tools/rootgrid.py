# -*- coding: utf-8 -*-
"""rootgrid.py <キャラ名> <番号> [--box x0,y0,x1,y1] [--tepi atas|bawah|kiri|kanan] [--poly "x,y;x,y;..."] [--pembesaran skala] [--out output.png]

Bandingkan **dasar** gambar tambahan (extras.jobs.<番号> di char.json, seperti telinga yang menempel di kepala) dengan gambar aslinya.
Digunakan untuk menentukan poligon yang akarnya ditambahkan dari gambar aslinya (extras.jobs.<番号>.root. Penjelasan di awal extras.py).

Pada gambar yang digambar, akar rambut yang berada di bawah rambut terkadang digambar lebih pendek dan tipis dari gambar aslinya. Gambar konfirmasi yang Anda tempatkan (_check/p_<番号>.png) adalah
Jika ujung dan pola objeknya cocok, maka keduanya akan tampak serasi, jadi lihatlah alasnya secara terpisah di sini.

Apa yang harus diberikan:
  1. Gambar (default <作業フォルダ>/_check/root_<番号>.png). Koordinatnya adalah 3x piksel gambar. Skala dalam kelipatan 50 (angka dalam kelipatan 100)
       Atas: Gambar asli (latar belakang berwarna hijau), garis luar gambar yang ditempatkan (merah), dan area gambar sampul (titik biru. root.cover. Jika tidak, 03_front_hair).
       Bawah: Hanya gambar yang saya tempatkan
     Jika ada poligon (--poly atau root.poly dari char.json), gambarlah dengan warna biru muda.
  2. Nomor : Selisih tepi outline pada arah --edge (atas = tepi atas setiap kolom) antara gambar asli dan gambar ditempatkan.
     Jika selisih ujung benda mendekati 0, dan selisihnya semakin besar ke arah alas, maka alas tersebut pendek dan tipis. Titik yang selisihnya dalam 3 piksel menjadi pedoman batas poligon.

  --kotak Rentang tampilan (3x piksel gambar). Jika tidak ditulis, 60 piksel di sekitar area gambar yang ditempatkan
  --edge Arah perbandingan. Telinga di kepala berada di bagian atas (bagian atas adalah latar belakang, sehingga tepi atas garis dapat langsung dibandingkan). Atas bawaan

Contoh penggunaan:
  rootgrid.py chara7 43 --kotak 1800,340,2800,900
  rootgrid.py chara7 43 --box 1800,340,2800,900 --poly "1894,551;1950,524;..." # Periksa dengan poligon yang tumpang tindih"""
import sys, os, json, argparse
import numpy as np, cv2
from PIL import Image, ImageDraw

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kenv


def main():
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("char"); ap.add_argument("job")
    ap.add_argument("--box"); ap.add_argument("--edge", default="top", choices=["top", "bottom", "left", "right"])
    ap.add_argument("--poly"); ap.add_argument("--scale", type=float); ap.add_argument("--out")
    if len(sys.argv) < 3 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    o = ap.parse_args()
    cfg = os.path.join(HERE, "..", "chars", o.char, "char.json")
    if not os.path.isfile(cfg):
        sys.exit("char.json がありません: " + os.path.abspath(cfg))
    job = ((json.load(open(cfg, encoding="utf-8")).get("extras") or {}).get("jobs") or {}).get(o.job)
    if not job:
        sys.exit("char.json の extras.jobs に、その番号がありません: " + o.job)
    work = kenv.char_work(o.char)
    root = job.get("root") or {}
    bp = os.path.join(work, ((job.get("ref") or {}).get("from") or "00_base") + "_3x.png")
    pp = os.path.join(work, job["out"] + "_placed.png")
    for p in (bp, pp):
        if not os.path.isfile(p):
            sys.exit("絵がありません（先に PY place を）: " + p)
    base = Image.open(bp).convert("RGBA"); part = Image.open(pp).convert("RGBA")
    if base.size != part.size:
        sys.exit("もとの絵と、置いた絵の大きさが違います: %s %s" % (base.size, part.size))
    PA = np.asarray(part)[..., 3] > 128; BA = np.asarray(base)[..., 3] > 128
    if o.box:
        box = [int(float(v)) for v in o.box.split(",")]
    else:
        ys, xs = np.where(PA)
        box = [int(max(0, xs.min() - 60)), int(max(0, ys.min() - 60)), int(min(base.width, xs.max() + 61)), int(min(base.height, ys.max() + 61))]
    x0, y0, x1, y1 = box
    poly = None
    if o.poly:
        poly = [tuple(float(t) for t in p.split(",")) for p in o.poly.split(";") if p]
    elif root.get("poly"):
        poly = [tuple(p) for p in root["poly"]]
    cov = np.zeros(PA.shape, bool)
    for c in (root.get("cover") or ["03_front_hair"]):
        cp = os.path.join(work, c + "_3x.png")
        if os.path.isfile(cp):
            cov |= np.asarray(Image.open(cp).convert("RGBA"))[..., 3] > 128
    S = o.scale or min(2.5, max(0.5, 1400.0 / max(1, x1 - x0)))

    def panel(im, marks):
        bg = Image.new("RGBA", im.size, (60, 170, 60, 255)); bg.alpha_composite(im)
        A = np.asarray(bg.convert("RGB").crop(box)).copy()
        if marks:
            pa = PA[y0:y1, x0:x1]
            A[(cv2.dilate(pa.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~pa] = (255, 0, 0)
            yy, xx = np.mgrid[0:A.shape[0], 0:A.shape[1]]
            A[cov[y0:y1, x0:x1] & (xx % 8 == 0) & (yy % 8 == 0)] = (60, 120, 255)
        im2 = Image.fromarray(A).resize((int(A.shape[1] * S), int(A.shape[0] * S)), Image.LANCZOS)
        d = ImageDraw.Draw(im2)
        for x in range((x0 // 50 + 1) * 50, x1, 50):
            d.line([((x - x0) * S, 0), ((x - x0) * S, im2.height)], fill=(255, 255, 0) if x % 100 == 0 else (120, 120, 0), width=1)
            if x % 100 == 0:
                d.text(((x - x0) * S + 3, 3), str(x), fill=(255, 255, 0))
        for y in range((y0 // 50 + 1) * 50, y1, 50):
            d.line([(0, (y - y0) * S), (im2.width, (y - y0) * S)], fill=(255, 255, 0) if y % 100 == 0 else (120, 120, 0), width=1)
            if y % 100 == 0:
                d.text((3, (y - y0) * S + 3), str(y), fill=(255, 255, 0))
        if poly:
            d.line([((x - x0) * S, (y - y0) * S) for x, y in poly + poly[:1]], fill=(0, 255, 255), width=2)
        return im2

    a, b = panel(base, True), panel(part, False)
    sheet = Image.new("RGB", (a.width, a.height * 2 + 6), (0, 0, 0)); sheet.paste(a, (0, 0)); sheet.paste(b, (0, a.height + 6))
    out = o.out or os.path.join(work, "_check", "root_%s.png" % o.job)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out)
    # Perbedaan tepi bentuk luar (gambar asli - gambar ditempatkan. + menandakan gambar ditempatkan di dalam = lebih pendek dan tipis)
    col = o.edge in ("top", "bottom")
    lo, hi = (x0, x1) if col else (y0, y1)
    step = max(20, (hi - lo) // 24 // 10 * 10)
    name = {"top": "上の端", "bottom": "下の端", "left": "左の端", "right": "右の端"}[o.edge]
    print("外形の%s（%s ごと。もとの絵 / 置いた絵 / 差。差が＋なら、置いた絵の方が内側）:" % (name, "列" if col else "行"))
    for t in range((lo // step + 1) * step, hi, step):
        vb = np.where(BA[y0:y1, t] if col else BA[t, x0:x1])[0]; vp = np.where(PA[y0:y1, t] if col else PA[t, x0:x1])[0]
        if not len(vb) or not len(vp):
            continue
        off = y0 if col else x0
        eb, ep = ((vb.min(), vp.min()) if o.edge in ("top", "left") else (vb.max(), vp.max()))
        d = (ep - eb) if o.edge in ("top", "left") else (eb - ep)
        print("  %s %5d   %5d / %5d   差 %+d" % ("x" if col else "y", t, eb + off, ep + off, d))
    print("絵:", out, sheet.size, " 範囲", box, " 倍率 %.2f" % S)


if __name__ == "__main__":
    main()
