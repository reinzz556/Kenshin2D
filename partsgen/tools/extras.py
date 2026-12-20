# -*- coding: utf-8 -*-
"""ekstra.py <作業フォルダ> <番号>=<出力の名前> ...
   extras.py <作業フォルダ> --fullfit Menghitung ulang superposisi gambar referensi seluruh tubuh (00f_full) dan gambar referensi (00_base) (_full_fit.json・_check/full_fit.png)

Tempatkan gambar tambahan yang digambar (objek gemetar, dll., extras.jobs di char.json) pada posisi gambar aslinya.

Gambar yang saya minta mereka gambar adalah versi yang lebih besar dari gambar yang sama seperti contohnya (_ref_<番号>.png = bagian yang diperbesar dari gambar aslinya).
Cocokkan titik-titik yang berpola sama antara sampel dan gambar yang digambar (SIFT + RANSAC), carilah perbesaran, putaran, dan posisinya.
(Anda tidak akan mendapatkan poin untuk lukisan kecil dengan sedikit pola, jadi carilah bentuk dan warna pada sampel sambil mengubah ukurannya.)
Letakkan di atas kanvas yang ukurannya sama dengan lukisan 3x (<名前>_placed.png). Posisi dan kualitasnya lebih bisa diandalkan dibandingkan ditarik pada posisi yang sama.
Gambar yang rentang sampelnya ditentukan pada gambar referensi seluruh tubuh (ref "from": "00f_full") ditempatkan pada koordinat 00f kemudian disalin ke koordinat 00 (full_fit).

Jika korespondensi tidak memungkinkan (seperti gambar kecil dengan sedikit pola), letakkan secara manual menggunakan extras.jobs.<番号>.place = [magnification, left, top] (nilai untuk gambar 3x) di char.json.
Untuk konfirmasi, unggah gambar untuk dibandingkan dengan gambar asli di _check/p_<番号>.png (kiri: gambar asli, tengah: gambar ditempatkan, kanan: gambar ditumpangkan secara bergantian).

Menambahkan root (extras.jobs.<番号>.root di char.json. Jika tidak ditulis, jangan lakukan = sama seperti sebelumnya):
  "root": {"poly": [[x, y], …], "cover": ["03_front_hair"], "feather": 6}
  Saat menggambar sesuatu yang menempel di kepala anak (seperti telinga berbulu), akar yang berada di bawah rambut mungkin digambar lebih pendek dan tipis dibandingkan gambar aslinya (berakhir dengan ujung membulat).
  Bentuk alas gambar yang saya tempatkan berbeda dengan gambar aslinya, sehingga meskipun dilihat dari depan, ujung alas terlihat di luar tepi rambut, dan rambut serta latar belakang di belakang dapat terlihat melalui celah tersebut.
  Buat ulang bagian dalam poli (piksel gambar 3x, poligon yang mengelilingi alasnya) sebagai berikut:
    - Area yang tidak tertutup oleh gambar sampul (seperti gambar hanya rambut, dll, kecuali nama _3x.png) = gambar asli, dan bagian yang terlihat objeknya harus diubah menjadi **piksel dari gambar asli**
      (Batas antara gambar yang ditempatkan dicampur dengan piksel bulu. Batas tersebut digambar jika gambar asli dan gambar yang ditempatkan memiliki permukaan dengan warna yang sama.)
    - Untuk area yang tertutup cover, jika ada gambar yang Anda tempatkan, catlah apa adanya, atau jika tidak ada, luaskan warna pada area yang paling dekat terlihat (sembunyikan di bawah rambut, rekatkan).
      Garis tepi/pita berlanjut ke bagian bawah sampul. "fill": Tulisan [R, G, B] akan terisi dengan satu warna tersebut. Saat saya mengecatnya dengan warna datar, pitanya tampak terpotong tepat sebelum tepi sampulnya.)
  Di antara tepi-tepi poligon, tepi-tepi yang merentang garis luar objek ditempatkan di latar belakang (bagian transparan dari gambar asli) atau di bawah penutup (sehingga tidak mengambil objek lain dalam gambar asli).
  Tentukan poligon menggunakan rootgrid.py (jumlah selisih antara tepi luar gambar yang ditempatkan dan gambar asli, serta gambar dengan skala), dan periksa dari depan model, terus ke kiri dan kanan.

Finishing setelah penempatan (dua-duanya, kalau tidak tulis jangan = sama seperti sebelumnya. Tempat → bg_key → patch → root → extend_top):
  "bg_key": {"rgb": [R, G, B], "dekat": 22, "jauh": 55, "despill": benar, "terbesar": benar}
    Ketika pembuatan gambar mengembalikan satu warna (seperti warna di ref.bg) tanpa membuat latar belakang transparan, hapus warna tersebut. Jika jarak warna dekat atau kurang maka transparan, jika jauh atau lebih maka buram.
    Lancar di antaranya. despill: Warna latar belakang yang tersisa di tepi diambil kembali oleh opacity. terbesar: Sisakan hanya blok terbesar (dan 2 piksel di sekitarnya).
  "patch": {"onto": "_orig_53", "boxes": [[x0, y0, x1, y1], …], "where": {…}, "grow": 12, "feather": 3, "gain": 1.2}
    Jangan gunakan gambar yang Anda buat (gambar yang Anda tempatkan) sebagaimana adanya, tetapi gantilah hanya sebagian dari gambar aslinya (<onto>_3x.png di folder kerja) dengan gambar yang Anda buat.
    Ketika Anda meminta siswa menggambar ``tubuh dengan dekorasi yang dihilangkan,'' selain objek yang dihilangkan, huruf, pola, dan garis tepinya berubah sedikit demi sedikit. Ganti saja apa yang telah dihapus, dan yang lainnya akan tetap seperti semula.
    Tempat mengganti: Di ​​dalam kotak (tiga kali piksel gambar), piksel tempat warna gambar asli berada diperluas dengan piksel bertambah, piksel bulu diburamkan, dan bobot dikalikan dengan penguatan (mencapai batas atas 1).
    dimana: {"alpha_gt": 128, "rgb_gt": [R, G, B], "rgb_lt": [R, G, B], "minus_gt": [[ch1, ch2, Difference], …]} (semua dapat dihilangkan. ch adalah 0 = R・1 = G・2 = B.
    Untuk rgb_gt dan rgb_lt, warna tanpa syarat ditulis -1 dan 256). Selain warna, Anda juga dapat menggunakan "poli": [[x, y], …] untuk menentukan lokasi yang akan diganti menggunakan poligon.
    (Di suatu tempat yang terpisah adalah "poli": [[[x, y], …], …]. Jika ditulis dengan poli, berarti keduanya).
    Opasitasnya tetap sama dengan gambar aslinya. Jika Anda menulis "alpha": benar, opacity juga akan diambil dari gambar yang digambar ("badan dengan celana dilepas").
    (Ganti hanya bagian di bawah sabuk bodi aslinya, termasuk bagian transparan)."""
