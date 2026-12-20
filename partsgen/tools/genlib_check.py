# -*- coding: utf-8 -*-
"""Memeriksa pembuatan gambar genlib.py dan imgutil.py (pembuatan gambar dan browser tidak digunakan. Beberapa detik).
  python -I partsgen/tools/genlib_check.py Jika semuanya baik-baik saja, kode keluarnya adalah 0
Hal-hal yang perlu diperiksa:
  ・Kata-kata yang ditujukan hanya untuk Codex (folder kerja, laporan) akan hilang dari instruksi untuk metode eksternal dan bawaan. Tidak ada baris tersisa di semua instruksi yang disertakan.
  - Jika Anda mencoba menghapus secara otomatis gambar dengan latar belakang putih sebagai "latar belakang satu warna", itu akan berhenti (karena akan menghilangkan rambut dan telinga putih). Anda dapat keluar dengan menentukan warna putih dengan --bg. Latar belakang hijau muncul seperti sebelumnya.
  - Periksa gambar yang diambil (tidak ada transparansi, rasio aspek, lubang dalam) - Nama evakuasi gambar sebelumnya - Rasio piksel keputihan
  ・Contoh gambar referensi seluruh tubuh (00f) (fullref.py): Tempatkan gambar asli yang bukan 2:3 di tengah 2:3 tanpa memperkecilnya. Mengidentifikasi gambar sebelumnya dan --from-src.
    Merakit gambar untuk dilewati (pipe_draw._inputs). Anda dapat membuat gambar perbandingan kepala dan badan (fidelity.py lengkap)"""
import glob, io, os, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
HERE = os.path.dirname(os.path.abspath(__file__))
PARTSGEN = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import genlib, imgutil

bad = 0


def say(ok, what):
    global bad
    print(("ok  " if ok else "NG  ") + what)
    if not ok:
        bad += 1


# ---- Teks arahan
src = ("添付した 1 枚（eye.png。作業フォルダにも同じものがあります）は、片目の絵です。\n"
       "画像生成ツール（image generation）を使って、次の絵を 1 枚だけ描き、作業フォルダに 22_x.png という名前で保存してください。\n"
       "1. 必ず画像生成ツールで描いてください。コードを使ってよいのは、生成された画像ファイルを指定の名前で保存し直すときだけです。\n"
       "最後に、保存したファイルの場所を 1〜2 行で報告してください。ほかのファイルは作らないでください。\n")
got, left = genlib.external_prompt(src)
say("作業フォルダ" not in got and "報告" not in got and "22_x.png という名前で保存" in got and "（eye.png）" in got and not left,
    "指示文: Codex だけに向けた言い方が消え、保存する名前は残る")
files = (glob.glob(os.path.join(HERE, "codex", "*.txt")) + glob.glob(os.path.join(HERE, "codex", "styles", "*", "*.txt"))
         + glob.glob(os.path.join(PARTSGEN, "chars", "*", "prompts", "*.txt"))
         + glob.glob(os.path.join(PARTSGEN, "chars", "_template", "prompt_example_*.txt")))
rest = []
for p in files:
    _, l = genlib.external_prompt(io.open(p, encoding="utf-8").read())
    rest += ["%s: %s" % (os.path.relpath(p, PARTSGEN), x[:60]) for x in l]
say(not rest, "指示文: 手元の %d ファイルで、Codex 向けの言い方が残らない%s" % (len(files), "（" + " / ".join(rest[:3]) + "）" if rest else ""))


# ---- Latar belakang putih (C6)
def figure(bg, body, size=(240, 360)):
    """背景 bg に、濃いふちの付いた body 色の丸と、白い耳のような三角を描いた絵"""
    im = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(im)
    d.ellipse((50, 90, 190, 300), fill=body, outline=(60, 50, 50), width=5)
    d.polygon([(70, 110), (95, 20), (120, 110)], fill=(250, 250, 250), outline=(60, 50, 50))
    return np.asarray(im)


white = figure((255, 255, 255), (245, 245, 248))
try:
    imgutil.chromakey_rgba(white, "auto")
    say(False, "白い背景: 自動では止まる（止まらなかった）")
except imgutil.ChromaKeyError as e:
    say("白" in str(e), "白い背景: 自動では止まる（" + str(e)[:40] + "…）")
