# -*- coding: utf-8 -*-
# tahap build2.py: Membuat susunan lapisan (spesifikasi) sesuai dengan sistem koordinat mesin
# build2.py dijalankan secara berurutan di lokasi bernama sama (global) dengan tahapan lainnya (tidak berjalan secara independen di sini).
# Awalnya baris 822 hingga 1152 dari build2.py (dipisahkan pada tahap 1 dari refactoring Tanpa Batas tanpa mengubah gaya penulisan)

# ---------- Sejajarkan dengan sistem koordinat mesin (Puncak kepala y=111, Ujung dagu y=1167, Tengah muka x=1500. Koordinat model pertama (PSD dengan bagian sudah terbagi))
S = 1056.0 / (chin - head_top)
OW, OH, YMAX = 3000, 2362, 2360
# Seluruh badan (body_ymax di char.json. Jika tidak ditulis 2360 = dipotong di bawah dada, sama seperti sebelumnya): Sisipkan gambar badan setinggi ini (koordinat model).
# Titik tumpu pergerakan bodi (Pivot bodi mesin) tetap di 2360 (pergerakan bodi bagian atas sama seperti sebelumnya. Apa pun yang berada di bawahnya tidak akan bergerak mulus)
if CHAR.get("body_ymax"):
    YMAX = int(CHAR["body_ymax"]); OH = YMAX + 2
# Tepi kanan gambar model (body_xmax di char.json. Jika tidak ditulis 3000 = sama seperti sebelumnya): Saat ekor/sayap besar menonjol ke kanan. Perluas gambar yang akan ditempatkan menggunakan canvas_w di extras.jobs
if CHAR.get("body_xmax"):
    OW = int(CHAR["body_xmax"])
PADY = int(CHAR.get('pad_top', 0))      # Margin untuk bagian yang menonjol di atas kepala (misalnya topi). lapisan y menjadi negatif
PADX = int(CHAR.get('pad_left', 0))     # Margin untuk bagian yang menonjol ke kiri x=0 (misalnya tangan yang terulur). x lapisan menjadi negatif
ox, oy = int(round(1500 - S * cxm)), int(round(111 - S * head_top))
sw, sh = int(round(Ww * S)), int(round(Hh * S))


def place(rgb, a):
    pm = np.dstack([rgb * a[..., None], a * 255]).astype(np.float32)
    # Gambar yang ukurannya sama dengan gambar aslinya sama seperti sebelumnya (sw×sh). Gambar yang menonjol ke bawah (seperti kaki seluruh tubuh; lebarnya sama, tetapi tingginya lebih besar) diperkecil dengan perbesaran yang sama.
    sm = cv2.resize(pm, (sw if pm.shape[1] == Ww else int(round(pm.shape[1] * sw / Ww)), sh if pm.shape[0] == Hh else int(round(pm.shape[0] * sh / Hh))), interpolation=cv2.INTER_AREA)
    c = np.zeros((OH + PADY, OW + PADX, 4), np.float32)
    xo, yo = ox + PADX, oy + PADY
    x0, y0 = max(0, xo), max(0, yo)
    x1, y1 = min(OW + PADX, xo + sm.shape[1]), min(OH + PADY, yo + sm.shape[0])
    c[y0:y1, x0:x1] = sm[y0 - yo:y1 - yo, x0 - xo:x1 - xo]
    al = c[..., 3] / 255
    return np.where(al[..., None] > 1e-4, c[..., :3] / np.maximum(al[..., None], 1e-4), 0), al