import sys, os, json
import numpy as np
import cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -Saya tidak memuat folder ini
from charfmt import with_defaults

sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
CHAR = with_defaults(json.load(open(os.environ["CHARCFG"], encoding="utf-8")) if os.environ.get("CHARCFG") else {})   # "format": Jika 2, masukkan nilai awal (charfmt.py)
JOBS = (CHAR.get("extras") or {}).get("jobs") or {}


def premult(im):
    a = im[..., 3:4].astype(np.float32) / 255
    return np.dstack([im[..., :3].astype(np.float32) * a, a * 255])


def unpremult(pm):
    a = pm[..., 3:4] / 255
    rgb = np.where(a > 1e-4, pm[..., :3] / np.maximum(a, 1e-4), 0)
    return np.clip(np.dstack([rgb, pm[..., 3:4]]), 0, 255).astype(np.uint8)


def on_gray(rgba, bg=128):
    a = rgba[..., 3:4].astype(np.float32) / 255
    return (rgba[..., :3].astype(np.float32) * a + bg * (1 - a)).astype(np.uint8)


def add_root(res, base, root, work):
    """付け根を、もとの絵から描き足す（extras.jobs.<番号>.root。冒頭の説明）。res・base は RGBA（置く絵の大きさ。base は、比べる相手 cmp_base）"""
    H, W = res.shape[:2]
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.int32(np.round(np.array(root["poly"], np.float32)))], 255)
    inp = m > 0
    cov = np.zeros((H, W), bool)
    for c in root.get("cover", []):
        cp = os.path.join(work, c + "_3x.png")
        if not os.path.isfile(cp):
            sys.exit("extras.jobs の root.cover の絵がありません: " + cp)
        ca = np.asarray(Image.open(cp).convert("RGBA"))[..., 3] > 128
        cov[:min(H, ca.shape[0]), :min(W, ca.shape[1])] |= ca[:H, :W]   # Jika lebih kecil dari gambar yang Anda tempatkan (canvas_h・00f), biarkan bagian yang menonjol tidak tertutup.
    cov = cv2.dilate(cov.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0          # Jangan menarik garis atau pita di sekitar tepi sampul.
    pa = res[..., 3].astype(np.float32) / 255
    ba = base[..., 3].astype(np.float32) / 255
    vis = inp & ~cov
    src = vis & (ba > 0.9)
    if not src.any():
        sys.exit("extras.jobs の root.poly の中に、もとの絵の見えている所がありません")
    f = float(root.get("feather", 6))
    w = cv2.GaussianBlur(inp.astype(np.float32), (0, 0), f) if f > 0 else inp.astype(np.float32)
    w = np.where(pa > 0.02, w, inp.astype(np.float32)) * vis                       # Padukan batas hanya di tempat gambar ditempatkan.
    out = premult(res) * (1 - w[..., None]) + premult(base) * w[..., None]
    hid = inp & cov & (pa < 0.5)                                                   # Di bawah sampul, dimana tidak ada gambar ditempatkan
    if root.get("fill"):
        out[hid] = np.concatenate([np.array(root["fill"], np.float32), [255.0]])
        how = "色 %s" % [int(v) for v in root["fill"]]
    elif hid.any():
        # Perpanjang warna "tempat yang diambil dari gambar asli" terdekat (jangan perpanjang warna gambar yang ditempatkan: garis gelap di ujung alas yang membulat telah diperpanjang menjadi irisan hitam)
        ys, xs = np.where(inp)
        y0, y1, x0, x1 = max(0, ys.min() - 8), min(H, ys.max() + 9), max(0, xs.min() - 8), min(W, xs.max() + 9)
        sub = out[y0:y1, x0:x1]
        known = (sub[..., 3] > 250) & src[y0:y1, x0:x1] & (w[y0:y1, x0:x1] > 0.98)
        _, lab = cv2.distanceTransformWithLabels((~known).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        lut = np.zeros((int(lab.max()) + 1, 2), np.int32)
        lut[lab[known]] = np.argwhere(known)
        hy, hx = np.where(hid[y0:y1, x0:x1])
        sy, sx = lut[lab[hy, hx]].T
        sub[hy, hx] = sub[sy, sx]
        how = "近くの色を延ばした"
    else:
        how = "なし"
    print("  root: もとの絵から %d 画素、覆いの下の塗り %d 画素（%s）" % (int((w > 0.5).sum()), int(hid.sum()), how))
    return unpremult(np.clip(out, 0, 255))


def bg_key(res, k):
    """単色の背景を抜く（extras.jobs.<番号>.bg_key。冒頭の説明）。res は RGBA（uint8）"""
    s = res.astype(np.float32)
    bg = np.array(k["rgb"], np.float32)
    near, far = float(k.get("near", 22)), float(k.get("far", 55))
    dist = np.sqrt(((s[..., :3] - bg) ** 2).sum(2))
    al = np.clip((dist - near) / (far - near), 0, 1) * (s[..., 3] / 255.0)
    if k.get("despill", True):
        ka = al[..., None]                                   # Kurangi warna latar belakang yang tersisa di tepi dengan mengatur opacity
        rgb = np.where(ka > 0.02, (s[..., :3] - bg * (1 - ka)) / np.maximum(ka, 0.02), 0)
    else:
        rgb = s[..., :3]
    out = np.dstack([np.clip(rgb, 0, 255), al * 255])
    cnt = 1
    if k.get("largest", True):
        cnt, lab, st, _ = cv2.connectedComponentsWithStats((al > 0.5).astype(np.uint8))
        if cnt > 2:                                          # Hapus potongan-potongan kecil (sisakan hanya potongan terbesar dan 2 piksel di sekitarnya)
            big = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
            out[..., 3] *= cv2.dilate((lab == big).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    print("  bg_key: 背景の色 %s を抜いた（塊 %d）" % ([int(v) for v in k["rgb"]], max(0, cnt - 1)))
    return out.astype(np.uint8)


def patch(res, p, work):
    """もとの絵の一部だけを、描かせた絵で置き換える（extras.jobs.<番号>.patch。冒頭の説明）。res は置いた絵（RGBA）"""
    op = os.path.join(work, p["onto"] + "_3x.png")
    if not os.path.isfile(op) and os.path.isfile(os.path.join(work, p["onto"] + ".png")):
        # Jika tidak ada <onto>_3x.png, <onto>.png (gambar setelah penempatan, seperti "48_body_nopants_placed". Sebelumnya berhenti di sini).
        # Saat mengganti hanya sebagian badan (badan yang celananya dilepas) yang sudah digambar ulang dengan nomor berbeda (kuro: 48 dengan rantai dan gantungan kunci dilepas 53)
        op = os.path.join(work, p["onto"] + ".png")
    if not os.path.isfile(op):
        sys.exit("extras.jobs の patch.onto の絵がありません: " + op)
    o = np.asarray(Image.open(op).convert("RGBA")).astype(np.float32)
    H, W = res.shape[:2]
    if o.shape[:2] != (H, W):
        sys.exit("extras.jobs の patch.onto の絵の大きさ %s が、置いた絵 %s と違います" % (o.shape[1::-1], (W, H)))
    n = res.astype(np.float32)
    m = np.zeros((H, W), np.uint8)
    if p.get("poly") or p.get("polys"):
        # "polys": [[[x, y], …], …] (tidak digunakan jika tidak ditulis): Tentukan lokasi jauh satu poligon pada satu waktu (badan dengan rantai dan gantungan kunci dilepas. kuro)
        pl = ([p["poly"]] if p.get("poly") else []) + list(p.get("polys") or [])
        cv2.fillPoly(m, [np.int32(np.round(np.array(q, np.float32))) for q in pl], 1)
    else:
        wh = p.get("where") or {}
        sel = o[..., 3] > float(wh.get("alpha_gt", 128))
        for c in range(3):
            if "rgb_gt" in wh:
                sel &= o[..., c] > float(wh["rgb_gt"][c])
            if "rgb_lt" in wh:
                sel &= o[..., c] < float(wh["rgb_lt"][c])
        for c1, c2, v in wh.get("minus_gt", []):
            sel &= o[..., c1] - o[..., c2] > float(v)
        for x0, y0, x1, y1 in p["boxes"]:
            m[y0:y1, x0:x1] = sel[y0:y1, x0:x1]
    g = int(p.get("grow", 12))
    if g > 0:
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * g + 1, 2 * g + 1)))
    f = float(p.get("feather", 3))
    w = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), f) if f > 0 else m.astype(np.float32))[..., None]
    w = np.clip(w * float(p.get("gain", 1.0)), 0, 1)
    if p.get("alpha"):
        # alpha : true (Jika tidak ditulis, opacitynya tetap sama dengan gambar aslinya = sama seperti sebelumnya): Dimana diganti, opacitynya juga diambil dari gambar yang digambar.
        #(``Badan yang celananya dilepas'' menggantikan badan asli di bawah ikat pinggang, menjadikannya transparan). Campur dengan warna dikalikan dengan opacity
        out = unpremult(premult(o) * (1 - w) + premult(n) * w)
        print("  patch: %s の %d 画素を、描かせた絵で置き換えた（不透明度も）" % (p["onto"], int((w[..., 0] > 0.5).sum())))
        return out
    out = o.copy()
    out[..., :3] = o[..., :3] * (1 - w) + n[..., :3] * w
    print("  patch: %s の %d 画素を、描かせた絵で置き換えた" % (p["onto"], int((w[..., 0] > 0.5).sum())))
    return np.clip(out, 0, 255).astype(np.uint8)


