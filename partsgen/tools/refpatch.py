# -*- coding: utf-8 -*-
"""refpatch.py <土台の絵> <もらう絵> <出力.png> <x0,y0,x1,y1> [Lebar untuk mengaburkan tepi (default 8)]
Buatlah ``sampel'' dengan mengganti luas lukisan dasar saja dengan luas lukisan yang akan Anda terima (kedua lukisan tersebut berukuran sama dan komposisinya sama).

Alat untuk membuat sampel untuk menggambar ulang. **Jangan digunakan sebagai lukisan yang sudah jadi** (Akan ada bekas tambal sulam. Berikan sebagai sampel dan katakan, ``Salin persis seperti apa adanya.''
Mintalah mereka menggambar hanya jejak inset, menyatu dengan lingkungan sekitar.)

Kapan menggunakannya (Langkah 1 dari WORKFLOW.md): Saat Anda ingin mengembalikan hanya satu bagian kecil (seperti bentuk hiasan rambut) dari gambar referensi yang hampir bagus ke bentuk gambar yang digambar sebelumnya.
Jika Anda hanya meminta seseorang untuk membuatnya menjadi contoh bentuk ini dengan kata-kata dan contoh yang diperbesar, bentuk gambar saat ini akan tetap ada dan mungkin tidak kembali (bentuk pada gambar asli lebih efektif).
Jika Anda memperbaiki sampelnya sendiri, sampel tersebut akan dianggap ``tidak ada perubahan''."""
import sys
from PIL import Image, ImageFilter

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def main(argv):
    if len(argv) < 4:
        sys.exit(__doc__)
    a = Image.open(argv[0]).convert("RGBA")
    b = Image.open(argv[1]).convert("RGBA")
    if a.size != b.size:
        sys.exit("2 枚の大きさが違います: %s と %s" % (a.size, b.size))
    x0, y0, x1, y1 = [int(round(float(v))) for v in argv[3].split(",")]
    f = int(argv[4]) if len(argv) > 4 else 8
    m = Image.new("L", a.size, 0)
    m.paste(255, (x0 + f, y0 + f, x1 - f, y1 - f))
    if f > 0:
        m = m.filter(ImageFilter.GaussianBlur(f / 2.0))
    Image.composite(b, a, m).save(argv[2])
    print("%s（%s の %d,%d〜%d,%d を、%s から）" % (argv[2], argv[0], x0, y0, x1, y1, argv[1]))


if __name__ == "__main__":
    main(sys.argv[1:])