EMPTY = (np.zeros((Hh, Ww, 3), np.float32), np.zeros((Hh, Ww), np.float32))
fr_rgb, fr_a = L["front"]
# Jika Anda memiliki gambar dengan "poni saja" dan "hanya rambut sisi kiri dan kanan" yang digambar secara terpisah, buat setiap helai menjadi lapisan terpisah (BANGS_ONLY/SIDE_ONLY)
SIDE_R = SIDE_L = HAIR_BASE = None
if os.environ.get("BANGS_ONLY") and os.environ.get("SIDE_ONLY"):
    # Pangkal rambut: Bagian atas telinga pada gambar poni sebelum dibelah. Saat poni dan rambut samping bergerak terpisah dan menimbulkan celah,
    # Membuat rambut terlihat, bukan kulit di kepala (saat saya menoleh ke samping, saya bisa melihat warna kulit di pelipis)
    # Menjadikan tepi rambut Anda jernih. Pada gambar yang saya gambar, opacity pada ujung rambut dan tepi rambut kabur (ujung rambut tembus pandang, kabut, kumis tipis),
    # Ujung rambutnya terlihat di kulitnya. Potong dengan garis dengan opacity 0,5, hilangkan kumis tipisnya, dan ratakan bagian tepinya saja sekitar 1 piksel.
    def harden(a, r=5, keep=400):
        m = cv2.morphologyEx((a > 0.5).astype(np.uint8), cv2.MORPH_OPEN, ell(r))
        n_, lab_, st_, _ = cv2.connectedComponentsWithStats(m)
        m = np.isin(lab_, [i for i in range(1, n_) if st_[i, cv2.CC_STAT_AREA] >= keep])
        return soft(m, 1.0).astype(np.float32)
    base_rgb, base_a = fr_rgb, fr_a
    fr_rgb, fr_a = load(os.environ["BANGS_ONLY"])
    fr_a[fr_a < 0.03] = 0
    sd_rgb, sd_a = load(os.environ["SIDE_ONLY"])
    sd_a[sd_a < 0.03] = 0
    if not CHAR.get("hair_soft_edge"):
        fr_a, sd_a = harden(fr_a), harden(sd_a)
    # Oleskan alas bedak pada rambut hanya di sekitar poni (di antara pelipis). Sebelumnya, saya telah menata salinan rambut samping saya, memburamkannya sampai ke bawah.
    # Saat rambut sampingnya berayun, celah buram pada gambar tak bergerak muncul di atas pipinya.
    # Rentangkan hanya ke samping (jika dibentangkan ke bawah, Anda akan melihat potongan rambut rata di bawah ujung poni)
    br = int(CHAR.get("hair_base_grow", 16))
    near_bangs = cv2.dilate((fr_a > 0.5).astype(np.uint8), np.ones((5, 2 * br + 1), np.uint8)) > 0
    HAIR_BASE = (base_rgb, (harden(base_a) if not CHAR.get("hair_soft_edge") else base_a) * soft(near_bangs, 1.2))
    SIDE_R = (sd_rgb, sd_a * (xx < cxm))
    SIDE_L = (sd_rgb, sd_a * (xx >= cxm))
# char.json neck_clean: Menghapus "potongan garis leher" yang tersisa pada gambar tubuh.
# Saat memisahkan leher dari badan, bagian luar garis leher mungkin tetap berupa garis vertikal tipis di sisi badan (di dalam kerah, satu di setiap sisi). Bahkan dalam gambar (ekstra) yang hanya tubuhnya saja yang digambar ulang,
# Gambar tetap dari sampel. Garis ini bergerak mengikuti badan, sehingga ketika leher digerakkan, bagian tepi leher tampak memiliki dua sisi (“leher ganda”).
# Hanya area dekat leher (dalam jarak 30 piksel dari bentuk leher) yang warnanya mendekati garis leher/kulit (kemerahan, bukan warna pakaian) yang harus dikoreksi:
# Hapus area tipis yang menonjol di luar pakaian (lebarnya kurang dari 17 piksel). Untuk area di dalam pakaian (seperti bagian belakang kerah), catlah dengan warna pakaian di sebelahnya, bukan membuat lubang.
# Jangan gunakan ini untuk karakter yang bajunya berwarna merah atau berwarna kulit, karena bajunya juga akan diperbaiki (jangan tulis neck_clean).
NECK_MASK = None
def cut_neck_slivers(rgb_, a_, name_):
    if NECK_MASK is None or not CHAR.get("neck_clean"):
        return rgb_, a_
    near_ = cv2.dilate(NECK_MASK.astype(np.uint8), ell(61)) > 0
    op_ = a_ > 0.5
    b_, g_, r_ = rgb_[..., 0], rgb_[..., 1], rgb_[..., 2]
    red_ = op_ & near_ & (r_ - b_ > 20) & (r_ - g_ > 20) & (r_ > 90)           # Kontur leher (coklat kemerahan) dan warna kulit. Pakaian berwarna biru tua, hitam, dan putih tidak diperbolehkan.
    if not red_.any():
        return rgb_, a_
    red_ = (cv2.dilate(red_.astype(np.uint8), ell(5)) > 0) & near_ & (a_ > 0.02)      # Piksel di bagian tepinya menyatu dengan warna pakaian.
    wide_ = cv2.morphologyEx((op_ & ~red_).astype(np.uint8), cv2.MORPH_OPEN, ell(17)) > 0
    inside_ = red_ & (cv2.morphologyEx((wide_ | red_).astype(np.uint8), cv2.MORPH_OPEN, ell(17)) > 0)   # apa yang ada di dalam pakaianmu
    # Hapus bagian yang tumpang tindih dengan bentuk leher (termasuk garis tepinya) tanpa mengecat (jika dicat, garis leher di bawahnya akan tertutup oleh warna pakaian dan garisnya akan terputus)
    inside_ &= ~(cv2.dilate(NECK_MASK.astype(np.uint8), ell(3)) > 0)
    out_ = red_ & ~inside_                                                              # Area tipis yang menonjol di luar pakaian dan area yang tumpang tindih dengan leher
    rgb2_ = extend_fill(rgb_, op_ & ~red_, red_)
    ys_, xs_ = np.where(red_)
    print("neck_clean: %s に残っていた、首の線の切れ端を直しました（%d 画素。x %d〜%d y %d〜%d。消した %d・服の色で塗った %d）" % (
        name_, int(red_.sum()), xs_.min(), xs_.max(), ys_.min(), ys_.max(), int(out_.sum()), int(inside_.sum())))
    return rgb2_, a_ * (1 - np.clip(soft(out_, 0.7) * 1.6, 0, 1) * (~(inside_ | wide_)))


