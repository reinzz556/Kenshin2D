# -*- coding: utf-8 -*-
# Pemrosesan layer_ops yang umum digunakan. Pelaksana (build/s70_layer_ops.py) membacanya sebelum proses lainnya.
# Tulis gambar konfirmasi ke _check/ di folder kerja (EXTRAS_DIR). Saat mengekspor tanpa folder yang berfungsi (tidak ada EXTRAS_DIR), folder tersebut tidak akan dibuat.


def check_on_():
    """確認の絵を作るか（作業フォルダがあるとき）"""
    return bool(os.environ.get("EXTRAS_DIR"))


def save_check_(name, img):
    """確認の絵を、作業フォルダの _check/<name> に書く（cv2.imwrite と同じ中身。日本語のパスにも書ける）"""
    d_ = os.path.join(os.environ["EXTRAS_DIR"], "_check")
    os.makedirs(d_, exist_ok=True)
    ok_, buf_ = cv2.imencode(os.path.splitext(name)[1] or ".png", img)
    if ok_:
        buf_.tofile(os.path.join(d_, name))
