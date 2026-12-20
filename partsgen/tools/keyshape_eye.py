# -*- coding: utf-8 -*-
"""keyshape.py（目・口のキーを取る）の、目: まつげ・白目・下まぶたの線・二重の線を分けて、キーの絵と線を作る（do_eye）。
リファクタリング C5 で keyshape.py から分けた（式は前と同じ。指定の値は K.<名前>）。使い方は keyshape.py の先頭"""
import sys, os, json
import numpy as np, cv2
from PIL import Image
import keyshape_common as K
from keyshape_common import CW, CH, NM, dark_static, cells, best_shift, load_ref, static_lines, align, soft_rgba, matte_rgba, smooth1, med1


# ---------------------------------------------------------------- mata
def eye_masks(c, skin_ref, static=None):
    """コマから、まつげ（濃い線: 上まつげ・二重・下まつげ・目のふちの線）と、白目を分ける。
    色で 3 つに分ける: 濃いまつげ（暗い紫〜黒）、赤茶の細い線（下まつげ・二重・目尻の線。顔の輪郭線・耳の線も同じ色）、白目。
    赤茶の線は、コマのふちに触れる塊（輪郭線・耳）を外す。濃いまつげは、目尻のはねが輪郭線に重なっていても、色で分かれるので残る"""
    diff = np.abs(c - skin_ref).max(2)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    mn = c.min(2)
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    skin_lum = float(0.3 * skin_ref[0] + 0.59 * skin_ref[1] + 0.11 * skin_ref[2])
    white0 = (mn > K.WHITE_MIN) & ((r - np.minimum(g, b)) < K.WHITE_WARM) & (diff > K.WHITE_DIFF)
    if K.WHITE_SHADE:
        # Bayangan abu-abu: Rentang warnanya kecil (perbedaan antara R dan B untuk kulit sekitar 60), dan B tidak lebih kecil dari G (keunguan)
        white0 = white0 | ((mn > 150) & ((c.max(2) - mn) < 30) & (b >= g - 4) & (diff > 14))
    lashdark = (lum < K.LASH_LUM) & ((r - b) < K.LASH_RB)        # Bulu mata gelap (ungu kehitaman). Garis kontur dan garis telinga berwarna gelap namun berwarna coklat kemerahan (R lebih besar dari B). Bulu mata hitam coklat kemerahan --lash-rb
    red = (diff > 34) & ~white0 & ~lashdark & (lum < skin_lum - K.RED_MARGIN)
    if K.DARK_STATIC is not None:                         # Garis garis hitam/garis telinga tidak boleh terdapat pada bulu mata atau garis coklat kemerahan (--statis gelap)
        lashdark = lashdark & ~K.DARK_STATIC
        red = red & ~K.DARK_STATIC

    def inner(mask, close=3, amin=30, top_ok=False):
        m = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((close, close), np.uint8))
        n, lab, st, cen = cv2.connectedComponentsWithStats(m, connectivity=8)
        keep = np.zeros((CH, CW), bool)
        for k in range(1, n):
            x, y, w, h, a = st[k]
            if a < amin or x <= 1 or x + w >= CW - 1 or y + h >= CH - 1 or (y <= 1 and not top_ok):
                continue
            if cen[k][1] > CH * 0.86 or cen[k][0] > CW * 0.93 or cen[k][1] < CH * 0.1:
                continue
            keep[lab == k] = True
        return keep & mask

    dk = inner(lashdark, amin=40, top_ok=K.LASH_TOP)
    if K.LASH_FILL:
        # Bayangan kemerahan dan gelap di sudut mata menyimpang dari persyaratan warna bulu mata gelap dan menjadi lubang pada pita. Masukkan hanya lubang kecil yang dikelilingi obi ke dalam obi.
        ff_ = dk.astype(np.uint8).copy(); m_ = np.zeros((CH + 2, CW + 2), np.uint8); cv2.floodFill(ff_, m_, (0, 0), 2)
        hn_, hlab_, hst_, _ = cv2.connectedComponentsWithStats((ff_ == 0).astype(np.uint8), connectivity=4)
        for k_ in range(1, hn_):
            if hst_[k_, 4] <= K.LASH_FILL:
                dk |= hlab_ == k_
    if K.DARK_STATIC is not None:
        # Untuk bulu mata, hanya pita terbesar dan cluster dalam jarak 15 piksel darinya (hilangkan bagian yang jauh seperti garis tipis di tepi alis dan tepi alis lainnya)
        dn_, dl_, dst_, _ = cv2.connectedComponentsWithStats(dk.astype(np.uint8), connectivity=8)
        if dn_ > 1:
            bb_ = 1 + int(np.argmax(dst_[1:, 4]))
            near_ = cv2.dilate((dl_ == bb_).astype(np.uint8), np.ones((31, 31), np.uint8)) > 0
            dk0_ = dk
            dk = np.isin(dl_, [k_ for k_ in range(1, dn_) if k_ == bb_ or (near_ & (dl_ == k_)).any()])
            if K.CREASE_DARK:
                eye_masks.dark_off = dk0_ & ~dk           # Benjolan hitam lepas dari pita dan dikeluarkan dari bulu mata (calon garis hitam ganda. --lipatan-gelap)
    if K.LASH_RB != 30 or K.LASH_LUM != 84:
        # Saat memperlebar rentang warna bulu mata gelap dengan --lash-rb dan --lash-lum: Piksel gelap yang tidak sesuai dengan pita (area gelap pada garis kelopak mata bawah, inti duri bulu mata bawah) adalah
        # Diperlakukan sebagai garis coklat kemerahan. Lebar warna yang diperluas juga mencakup garis kelopak mata bawah (misalnya (105,51,52)). Benjolan yang lepas dari pitanya dikeluarkan dari bulu mata bagian atas, jadi
        # Jika dibiarkan apa adanya, maka tidak akan masuk ke bulu mata atau garis coklat kemerahan, dan hanya bagian gelap garis saja yang keluar dari gambar bulu mata bagian bawah (bawah).
        red = red | (lashdark & ~dk & (diff > 34) & ~white0 & (lum < skin_lum - K.RED_MARGIN))
    rd = inner(red, amin=24)
    # Bagian putih mata : benjolan terbesar (menghilangkan bagian putih kecil seperti hidung). isi lubangnya
    wn, wlab, wst, wcen = cv2.connectedComponentsWithStats(cv2.morphologyEx(white0.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), connectivity=8)
    wmain = np.zeros((CH, CW), bool)
    eg_ = 12 if K.DARK_STATIC is not None else 1     # Bingkai dengan potongan lebar di sekitar mata memiliki latar belakang putih di dekat tepinya (dipilih sebagai bingkai tanpa mata putih)
    cand = [k for k in range(1, wn) if wst[k, 4] >= 300 and wst[k, 0] > eg_ and wst[k, 0] + wst[k, 2] < CW - eg_ and wst[k, 1] > (eg_ if eg_ > 1 else -1) and wst[k, 1] + wst[k, 3] < CH - eg_ and wcen[k][0] < CW * 0.86]
    if K.WHITE_BY_LASH:
        # Bagian putih mata terletak tepat di bawah pita bulu mata. Benjolan cerah tanpa warna (abu-abu/putih alis) di luar pita tidak tampak putih (--putih demi bulu mata)
        nd_ = cv2.dilate(dk.astype(np.uint8), np.ones((41, 41), np.uint8)) > 0
        cand = [k for k in cand if ((wlab == k) & nd_).any()]
    if cand:
        big = max(cand, key=lambda k: wst[k, 4])
        wmain = cv2.dilate((wlab == big).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        wmain &= ~dk
        ff = wmain.astype(np.uint8).copy(); m = np.zeros((CH + 2, CW + 2), np.uint8); cv2.floodFill(ff, m, (0, 0), 2)
        wmain = (ff != 2) & ~dk
    # Garis coklat kemerahan (bulu mata bawah, garis sudut luar, garis ganda) menyambung dan terpisah dari garis kontur dari bingkai ke bingkai, sehingga sulit untuk menggambarnya dengan cara yang sama.
    # Jangan dicantumkan dalam gambar utama (buat hanya bulu mata yang gelap), ambil bingkai mata terbuka saja, dan buat gambar lain (di bawah):
    # Garis bulu mata bawah/sudut luar = coklat kemerahan dalam jarak 27 piksel dari bagian putih mata / Garis ganda = coklat kemerahan tepat di atas pita bulu mata atas (antara sisi kiri dan kanan bagian putih mata)
    under = np.zeros((CH, CW), bool)
    if wmain.sum() > 300:
        nearw = cv2.dilate(wmain.astype(np.uint8), np.ones((55, 55), np.uint8)) > 0
        wx = np.where(wmain.any(0))[0]; wy = np.where(wmain.any(1))[0]
        above = np.zeros((CH, CW), bool)
        above[max(0, wy.min() - 150):wy.min() + 10, wx.min():min(CW, wx.max() + 50)] = True
        neard = cv2.dilate(dk.astype(np.uint8), np.ones((91, 91), np.uint8)) > 0
        under = red & ((nearw) | (above & neard)) & ~wmain & ~dk
        n, lab, st, cen = cv2.connectedComponentsWithStats(under.astype(np.uint8), connectivity=8)
        # Buang potongan-potongan kecil (di atas obi, Anda hanya ingin meninggalkan garis ganda, jadi hanya potongan besar)
        ymid = (wy.min() + wy.max()) / 2
        up = [k for k in range(1, n) if cen[k][1] < wy.min()]
        upbig = max(up, key=lambda k: st[k, 4]) if up else -1
        under = np.isin(lab, [k for k in range(1, n) if (k == upbig) or (k not in up and st[k, 4] >= 12)])
    if K.LOWER_RIM and wmain.sum() > 300:
        # Garis di bawah bagian putih mata (garis kelopak mata bawah): Untuk setiap baris, tepat di bawah piksel bagian bawah bagian putih mata LOWER_RIM Area piksel yang terlihat lebih gelap daripada kulit (hitam dan coklat kemerahan).
        # Masukkan ke dalam gambar bulu mata bagian bawah (bawah) (hanya bingkai mata terbuka yang menjadi eye_under.png). Di bawah bergerak sepanjang garis kelopak mata bawah L, jadi
        # Bahkan saat Anda menyipitkan mata saat tersenyum (kelopak mata bagian bawah terangkat dan pupil terpotong), terdapat garis-garis di bawah mata.
        darkish_ = (diff > 34) & ~white0 & (lum < skin_lum - K.RED_MARGIN)
        below_ = np.zeros((CH, CW), bool)
        for x_ in np.where(wmain.any(0))[0]:
            yb_ = int(np.where(wmain[:, x_])[0].max())
            below_[yb_ + 1:yb_ + 1 + K.LOWER_RIM, x_] = True
        rim_ = darkish_ & below_
        if K.DARK_STATIC is not None:
            rim_ &= ~K.DARK_STATIC
        rim_ = cv2.morphologyEx(rim_.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0      # 1 titik piksel tidak termasuk
        under = under | (rim_ & ~wmain)
        eye_masks.rim = rim_ & ~wmain                      # Area di mana do_eye tumpang tindih dengan pita bulu mata (area garis hitam) juga digunakan untuk membiarkannya pada gambar bulu mata bagian bawah.
    return dk & ~wmain, wmain, under, red & ~wmain


def split_corner(under, white):
    """under のうち、目尻・目頭の線（白目の左右の端の外側にあって、白目の下のふちより上にある所）。目を閉じると、まつげの帯に隠れる"""
    wx = np.where(white.any(0))[0]; wy = np.where(white.any(1))[0]
    w = wx.max() - wx.min(); h = wy.max() - wy.min()
    yy, xx = np.mgrid[0:CH, 0:CW]
    side = (xx < wx.min() + 0.07 * w) | (xx > wx.max() - 0.05 * w)
    corner = under & side & (yy < wy.max() - 0.18 * h) & (yy > wy.min() - 4)
    # Bayangan di sudut luar mata (bentuk irisan tebal di sisi sudut luar garis kelopak mata bawah) sebaiknya ditempatkan seluruhnya di sudut luar garis mata. Jika Anda memotong secara vertikal sebesar 7% dari tepi bagian putih irisan di atas, bagian kanan irisan akan menjadi
    # Itu tetap berada di sisi bulu mata bagian bawah dan ketika mata ditutup, itu tampak sebagai noda lurus pada potongan di bawah pita bulu mata.
    # Garis bulu mata bagian bawah tipis, jadi bagilah berdasarkan ketebalannya (dari area yang lebih tebal, gumpalan terbesar di sudut luar = irisan).
    # Pada sisi bulu mata bagian bawah (pertahankan), sisakan hanya bagian tepi pipi yang wedge (sambungan garis kelopak mata bagian bawah). Saat mata terbuka, di atasnya digambar irisan, sehingga tidak ada pembatas.
    low = under & (yy > wy.min() + 0.25 * h)
    body = cv2.morphologyEx(low.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    body[:, int(wx.min() + 0.5 * w):] = 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(body, connectivity=8)
    keep = under & ~corner
    if n > 1:
        big = 1 + int(np.argmax(st[1:, 4]))
        if st[big, 4] >= 120:
            wedge = (cv2.dilate((lab == big).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) > 0) & under
            corner = corner | wedge
            # Tepi pipi: berjarak 3,5 piksel dari kulit (bukan coklat kemerahan atau putih mata), di bawah 30% tinggi bagian bawah putih mata (sehingga tidak ada garis di atas pita bulu mata yang tertutup)
            skin = ~(under | white)
            near_skin = cv2.dilate(skin.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) > 0
            below_white = np.zeros((CH, CW), bool)                 # Di bawah bagian putih mata (di baris putih, di bawah tepi bawah bagian putih mata). Jangan biarkan tepi irisan berada di sisi putihnya.
            for x in range(CW):
                ys = np.where(white[:, x])[0]
                below_white[(ys.max() + 1 if len(ys) else int(wy.min() + 0.5 * h)):, x] = True
            keep = (under & ~corner) | (wedge & near_skin & below_white & (yy > wy.min() + 0.72 * h))
    return corner, keep


def crease_mask(lash, red, T, xa, xb, c=None, dark=None):
    """二重の線: まつげの帯の上のふち T より上にある赤茶の線（いちばん大きい塊と、まつげのはねで切れた続き）。無ければ None。
    dark（--crease-dark）: 帯から離れた黒い塊。帯の上のふちから 60 画素以内の物を、線の候補に足す（眉の下のふちを拾わないため、赤茶の 100 画素より狭い）"""
    m = np.zeros((CH, CW), bool)
    dm = np.zeros((CH, CW), bool)
    for x in range(max(0, xa - 60), min(CW, xb + 70)):
        i = min(max(x - xa, 0), len(T) - 1)
        y1 = int(T[i]) - 1 + (10 if x > xb else 0)
        y0 = max(0, y1 - 100)
        if y1 > y0:
            m[y0:y1, x] = red[y0:y1, x]
            if dark is not None:
                dm[max(0, y1 - 60):y1, x] = dark[max(0, y1 - 60):y1, x]
    m &= ~lash
    if c is not None:
        # Jangan memasukkan bagian tepi bulu mata (coklat kemerahan tua, campuran warna hitam dan kulit) ke dalam garis. Saat dimasukkan, benjolan kecil akan tertinggal di tempat percikan melewati garis.
        # Garis ganda berwarna merah cerah hingga merah muda (R lebih besar)
        m &= c[..., 0] > 150
    m |= dm & ~lash
    n, lab, st, cen = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
    if n <= 1:
        return None
    big = 1 + int(np.argmax(st[1:, 4]))
    keep = lab == big
    near = cv2.dilate(keep.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 11))) > 0
    for i in range(1, n):
        if i != big and st[i, 4] >= 20 and (near & (lab == i)).any():
            keep |= lab == i
    return keep


def crease_rgba(c, keep):
    """二重の線の絵。まつげのはねが横切って切れている所は、線の色でつなぐ（線は、まつげの下に敷く。目を閉じると、はねが下がって、切れ目が見えてしまう）"""
    m = keep.astype(np.uint8)
    full = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (27, 5)))
    core = cv2.erode(m, np.ones((3, 3), np.uint8))
    if core.sum() < 20:
        core = m
    rgb = c.copy().astype(np.uint8)
    inp = cv2.inpaint(rgb, ((1 - core) * 255).astype(np.uint8), 4, cv2.INPAINT_TELEA)
    a = cv2.GaussianBlur(full.astype(np.float32), (0, 0), 0.9)
    a = np.clip((a - 0.25) / 0.5, 0, 1)
    return np.dstack([inp, (a * 255)]).astype(np.uint8), full > 0


