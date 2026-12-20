# -*- coding: utf-8 -*-
# tahap build2.py: memuat gambar dan fungsi kecil umum (alpha_full dll.)
# build2.py dijalankan secara berurutan di lokasi bernama sama (global) dengan tahapan lainnya (tidak berjalan secara independen di sini).
# Awalnya baris 10 hingga 80 dari build2.py (dipisahkan pada tahap 1 dari refactoring Tanpa Batas tanpa mengubah gaya penulisan)


# Di antara lapisan dengan nama tetap yang dibuat oleh alat, lapisan yang digunakan sebagai mitra ketika pasca-pemrosesan (layer_ops) dan pembagian pin tidak ditulis (tabel yang merangkumnya).
# Tahap refactoring tanpa batas 2). Nama yang bergantung pada karakter (lengan kiri, rok, dll) tidak ditulis di tools, tetapi hanya di char.json.
LAYER_NAMES = {"face": "輪郭ベース", "hat": "帽子", "pin": "髪飾り", "sclera": ["白目R", "白目L"]}

# Gambar yang digambar mungkin memiliki opasitas 254 (bukan 255) di area buram. Jika berlapis sebagaimana adanya, setiap lapisan akan menjadi 0,4% transparan,
# Bentuk leher di bawah wajah terlihat samar-samar melalui wajah. Perlakukan char.json alpha_full (mis. 250) atau lebih tinggi sebagai buram sepenuhnya (default tidak menghasilkan apa-apa)
ALPHA_FULL = CHAR.get("alpha_full")


def load(p):
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if im.shape[2] == 3:
        return im.astype(np.float32), np.ones(im.shape[:2], np.float32)
    a = im[..., 3].astype(np.float32) / 255
    if ALPHA_FULL:
        a[im[..., 3] >= ALPHA_FULL] = 1.0
    return im[..., :3].astype(np.float32), a


def imread_rgba(p):
    """清書した絵（大きく描かせた絵）を読む。alpha_full があれば、不透明な所を 255 にする"""
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if ALPHA_FULL and im is not None and im.ndim == 3 and im.shape[2] == 4:
        im = im.copy()
        im[..., 3][im[..., 3] >= ALPHA_FULL] = 255
    return im


def part(name):
    p = os.path.join(pdir, name + ".png")
    if not os.path.exists(p):
        return np.zeros((Hh, Ww, 3), np.float32), np.zeros((Hh, Ww), np.float32)
    return load(p)


def fill_holes(m):
    m = m.astype(np.uint8)
    ff = np.zeros((m.shape[0] + 2, m.shape[1] + 2), np.uint8)
    ff[1:-1, 1:-1] = m
    cv2.floodFill(ff, None, (0, 0), 2)
    return ff[1:-1, 1:-1] != 2


def largest(m):
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    if n < 2:
        return m.astype(bool)
    return lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])


Nrgb, aN = load(fN)
Hh, Ww = aN.shape
yy, xx = np.mgrid[0:Hh, 0:Ww]
L = {}
for n in ["10_head", "11_ears", "12_nose", "13_brow_L", "13_brow_R", "14_mouth_line", "40_neck", "41_body"] + \
         ["%s_%s" % (k, s) for k in ("20_eye_white", "21_iris", "22_lash_upper", "23_lash_lower", "24_eyelid_crease") for s in "LR"]:
    L[n] = part(n)
if os.path.exists(os.path.join(pdir, "17_lip.png")):
    L["17_lip"] = part("17_lip")       # Lukisan bibir (bergerak dengan mulut)

def extend_fill(rgb, mask, grow):
    """grow のうち mask の外を、いちばん近い mask 内の色で埋める"""
    src = mask.astype(np.uint8)
    dist, lab = cv2.distanceTransformWithLabels(1 - src, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys_, xs_ = np.where(src > 0)
    lut = np.zeros((lab.max() + 1, 2), np.int32)
    lut[lab[ys_, xs_]] = np.c_[ys_, xs_]
    out = rgb.copy()
    gy, gx = np.where(grow & ~mask)
    out[gy, gx] = rgb[lut[lab[gy, gx], 0], lut[lab[gy, gx], 1]]
    return out