rgba, desc = imgutil.chromakey_rgba(white, "255,255,255")
say(rgba[5, 5, 3] == 0 and rgba[200, 120, 3] == 255, "白い背景: --bg 255,255,255 なら外周の白だけを抜く")
gray = figure((236, 236, 236), (120, 90, 200))
try:
    imgutil.chromakey_rgba(gray, "auto")
    say(False, "明るい灰色の背景: 自動では止まる（止まらなかった）")
except imgutil.ChromaKeyError:
    say(True, "明るい灰色の背景: 自動では止まる")
green = figure((0, 255, 0), (245, 245, 248))
rgba, desc = imgutil.chromakey_rgba(green, "auto")
say(rgba[5, 5, 3] == 0 and rgba[200, 120, 3] == 255 and "緑" in desc, "緑の背景: 自動で抜ける（白いキャラも残る）")
dark = figure((40, 40, 60), (245, 245, 248))
rgba, desc = imgutil.chromakey_rgba(dark, "auto")
say(rgba[5, 5, 3] == 0 and "外周単色" in desc, "暗い単色の背景: 前と同じに、外周の単色として抜く")

# ---- Gambar yang dilukis, evakuasi, putih
with tempfile.TemporaryDirectory() as td:
    p = os.path.join(td, "a.png")
    Image.fromarray(white).save(p)
    n = genlib.check_drawn(p, True, (1024, 1536))
    say(any("透過がない" in x for x in n) and not any("縦横比" in x for x in n), "描けた絵: 透過が無いことに気づく（縦横比 2:3 は合っている）")
    n = genlib.check_drawn(p, True, (1536, 1024))
    say(any("縦横比" in x for x in n), "描けた絵: 縦横比のちがいに気づく")
    a = np.zeros((300, 200, 4), np.uint8); a[40:260, 40:160] = (200, 100, 100, 255); a[120:140, 90:110, 3] = 0
    Image.fromarray(a, "RGBA").save(p)
    n = genlib.check_drawn(p, True, (1024, 1536))
    say(any("穴" in x for x in n), "描けた絵: 内側の穴に気づく")
    a[120:140, 90:110, 3] = 255
    Image.fromarray(a, "RGBA").save(p)
    say(genlib.check_drawn(p, True, (1024, 1536)) == [], "描けた絵: 問題の無い絵では何も言わない")
    t = os.path.join(td, "_tries")
    r1 = genlib.archive_try(p, t, "a"); Image.fromarray(a, "RGBA").save(p); r2 = genlib.archive_try(p, t, "a")
    say(os.path.basename(r1) == "a_try1.png" and os.path.basename(r2) == "a_try2.png" and not os.path.isfile(p)
        and genlib.archive_try(p, t, "a") is None, "退避: a_try1.png・a_try2.png の順に、前の絵を動かす")
w4 = np.dstack([white, np.full(white.shape[:2], 255, np.uint8)])
k4 = np.zeros((10, 10, 4), np.uint8); k4[..., 3] = 255; k4[..., :3] = (30, 30, 30)
say(genlib.light_ratio(w4) > 0.8 and genlib.light_ratio(k4) == 0.0, "白っぽい画素の割合")
g4 = np.zeros((10, 10, 4), np.uint8); g4[..., 3] = 255; g4[..., :3] = (160, 180, 160)
say(genlib.near_ratio(g4, (157, 184, 160)) == 1.0 and genlib.near_ratio(w4, (157, 184, 160)) == 0.0 and genlib.near_ratio(k4, (157, 184, 160)) == 0.0, "背景色に近い画素の割合")

# ---- Perbandingan sampel gambar referensi seluruh tubuh (00f), --from-src, dan kepala dan tubuh
import fullref
say(fullref.needs_pad(1552, 3104) and fullref.needs_pad(1000, 2000) and not fullref.needs_pad(1024, 1536) and not fullref.needs_pad(1030, 1536),
    "00f の見本: 1:2 は余白を足す・2:3（とほぼ 2:3）は足さない")
