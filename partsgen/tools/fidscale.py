# -*- coding: utf-8 -*-
"""fidscale.py <キャラ名> <モデル名>[,<モデル名>…] <出力.png> [--box x0,y0,x1,y1[;x0,y0,x1,y1…]] [--fit s,ox,oy] [--cell 1000] [--folder kerja] [--q "Spesifikasi untuk ditambahkan ke URL"]

Susunlah gambar referensi (00_base) dan bagian depan model secara berdampingan dengan skala dan posisi yang sama (kiri: gambar referensi, kanan: model. Jika nama model sudah tersusun, tambahkan ke kanan dengan urutan = bandingkan sebelum dan sesudah koreksi).
Saat memperbesar `pipeline.py fidelity`, setiap gambar dipotong secara terpisah, sehingga skalanya tidak sama (saya tidak menyadari bahwa hiasan rambut itu 1,5 kali lebih besar dan rambutnya menyembunyikan kelopak mata).

  --box Rentang untuk dibandingkan. Koordinat persegi gambar 3x (00_base_3x.png). Pisahkan dengan ; dan gunakan kolom sebanyak yang Anda suka. Jika dihilangkan, seluruh kepala dan dua bagian wajah (alis hingga dagu)
         (Ditentukan dari hair.center_x/head_r dari char.json dan tinggi eyeL.box)
  --paskan 3x koordinat gambar → koordinat model (x' = ox + s・x). Jika dihilangkan, sesuaikan model.json model (ditulis oleh build2.py).
         Jika model lama tidak cocok, teruskan nilai model lain yang dibuat dari gambar referensi yang sama.
Satu bingkai keluaran adalah --cell pixel. Ambil gambar model dengan ?hair=1&yaw=0&sim=3 dan rentang cx, cy, dan zoom.
  --q Spesifikasi untuk ditambahkan ke URL. Jika Anda menulis "rambut=0", Anda dapat mengambil gambar model tanpa rambut (saat mengukur posisi mata untuk karakter yang rambutnya menyembunyikan sudut mata atau alis)"""
import sys, os, json, argparse, subprocess, shutil
from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import kenv
ap = argparse.ArgumentParser()
ap.add_argument("char"); ap.add_argument("models"); ap.add_argument("out")
ap.add_argument("--box"); ap.add_argument("--fit"); ap.add_argument("--cell", type=int, default=1000)
ap.add_argument("--work"); ap.add_argument("--q", default="")
o = ap.parse_args()
work = o.work or kenv.char_work(o.char)     # Lokasi folder kerja adalah kenv.py
conf = json.load(open(os.path.join(HERE, "..", "chars", o.char, "char.json"), encoding="utf-8"))
models = [m for m in o.models.split(",") if m]


def fit_of(model):
    if o.fit:
        s, ox, oy = [float(v) for v in o.fit.split(",")]
        return s, ox, oy
    f = json.load(open(os.path.join(ROOT, "models", model, "model.json"), encoding="utf-8")).get("fit")
    if not f:
        sys.exit("%s/model.json に fit がありません（--fit s,ox,oy で渡すか、PY model で書き出し直す）" % model)
    return f["s"], f["ox"], f["oy"]


if o.box:
    boxes = [[float(v) for v in b.split(",")] for b in o.box.split(";") if b]
    for b in boxes:
        if abs((b[2] - b[0]) - (b[3] - b[1])) > 1:      # Jika tidak berbentuk persegi, hanya gambar referensi yang akan diregangkan dengan perbesaran berbeda baik secara vertikal maupun horizontal sehingga terlihat ukurannya tidak sesuai dengan model.
            print("注意: --box %s は正方形ではありません（幅 %d・高さ %d）。基準画像とモデルの縮尺が、合わなくなります。正方形にしてください" % (",".join("%d" % v for v in b), b[2] - b[0], b[3] - b[1]))
else:
    h = conf.get("hair") or {}
    cx = float(h.get("center_x") or conf["build"]["seed_head"][0]); r = float(h.get("head_r") or 520)
    eb = conf["eyeL"]["box"]; ey = (eb[1] + eb[3]) / 2.0                                              # Tinggi mata (gambar 3x)
    boxes = [[cx - 1.33 * r, ey - 0.45 * r - 1.33 * r, cx + 1.33 * r, ey - 0.45 * r + 1.33 * r],      # Seluruh kepala (tepi topi hingga kerah)
             [cx - 0.8 * r, ey + 0.2 * r - 0.8 * r, cx + 0.8 * r, ey + 0.2 * r + 0.8 * r]]            # Wajah (alis ke dagu)
base = Image.open(os.path.join(work, "00_base_3x.png")).convert("RGB")
C = o.cell
tmp = kenv.tmp_dir("fidscale_")             # Folder sementara (kenv.py) dengan jalur yang hanya berisi karakter alfanumerik
try:
    shots = {}
    for m in models:
        s, ox, oy = fit_of(m)
        poses = []
        for i, (x0, y0, x1, y1) in enumerate(boxes):
            half = s * (y1 - y0) / 2
            hair = "" if "hair=" in o.q else "hair=1&"            # Jika Anda menulis hair=0 di --q, Anda dapat mengambil foto tanpa rambut (bandingkan mata, alis, dan kontur tanpa menyembunyikannya di rambut)
            poses.append("b%d=%syaw=0&sim=3&zoom=%.4f&cx=%.1f&cy=%.1f%s" % (i, hair, 1060 / half, ox + s * (x0 + x1) / 2, oy + s * (y0 + y1) / 2, ("&" + o.q) if o.q else ""))
        d = os.path.join(tmp, m)
        rc = subprocess.run([sys.executable, "-I", os.path.join(HERE, "regress.py"), "shoot", m, d, "--poses", ";".join(poses), "--size", str(C), "--timeout", "120"],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT).returncode
        if rc:
            print("%s: 撮影に失敗した絵があります" % m)
        shots[m] = d
    cols = 1 + len(models)
    S = Image.new("RGB", (cols * C + (cols - 1) * 8, len(boxes) * C + (len(boxes) - 1) * 8), (255, 255, 255)); dr = ImageDraw.Draw(S)
    for i, (x0, y0, x1, y1) in enumerate(boxes):
        y = i * (C + 8)
        S.paste(base.crop((int(x0), int(y0), int(x1), int(y1))).resize((C, C), Image.LANCZOS), (0, y))
        dr.rectangle([0, y, 150, y + 20], fill=(0, 0, 0)); dr.text((4, y + 4), "00_base", fill=(255, 255, 255))
        for k, m in enumerate(models):
            p = os.path.join(shots[m], "b%d.png" % i); x = (k + 1) * (C + 8)
            if os.path.isfile(p):
                S.paste(Image.open(p).convert("RGB").resize((C, C), Image.LANCZOS), (x, y))
            dr.rectangle([x, y, x + 150, y + 20], fill=(0, 0, 0)); dr.text((x + 4, y + 4), m, fill=(255, 255, 255))
    os.makedirs(os.path.dirname(os.path.abspath(o.out)), exist_ok=True)
    S.save(o.out); print(o.out, S.size)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