# neck_clean char.json: Jadikan bagian belakang kerah (bagian dalam kerah yang melingkari bagian belakang leher) menjadi satu lapisan yang berada di bawah leher (lapisan "bagian belakang kerah". Bergerak mengikuti badan).
# Pada gambar badan terdapat lubang berbentuk leher yang merupakan tempat leher dulunya berada. Jika diam maka leher akan menutup lubang, namun karena leher bergerak sedikit bersama kepala (memiringkan/menyamping),
# Sebuah celah terbuka antara tepi lubang dan leher, memungkinkan rambut belakang dan latar belakang terlihat keluar. Hubungkan lubang-lubang tersebut dengan warna kerah kiri dan kanan lalu letakkan gambar di bawah leher Anda.
def collar_back(rgb_, a_):
    op_ = a_ > 0.5
    ys_, xs_ = np.where(NECK_MASK)
    cx_ = int((xs_.min() + xs_.max()) // 2)
    lim0_, lim1_ = xs_.min() - 60, xs_.max() + 60
    prgb_ = np.zeros_like(rgb_)
    pm_ = np.zeros(a_.shape, bool)
    for y in range(int(ys_.min()), min(int(ys_.max()) + 40, a_.shape[0])):
        row = op_[y]
        if row[cx_]:
            continue                                   # Pakaian di tengah = lubang berakhir di sini
        lx_ = np.where(row[:cx_])[0]
        rx_ = np.where(row[cx_:])[0]
        if not len(lx_) or not len(rx_):
            continue
        xl_, xr_ = int(lx_.max()), cx_ + int(rx_.min())
        if xl_ < lim0_ or xr_ > lim1_:
            continue                                   # Barisan tanpa kerah baik di sisi kiri maupun kanan (di atas kerah)
        cl_, cr_ = rgb_[y, max(xl_ - 4, 0)], rgb_[y, min(xr_ + 4, a_.shape[1] - 1)]
        a0_, a1_ = max(xl_ - 4, 0), min(xr_ + 5, a_.shape[1])
        t_ = np.linspace(0, 1, a1_ - a0_, dtype=np.float32)[:, None]
        prgb_[y, a0_:a1_] = cl_[None, :] * (1 - t_) + cr_[None, :] * t_
        pm_[y, a0_:a1_] = True
    if not pm_.any():
        return None
    ys2_, xs2_ = np.where(pm_)
    print("えり裏（首の下に敷く絵。neck_clean・neck_back） x %d〜%d y %d〜%d" % (xs2_.min(), xs2_.max(), ys2_.min(), ys2_.max()))
    return prgb_, np.clip(soft(pm_, 0.8) * 1.3 - 0.15, 0, 1) * pm_


# Jika ada gambar yang hanya memperlihatkan bagian leher dan badan dalam keadaan utuh, ambillah bagian leher dan badan dari situ (NECKDOWN).
# Warna, bayangan, dan garis leher dan badan saling terhubung, sehingga terlihat lebih natural dibandingkan leher yang digambar terpisah.
if os.environ.get("NECKDOWN"):
    D_rgb, D_a = load(os.environ["NECKDOWN"])
    D_a[D_a < 0.03] = 0
    db, dg, dr = D_rgb[..., 0], D_rgb[..., 1], D_rgb[..., 2]
    # Untuk karakter yang bajunya berwarna putih hingga krem, naikkan batas bawah selisih merah dan hijau (tone_rg_min). Turunkan batas bawah warna biru untuk karakter dengan bayangan kulit gelap dengan sedikit warna biru (tone_bmin. Item yang sama seperti build.py)
    toneD = (dr > CHAR.get('tone_rmin', 200)) & (dg > 125) & (db > CHAR.get('tone_bmin', 130)) & (dr - dg > CHAR.get('tone_rg_min', 8)) & (D_a > 0.9)      # tone_rmin: Karakter yang kulitnya kurang merah (item yang sama dengan build.py)
    old_a = L["40_neck"][1]
    oy_, ox_ = np.where(old_a > 0.5)
    lab_n, lab_ = cv2.connectedComponents(toneD.astype(np.uint8))
    ids_, cnt_ = np.unique(lab_[oy_, ox_][lab_[oy_, ox_] > 0], return_counts=True)
    K = lab_ == ids_[np.argmax(cnt_)]                       # kulit leher
    cloth = largest(cv2.morphologyEx((~toneD & (D_a > 0.5)).astype(np.uint8), cv2.MORPH_OPEN, ell(15)))
    # char.json neck_clean : Bagian garis leher yang menyentuh bagian belakang kerah (kerah yang melingkari bagian belakang leher) menjadi gumpalan yang menempel pada pakaian, sehingga jatuh ke dalam "pakaian".
    # Kemudian, garis itu tetap berada di badan (garis merah yang tidak bergerak), dan garis leher berakhir tepat sebelum kerah. Piksel warna garis (coklat kemerahan) tepat di luar kulit leher dimasukkan ke dalam leher.
    if CHAR.get("neck_clean"):
        nline_ = (cv2.dilate(K.astype(np.uint8), ell(int(CHAR.get("neck_grow", 15)))) > 0) & (D_a > 0.5) & (dr - db > 20) & (dr - dg > 20) & (dr > 90)
        print("neck_clean: 服から首へ移した、輪郭線の画素", int((cloth & nline_).sum()))
        cloth = cloth & ~nline_
    # Dari kulit leher, sebarkan sesuai garis kontur leher Anda. Untuk desain dengan garis tebal, bagian luar garis akan tetap berupa garis tipis pada lapisan bodi,
    # Jika Anda memiringkan kepala, Anda dapat melihat garis di kerah yang tidak bergerak. Tingkatkan neck_grow (default 15) di char.json
    ring_ = (cv2.dilate(K.astype(np.uint8), ell(int(CHAR.get("neck_grow", 15)))) > 0) & (D_a > 0.05)
    if CHAR.get("neck_line_lum"):
        # char.json neck_line_lum: Hanya garis leher (piksel yang lebih gelap dari kecerahan ini) yang harus disisipkan di area yang diperluas (jika tidak ditulis, sama seperti sebelumnya).
        # Desain ini memiliki garis tepi hitam, dan diperuntukkan bagi karakter yang kerah, headphone, dll. bersentuhan dengan leher (desain dengan garis tepi coklat kemerahan adalah neck_clean).
        # (1) “Pakaian” adalah massa terbesar 15 piksel yang bukan kulit. Jika kerahnya berusuk dan garis bayangan rusuknya berwarna mendekati kulit, maka kerahnya akan terlihat seperti garis bayangan.
        # Dipotong kecil-kecil, dan bagian yang menyentuh leher terlepas dari pakaian dan masuk ke lapisan leher (saat Anda memutar kepala, potongan kerah itu bergerak mengikuti leher Anda).
        # → Jangan memasang piksel terang (kerah) di leher Anda.
        # (2) Apabila garis garis tersebut bersentuhan dengan pakaian berwarna gelap (ikatan di sekeliling leher belakang, bagian belakang kerah), maka garis dan pakaian tersebut menjadi satu kesatuan yang tebal dan masuk ke dalam "pakaian".
        # Garis-garis tetap ada pada gambar tubuh (potongan muncul pada garis leher, dan ketika Anda memiringkan kepala, Anda dapat melihat tepi garis yang tersisa pada tubuh).
        # → char.json neck_line_black (batas atas kecerahan hitam. Jika Anda tidak menulisnya, itu tidak akan berfungsi): Piksel yang lebih gelap (garis hitam) pada "tetangga kiri dan kanan" kulit leher adalah
        # Lepaskan dari pakaian Anda dan letakkan di leher Anda. Tetapkan nilai yang tidak termasuk pakaian berwarna coklat tua (kecerahan sekitar 30) (inti garis adalah 0 sampai 6. Contoh 12).
        # Alasan mengapa diletakkan hanya di samping kiri dan kanan adalah untuk mencegah agar pinggiran pakaian (baju) di bawah leher tidak tertarik ke leher.
        lum_ = 0.114 * db + 0.587 * dg + 0.299 * dr
        dark_ = ring_ & (lum_ < float(CHAR["neck_line_lum"]))
        edge_ = (cv2.dilate(K.astype(np.uint8), ell(7)) > 0) & (D_a > 0.05)      # Piksel dengan warna campuran pada batas antara kulit dan garis
        if CHAR.get("neck_line_black"):
            gw_ = int(CHAR.get("neck_grow", 15))
            side_ = cv2.dilate(K.astype(np.uint8), np.ones((1, 2 * gw_ + 1), np.uint8)) > 0
            black_ = ring_ & side_ & (lum_ < float(CHAR["neck_line_black"]))
            cloth = cloth & ~black_
            print("neck_line_black: 服から外して首に入れた輪郭線の画素 %d" % int(black_.sum()))
        grown_ = ring_ & ~cloth & (K | dark_ | edge_)
        print("neck_line_lum: 首に入れた輪郭線の画素 %d" % int((dark_ & ~cloth & ~K).sum()))
    else:
        grown_ = ring_ & ~cloth
    neckm = fill_holes(grown_)
    neckm = largest(neckm)
    bodym = largest((D_a > 0.02) & ~neckm)
    # Tambahkan sedikit pada bagian bawah kerah (perpanjang warna pada bagian bawah leher ke bawah, baris demi baris)
    # neck_clean dari char.json: Menghapus batas antara leher dan area yang ditambahkan.
    # Beberapa piksel di tepi bawah leher (yang menyentuh garis kerah) memiliki warna yang kabur dengan garis kerah (garis terang). Di depan, rentangkan warna 6 piksel di atas tepi bawah,
    # Karena saya hanya meratakan area yang telah saya tambahkan, garis terang dan gradasi warna tetap berada di batasnya. Biasanya bersembunyi di balik kerah, tapi saat Anda menoleh, ia muncul di atas kerah.
    # Sepertinya ada leher lain di bawah leher. → Perluas warna 14 piksel di atas tepi bawah ke bawah bersama dengan pita pembatas, dan tingkatkan penghalusan saat menjauhi pembatas.
    nk = D_rgb.copy()
    grow_ = np.zeros((Hh, Ww), bool)
    clean_ = bool(CHAR.get("neck_clean"))
    up_ = 14 if clean_ else 6
    deep_ = np.zeros((Hh, Ww), np.float32)                  # Jarak dari garis yang mulai Anda perpanjang (neck_clean)
    skrun_ = np.zeros((Hh, Ww), bool)                       # Dimana warna kulitnya memanjang (neck_clean)
    okc_ = (toneD | nline_) if clean_ else None            # Warna yang dapat diperluas (kontur kulit/leher). Jangan memanjangkan garis hitam pada kerah atau warna kancing.
    for x in np.where(neckm.any(0))[0]:
        col = np.where(neckm[:, x])[0]
        b_ = col.max()
        s_ = max(b_ - up_, col.min())
        band_ok_ = clean_
        if clean_:
            # Piksel terendah yang lebih dari 14 piksel di atas tepi bawah. Temukan kulitnya terlebih dahulu dan gunakan warna garis hanya pada baris yang hilang (baris outline)
            # (Pada takik kerah, piksel gelap garis hitam kerah dan kulit tampak seperti ``warna garis.'' Jika Anda memanjangkannya, garis vertikal gelap akan muncul di takik.)
            s0_ = s_
            c0_ = int(col.min())
            sk_r = np.where(toneD[c0_:s0_ + 1, x])[0]
            ln_w = okc_[max(c0_, s0_ - 40):s0_ + 1, x]
            skin_s_ = True
            if len(sk_r) and s0_ - (c0_ + sk_r.max()) <= 40:
                s_ = c0_ + int(sk_r.max())                              # kulit
            elif ln_w.mean() >= 0.6:
                s_ = max(c0_, s0_ - 40) + int(np.where(ln_w)[0].max())  # Deretan garis outline (warna garis berlanjut dari atas ke bawah)
                skin_s_ = False
            elif len(sk_r):
                s_ = c0_ + int(sk_r.max())                              # Bagian bawah takik (tempat warna tombol dicampur): Perluas dari kulit bawah di baris itu.
            else:
                s_ = max(b_ - 6, c0_); band_ok_ = False                 # Kolom yang hilang sama seperti sebelumnya
        nk[b_ + 1:b_ + 61, x] = D_rgb[s_, x]
        grow_[b_ + 1:b_ + 61, x] = True
        if band_ok_:
            nk[s_ + 1:b_ + 1, x] = D_rgb[s_, x]
            n_ = min(b_ + 61, Hh) - (s_ + 1)
            deep_[s_ + 1:s_ + 1 + n_, x] = np.arange(1, n_ + 1)
            if skin_s_:
                skrun_[s_ + 1:s_ + 1 + n_, x] = True
    grow_ &= bodym
    # Area yang saya tambahkan warna hanya memperluas warna tiap kolomnya, sehingga menjadi garis vertikal. Meletakkannya (tersembunyi di balik kerah, tapi sedikit terlihat saat Anda bergerak)
    nb_ = cv2.GaussianBlur(nk * grow_[..., None], (0, 0), 14) / np.maximum(cv2.GaussianBlur(grow_.astype(np.float32), (0, 0), 14), 1e-3)[..., None]
    if clean_:
        w_ = np.clip((deep_ - up_) / 40.0, 0, 1)[..., None]
        nk = np.where(grow_[..., None], nk * (1 - w_) + nb_ * w_, nk)
        # Bahkan ketika warna kulit direntangkan (pada pita pembatas dan pada potongan kerah), baris dan warna yang berdekatan akan berada dalam tingkatan, jadi semakin jauh Anda dari awal peregangan, kulit akan semakin halus (jangan menghaluskan garis garis).
        sr_ = skrun_ & (neckm | grow_)
        nb2_ = cv2.GaussianBlur(nk * sr_[..., None], (0, 0), 5) / np.maximum(cv2.GaussianBlur(sr_.astype(np.float32), (0, 0), 5), 1e-3)[..., None]
        w2_ = (np.clip(deep_ / 10.0, 0, 1) * sr_)[..., None]
        nk = nk * (1 - w2_) + nb2_ * w2_
    else:
        nk = np.where(grow_[..., None], nb_, nk)
    na_ = np.maximum(soft(neckm, 0.8) * D_a, soft(grow_, 1.0))
    # Isi garis tipis yang tersisa di antara leher dan area di bawah kerah.
    seam_ = (cv2.morphologyEx((neckm | grow_).astype(np.uint8), cv2.MORPH_CLOSE, ell(11)) > 0) & ~(cv2.erode((neckm | grow_).astype(np.uint8), ell(3)) > 0)
    nk = extend_fill(nk, (neckm | grow_) & ~seam_, seam_)
    na_ = np.maximum(na_, soft(cv2.morphologyEx((neckm | grow_).astype(np.uint8), cv2.MORPH_CLOSE, ell(11)) > 0, 0.8) * (cv2.dilate((na_ > 0.5).astype(np.uint8), ell(9)) > 0))
    # char.json neck_clean: Menghapus garis tipis terang yang muncul di luar tepi leher.
    # ``Garis pengisi'' di atas membuat seluruh bagian dalam leher menjadi buram, sehingga bahkan ``tepi luar garis luar'', yang semi-transparan pada gambar yang saya gambar, menjadi buram.
    # Warna yang tersisa setelah latar belakang dihilangkan (warna cerah), sehingga satu garis terang muncul di luar garis luar (salah satu alasan mengapa leher tampak ganda).
    # Tepinya (yang gambarnya semi-transparan) kembali ke opasitas gambar yang digambar, dan warnanya diatur ke warna garis tepat di dalamnya. Biarkan area di mana Anda menambahkannya di bawah kerah apa adanya.
    if CHAR.get("neck_clean"):
        half_ = neckm & (D_a < 0.9) & ~(cv2.dilate(grow_.astype(np.uint8), ell(7)) > 0)
        na_ = np.where(half_, np.minimum(na_, D_a), na_)
        nk = extend_fill(nk, (neckm & (D_a >= 0.9)) | grow_, half_)
        print("neck_clean: 首のふちの半透明の画素", int(half_.sum()))
        # Cocokkan dengan warna outline. Gambar yang digambar mungkin berubah menjadi merah terang di bagian tengah (beberapa lusin piksel di dekat kerah) meskipun itu adalah satu garis yang sama.
        # Lihatlah warna inti garis (piksel dengan jumlah hijau paling sedikit) untuk setiap baris dan kiri dan kanan, dan jika lebih terang dari standar (warna median inti garis), pindahkan ke arah standar sesuai dengan kepadatan garis.
        band_ = (neckm | grow_) & ~(cv2.erode((neckm | grow_).astype(np.uint8), ell(31)) > 0)      # Pita 15 piksel dari tepi
        lt_ = np.clip((170.0 - nk[..., 1]) / 130.0, 0, 1) * band_                                  # Kemiripan garis (hijau: kulit 170 atau lebih tinggi → 0, garis 40 → 1)
        lt_ = lt_ * ((nk[..., 2] - nk[..., 0] > 20) & (nk[..., 2] - nk[..., 1] > 20))              # Hanya garis coklat kemerahan (tidak termasuk piksel bercampur garis hitam di kerah)
        cx_n = int(np.where(neckm.any(0))[0].mean())
        cores_ = []
        rows_ = np.where(band_.any(1))[0]
        for y in rows_:
            for sl in (slice(0, cx_n), slice(cx_n, Ww)):
                t_ = lt_[y, sl]
                if t_.max() > 0.6:
                    cores_.append((y, sl, nk[y, sl][int(np.argmax(t_))].copy()))
        if cores_:
            ref_ = np.median(np.array([c for _, _, c in cores_]), axis=0)
            nfix_ = 0
            for y, sl, c_ in cores_:
                if c_[2] > ref_[2] + 25:                                                       # Baris yang warna merahnya lebih terang dari standar
                    nk[y, sl] = np.clip(nk[y, sl] + lt_[y, sl][:, None] * (ref_ - c_)[None, :], 0, 255)
                    nfix_ += 1
            print("neck_clean: 輪郭線の色をそろえた行", nfix_, "基準の色(BGR)", ref_.round(0))
    NECK_MASK = neckm
    L["40_neck"] = (nk, na_)
    ba = soft(bodym, 0.8) * D_a
    inner_ = cv2.erode(bodym.astype(np.uint8), ell(5)) > 0
    ba[inner_] = D_a[inner_]
    L["41_body"] = cut_neck_slivers(D_rgb, ba, "体")
    if CHAR.get("creation") and neckm.any():
        from part_checks import neck_frame
        yy_, xx_ = np.where(neckm)
        roi_ = np.s_[yy_.min():(yy_.min() + yy_.max()) // 2, max(0, xx_.min()-25):xx_.max()+26]
        if neck_frame(np.dstack((D_rgb[roi_], ba[roi_] * 255)).astype(np.uint8)) is not None:
            print("注意: 胴に首の輪郭線の候補。首と胴を別々に確認してください")
    print("neckdown: neck px", int(neckm.sum()), "body px", int(bodym.sum()))
# Jika Anda memiliki gambar yang hanya memperlihatkan bagian leher saja, gunakan gambar yang memperlihatkan sisi yang tersembunyi di balik dagu (NECK_ONLY)
if os.environ.get("NECK_ONLY") and not os.environ.get("NECKDOWN"):
    nk_rgb, nk_a = load(os.environ["NECK_ONLY"])
    nk_a[nk_a < 0.03] = 0
    L["40_neck"] = (nk_rgb, nk_a)
ear_rgb, ear_a = L["11_ears"]
# (Nama, Jalur, Material, Sembunyikan) Dari bawah ke atas
spec = [
    ("後ろ髪2", "後ろ髪", L["back"], False),
    ("後ろ髪1R", "後ろ髪", L["tail_R"], False),
    ("後ろ髪1L", "後ろ髪", L["tail_L"], False),
    ("首", "上半身", L["40_neck"], False),
    ("シャツ", "上半身", L["41_body"], False),
    ("カーディガン影R", "カーディガン", None, False),
    ("カーディガン影L", "カーディガン", None, False),
    ("耳R", "頭/耳", (ear_rgb, ear_a * (xx < cxm)), False),
    ("耳L", "頭/耳", (ear_rgb, ear_a * (xx >= cxm)), False),
    ("輪郭ベース", "頭/顔/輪郭", L["10_head"], False),
    ("鼻", "頭/顔/鼻", L["12_nose"], False),
    ("口内", "頭/顔/口", L["mouth_in"], True),
    ("舌", "頭/顔/口", L["tongue"], True),
    ("下唇線", "頭/顔/口", L["14_mouth_line"], False),
    ("リップ", "頭/顔/口", L.get("17_lip"), False),
] + [("口キー_" + k_, "頭/顔/口", KEY_MOUTH_IMG[k_], True) for k_ in KEY_MOUTH_IMG]
for tom, mine in (("R", "L"), ("L", "R")):       # Mesin R = layar kiri = di sini _L
    p = "頭/顔/瞳" + tom
    spec += [
        ("白目" + tom, p, L["20_eye_white_" + mine], False),
        ("瞳ベース" + tom, p, L["21_iris_" + mine], False),
        ("ハイライト1" + tom, p, L.get("hl_" + mine), False),
        ("下まつげ" + tom, p, L["23_lash_lower_" + mine], bool(KEY_EYE_IMG)),
        ("二重" + tom, p, L["24_eyelid_crease_" + mine], bool(KEY_EYE_IMG)),
        ("アイライン線" + tom, p, L["22_lash_upper_" + mine], bool(KEY_EYE_IMG)),
    ]
    # Mata berbentuk kunci (gambar bulu mata. Mesin mengubahnya menjadi garis kelopak mata saat ini dan tumpang tindih). under artinya bulu mata bagian bawah, garis sudut luar, garis ganda
    # lipatan adalah garis ganda (satu garis diambil dari setengah bingkai; ditempatkan di bawah bulu mata)
    for k_ in [k2_ for k2_ in ("crease", "under", "corner") if k2_ in KEY_EYE_IMG] + [k2_ for k2_ in KEY_EYE_IMG if k2_ not in ("crease", "under", "corner")]:
        spec.append(("目キー_" + k_ + tom, p, KEY_EYE_IMG[k_][mine], k_ not in ("open", "crease", "under", "corner")))
spec += [
    ("眉毛R", "頭/顔/眉毛", L["13_brow_L"], False),
    ("眉毛L", "頭/顔/眉毛", L["13_brow_R"], False),
    ("前髪2", "頭/前髪", HAIR_BASE, False),               # Pangkal rambut (bergerak bersama kepala)
    ("前髪6", "頭/前髪", SIDE_R, False),                  # Rambut samping di sisi kiri layar (lebih berayun daripada poni)
    ("前髪7", "頭/前髪", SIDE_L, False),                  # Rambut samping di sisi kanan layar
    ("前髪1", "頭/前髪", (fr_rgb, fr_a), False),          # Poni dan bagian atas kepala. Jangan memotong bagian tengahnya karena akan membuat jahitan.
]
# Topi (boleh menonjol di atas bagian atas kepala. Digerakkan bersama kepala, hanya bagian tepinya yang sedikit bergoyang) dan hiasan rambut (digerakkan bersama kepala; jangan ditekuk)
for env_, nm_, path_ in (("HAT", "帽子", "頭/帽子"), ("ORNAMENT", "髪飾り", "頭/ピン留め")):
    if os.environ.get(env_):
        r_, a_ = load(os.environ[env_])
        a_[a_ < 0.03] = 0
        # Koreksi bila posisi gambar menyimpang dari gambar referensi (hat_shift/ornament_shift di char.json. [x, y], piksel dalam 3 kali gambar. Jika tidak ditulis jangan = sama seperti sebelumnya).
        # Bahkan jika Anda meminta pengguna untuk ``meletakkannya di tempat yang sama dengan standar,'' gambar yang hanya memiliki hiasan kecil mungkin akan tergambar keluar dari tempatnya (bentuk dan ukurannya benar, namun posisinya 40 piksel atau lebih di bawahnya, dll.).
        # Ukur pusat gravitasi permukaan warna yang sama dari hiasan gambar standar dan hiasan gambar yang digambar dengan ukuran 3 kali ukuran gambar, dan tuliskan selisihnya (jangan ulangi gambar ulang)
        sh_ = CHAR.get(env_.lower() + "_shift")
        if sh_:
            Mt = np.float32([[1, 0, sh_[0]], [0, 1, sh_[1]]])
            r_, a_ = cv2.warpAffine(r_, Mt, (Ww, Hh)), cv2.warpAffine(a_, Mt, (Ww, Hh))
        spec.append((nm_, path_, (r_, a_), False))