def register(gen, ref):
    """描かせた絵 gen（RGBA）→ 見本 ref（RGB）への相似変換（2x3）と、対応した点の数"""
    g = cv2.cvtColor(on_gray(gen), cv2.COLOR_RGB2GRAY)
    r = cv2.cvtColor(ref, cv2.COLOR_RGB2GRAY)
    best = (None, 0)
    for sc in (1.0, 0.5):                                   # Cobalah versi gambar yang lebih kecil jika ukurannya berbeda.
        g2 = cv2.resize(g, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA) if sc != 1 else g
        sift = cv2.SIFT_create(nfeatures=6000, contrastThreshold=0.02)
        k1, d1 = sift.detectAndCompute(g2, None)
        k2, d2 = sift.detectAndCompute(r, None)
        if d1 is None or d2 is None or len(k1) < 8 or len(k2) < 8:
            continue
        m = cv2.BFMatcher().knnMatch(d1, d2, k=2)
        good = [a for a, b in (p for p in m if len(p) == 2) if a.distance < 0.78 * b.distance]
        if len(good) < 8:
            continue
        p1 = np.float32([k1[a.queryIdx].pt for a in good]) / sc
        p2 = np.float32([k2[a.trainIdx].pt for a in good])
        M, inl = cv2.estimateAffinePartial2D(p1, p2, method=cv2.RANSAC, ransacReprojThreshold=6.0, maxIters=5000, confidence=0.999)
        n = int(inl.sum()) if inl is not None else 0
        if M is not None and n > best[1]:
            best = (M, n)
    return best