def eye_lines(lash, white, xr=None):
    """列ごとの、上まつげの帯の上のふち T・下のふち B・下まぶたの線 L（白目の下のふち）。xr = (xa, xb) を渡すと、その範囲で出す"""
    has_white = white.sum() > 300
    T = np.full(CW, np.nan, np.float32); B = T.copy(); Lw = T.copy()
    # Pita bulu mata bagian atas = kelompok bulu mata terbesar
    n, lab, st, cen = cv2.connectedComponentsWithStats(lash.astype(np.uint8), connectivity=8)
    if n <= 1:
        return None
    big = 1 + int(np.argmax(st[1:, 4]))
    band = lab == big
    if has_white:
        cols = np.where(white.any(0))[0]
        for x in cols:
            ys = np.where(white[:, x])[0]
            b, l = ys.min(), ys.max() + 1
            # Kelanjutan bulu mata tepat di atas bagian putih mata (berikan jarak 1 hingga 3 piksel)
            y = b - 1; gap = 0; top = None
            while y >= 0 and gap <= 4:
                if lash[y, x]:
                    top = y; gap = 0
                else:
                    gap += 1
                y -= 1
            if top is None:
                continue
            T[x], B[x], Lw[x] = top, b, l
    else:
        for x in np.where(band.any(0))[0]:
            ys = np.where(band[:, x])[0]
            # Kelanjutan paling tebal di kolom itu
            runs = np.split(ys, np.where(np.diff(ys) > 2)[0] + 1)
            r = max(runs, key=len)
            T[x], B[x] = r.min(), r.max() + 1
            Lw[x] = B[x]
    ok = np.where(~np.isnan(T))[0]
    if len(ok) < 20:
        return None
    xa, xb = (int(ok.min()), int(ok.max())) if xr is None else xr
    xs = np.arange(xa, xb + 1)
    def fill(v):
        o = np.where(~np.isnan(v))[0]
        return np.interp(xs, o, v[o])           # Di luar rentang, nilai akhir
    T2, B2, L2 = fill(T), fill(B), fill(Lw)
    if has_white:
        # Barisan tanpa bagian putih mata (di luar sudut dalam dan luar mata) merupakan tempat bertemunya kelopak mata atas dan bawah. Pindahkan B dan L ke tengah ketinggian baris di tepi bagian putih mata.
        wx = np.where(white.any(0))[0]
        for i, x in enumerate(xs):
            if x < wx.min() or x > wx.max():
                e = wx.min() if x < wx.min() else wx.max()
                mid = (B[e] + Lw[e]) / 2 if not np.isnan(B[e]) else B2[i]
                B2[i] = L2[i] = mid
                T2[i] = min(T2[i], mid - 2)
    B2, L2 = smooth1(med1(B2), 2.5), smooth1(med1(L2), 2.5)
    # Tepi atas obi merupakan tepi badan utama obi, tidak termasuk bulu-bulu yang menonjol ke atas. Ratakan ketebalannya minimal ±22 kolom kiri dan kanan, lalu kurangi B.
    th = np.maximum(B2 - T2, 2)
    k = 22; p = np.pad(th, k, mode="edge")
    th_min = np.array([p[i:i + 2 * k + 1].min() for i in range(len(th))], np.float32)
    if K.NO_EDGE_ERODE:
        # Nilai awal (sebelumnya --no-edge-erode): Minimal ±22 kolom di kedua sisi menambah ketipisan (2 piksel) sudut dalam dan luar mata menjadi 22 kolom dalam, di mana tepi atas pita T
        # Itu jatuh ke B (akuma: di depan sudut dalam mata terbuka, ketebalan pita berkurang dari 26 menjadi 1,3. Kunci untuk mata sipit tetap 28).
        # Ketika saya memicingkan mata, pita itu berhenti bergerak di baris itu, dan ujung bulu mata saya tertinggal dan patah di sudut dalam mata saya, menciptakan garis vertikal.
        # Untuk sisi pinggirnya (30% dari kedua ujungnya), lihat sisi tengahnya saja dan jadikan paling kecil di salah satu sisinya (splash = potong gunung tebal di tengahnya seperti sebelumnya)
        n_ = len(th); mid_ = n_ // 2
        th_in = np.array([th[i:min(n_, i + k + 1)].min() if i < mid_ else th[max(0, i - k):i + 1].min() for i in range(n_)], np.float32)
        u_ = np.linspace(0.0, 1.0, n_, dtype=np.float32)
        w_ = np.clip((np.abs(u_ - 0.5) - 0.18) / 0.14, 0.0, 1.0)
        th = th_min * (1.0 - w_) + np.maximum(th_min, th_in) * w_
        if K.EDGE_FLOOR > 0:
            # --edge-floor <割合>: Jangan membuat tali lebih tipis dari persentase ketebalan tengah ini (5% di bagian tepi, turun hingga setengahnya).
            # Gambar mata yang terbuka tiba-tiba meruncing pada bagian sudut mata, sehingga kurang lebih 10 baris pada ujungnya, tepi atas T pita menempel pada tepi bawah B,
            # Saat berkedip, ujung sudut dalam mata tertinggal dan terlipat kecil-kecil (akuma. Sekitar 8 piksel tersisa setelah --no-edge-erode)
            core_ = float(np.median(th[n_ // 4: 3 * n_ // 4]))
            e_ = np.clip(np.minimum(u_, 1.0 - u_) / 0.05, 0.0, 1.0)
            th = np.maximum(th, K.EDGE_FLOOR * core_ * (0.5 + 0.5 * e_))
    else:
        th = th_min
    T2 = B2 - smooth1(th, 6.0)
    B2 = np.maximum(B2, T2 + 2); L2 = np.maximum(L2, B2)
    return xa, xb, T2, B2, L2


def eye_diag(out, data):
    """確かめの数字を出す（出力のファイルは変えない）。
    閉じた目の目頭のせり出し: 開いた目のまつげの目頭の端（画面左の目の、右の端）より、閉じた目のまつげが、鼻の側へ出ていないか
    （出ていると、目を閉じたとき、目と目が近く見える。char.json の key_eye_adjust で、dx・sx を直す）。
    二重の線の、開いた目での余裕: エンジンは、二重の線を、帯の動きの keyEyeCreaseFollow（書かなければ 0.4）だけ動かす。
    開いた目で、線が、帯の上のふち T より上に見えるか（負なら、帯の下に隠れる）"""
    keys = data.get("keys", {})
    def xmax(n):
        p_ = os.path.join(out, "eye_%s.png" % n)
        if not os.path.isfile(p_):
            return None
        a_ = np.asarray(Image.open(p_).convert("RGBA"))[..., 3] > 128
        xs_ = np.where(a_.any(0))[0]
        return int(xs_.max()) if len(xs_) else None
    xo = xmax("open") if "open" in keys else None
    if xo is not None:
        for n in ("closed", "smileClosed", "o20", "smileNarrow", "shut"):
            xk = xmax(n) if n in keys else None
            if xk is None:
                continue
            d_ = xk - xo
            print("目頭の端: %-11s %+d（開いた目より、鼻の側へ + 画素）%s" % (n, d_, "  注意: 閉じると目と目が近く見える。char.json の key_eye_adjust（dx・sx）を検討" if d_ >= 12 else ""))
    if "open" in keys:
        # Sudut sudut: Apakah hanya pita mata terbuka yang lebih tipis pada sisi sudut dalam (kanan 30%)? Jika tipis, mata akan berada di tengah kedipan, setengah kedip, atau pada mata normal dengan keyEyeRest < 1.
        # Gambaran mata terbuka terbentang ke atas pada sudut mata bagian dalam, dan ujung bulu mata tertinggal sehingga menyebabkan patah dan membentuk guratan vertikal.
        # Rasio ketebalan = (ketebalan pita tuts ÷ ketebalan bagian tengah tuts) ÷ (ketebalan pita mata terbuka ÷ ketebalan bagian tengah mata terbuka). Hitung kolom lebih besar dari atau sama dengan 1,4
        # Reversal = Tepi atas bergerak ke arah menutup (turun) di tengah, namun besarnya (piksel) bergerak ke atas di sudut mata bagian dalam
        # Metode penghitungan yang sama seperti "baris dalam ke-4" dari base_calib.py (kalib PY) (diukur dengan model yang diekspor, diperbaiki dengan 15 kolom dan 3,5 piksel untuk o70, o50, dan o20)
        ko = keys["open"]
        def col_(k_, x):
            i_ = x - k_["xa"]
            t_, b_ = k_["T"][i_], k_["B"][i_]
            return (np.nan, np.nan) if t_ is None or b_ is None else (float(t_), float(b_))
        def mid_th(k_):
            th_ = np.array([np.nan if (t_ is None or b_ is None) else b_ - t_ for t_, b_ in zip(k_["T"], k_["B"])], np.float32)
            return float(np.nanmedian(th_[len(th_) // 4: 3 * len(th_) // 4])), th_
        mo_, tho = mid_th(ko)
        half_ = 0.5 * mo_
        for n in ("o70", "o50", "o20", "smileNarrow", "jito"):
            if n not in keys:
                continue
            kn = keys[n]
            mk_, _ = mid_th(kn)
            x0_, x1_ = max(ko["xa"], kn["xa"]), min(ko["xb"], kn["xb"])
            xi_ = range(int(x1_ - 0.3 * (x1_ - x0_)), x1_ + 1)
            cnt_ = 0; nmax_ = 0.0; cnt2_ = 0; dTi_ = []
            for x in xi_:
                to_, bo_ = col_(ko, x); tk_, bk_ = col_(kn, x)
                if np.isnan(to_) or np.isnan(tk_):
                    continue
                if (bo_ - to_) < half_ and (bk_ - tk_) >= half_:
                    cnt_ += 1
                rk_ = (bk_ - tk_) / max(mk_, 1.0); ro_ = (bo_ - to_) / max(mo_, 1.0)
                nr_ = rk_ / max(ro_, 0.05)
                nmax_ = max(nmax_, nr_)
                if rk_ >= 0.5 and nr_ >= 1.4:
                    cnt2_ += 1
                dTi_.append(tk_ - to_)
            dTm_ = [col_(kn, x)[0] - col_(ko, x)[0] for x in range(int(x0_ + 0.25 * (x1_ - x0_)), int(x0_ + 0.75 * (x1_ - x0_)) + 1)]
            dmid_ = float(np.nanmedian(dTm_)) if dTm_ else 0.0
            rev_ = max(0.0, -float(np.nanmin(dTi_))) if dTi_ and dmid_ > 4.0 else 0.0
            note_ = ""
            if n != "jito" and (cnt2_ >= 15 or (n != "smileNarrow" and rev_ >= 3.5)):
                note_ = ("  注意: 目を細めると、目頭でまつげが折れる。末尾に --edge-floor 0.45（まだ折れるなら 0.55〜0.6）を付けて取り直す" if K.NO_EDGE_ERODE
                         else "  注意: 目を細めると、目頭でまつげが折れる。--legacy-edge-erode を外して取り直す")
            print("目頭の段: %-11s 開いた目の帯だけが細い列 %d・太さの比 1.4 倍以上の列 %d（最大 %.2f）・閉じる向きの逆転 %.1f%s"
                  % (n, cnt_, cnt2_, nmax_, rev_, note_))
    ck = (data.get("crease") or {}).get("key")
    cp_ = os.path.join(out, "eye_crease.png")
    if ck in keys and "open" in keys and os.path.isfile(cp_):
        a_ = np.asarray(Image.open(cp_).convert("RGBA"))[..., 3].astype(np.float32)
        ko, kc = keys["open"], keys[ck]
        res_ = {f: [] for f in (0.4, 0.85)}
        for x in range(max(ko["xa"], kc["xa"]), min(ko["xb"], kc["xb"]) + 1, 2):
            col = a_[:, x]
            if col.sum() < 255:
                continue
            yc = float((np.arange(len(col)) * col).sum() / col.sum())
            to, tc = ko["T"][x - ko["xa"]], kc["T"][x - kc["xa"]]
            if to is None or tc is None:
                continue
            for f in res_:
                res_[f].append(to - (yc + (to - tc) * f))
        if res_[0.4]:
            m4, m85 = float(np.median(res_[0.4])), float(np.median(res_[0.85]))
            print("二重の線（%s から）の、開いた目での余裕（帯の上のふちより上が +）: 0.4 で %+.1f、0.85 で %+.1f%s" % (ck, m4, m85,
                  "  注意: 0.4 では、開いた目で、二重の線が帯に隠れる。char.json に \"keyEyeCreaseFollow\": 0.85〜0.9 を検討" if m4 <= 3 else ""))


def do_eye(work, sheet, grid, names, refjson, nohair):
    rows, cols = [int(v) for v in grid.split("x")]
    box, ref = load_ref(refjson, nohair)
    cs, skin_ref = align(cells(sheet, rows, cols), ref, "eye")
    static = static_lines(ref, skin_ref, "eye")
    if K.DARK_STATIC is not None:
        K.DARK_STATIC = dark_static(ref)
    out = os.path.join(work, "key"); os.makedirs(out, exist_ok=True)
    jp = os.path.join(out, "eye.json")
    data = json.load(open(jp)) if os.path.isfile(jp) else {"canvas": [CW, CH], "box": box, "keys": {}}
    data["box"] = box
    res = []
    for (c, dx, dy, dskin), name in zip(cs, names):
        eye_masks.rim = None
        eye_masks.dark_off = None
        lash, white, under, red = eye_masks(c, skin_ref, static)
        res.append([name, c, lash, white, dx, dy, dskin, under, red, eye_masks.rim, eye_masks.dark_off])
    # Kisaran kolom adalah kisaran bagian putih mata yang terbuka. Jika tidak ada yang terbuka pada sheet ini, nilai sheet yang telah diproses sebelumnya
    xr = tuple(data.get("xr") or ()) or None
    for name, c, lash, white, *_ in res:
        if name == "open":
            wx = np.where(white.any(0))[0]
            xr = (int(wx.min()), int(wx.max())); data["xr"] = list(xr)
    if xr is None:
        sys.exit("open のコマがありません（列の範囲が決まりません）")
    # Ujung pita bulu mata di sudut dalam mata berubah warna dari ungu tua menjadi coklat kemerahan. Jika Anda hanya memotong warna gelap, ujungnya akan robek menjadi potongan-potongan bergerigi
    # Coklat kemerahan (dalam 14 piksel) yang bersentuhan dengan pita akan ditempatkan di pita. Jangan memperlebar area sekitar sudut luar mata (di luar tepi kiri mata yang putih) karena garis konturnya berdekatan.
    xx = np.mgrid[0:CH, 0:CW][1]
    for r_ in res:
        grow = cv2.dilate(r_[2].astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (29, 29))) > 0
        add = r_[8] & grow & (xx > xr[0] + 0.6 * (xr[1] - xr[0]))
        r_[2] = r_[2] | add
        if K.LASH_FILL:
            # Isi lubang kecil yang tersisa di obi setelah menambahkan warna coklat kemerahan (--lash-fill). Pada pola di mana sudut dalam obi berubah dari hitam menjadi coklat kemerahan tua,
            # Di sebelah kiri batas area yang akan ditambahkan (60% lebar bagian putih mata), warna coklat kemerahan tua yang tidak ditambahkan tetap berupa lubang persegi pada pita.
            ff_ = r_[2].astype(np.uint8).copy(); m_ = np.zeros((CH + 2, CW + 2), np.uint8); cv2.floodFill(ff_, m_, (0, 0), 2)
            hn_, hlab_, hst_, _ = cv2.connectedComponentsWithStats((ff_ == 0).astype(np.uint8), connectivity=4)
            for k_ in range(1, hn_):
                if hst_[k_, 4] <= K.LASH_FILL:
                    r_[2] = r_[2] | (hlab_ == k_)
        r_[7] = r_[7] & ~r_[2]
        if r_[9] is not None:
            # Untuk garis kelopak mata bagian bawah (--pinggang bawah), sisakan bagian hitam pada pita bulu mata pada gambar bulu mata bagian bawah (untuk mata terbuka, garis yang sama akan digambar menjadi dua bagian,
            # Keduanya bergerak sepanjang garis kelopak mata bawah L, sehingga saling tumpang tindih. (Seluruh garis tetap ada meskipun gambar berubah ke tombol lain, seperti mata yang tersenyum dan menyipit.)
            r_[7] = r_[7] | r_[9]
    LN = {r_[0]: eye_lines(r_[2], r_[3], xr) for r_ in res if r_[0] != "-"}
    # Ambil garis ganda dari setengah bingkai (pita bulu mata diturunkan dan satu garis terlihat dari satu ujung ke ujung lainnya). Dalam bingkai mata terbuka, bagian kiri garisnya adalah
    # Itu dipotong menjadi benjolan terpisah oleh lalat bulu mata, dan saya hanya bisa mengeluarkan 40% dari sisi kanan (saat saya menutup mata, hanya potongan pendek yang terlihat mengambang di kelopak mata saya).
    # Mesin ditempatkan di bawah bulu mata dan hanya menggerakkan 40% gerakan pita (saat mata terbuka, separuh kirinya tersembunyi di bawah bulu mata).
    crease_view = None
    for nm_ in ((K.CREASE_KEY,) if K.CREASE_KEY else ("o50", "o70", "smileNarrow", "o20")):
        r_ = next((r2_ for r2_ in res if r2_[0] == nm_), None)
        if r_ is None or LN.get(nm_) is None:
            continue
        xa_, xb_, T_ = LN[nm_][0], LN[nm_][1], LN[nm_][2]
        keep = crease_mask(r_[2], r_[8], T_, xa_, xb_, r_[1], r_[10] if K.CREASE_DARK else None)
        if keep is None:
            continue
        kx = np.where(keep.any(0))[0]
        if kx.max() - kx.min() < 0.6 * (xr[1] - xr[0]):
            continue
        rgba_c, full_c = crease_rgba(r_[1], keep)
        if K.SOFT_LINES:
            # Untuk garis ganda, buat area di sekitar garis buram hingga lebih gelap dari kulit (bayangan kelopak mata yang pucat akan memudar perlahan dari garis).
            # Gunakan ``gambar yang dihubungkan dengan warna garis'' di atas hanya untuk area persilangan bulu mata (pita dan tepinya) (jika tidak disambung, Anda akan melihat potongannya saat Anda menutup mata)
            lz_ = cv2.dilate(r_[2].astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
            mt_ = matte_rgba(r_[1], keep, skin_ref, lz_, grow=6)
            ao_ = np.where(lz_, rgba_c[..., 3], 0)
            use_ = ao_ > mt_[..., 3]
            mt_[use_] = rgba_c[use_]
            rgba_c = mt_
        Image.fromarray(rgba_c, "RGBA").save(os.path.join(out, "eye_crease.png"))
        data["crease"] = {"key": nm_}
        crease_view = (nm_, rgba_c)
        print("二重の線: %s のコマから（x %d〜%d）" % (nm_, kx.min(), kx.max()))
        break
    tiles = []
    for name, c, lash, white, dx, dy, dskin, under, red, _rim, _doff in res:
        g = np.zeros((CH, CW, 3), np.float32); g[:] = (60, 200, 90)
        if name == "-":
            tiles.append(np.hstack([c.astype(np.uint8), g.astype(np.uint8)])); continue
        ln = LN.get(name)
        if ln is None:
            print("%s: 線が取れません" % name); tiles.append(np.hstack([c.astype(np.uint8), g.astype(np.uint8)])); continue
        xa, xb, T, B, L = ln
        if K.CREASE_DARK and data.get("crease"):
            # Bila garis hitam ganda dibuat menjadi lembaran tersendiri, hilangkan bongkahan (potongan garis ganda) yang melayang di atas tepi atas pita dan pisahkan dari pita pada gambar bulu mata.
            Tc_ = np.interp(np.arange(CW), np.arange(xa, xb + 1), T)
            ln_n, ln_lab, ln_st, _ = cv2.connectedComponentsWithStats(lash.astype(np.uint8), connectivity=8)
            if ln_n > 2:
                ln_big = 1 + int(np.argmax(ln_st[1:, 4]))
                for k_ in range(1, ln_n):
                    x_, y_, w_, h_, _a = ln_st[k_]
                    if k_ != ln_big and y_ + h_ - 1 < Tc_[x_:x_ + w_].min() + 2:
                        lash = lash & (ln_lab != k_)
        rgba = soft_rgba(c, lash)
        Image.fromarray(rgba, "RGBA").save(os.path.join(out, "eye_%s.png" % name))
        if name == "open":                               # Bagian putih mata terbuka (untuk konfirmasi. Bagian putih mata model ada pada gambar 31) dan garis coklat kemerahan (bulu mata bawah, garis sudut luar, garis ganda)
            Image.fromarray(soft_rgba(c, white), "RGBA").save(os.path.join(out, "eye_white_open.png"))
            if data.get("crease"):                       # Saat Anda membuat garis ganda ke lembar lain (eye_crease.png), hapus dari sini (coklat kemerahan di atas tepi obi)
                yy_, xx_ = np.mgrid[0:CH, 0:CW]
                Tl = np.interp(np.arange(CW), np.arange(xa, xb + 1), T) + np.where(np.arange(CW) > xb, 10, 0)
                under = under & (yy_ >= Tl[None, :])
            corner, keep_u = split_corner(under, white)
            if K.SOFT_LINES:
                # Untuk bagian putih mata, hilangkan potongan tipisnya (garis terang pada bayangan sudut luar mata) lalu hilangkan (bila tidak dihilangkan maka akan muncul lubang seperti itu pada gambar sudut luar mata).
                wh_ = cv2.morphologyEx(white.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))) > 0
                blk_ = wh_ | (cv2.dilate(lash.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
                if data.get("crease"):                   # Garis ganda adalah garis lainnya (eye_crease.png). Apa pun yang berada di atas tepi atas obi tidak dapat dimasuki di sini.
                    blk_ = blk_ | (yy_ < Tl[None, :])
                Image.fromarray(matte_rgba(c, keep_u, skin_ref, blk_), "RGBA").save(os.path.join(out, "eye_under.png"))
                Image.fromarray(matte_rgba(c, corner, skin_ref, blk_), "RGBA").save(os.path.join(out, "eye_corner.png"))
                rgba_u = matte_rgba(c, under, skin_ref, blk_)
            else:
                Image.fromarray(soft_rgba(c, keep_u, core_erode=1), "RGBA").save(os.path.join(out, "eye_under.png"))
                Image.fromarray(soft_rgba(c, corner, core_erode=1), "RGBA").save(os.path.join(out, "eye_corner.png"))
                rgba_u = soft_rgba(c, under, core_erode=1)
        data["keys"][name] = {"xa": xa, "xb": xb, "T": [round(float(v), 2) for v in T], "B": [round(float(v), 2) for v in B], "L": [round(float(v), 2) for v in L],
                              "closed": bool(white.sum() <= 300)}
        al = rgba[..., 3:4] / 255.0
        v = (rgba[..., :3] * al + g * (1 - al)).astype(np.uint8).copy()
        if name == "open":
            au = rgba_u[..., 3:4] / 255.0
            v = (rgba_u[..., :3] * au + v * (1 - au)).astype(np.uint8)
        if crease_view and crease_view[0] == name:       # Untuk bingkai dengan garis ganda, perlihatkan garis yang Anda ambil tumpang tindih.
            au = crease_view[1][..., 3:4] / 255.0
            v = (crease_view[1][..., :3] * au + v * (1 - au)).astype(np.uint8)
        v[white] = (v[white] * 0.4 + np.array([255, 255, 255]) * 0.6).astype(np.uint8)
        for i, x in enumerate(range(xa, xb + 1)):
            for arr, col in ((T, (255, 60, 60)), (B, (255, 220, 0)), (L, (0, 120, 255))):
                y = int(round(arr[i]))
                if 0 <= y < CH:
                    v[y, x] = col
        cv2.putText(v, name, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
        tiles.append(np.hstack([c.astype(np.uint8), v]))
        print("%-12s ずれ dx %+d dy %+d  肌の差 %+.0f %+.0f %+.0f  開き（まん中） %.1f  帯の太さ %.1f  白目 %d" % (name, dx, dy, *dskin, float((L - B)[len(B) // 2]), float((B - T)[len(B) // 2]), int(white.sum())))
    json.dump(data, open(jp, "w"))
    eye_diag(out, data)
    chk = np.vstack(tiles)
    p = os.path.join(out, "_eye_check_%s.png" % os.path.splitext(os.path.basename(sheet))[0])
    Image.fromarray(chk).save(p); print(p)
