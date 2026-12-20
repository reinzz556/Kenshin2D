# -*- coding: utf-8 -*-
"""refsheet.py <絵> <出力.png> <範囲>... [--tinggi piksel] [--nomor kolom] [--bg R,G,B]
Buatlah “contoh” benda-benda kecil pada gambar (aksesoris, mata, mulut, dll) diperbesar dan disusun. Tambahkan sampel lain ke gambar yang akan digambar (job_inputs di char.json).

  Rentang: x0,y0,x1,y1[,angle] Piksel gambar. Besaran sudutnya searah jarum jam (ditulis bila ingin meluruskan benda kecil pada gambar yang kepalanya dimiringkan. disingkat 0)
  --height Sejajarkan satu dengan ketinggian ini (default 560)
  --cols Jumlah baris (default 3). Jika ada satu rentang, hanya akan ada satu gambar itu (tidak ada partisi)
  --bg Warna latar belakang gambar transparan dan warna ruang kosong saat diputar (default 255.255.255)

Jika Anda hanya memberikan gambar aslinya apa adanya, akan sulit untuk membaca bentuk aksesori kecil itu (garis besar gambar titik, jumlah cincin pada rantai, polanya).
Lampirkan sampel yang diperbesar dan tulis dalam petunjuknya, ``Sampel jenis apa, dimulai dari kiri atas?'' (Langkah 1 dari WORKFLOW.md).
Contoh: refsheet.py src.png item.png 1305,280,1465,424,21 1425,120,1665,550,21 1410,615,1630,895 1180,1495,1640,1705"""
import sys
from PIL import Image

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def cut(im, box, deg, bg, k=4):
    x0, y0, x1, y1 = box
    cx, cy, hw, hh = (x0 + x1) / 2.0, (y0 + y1) / 2.0, (x1 - x0) / 2.0, (y1 - y0) / 2.0
    if not deg:
        c = Image.new("RGB", (int(x1 - x0), int(y1 - y0)), bg)
        c.paste(im, (-int(x0), -int(y0)))
        return c
    R = int((hw * hw + hh * hh) ** 0.5) + 4                      # Potong bagian sudutnya hingga ukurannya tidak pecah bahkan jika diputar, lalu putar.
    c = Image.new("RGB", (2 * R, 2 * R), bg)
    c.paste(im, (-int(cx - R), -int(cy - R)))
    c = c.resize((c.width * k, c.height * k), Image.LANCZOS).rotate(-deg, resample=Image.BICUBIC, fillcolor=bg)
    m = c.width // 2
    return c.crop((int(m - hw * k), int(m - hh * k), int(m + hw * k), int(m + hh * k)))


def main(argv):
    opt = {"--height": "560", "--cols": "3", "--bg": "255,255,255"}
    args = []
    i = 0
    while i < len(argv):
        if argv[i] in opt:
            opt[argv[i]] = argv[i + 1]; i += 2
        else:
            args.append(argv[i]); i += 1
    if len(args) < 3:
        sys.exit(__doc__)
    H, cols = int(opt["--height"]), int(opt["--cols"])
    bg = tuple(int(v) for v in opt["--bg"].split(","))
    src = Image.open(args[0]).convert("RGBA")
    base = Image.new("RGBA", src.size, bg + (255,)); base.alpha_composite(src)
    base = base.convert("RGB")
    tiles = []
    for a in args[2:]:
        v = [float(t) for t in a.split(",")]
        if len(v) not in (4, 5):
            sys.exit("範囲は x0,y0,x1,y1[,角度] と書きます: " + a)
        c = cut(base, v[:4], v[4] if len(v) == 5 else 0.0, bg)
        tiles.append(c.resize((max(1, int(round(c.width * H / float(c.height)))), H), Image.LANCZOS))
    if len(tiles) == 1:
        out = tiles[0]
    else:
        G = 24                                                    # Partisi (abu-abu)
        rows = [tiles[j:j + cols] for j in range(0, len(tiles), cols)]
        w = max(sum(t.width for t in r) + G * (len(r) + 1) for r in rows)
        out = Image.new("RGB", (w, (H + G) * len(rows) + G), (120, 120, 120))
        y = G
        for r in rows:
            x = G
            for t in r:
                out.paste(t, (x, y)); x += t.width + G
            y += H + G
    out.save(args[1])
    print("%s 大きさ %s（%d 個）" % (args[1], out.size, len(tiles)))


if __name__ == "__main__":
    main(sys.argv[1:])
