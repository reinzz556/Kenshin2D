# -*- coding: utf-8 -*-
# tahap build2.py: Ukur lekuk mata, alis, mulut, dll.
# build2.py dijalankan secara berurutan di lokasi bernama sama (global) dengan tahapan lainnya (tidak berjalan secara independen di sini).
# Awalnya baris 2327 hingga 2414 dari build2.py (dipisahkan pada tahap 1 dari refactoring Tanpa Batas tanpa mengubah gaya penulisan)

# ---------- Kurva
def smooth(v, sig):
    v = np.asarray(v, np.float32)
    r = max(1, int(sig * 3))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2)
    k /= k.sum()
    return np.convolve(np.pad(v, r, mode="edge"), k, mode="valid")


def fix(v):
    bad = np.isnan(v)
    v[bad] = np.interp(np.where(bad)[0], np.where(~bad)[0], v[~bad])
    return v


def lid_curves(name):
    a, px, py = alpha_of[name]
    cols = np.where((a > 0.5).any(0))[0]
    xa, xb = cols.min(), cols.max()
    U, Lo = [], []
    for c in range(xa, xb + 1):
        r = np.where(a[:, c] > 0.5)[0]
        U.append(r.min() if len(r) else np.nan)
        Lo.append(r.max() + 1 if len(r) else np.nan)
    U, Lo = fix(np.array(U, np.float32)), fix(np.array(Lo, np.float32))
    return {"xa": int(px + xa), "xb": int(px + xb), "U": [round(float(t), 1) for t in smooth(U, 3) + py],
            "L": [round(float(t), 1) for t in smooth(Lo, 3) + py]}


def center_line(name):
    a, px, py = alpha_of[name]
    cols = np.where((a > 0.3).any(0))[0]
    xa, xb = cols.min(), cols.max()
    yv = np.arange(a.shape[0], dtype=np.float32)
    ys2 = []
    for c in range(xa, xb + 1):
        w = a[:, c]
        ws = np.where(w > 0.35, w, 0)          # Ambil pusat gravitasi hanya dengan menggunakan piksel dengan garis yang jelas (mencegah kurva menjadi tajam karena tertarik oleh warna pucat di bawah garis)
        if ws.sum() > 0.3:
            w = ws
        ys2.append((w * yv).sum() / max(w.sum(), 1e-6) if w.sum() > 0.05 else np.nan)
    ys2 = fix(np.array(ys2, np.float32))
    return {"xa": int(px + xa), "xb": int(px + xb), "Y": [round(float(t), 1) for t in smooth(ys2, CHAR.get('mouth_smooth', 2)) + py]}


def bottom_edge(name):
    a, px, py = alpha_of[name]
    cols = np.where((a > 0.5).any(0))[0]
    xa, xb = cols.min(), cols.max()
    ys2 = []
    for c in range(xa, xb + 1):
        r = np.where(a[:, c] > 0.5)[0]
        ys2.append(r.max() + 1 if len(r) else np.nan)
    ys2 = fix(np.array(ys2, np.float32))
    return {"xa": int(px + xa), "xb": int(px + xb), "Y": [round(float(t), 1) for t in smooth(ys2, 5) + py]}


def row_halfwidth(name):
    a, px, py = alpha_of[name]
    rows = np.where((a > 0.5).any(1))[0]
    ya, yb = rows.min(), rows.max()
    hw, cx = [], []
    for r in range(ya, yb + 1):
        c = np.where(a[r] > 0.5)[0]
        hw.append((c.max() - c.min() + 1) / 2)
        cx.append((c.max() + c.min() + 1) / 2 + px)
    return {"y0": int(py + ya), "R": [round(float(t), 1) for t in smooth(hw, 6)], "cx": round(float(np.median(cx)), 1)}


def centroid(name):
    a, px, py = alpha_of[name]
    ys2, xs2 = np.where(a > 0.5)
    return [round(float(px + xs2.mean()), 1), round(float(py + ys2.mean()), 1)]


curves = {
    "eyeR": dict(lid_curves("白目R"), iris=centroid("瞳ベースR"), lash=bottom_edge("アイライン線R")),
    "eyeL": dict(lid_curves("白目L"), iris=centroid("瞳ベースL"), lash=bottom_edge("アイライン線L")),
    "mouth": center_line("下唇線"),
    "face": row_halfwidth("輪郭ベース"),
    "browR": centroid("眉毛R"),
    "browL": centroid("眉毛L"),
}
# Nilai awal untuk penyesuaian (ganti dengan tune/params di char.json. Jika tidak, nilai ditentukan saat menjalankan model pertama)
TUNE = CHAR.get("tune", {"yawMax": 10, "upMax": 5, "downMax": 5, "rollMax": 18, "depth": 1.0, "sway": 2.5})
PARAMS_DEF = CHAR.get("params", {"mouthForm": -0.1, "mouthWidth": 0.85})     # Nilai awal bentuk mulut dan lebar mulut
