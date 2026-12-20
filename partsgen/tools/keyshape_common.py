# -*- coding: utf-8 -*-
"""keyshape.py（目・口のキーを取る）の共通の部分: コマの切り出し・位置合わせ・見本・ならし、と、指定（--lash-fill など）の値。
リファクタリング C5 で keyshape.py から分けた（式は前と同じ）。指定の値は、keyshape.py が、走らせる前に、このモジュールの名前へ入れる
（目・口のファイルは K.<名前> で読む）。使い方と指定の説明は keyshape.py の先頭"""
import sys, os, json
import numpy as np, cv2
from PIL import Image

CW, CH = 768, 512          # Ukuran untuk menyelaraskan bingkai (tempatkan rentang sampel pada ukuran ini)
LASH_FILL = 0              # Batas atas area yang dapat diisi pada lubang yang dikelilingi pita bulu mata (--lash-fill; jika 0, sama seperti sebelumnya)
DARK_STATIC = None         # Garis hitam/garis telinga (--statis gelap. Buat dari sampel. Jika Tidak Ada, sama seperti sebelumnya)
WHITE_SHADE = False        # Tambahkan juga bayangan abu-abu kemerahan di atas bagian putih mata (--bayangan putih. Jika Salah, sama seperti sebelumnya)
WHITE_WARM = 16            # Lebar warna yang dianggap putih mata (selisih antara R dan yang lebih kecil dari G dan B kurang dari ini. --putih-hangat. Kalau 16 sama seperti sebelumnya)
LOWER_RIM = 0              # Ketinggian seluruh garis tepi bawah bagian putih mata (garis kelopak mata bawah) termasuk dalam gambar bulu mata bagian bawah (bawah) (--pinggir bawah. Jika 0, sama seperti sebelumnya)
WHITE_BY_LASH = False      # Untuk bagian putih mata, batasi cluster di dekat pita bulu mata yang gelap (--putih demi bulu mata; jika Salah, sama seperti sebelumnya)
WHITE_MIN = 150            # Batas bawah kecerahan dianggap bagian putih mata (--putih-min. 150 sama seperti sebelumnya)
WHITE_DIFF = 14            # Batas bawah selisih warna kulit yang dianggap putih mata (--white-diff. 14 sama seperti sebelumnya)
RED_MARGIN = 28            # Lebarnya lebih gelap dari kulit, dianggap sebagai garis coklat kemerahan (--margin merah; 28 sama seperti sebelumnya)
STATIC_MIN = 0             # Di antara gumpalan gelap yang jauh dari bagian putih mata, benda yang lebih kecil tidak menjadi garis statis (--statis-min; jika 0, sama seperti sebelumnya)
STATIC_THICK = 15          # --batas atas ketebalan gelap-statis dianggap sebagai "garis tipis tak bergerak (garis kontur/garis telinga)" (diameter inti elips. --tebal statis; 15 sama seperti sebelumnya)
MOUTH_FILL = False         # Buat segala sesuatu di antara garis atas U dan garis bawah Lo pada mulut terbuka menjadi buram (untuk desain yang gigi putihnya mendekati warna kulit. --isi mulut. Jika Salah, sama seperti sebelumnya)
SOFT_LINES = False         # Membuat bulu mata bagian bawah dan sudut luar mata lebih halus dengan membuatnya lebih gelap dari kulit (--garis halus. Jika Salah, sama seperti sebelumnya)
LASH_RB = 30               # Lebar kemerahan yang dianggap bulu mata gelap (R − B kurang dari ini. --lash-rb; kalau 30 sama seperti sebelumnya)
MOUTH_JOIN = 0             # Letakkan potongan terbesar dari mulut dan potongan yang sejajar secara horizontal dalam piksel ini ke dalam mulut yang sama (--mouth-join. Jika 0, sama seperti sebelumnya)
MOUTH_OPEN = set()         # Nama bidak yang mempunyai "mulut yang memperlihatkan bagian dalam" tanpa ditentukan tingginya (--mulut terbuka. Jika kosong, sama seperti sebelumnya = hanya mulutnya yang lebih besar dari tinggi 34)
LASH_LUM = 84              # Batas atas kecerahan yang dianggap bulu mata gelap (--lash-lum; 84 sama seperti sebelumnya)
LASH_TOP = False           # Tinggalkan kumpulan bulu mata berwarna gelap meskipun menyentuh tepi atas bingkai (--lash-top; jika Salah, sama seperti sebelumnya)
EDGE_FLOOR = 0.0          # --edge-floor: Batas bawah ketebalan pita (rasio ketebalan di tengah. Jika 0, sama seperti sebelumnya)
NO_EDGE_ERODE = True      # Dengan mengatur ketebalan pita, jangan melebarkan ketipisan sudut mata dalam dan luar ke dalam (nilai awal. --legacy-edge-erode = False = minimal ±22 kolom di kedua sisi depan)
WHITE_Y = None            # Dalam sampel, massa putih yang pusatnya berada di atas ketinggian ini (0 hingga 1, dengan puncaknya adalah 0) tidak dianggap sebagai bagian putih mata (--putih-y; jika Tidak ada, sama seperti sebelumnya)
CREASE_DARK = False       # Hapus juga garis hitam ganda (--crease-dark. Jika False, sama seperti sebelumnya)
CREASE_KEY = None         # Bingkai yang mengambil garis ganda (--kunci lipat. Jika Tidak Ada, sama seperti sebelumnya = bingkai pertama diambil dengan urutan o50, o70, smileNarrow, o20)


