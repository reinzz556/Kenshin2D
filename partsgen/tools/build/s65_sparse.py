# -*- coding: utf-8 -*-
# tahap build2.py: Gunting gambar (Jarang) dan cara menempatkannya
# build2.py dijalankan secara berurutan di lokasi bernama sama (global) dengan tahapan lainnya (tidak berjalan secara independen di sini).
# Awalnya baris 1414-1441 dari build2.py (dipisahkan pada tahap 1 dari refactoring Tanpa Batas tanpa mengubah gaya penulisan)

# ---------- Rambut dibagi menjadi beberapa lapisan yang tumpang tindih (output dari hairlayers.py. Variabel lingkungan HAIR_LOCKS = hair_locks.json)
# Ganti lapisan poni, rambut samping, pangkal rambut, dan rambut belakang dengan lapisan (jumbai) (s80_hair.py).
# Pegang gambar pada "potongan gambar + posisi kiri atas" berdasarkan koordinat tiga kali gambar (karena ada banyak lapisan, jangan membuat setiap gambar berukuran keseluruhan)
class Sparse:
    def __init__(self, path, x, y):
        im = cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float32)
        self.rgb, self.a, self.x, self.y = im[..., :3], im[..., 3] / 255.0, int(x), int(y)

    def full_alpha(self):
        f = np.zeros((Hh, Ww), np.float32)
        h_, w_ = self.a.shape
        x0, y0, x1, y1 = max(self.x, 0), max(self.y, 0), min(self.x + w_, Ww), min(self.y + h_, Hh)
        f[y0:y1, x0:x1] = self.a[y0 - self.y:y1 - self.y, x0 - self.x:x1 - self.x]
        return f


def place_sparse(sp):
    """切り出した絵を、モデルの座標へ縮めて置く。返すのは（色, 不透明度, 左上 x, 左上 y）。x・y は余白 PADX・PADY を足した値"""
    pm = np.dstack([sp.rgb * sp.a[..., None], sp.a * 255]).astype(np.float32)
    fx0, fy0 = ox + PADX + S * sp.x, oy + PADY + S * sp.y
    ix0, iy0 = int(np.floor(fx0)), int(np.floor(fy0))
    w_, h_ = int(np.ceil(sp.a.shape[1] * S + 2)), int(np.ceil(sp.a.shape[0] * S + 2))
    M_ = np.float32([[S, 0, fx0 - ix0], [0, S, fy0 - iy0]])
    sm = cv2.warpAffine(cv2.resize(pm, None, fx=1, fy=1), M_, (w_, h_), flags=cv2.INTER_AREA if S < 0.6 else cv2.INTER_LINEAR)
    al = sm[..., 3] / 255
    return np.where(al[..., None] > 1e-4, sm[..., :3] / np.maximum(al[..., None], 1e-4), 0), al, ix0, iy0