tall = Image.new("RGB", (400, 800), (250, 248, 246)); ImageDraw.Draw(tall).rectangle((150, 10, 250, 790), fill=(200, 60, 60))
out, (ox, oy) = fullref.pad_to(tall)
o_a = np.asarray(out)
say(not fullref.needs_pad(*out.size) and out.height > 800 and out.width > 400 and oy > 0
    and (o_a[oy:oy + 800, ox:ox + 400] == np.asarray(tall)).all() and tuple(o_a[2, 2]) == (250, 248, 246),
    "00f の見本: 1:2 の絵が、縮まずに 2:3 のまん中に入り、まわりは元の背景の色 (%dx%d)" % out.size)
wide = Image.new("RGBA", (900, 500), (0, 0, 0, 0)); ImageDraw.Draw(wide).ellipse((100, 50, 800, 450), fill=(10, 200, 10, 255))
out2, (ox2, oy2) = fullref.pad_to(wide)
say(out2.mode == "RGBA" and not fullref.needs_pad(*out2.size) and out2.width >= 900 and np.asarray(out2)[1, 1, 3] == 0,
    "00f の見本: 横長・透過の絵は、上下を透過で足す (%dx%d)" % out2.size)

import pipe_common, pipe_draw, fidelity
from types import SimpleNamespace
with tempfile.TemporaryDirectory() as td:
    os.makedirs(os.path.join(td, "_tries"))
    tall.save(os.path.join(td, "src.png"))
    Image.new("RGB", (60, 60), (1, 2, 3)).save(os.path.join(td, "items.png"))
    fa = np.zeros((1536, 1024, 4), np.uint8); fa[60:1500, 400:620] = (200, 60, 60, 255)
    Image.fromarray(fa, "RGBA").save(os.path.join(td, "00f_full.png"))
    Image.fromarray(fa, "RGBA").save(os.path.join(td, "_tries", "00f_full_try1.png"))
    Image.fromarray(fa, "RGBA").save(os.path.join(td, "front1.png"))          # Salinan gambar sebelumnya
    say(fullref.is_drawn(td, "front1", ["00f_full"]) and not fullref.is_drawn(td, "items", ["00f_full"]) and fullref.is_drawn(td, "00_base", ["00_base"]),
        "前に描いた絵の見分け: _tries/ の絵と同じ中身の front1 は描いた絵・items は見本")
    keep = dict(pipe_common.JOBS)
    try:
        pipe_common.JOBS["00f"] = ("00f_full", {"src": "src", "items": "items", "front1": "front1"})
        pipe_common.JOBS["00"] = ("00_base", {"src": "src", "front1": "front1", "full": "00f_full"})
        o = SimpleNamespace(work=td, conf={}, from_src=False)
        r0 = pipe_draw._inputs(o, "00f")
        o.from_src = True
        r1 = pipe_draw._inputs(o, "00f"); r2 = pipe_draw._inputs(o, "00")
        o.conf = {"full_pad": False}
        r3 = pipe_draw._inputs(o, "00f")
        say([r[1] for r in r0] == ["_src_full", "items", "front1"] and r0[2][2] == "前に描いた絵",
            "渡す絵: 00f の src は余白つきの見本・前の絵 front1 を「前に描いた絵」と出す")
        say([r[1] for r in r1] == ["_src_full", "items"] and [r[1] for r in r2] == ["src", "00f_full"],
            "--from-src: 00f・00 から前の絵を外す（元の絵・見本・00 の full = 00f は渡す）")
        say([r[1] for r in r3] == ["src", "items"], "\"full_pad\": false なら、元の絵をそのまま渡す")
    finally:
        pipe_common.JOBS.clear(); pipe_common.JOBS.update(keep)
    o = SimpleNamespace(work=td, conf={})
    pipe_draw.full_src_ref(o)
    sp = Image.open(os.path.join(td, "_src_full.png")).size
    say(not fullref.needs_pad(*sp), "00f の見本の絵（_src_full.png）が 2:3 で作られる (%dx%d)" % sp)
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()) as buf:
        fp = fidelity.full_sheet(td, {"src_head_y": [10, 110], "full_head_y": [60, 240]})
    txt = buf.getvalue()
    say(os.path.isfile(fp) and "元の絵の頭身: 7.8" in txt and "00f の頭身: 8.0" in txt, "頭身の見比べ（fidelity full）の絵と数が出る")

print("全部 ok" if not bad else "NG %d 個" % bad)
sys.exit(1 if bad else 0)
