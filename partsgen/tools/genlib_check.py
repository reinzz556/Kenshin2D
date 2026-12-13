# -*- coding: utf-8 -*-
"""genlib.py と imgutil.py の、画像生成まわりの単体の確かめ（画像生成・ブラウザは使わない。数秒）。
  python -I partsgen/tools/genlib_check.py      全部 ok なら終了コード 0
確かめる物:
  ・外部・内蔵の方式の指示文から、Codex だけに向けた言い方（作業フォルダ・報告）が消える。同梱の指示文の全部で、残る行が無い
  ・白い背景の絵を「単色背景」として自動で抜こうとしたら止まる（白い髪・耳まで抜けるため）。--bg で白を明示すれば抜ける。緑の背景は前と同じに抜ける
  ・描けた絵の確かめ（透過が無い・縦横比・内側の穴）・前の絵の退避の名前・白っぽい画素の割合
"""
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


# ---- 指示文
src = ("添付した 1 枚（eye.png。作業フォルダにも同じものがあります）は、片目の絵です。\n"
       "画像生成ツール（image generation）を使って、次の絵を 1 枚だけ描き、作業フォルダに 22_x.png という名前で保存してください。\n"
       "1. 必ず画像生成ツールで描いてください。コードを使ってよいのは、生成された画像ファイルを指定の名前で保存し直すときだけです。\n"
       "最後に、保存したファイルの場所を 1〜2 行で報告してください。ほかのファイルは作らないでください。\n")
got, left = genlib.external_prompt(src)
say("作業フォルダ" not in got and "報告" not in got and "22_x.png という名前で保存" in got and "（eye.png）" in got and not left,
    "指示文: Codex だけに向けた言い方が消え、保存する名前は残る")
files = (glob.glob(os.path.join(HERE, "codex", "*.txt")) + glob.glob(os.path.join(HERE, "codex", "styles", "*", "*.txt"))
         + glob.glob(os.path.join(PARTSGEN, "chars", "*", "prompts", "*.txt")))
rest = []
for p in files:
    _, l = genlib.external_prompt(io.open(p, encoding="utf-8").read())
    rest += ["%s: %s" % (os.path.relpath(p, PARTSGEN), x[:60]) for x in l]
say(not rest, "指示文: 手元の %d ファイルで、Codex 向けの言い方が残らない%s" % (len(files), "（" + " / ".join(rest[:3]) + "）" if rest else ""))


# ---- 白い背景（C6）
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

# ---- 描けた絵・退避・白っぽさ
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

print("全部 ok" if not bad else "NG %d 個" % bad)
sys.exit(1 if bad else 0)