def dark_static(ref):
    """見本の中の、黒い動かない線（輪郭線・耳の線）。輪郭線を黒で描く絵柄では、輪郭線が「濃いまつげ」の色の条件に入り、
    目尻のはねと 1 つにつながって、コマのふちに触れる塊として外される（9 コマ中 7 コマで、線が取れなかった例がある）。
    濃い色のうち、細く（太い面を開いて残らない）、コマのふちに触れる線だけを取る。はねと交わる所は、太い面の一部なので残る"""
    r, g, b = ref[..., 0], ref[..., 1], ref[..., 2]
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    dk = ((lum < LASH_LUM) & ((r - b) < LASH_RB)).astype(np.uint8)
    core = cv2.morphologyEx(dk, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (STATIC_THICK, STATIC_THICK)))   # Garis besarnya harus setebal 8 hingga 10 piksel (--tebal statis untuk gambar dengan pembesaran tinggi)
    thin = dk & (1 - cv2.dilate(core, np.ones((3, 3), np.uint8)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(thin, connectivity=8)
    m = np.zeros((CH, CW), np.uint8)
    for k in range(1, n):
        x, y, w, h, a_ = st[k]
        if x <= 1 or y <= 1 or x + w >= CW - 1 or y + h >= CH - 1:
            m[lab == k] = 1
    m = cv2.dilate(m, np.ones((9, 9), np.uint8))           # Garis besar bingkai yang digambar berbeda dari sampel beberapa piksel. Sepotong pendek garis besarnya tetap berada di bawah percikan.
    far = np.zeros((CH, CW), np.uint8)
    # Benjolan berwarna gelap yang tidak berada di dekat bagian putih mata (alis, garis di dalam telinga, bayangan di hidung) juga merupakan garis yang tidak bergerak. Jika Anda memotong area lebar di sekitar mata, itu akan tetap berupa gumpalan yang tidak menyentuh tepi bingkai.
    # Kelopak mata bergerak menyatu (alis adalah pola tepat di atas mata). Biarkan benjolan di dekat bagian putih mata (pita bulu mata, meskipun bersinggungan dengan garis luarnya)
    mn = ref.min(2)
    w0 = ((mn > 150) & ((r - np.minimum(g, b)) < WHITE_WARM)).astype(np.uint8)
    wn_, wl_, ws_, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(w0, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), connectivity=8)
    cand_ = [k for k in range(1, wn_) if ws_[k, 4] >= 300 and ws_[k, 0] > 1 and ws_[k, 0] + ws_[k, 2] < CW - 1 and ws_[k, 1] + ws_[k, 3] < CH - 1]
    if WHITE_Y is not None:                                # Alis putih tidak bisa disalahartikan sebagai bagian putih mata (jika salah, pita bulu mata menjadi ``gumpalan'' yang terpisah dari bagian putih mata sehingga menimbulkan garis yang tidak bergerak).
        cand_ = [k for k in cand_ if ws_[k, 1] + ws_[k, 3] / 2.0 >= WHITE_Y * CH]
    if cand_:
        main_ = wl_ == max(cand_, key=lambda k: ws_[k, 4])
        near_ = cv2.dilate(main_.astype(np.uint8), np.ones((31, 31), np.uint8)) > 0
        dn_, dl_, dst_, _ = cv2.connectedComponentsWithStats(dk, connectivity=8)
        # Di dalam mata (area yang dikelilingi pita bulu mata dan tepi pupil). Sampel menunjukkan pupil, sehingga lingkaran hitam di sekitar pupil akan menjadi ``gumpalan menjauhi bagian putih mata.''
        # Jika dibuat garis yang tidak bergerak, maka pita bulu mata yang turun saat mata hendak menutup atau menutup saat tersenyum akan putus di tempat pupil berada (tidak ada pupil di sprei).
        eye_ = np.zeros((CH, CW), bool)
        for k in range(1, dn_):
            if ((dl_ == k) & near_).any():
                eye_ |= dl_ == k
        eye_ &= ~(m > 0)                                   # Kecualikan garis kontur dan garis telinga (memotong sayap dan menyambung dengan obi)
        ff_ = (eye_ | main_).astype(np.uint8); fm_ = np.zeros((CH + 2, CW + 2), np.uint8); cv2.floodFill(ff_, fm_, (0, 0), 2)
        inside_ = ff_ != 2
        iy_, ix_ = np.where(inside_)
        if len(ix_):
            # Bagian putih mata lainnya (bagian putih mata di sisi lain mata, cahaya dari mata) juga "dekat bagian putih mata" (garis pendek bulu mata di sudut dalam mata menjadi gugusan yang terpisah dari pita).
            for k in cand_:
                cx_, cy_ = ws_[k, 0] + ws_[k, 2] / 2.0, ws_[k, 1] + ws_[k, 3] / 2.0
                if ix_.min() - 16 <= cx_ <= ix_.max() + 16 and iy_.min() - 16 <= cy_ <= iy_.max() + 16:
                    near_ |= cv2.dilate((wl_ == k).astype(np.uint8), np.ones((31, 31), np.uint8)) > 0
        for k in range(1, dn_):
            cm_ = dl_ == k
            if not (cm_ & near_).any() and (cm_ & ~inside_).any():
                if STATIC_MIN and dst_[k, 4] < STATIC_MIN:
                    continue                               # Jangan membuat gumpalan kecil (rambut pendek di dekat bulu mata, titik di bulu mata bagian bawah) menjadi garis statis (--static-min)
                far[cm_] = 1
    return (m > 0) | (cv2.dilate(far, np.ones((13, 13), np.uint8)) > 0)  # Sebarkan agar tidak ada garis halus di sekitar tepi alis Anda.
NM = 33                    # Jumlah titik pada garis mulut


def cells(path, rows, cols):
    im = Image.open(path).convert("RGB"); w, h = im.size; cw, ch = w / cols, h / rows
    return [np.asarray(im.crop((round(c * cw), round(r * ch), round((c + 1) * cw), round((r + 1) * ch))).resize((CW, CH), Image.LANCZOS)).astype(np.float32)
            for r in range(rows) for c in range(cols)]


def best_shift(ref, cell, mask, R=22):
    """表情で変わらない所（mask）で、見本といちばん合うずれを探す。粗く探してから、細かく"""
    A = cv2.cvtColor(ref.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    B = cv2.cvtColor(cell.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    def score(dx, dy):
        return float(np.abs(A - np.roll(np.roll(B, dy, 0), dx, 1))[mask].mean())
    best = (1e9, 0, 0)
    for dy in range(-R, R + 1, 2):
        for dx in range(-R, R + 1, 2):
            s = score(dx, dy)
            if s < best[0]:
                best = (s, dx, dy)
    _, bx, by = best
    for dy in range(by - 2, by + 3):
        for dx in range(bx - 2, bx + 3):
            s = score(dx, dy)
            if s < best[0]:
                best = (s, dx, dy)
    return best


def load_ref(refjson, nohair):
    box = json.load(open(refjson))["box"]
    nb = Image.open(nohair).convert("RGBA")
    bg = Image.new("RGBA", nb.size, (255, 255, 255, 255)); bg.alpha_composite(nb)
    ref = np.asarray(bg.convert("RGB").crop(tuple(box)).resize((CW, CH), Image.LANCZOS)).astype(np.float32)
    return box, ref


def static_lines(ref, skin_ref, kind):
    """見本の中の、動かない線（輪郭線・耳・ほほの線・鼻）: 肌と違う色の塊のうち、ふちに触れるもの"""
    rnon = (np.abs(ref - skin_ref).max(2) > 34)
    lum = 0.3 * ref[..., 0] + 0.59 * ref[..., 1] + 0.11 * ref[..., 2]
    if kind == "eye":
        # Sudut mata tumpang tindih dengan garis kontur dan telinga. Jangan menggunakan warna bulu mata yang gelap (ungu tua hingga hitam) pada garis yang tidak bergerak (hanya garis luar coklat kemerahan dan garis telinga).
        rnon &= lum > 80
    rn, rlab, rst, _ = cv2.connectedComponentsWithStats(rnon.astype(np.uint8), connectivity=8)
    static = np.zeros((CH, CW), np.uint8)
    for k in range(1, rn):
        x, y, w, h, a_ = rst[k]
        if x <= 1 or x + w >= CW - 1 or y + h >= CH - 1 or (kind == "mouth" and y <= 1):
            if kind == "eye" and x > CW * 0.12 and x + w < CW * 0.9 and y + h < CH - 1:
                continue                                   # Sentuh hanya tepi atas bingkai; jangan menghilangkan benjolan di bagian tengah (alis, dll)
            static[rlab == k] = 1
    return cv2.dilate(static, np.ones((9, 9), np.uint8))


def align(cs, ref, kind):
    st = np.zeros((CH, CW), bool)
    if kind == "eye":
        st[:, :int(CW * 0.16)] = True; st[int(CH * 0.62):, int(CW * 0.82):] = True
    else:
        st[int(CH * 0.45):, :int(CW * 0.22)] = True; st[int(CH * 0.45):, int(CW * 0.78):] = True; st[:int(CH * 0.14), int(CW * 0.4):int(CW * 0.6)] = True
    st[:8] = False; st[-8:] = False; st[:, :8] = False; st[:, -8:] = False
    skin_ref = np.median(ref.reshape(-1, 3), 0)
    out = []
    for c in cs:
        d, dx, dy = best_shift(ref, c, st)
        c = np.roll(np.roll(c, dy, 0), dx, 1)
        skin = np.median(c.reshape(-1, 3), 0)
        c = np.clip(c + (skin_ref - skin), 0, 255)
        out.append((c, dx, dy, skin - skin_ref))
    return out, skin_ref


def soft_rgba(c, mask, core_erode=2):
    """mask の所だけを残した透過の絵。ふちの画素は、肌や白目の色が混じっているので、色は内側の色を外へのばして使い、不透明度だけをなめらかにする"""
    m = mask.astype(np.uint8)
    core = cv2.erode(m, np.ones((2 * core_erode + 1, 2 * core_erode + 1), np.uint8))
    if core.sum() < 20:
        core = m
    rgb = c.copy().astype(np.uint8)
    # Perluas warna dalam ke luar (isi dengan warna inti terdekat)
    inp = cv2.inpaint(rgb, ((1 - core) * 255).astype(np.uint8), 4, cv2.INPAINT_TELEA) if core.sum() < core.size else rgb
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.9)
    a = np.clip((a - 0.25) / 0.5, 0, 1)
    return np.dstack([inp, (a * 255)]).astype(np.uint8)


def matte_rgba(c, mask, skin_ref, block, grow=9, d0=5.0, d1=24.0):
    """mask（線と影の、おおよその形）のまわりを、肌より暗いぶんだけ不透明にした、透過の絵（--soft-lines）。
    色は、コマの色そのまま。不透明度 = （肌の明るさ − その画素の明るさ）を d0〜d1 で 0〜1 にした値 ×（mask を grow 画素 広げて、ふちをぼかした範囲）。
    線（肌より 50 ほど暗い）は不透明、淡い影（10〜20 暗い）は半透明、肌と同じ明るさの所は透明になる。形のふちは、しきい値の切り口ではなく、
    絵の濃淡のとおりに薄れる。block（白目・まつげの帯とそのふち）は、入れない"""
    m = cv2.dilate(mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1)))
    reg = np.clip((cv2.GaussianBlur(m.astype(np.float32), (0, 0), grow * 0.45) - 0.15) / 0.7, 0, 1)
    lum = 0.3 * c[..., 0] + 0.59 * c[..., 1] + 0.11 * c[..., 2]
    skin_lum = float(0.3 * skin_ref[0] + 0.59 * skin_ref[1] + 0.11 * skin_ref[2])
    a = np.clip((skin_lum - lum - d0) / (d1 - d0), 0, 1) * reg
    a[block] = 0
    a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 0.6)
    a[block] = 0
    return np.dstack([np.clip(c, 0, 255), a * 255]).astype(np.uint8)


def smooth1(v, sig=2.0):
    v = np.asarray(v, np.float32)
    k = max(1, int(sig * 3)); xs = np.arange(-k, k + 1); g = np.exp(-(xs / sig) ** 2 / 2); g /= g.sum()
    p = np.pad(v, k, mode="edge")
    return np.convolve(p, g, "valid")


def med1(v, k=5):
    v = np.asarray(v, np.float32); h = k // 2
    p = np.pad(v, h, mode="edge")
    return np.array([np.median(p[i:i + k]) for i in range(len(v))], np.float32)
