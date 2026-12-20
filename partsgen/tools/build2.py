# Dari gambar perbedaan yang dihasilkan (poni, rambut belakang, twintail, mulut terbuka) dan potongan wajah dan tubuh,
# Ekspor model (parts/Lxxx.png dan model.json) yang dapat dibaca oleh mesin (js/avatar.js)
#   python build2.py <nohair3x> <03_front_hair_3x> <04_back_hair_3x> <05_twintails_3x> <06_mouth_open_3x> <切り出し済み parts> <出力モデルフォルダ>
import sys, os, json, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

fN, f03, f04, f05, f06, pdir, out = sys.argv[1:8]
os.makedirs(os.path.join(out, "parts"), exist_ok=True)

# Jalankan file untuk setiap tahapan (partsgen/tools/build/s*.py) secara berurutan di lokasi dengan nama ini (global).
# Tahapan mewarisi variabel yang sama (spesifikasi, lapisan, MODEL, dll.). Mengubah urutan akan mengubah output
STAGE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build")
STAGES = ["s10_setup.py", "s20_eye_parts.py", "s21_keyshape.py", "s22_eye_lines.py", "s30_head_hair.py", "s40_fit.py", "s50_face_diffs.py", "s60_extras.py", "s65_sparse.py", "s70_layer_ops.py", "s80_hair.py", "s85_layer_ops_post.py", "s90_write.py", "s95_curves.py", "s99_model.py"]
for st_ in STAGES:
    p_ = os.path.join(STAGE_DIR, st_)
    exec(compile(open(p_, encoding="utf-8").read(), p_, "exec"), globals())