def register_shape(gen, ref):
    """模様の少ない小さな絵（花・リボン・玉の並びなど）用: 描かせた絵の形と色を、大きさを変えながら見本の上で探す（回転なし）。
    戻り値は、相似変換（2x3）と、一致の度合い（-1〜1）"""
    a = gen[..., 3] > 128
    ys, xs = np.where(a)
    bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    g = on_gray(gen)[by0:by1, bx0:bx1]
    m = (a[by0:by1, bx0:bx1] * 255).astype(np.uint8)
    gl = max(g.shape[:2])

    def search(f, scales):
        r = cv2.resize(ref, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        best = (-2, None)
        for sc in scales:
            w, h = int(round(g.shape[1] * sc * f)), int(round(g.shape[0] * sc * f))
            if w < 12 or h < 12 or w > r.shape[1] or h > r.shape[0]:
                continue
            t = cv2.resize(g, (w, h), interpolation=cv2.INTER_AREA)
            tm = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)
            res = cv2.matchTemplate(r, t, cv2.TM_CCOEFF_NORMED, mask=tm)
            res[~np.isfinite(res)] = -2
            _, v, _, loc = cv2.minMaxLoc(res)
            if v > best[0]:
                best = (v, (sc, loc[0] / f, loc[1] / f))
        return best

    rl = max(ref.shape[:2])
    f0 = 320.0 / rl
    v, b = search(f0, np.geomspace(0.12 * rl / gl, 1.0 * rl / gl, 60))
    if b is None:
        return None, -2
    f1 = min(1.0, 800.0 / rl)
    v, b = search(f1, b[0] * np.linspace(0.93, 1.07, 29))
    sc, tx, ty = b
    return np.float64([[sc, 0, tx - sc * bx0], [0, sc, ty - sc * by0]]), v


FULL = "00f_full"          # Gambar referensi seluruh tubuh (Tahap 1. Dari ujung kepala sampai ujung kaki)


def full_fit(work, force=False):
    """全身の基準画像（00f_full）の 3 倍の絵 → 基準画像（00_base）の 3 倍の絵 への相似変換（2x3）を、重なる所（頭〜太もも）の
    同じ模様の点（SIFT + RANSAC）で求め、<作業フォルダ>/_full_fit.json に残す（あれば、それを使う。force で求め直す）。
    00 は、00f の上の部分を、比率を変えずに大きく清書させた絵なので、倍率と位置だけで重なる（脚・しっぽなど 00 の外の物は、
    00f の上で範囲を決めて描かせ、この変換で 00 の座標へ写して置く。頭身や脚の長さを、推測で決めない）。
    確認の絵: _check/full_fit.png（左: 00、中: 00 の位置へ写した 00f、右: 交互に重ねた絵。ずれていると、ます目の境で線が食い違う）"""
    jp = os.path.join(work, "_full_fit.json")
    from pathlib import Path
    import creation_checks
    if os.path.isfile(jp) and not force:
        if not CHAR.get("creation") or creation_checks.fit_current(Path(work)):
            return np.float32(json.load(open(jp))["T"])
    def load3(stem):
        p3 = os.path.join(work, stem + "_3x.png")
        if os.path.isfile(p3):
            return Image.open(p3).convert("RGBA"), 1.0
        p1 = os.path.join(work, stem + ".png")
        if not os.path.isfile(p1):
            sys.exit("絵がありません: " + p1)
        return Image.open(p1).convert("RGBA"), 3.0         # Untuk gambar yang tidak diperbesar, atur koordinatnya sebanyak 3 kali.
    base, kb = load3("00_base")
    full, kf = load3(FULL)
    # Untuk gambar besar, diperlukan waktu untuk mencocokkan titik-titiknya, jadi perkecil menjadi sekitar 1600 pada sisi panjangnya, cocokkan, dan kembalikan perbesarannya.
    fb, ff = min(1.0, 1600.0 / max(base.size)), min(1.0, 1600.0 / max(full.size))
    bs = np.asarray(base.resize((int(base.width * fb), int(base.height * fb)), Image.LANCZOS))
    fs = np.asarray(full.resize((int(full.width * ff), int(full.height * ff)), Image.LANCZOS))
    M, cnt = register(bs, on_gray(fs))                     # 00 (menyusut) → 00f (menyusut)
    if M is None or cnt < 40:
        sys.exit("全身の基準画像（%s）と基準画像（00_base）の重なりが取れません（対応 %d 点）。00 を、00f の上の部分の清書として描き直します" % (FULL, cnt))
    # Konversi ke gambar 3x: 00 (3x) → 00 menyusut → 00f menyusut → 00f (3x)
    S1 = np.float64([[fb / kb, 0, 0], [0, fb / kb, 0], [0, 0, 1]])
    S2 = np.float64([[kf / ff, 0, 0], [0, kf / ff, 0], [0, 0, 1]])
    Mb2f = S2 @ np.vstack([M.astype(np.float64), [0, 0, 1]]) @ S1
    T = np.linalg.inv(Mb2f)[:2]                            # 00f (3x) → 00 (3x)
    sc = float(np.hypot(T[0, 0], T[1, 0]))
    info = {"T": T.tolist(), "points": cnt, "scale": sc, "rot_deg": float(np.degrees(np.arctan2(T[1, 0], T[0, 0])))}
    if CHAR.get("creation"):
        info["inputs"] = creation_checks.full_inputs(Path(work))
    json.dump(info, open(jp, "w"), indent=1)
    # Gambar konfirmasi (menyusut)
    W0, H0 = int(base.width * kb), int(base.height * kb)
    f3 = np.asarray(full.resize((int(full.width * kf), int(full.height * kf)), Image.LANCZOS)) if kf != 1 else np.asarray(full)
    b3 = np.asarray(base.resize((W0, H0), Image.LANCZOS)) if kb != 1 else np.asarray(base)
    wf = cv2.warpAffine(premult(f3), T.astype(np.float32), (W0, H0), flags=cv2.INTER_AREA)
    a = on_gray(b3, 90); b = on_gray(unpremult(np.clip(wf, 0, 255)), 90)
    yy, xx = np.mgrid[0:H0, 0:W0]
    chk = np.where((((xx // 160) + (yy // 160)) % 2 == 0)[..., None], a, b)
    im = Image.fromarray(np.hstack([a, b, chk]))
    im = im.resize((2400, int(im.height * 2400 / im.width)), Image.LANCZOS)
    os.makedirs(os.path.join(work, "_check"), exist_ok=True)
    im.save(os.path.join(work, "_check", "full_fit.png"))
    print("全身の基準画像 → 基準画像: 対応 %d 点、倍率 %.3f、回転 %.2f°、ずらし %.0f,%.0f（3 倍の絵）。00f の高さは、00 の座標で %.0f 画素"
          % (cnt, sc, np.degrees(np.arctan2(T[1, 0], T[0, 0])), T[0, 2], T[1, 2], full.height * kf * sc))
    return np.float32(T)


def main():
    work = sys.argv[1]
    os.makedirs(os.path.join(work, "_check"), exist_ok=True)
    if sys.argv[2:3] == ["--fullfit"]:
        full_fit(work, force=True)
        return
    bad = 0
    for arg in sys.argv[2:]:
        n, out = arg.split("=")
        mir = JOBS.get(n, {}).get("mirror")
        if mir:
            # Untuk objek yang berpasangan kiri dan kanan, gambarlah satu sisinya saja lalu putar sisi kiri dan kanannya. {"of": bilangan asli, "sumbu": x sumbu yang akan dikembalikan (dengan gambar 3x). Yang dihilangkan ada di tengah kiri dan kanan gambar "sekeliling"}
            srcp = Image.open(os.path.join(work, JOBS[mir["of"]]["out"] + "_placed.png")).convert("RGBA")
            ax = mir.get("axis")
            if ax is None:
                al = np.asarray(Image.open(os.path.join(work, JOBS[mir["around"]]["out"] + "_placed.png")).convert("RGBA"))[..., 3]
                xs = np.where(al.max(0) > 8)[0]
                ax = (xs.min() + xs.max() + 1) / 2.0
            Wm = srcp.width
            fl = srcp.transpose(Image.FLIP_LEFT_RIGHT)          # x -> Wm-1-x. Untuk kembali ke sumbu ax, geser lebih jauh sebanyak 2*ax-(Wm-1)
            res_ = Image.new("RGBA", srcp.size, (0, 0, 0, 0))
            res_.paste(fl, (int(round(2 * ax - Wm)), 0))
            res_.save(os.path.join(work, out + "_placed.png"))
            print("%s %s: %s を左右に返して置いた（軸 x=%.1f）" % (n, out, JOBS[mir["of"]]["out"], ax))
            continue
        meta = json.load(open(os.path.join(work, "_ref_%s.json" % n)))
        src = os.path.join(work, out + "_3x.png")
        up = 3.0 if os.path.isfile(src) else 1.0            # Jika Anda memiliki gambar yang diperbesar dengan Real-ESRGAN, letakkan gambar tersebut
        if up == 1.0:
            src = os.path.join(work, out + ".png")
        gen = np.asarray(Image.open(src).convert("RGBA"))
        bp_ = os.path.join(work, meta["from"] + "_3x.png")
        if not os.path.isfile(bp_) and os.path.isfile(os.path.join(work, meta["from"] + ".png")):
            bp_ = os.path.join(work, meta["from"] + ".png")     # Ketika sumber sampel adalah gambar yang ditempatkan (misalnya "53_body_noacc_placed")
        base = Image.open(bp_).convert("RGBA")
        W, H = base.size
        TF = None
        if meta["from"] == FULL:
            # Gambar dengan rentang yang ditentukan pada gambar referensi seluruh tubuh (00f): Letakkan pada koordinat 00f, lalu salin ke koordinat 00 (full_fit). Kanvas memiliki ukuran 00,
            # Bagian bawah adalah tinggi yang sesuai dengan ujung kaki 00f (jika canvas_h besar, gunakan itu)
            TF = full_fit(work).astype(np.float64)
            full_src = base
            fh = base.height
            base = Image.open(os.path.join(work, "00_base_3x.png")).convert("RGBA")
            W, H = base.size
            H = max(H, int(np.ceil(TF[1, 1] * fh + TF[1, 2])) + 40)
        # canvas_h (3x piksel gambar; jika tidak ditulis, sama tingginya dengan gambar aslinya): Tinggi gambar yang akan ditempatkan. Saat meletakkan benda yang menonjol di bawah gambar aslinya (misalnya kaki seluruh badan)
        H = max(H, int(JOBS.get(n, {}).get("canvas_h", 0)))
        # canvas_w (sama. Jika tidak ditulis, lebarnya sama dengan gambar aslinya): Saat meletakkan sesuatu yang menonjol di sebelah kanan gambar aslinya (ekor besar). Tambah lebar model dengan body_xmax
        W = max(W, int(JOBS.get(n, {}).get("canvas_w", 0)))
        # Seseorang untuk dibandingkan (digunakan untuk gambar konfirmasi dan menambahkan pangkal akar). Buatlah sama (H, W) dengan gambar yang akan ditempatkan. Salin gambar 00f ke koordinat 00 dan isi area di luar 00.
        #(Kaki, jari kaki, dan ekor di bawah 00 juga dapat dibandingkan dengan gambar referensi seluruh tubuh.) Untuk gambar yang bukan 00f, tambahkan transparansi di bagian bawah (saat canvas_h, yang sebelumnya jatuh sebagai root)
        cmp_base = np.zeros((H, W, 4), np.uint8)
        b_ = np.asarray(base)
        cmp_base[:min(H, b_.shape[0]), :min(W, b_.shape[1])] = b_[:H, :W]
        if TF is not None:
            fw_ = unpremult(np.clip(cv2.warpAffine(premult(np.asarray(full_src)), TF.astype(np.float32), (W, H), flags=cv2.INTER_AREA,
                                                   borderMode=cv2.BORDER_CONSTANT, borderValue=0), 0, 255))
            a_ = cmp_base[..., 3:4].astype(np.float32) / 255
            cmp_base = unpremult(np.clip(premult(cmp_base) + premult(fw_) * (1 - a_), 0, 255))
        x0, y0 = meta["box"][0], meta["box"][1]
        manual = JOBS.get(n, {}).get("place")
        if manual:
            # [Pembesaran, kiri, atas]. Jika Anda menulis 4, itu adalah [Pembesaran horizontal, pembesaran vertikal, kiri, atas] (Jika rasio aspek gambar yang digambar berbeda beberapa poin persentase dari aslinya. Jika 3, sama seperti sebelumnya)
            # Gambar yang referensinya 00f_full ditulis pada koordinat 00f_full_3x (kemudian seperti gambar lainnya disalin ke koordinat 00 menggunakan full_fit)
            if len(manual) == 4:
                s, s2, tx, ty = manual
            else:
                s, tx, ty = manual; s2 = s
            A = np.float32([[s / up, 0, tx], [0, s2 / up, ty]]); info = "手置き"
        else:
            small = np.asarray(Image.open(os.path.join(work, out + ".png")).convert("RGBA"))
            ref = np.asarray(Image.open(os.path.join(work, "_ref_%s.png" % n)).convert("RGB"))
            M, cnt = register(small, ref)
            how = "対応 %d 点" % cnt
            if M is None or cnt < 40:                       # Dalam gambar dengan sedikit pola, korespondensi antar titik tidak dapat diandalkan. Cari berdasarkan bentuk dan warna
                M, v = register_shape(small, ref)
                how = "形で合わせた（一致 %.2f）" % v
                if M is None or v < 0.25:
                    print("%s %s: 見本との対応が取れません（%s）。extras.jobs.%s.place で手で置いてください" % (n, out, how, n)); bad += 1; continue
            # Gambar yang dilukis → sampel → 3 kali ukuran gambar. Sampelnya adalah kotak rentang dikalikan skala
            A = M.astype(np.float64) / meta["scale"]
            A[0, 2] += x0; A[1, 2] += y0
            A[:, :2] /= up
            A = A.astype(np.float32)
            sc = float(np.hypot(M[0, 0], M[1, 0])) / meta["scale"]
            info = "%s  拡大率 %.3f  回転 %.2f°" % (how, sc, np.degrees(np.arctan2(M[1, 0], M[0, 0])))
            if sc > 1.15 and up == 1.0:
                info += "  ※ 引き伸ばして置いています（先に upscale で拡大すると、線がくっきりします）"
        if TF is not None:
            A = (np.vstack([TF, [0, 0, 1]]) @ np.vstack([A.astype(np.float64), [0, 0, 1]]))[:2].astype(np.float32)
            info += "  → 全身の基準画像から 00 の座標へ"
        sc_net = float(np.hypot(A[0, 0], A[1, 0]))
        placed = cv2.warpAffine(premult(gen), A, (W, H), flags=cv2.INTER_AREA if sc_net < 0.7 else cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        res = unpremult(np.clip(placed, 0, 255))
        if JOBS.get(n, {}).get("bg_key"):
            res = bg_key(res, JOBS[n]["bg_key"])
        if JOBS.get(n, {}).get("patch"):
            res = patch(res, JOBS[n]["patch"], work)
        if JOBS.get(n, {}).get("root"):
            res = add_root(res, cmp_base, JOBS[n]["root"], work)
        if JOBS.get(n, {}).get("extend_top"):
            # extend_top: piksel (3x gambar; tidak akan memanjang jika Anda tidak menulisnya). Untuk setiap baris, perluas warnanya sedikit di bawah area buram atas ke atas.
            #(Tepi atas kaki tersembunyi di balik rok. Pastikan tepi atas gambar yang Anda gambar tidak terlihat dari bawah keliman. Hanya benda yang lurus vertikal seperti kaki)
            # Perpanjang hanya kolom yang tepi atasnya berada dalam jarak 30 piksel dari baris atas (jangan perpanjang kolom yang dimulai dari tengah, misalnya di samping lutut atau di atas pita sepatu)
            N = int(JOBS[n]["extend_top"]); al_ = res[..., 3]
            cols_ = np.where((al_ > 200).any(0))[0]
            tops_ = {int(x_): int(np.argmax(al_[:, x_] > 200)) for x_ in cols_}
            ymin_ = min(tops_.values()) if tops_ else 0
            for x_, y0_ in tops_.items():
                if y0_ > ymin_ + 30:
                    continue
                ys_ = min(res.shape[0] - 1, y0_ + 4); top_ = max(0, y0_ - N)
                res[top_:ys_, x_] = res[ys_, x_]
        Image.fromarray(res).save(os.path.join(work, out + "_placed.png"))
        # Pemeriksaan : Gambar asli, gambar ditempatkan, dan gambar ditumpuk bergantian pada kotak-kotak (bila tidak sejajar maka garis tepi kotak akan berbeda)
        ys, xs = np.where(res[..., 3] > 8)
        bx = [max(0, xs.min() - 40), max(0, ys.min() - 40), min(W, xs.max() + 40), min(H, ys.max() + 40)]
        a = on_gray(cmp_base[bx[1]:bx[3], bx[0]:bx[2]], 90); b = on_gray(res[bx[1]:bx[3], bx[0]:bx[2]], 90)
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        chk = np.where((((xx // 80) + (yy // 80)) % 2 == 0)[..., None], a, b)
        sheet = np.hstack([a, b, chk])
        im = Image.fromarray(sheet)
        if im.width > 3000:
            im = im.resize((3000, int(im.height * 3000 / im.width)), Image.LANCZOS)
        im.save(os.path.join(work, "_check", "p_%s.png" % n))
        print("%s %s: %s  範囲 %d,%d-%d,%d" % (n, out, info, xs.min(), ys.min(), xs.max(), ys.max()))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
