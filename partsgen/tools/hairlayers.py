# -*- coding: utf-8 -*-
"""hairlayers.py <hairlayers.json> Buat rambut dengan "lapisan yang tumpang tindih (millefeuille)" (hair.<部分>.layers di char.json. Jika tidak ditulis, tidak akan digunakan)

Cara sebelumnya (desain → bagian → gambar → kunci di hairdraw.py) memotong rambut yang terlihat agar tidak tumpang tindih (puzzle bidang).
Ketika diguncang, lubang akan terbuka, dan bundel tipis, tutup, dan potongan untuk mengisi celah ditambahkan kemudian (usagi: 28 cluster dan 9 jenis ubahan).
Cara ini sama dengan cara membuat Live2D, yaitu dengan menumpuk jumbai-jumbai yang bergoyang dengan urutan susun yang telah ditentukan di atas alas yang tidak dapat digoyahkan (bagian atas kepala/belakang kepala):
  1. Untuk setiap lapisan, gunting rentang (kotak) gambar referensi (00_base_3x.png) dan gambar hanya satu lapisan besar tersebut (hairdraw.py guide・draw).
     Gambar yang akan diserahkan adalah gambar referensi (chara.png) yang telah dipotong, dan tanda berwarna merah muda terang yang menunjukkan lapisan yang akan digambar (guide.png). Petunjuknya adalah codex/hair_layer.txt
  2. Gandakan gambar yang Anda gambar (Real-ESRGAN), kembalikan ke ukuran rentang, dan biarkan apa adanya. Jangan mengubah bentuk (jangan memperbesar, meregangkan, atau mengubah untuk menutup celah).
     Temukan dan koreksi hanya penyimpangan dalam ±12 piksel yang warnanya sesuai dengan gambar referensi ("sejajarkan": salah, jangan dikoreksi)
  3. Layer "mirror": {"of": nama layer, "axis": x} tidak dapat digambar. Balikkan layer asli ke kiri dan kanan menggunakan sumbu x = (kembalikan juga akar dan ujung rambut)
  4. Urutan susunnya adalah "z" (semakin kecil angkanya, semakin dalam. Jika sama, maka urutan penulisannya). "peran": lapisan "dasar" adalah fondasi yang tidak goyang (depan: pangkal ubun-ubun, belakang: belakang kepala)
  5. Jika sumbu goyang (“akar” dan “ujung”; koordinat gambar 3x) tertulis, biarkan apa adanya. Jika tidak, keluarkan dari tepi atas dan bawah gambar.
Output: <out>/hair_locks.json (format yang sama seperti hairlocks.py dan hairclumps.py sebelumnya. Baca ekspor model (build2.py) apa adanya),
      <out>/<id>.png, <out>/_layers_sheet_<部分>.png (gambar, nama, z, sumbu getar setiap lapisan), <out>/_layers_overlay.png (kiri: gambar referensi, tengah: gambar berlapis, kanan: perbedaan)

Pengaturan lapisan (salah satu lapisan hair.<部分> di char.json):
  {"name": name, "id": nama operasi (alfanumerik, disingkat <部分>_lNN), "role": "base" | "rumpun", "g": "poni" | "sisi" | "kembali",
   "z": Urutan susun, "kotak": [x0, y0, x1, y1] (3 kali ukuran gambar. Rentang yang akan digambar. Sebarkan agar sesuai dengan rasio aspek gambar Codex 1:1, 2:3, 3:2),
   "guide_poly": [[x, y], ...] (perkiraan rentang lapisan yang akan digambar), "root": [x, y], "tip": [x, y], "note": urutkan cara menggambar lapisan ini saja, "align": true}"""
import sys, os, json, math, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
HERE = os.path.dirname(os.path.abspath(__file__))
SIZES = [(1024, 1024), (1024, 1536), (1536, 1024)]


def resolve(part, layers):
    """層の設定を、そろえる（id・z・描かせる大きさ size・広げた範囲 ebox）。mirror の層は、そのまま（もとの層は、あとで探す）"""
    out = []
    for i, L in enumerate(layers):
        e = dict(L); e['part'] = part; e.setdefault('z', i + 1); e['order'] = i
        e.setdefault('role', 'clump'); e.setdefault('g', 'back' if part == 'back' else 'side')
        if e.get('mirror'):
            out.append(e); continue
        e.setdefault('id', '%s_l%02d' % (part, i))
        x0, y0, x1, y1 = [float(v) for v in e['box']]; w, h = x1 - x0, y1 - y0
        size = tuple(e.get('size') or min(SIZES, key=lambda s: abs(math.log((s[0] / s[1]) / (w / h)))))
        ar = size[0] / float(size[1])
        if w / h < ar:
            nw = h * ar; x0 -= (nw - w) / 2; x1 = x0 + nw
        else:
            nh = w / ar; y0 -= (nh - h) / 2; y1 = y0 + nh
        e['ebox'] = [int(round(v)) for v in (x0, y0, x1, y1)]; e['size'] = [int(size[0]), int(size[1])]
        out.append(e)
    return out


def crop_base(base_rgba, ebox, size, bg):
    """基準画像（3 倍）の ebox を、背景色に重ねて切り出し、size にする（範囲は、絵の外へ出てもよい。外は背景色）"""
    x0, y0, x1, y1 = ebox
    b = Image.new('RGBA', base_rgba.size, tuple(bg) + (255,)); b.alpha_composite(base_rgba)
    out = Image.new('RGB', (x1 - x0, y1 - y0), tuple(bg)); out.paste(b.convert('RGB'), (-x0, -y0))
    return out.resize(tuple(size), Image.LANCZOS)


def guide_image(chara, e):
    """目印: chara の上に、描く層の範囲（guide_poly）を、薄いピンク（下の線が読める濃さ）と、点線の枠で示す"""
    x0, y0, x1, y1 = e['ebox']; s = e['size'][0] / float(x1 - x0)
    g = chara.convert('RGBA')
    poly = e.get('guide_poly')
    if poly:
        pts = [((px - x0) * s, (py - y0) * s) for px, py in poly]
        ov = Image.new('RGBA', g.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        d.polygon(pts, fill=(255, 70, 160, 72))
        g.alpha_composite(ov)
        d = ImageDraw.Draw(g)
        for k in range(len(pts)):
            (ax, ay), (bx, by) = pts[k], pts[(k + 1) % len(pts)]
            n = max(1, int(math.hypot(bx - ax, by - ay) / 14))
            for j in range(0, n, 2):                                    # garis putus-putus
                t0, t1 = j / float(n), min(1.0, (j + 1) / float(n))
                d.line([(ax + (bx - ax) * t0, ay + (by - ay) * t0), (ax + (bx - ax) * t1, ay + (by - ay) * t1)], fill=(230, 0, 120, 255), width=3)
    return g.convert('RGB')


def font(size):
    for p in (r"C:\Windows\Fonts\meiryo.ttc", r"C:\Windows\Fonts\YuGothM.ttc", r"C:\Windows\Fonts\msgothic.ttc"):
        if os.path.isfile(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default()


def upscale2(srcs, tmp):
    """描かせた層の絵を、Real-ESRGAN で 2 倍に（upscale.py）。もう作ってあれば使う（前の hairlocks.py から移した。中身は同じ）"""
    os.makedirs(tmp, exist_ok=True)
    need = []
    for s in srcs:
        d = os.path.join(tmp, os.path.splitext(os.path.basename(s))[0] + '_2x.png')
        if not os.path.isfile(d) or os.path.getmtime(d) < os.path.getmtime(s):
            need.append(s)
    if need:
        r = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'upscale.py')] + need + ['--scale', '2', '--out', tmp, '--force'])
        if r.returncode:
            sys.exit('拡大に失敗しました')
    return {s: os.path.join(tmp, os.path.splitext(os.path.basename(s))[0] + '_2x.png') for s in srcs}


def premult_resize(img, size):
    pm = img.astype(np.float32).copy(); pm[..., :3] *= pm[..., 3:4] / 255
    o = cv2.resize(pm, size, interpolation=cv2.INTER_AREA if size[0] < img.shape[1] else cv2.INTER_LANCZOS4)
    a = np.maximum(o[..., 3:4], 1e-3) / 255
    o[..., :3] = np.clip(o[..., :3] / a, 0, 255); o[..., 3] = np.clip(o[..., 3], 0, 255)
    return o


def find_shift(img, ref, r=24):
    """描かせた層（img: RGBA float、ebox の大きさ）を、基準画像の同じ範囲（ref: RGB）に合わせる、ずれだけを探す（半分の大きさで）。
    描いた層の不透明な所のうち、基準画像と色が近い画素の割合が、いちばん多いずれ。倍率は変えない"""
    h, w = img.shape[:2]
    a = cv2.resize((img[..., 3] > 128).astype(np.float32), (w // 2, h // 2), interpolation=cv2.INTER_AREA) > 0.5
    c = cv2.resize(img[..., :3], (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    R = cv2.resize(ref.astype(np.float32), (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    best = (-1, 0, 0)
    for dy in range(-r // 2, r // 2 + 1):
        for dx in range(-r // 2, r // 2 + 1):
            M = np.float32([[1, 0, dx], [0, 1, dy]])
            a2 = cv2.warpAffine(a.astype(np.float32), M, (w // 2, h // 2)) > 0.5
            c2 = cv2.warpAffine(c, M, (w // 2, h // 2))
            same = a2 & (np.abs(c2 - R).max(-1) < 28)
            v = same.sum() / max(a2.sum(), 1) - 0.004 * (abs(dx) + abs(dy))
            if v > best[0]:
                best = (v, dx, dy)
    return best[1] * 2, best[2] * 2, best[0]


def auto_axis(a, x0, y0):
    """揺れの軸（書いていないとき）: 根元 = 上の端の行の、まん中。毛先 = いちばん下の画素"""
    ys, xs = np.where(a > 128)
    top = ys.min(); band = xs[ys < top + max(6, (ys.max() - top) * 0.04)]
    bot = ys.max(); bx = xs[ys > bot - 6]
    return [float(x0 + band.mean()), float(y0 + top)], [float(x0 + bx.mean()), float(y0 + bot)]


def clip_base_gaps(placed, bn, clump_names, opt, out):
    """前の土台（頭頂ベース）の、前髪のすき間からおでこへのぞく所を、透明にする（char.json の hair_base_clip_gaps。"format": 2 の初期値に入っている）。
    土台は、前髪の裏を埋めるための物なのに、おでこまで下りて描かれると、前髪の毛先どうしのすき間から、髪の色（紫など）がのぞき、
    おでこが髪の色に染まって見える（akuma。usagi は erase を 3 つ書いてしのいでいた）。
    やり方: 前の房（前髪・横髪）の無い所のうち、髪のシルエットの左右の幅の中で、下の端（顔の側）とつながる所 = おでこと、毛先どうしのすき間。
    そこを margin 画素ふくらませ、feather 画素ぼかして、土台から抜く。頭の外側（背景）は、幅の外なので、たどらない（頭頂の外周を削らない）。
    土台に erase を書いた層（usagi）は、"clip_gaps": true と書かない限り、しない（前と同じ）。"clip_gaps": false でも、しない"""
    img, bx0, by0, root, tip, be = placed[bn]
    cg = be.get('clip_gaps')
    if cg is False or (cg is None and be.get('erase')):
        print('  %-12s おでこのくり抜き: しない（%s）' % (bn, 'clip_gaps: false' if cg is False else 'erase を書いた層'))
        return
    margin, feather = int(opt.get('margin', 24)), float(opt.get('feather', 12))
    boxes = [(placed[n][1], placed[n][2], placed[n][1] + placed[n][0].shape[1], placed[n][2] + placed[n][0].shape[0]) for n in [bn] + clump_names]
    X0, Y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    X1, Y1 = max(b[2] for b in boxes), max(b[3] for b in boxes) + 40
    W, H = X1 - X0, Y1 - Y0
    base_a = np.zeros((H, W), np.float32); clump_a = np.zeros((H, W), np.float32)
    base_a[by0 - Y0:by0 - Y0 + img.shape[0], bx0 - X0:bx0 - X0 + img.shape[1]] = img[..., 3] / 255
    for n in clump_names:
        ci, cx0, cy0 = placed[n][0], placed[n][1], placed[n][2]
        sl = (slice(cy0 - Y0, cy0 - Y0 + ci.shape[0]), slice(cx0 - X0, cx0 - X0 + ci.shape[1]))
        clump_a[sl] = np.maximum(clump_a[sl], ci[..., 3] / 255)
    hair = (base_a > 0.5) | (clump_a > 0.5)
    in_span = np.zeros((H, W), bool)
    rows = np.where(hair.any(1))[0]
    last = None
    for y in range(H):
        if hair[y].any():
            xs = np.where(hair[y])[0]; last = (xs.min(), xs.max())
        if last is not None and y >= rows.min():
            in_span[y, last[0]:last[1] + 1] = True               # Perpanjang garis margin di bawah rambut hingga lebarnya sama dengan garis tepat di atasnya.
    free = ((clump_a <= 0.5) & in_span).astype(np.uint8)
    n_, lab = cv2.connectedComponents(free, connectivity=4)
    # Titik awal: Ruang selebar rambut di bawah tepi bawah alas (di sisi wajah). Dari situ ikuti tempat sebelumnya yang tidak ada jumbainya dan sambungkan ke tempat tersebut (dahi, celah antar ujung rambut)
    yb = int(np.where((base_a > 0.5).any(1))[0].max()) + 1
    low = np.unique(lab[yb:][free[yb:] > 0])
    fore = np.isin(lab, low[low > 0])
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * margin + 1,) * 2)
    cut = cv2.dilate(fore.astype(np.uint8), k).astype(np.float32)
    if feather > 0:
        cut = cv2.GaussianBlur(cut, (0, 0), feather)
    cut_b = cut[by0 - Y0:by0 - Y0 + img.shape[0], bx0 - X0:bx0 - X0 + img.shape[1]]
    a0 = img[..., 3].copy()
    img[..., 3] = a0 * (1 - cut_b)
    gone = int(((a0 > 128) & (img[..., 3] <= 128)).sum())
    print('  %-12s おでこのくり抜き: 前髪のすき間から、おでこへのぞく所を %d 画素 透明にした（margin %d・feather %.0f）' % (bn, gone, margin, feather))
    # Gambar konfirmasi: Kiri = sebelum dipotong, tengah = setelah dipotong, kanan = merah tempat pemotongan dilakukan (background berwarna hijau)
    def on_bg(a, rgb):
        return rgb * (a[..., None] / 255) + np.array([140, 200, 150], np.float32) * (1 - a[..., None] / 255)
    rgb = img[..., :3]                                              # Warnanya adalah warna tanpa opacity
    before, after = on_bg(a0, rgb), on_bg(img[..., 3], rgb)
    red = before.copy(); m_ = (a0 > 128) & (img[..., 3] <= 128); red[m_] = red[m_] * 0.4 + np.array([255, 0, 0]) * 0.6
    sheet = np.hstack([before, np.full((img.shape[0], 8, 3), 255.0), after, np.full((img.shape[0], 8, 3), 255.0), red])
    s_ = 1800.0 / sheet.shape[1]
    Image.fromarray(np.clip(sheet, 0, 255).astype(np.uint8)).resize((1800, int(sheet.shape[0] * s_)), Image.LANCZOS).save(os.path.join(out, '_layers_base_clip.png'))


def main():
    cfg_p = sys.argv[1]
    cfg = json.load(open(cfg_p, encoding='utf-8'))
    base_dir = os.path.dirname(os.path.abspath(cfg_p))
    out = os.path.join(base_dir, cfg.get('out', 'layers'))
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith('.png') and not f.startswith('_'):
            os.remove(os.path.join(out, f))
    sys.path.insert(0, HERE)
    base = Image.open(cfg['base']).convert('RGBA')
    baseA = np.asarray(base).astype(np.float32)
    bg = cfg.get('ref_bg', [157, 184, 160])
    man = {}
    placed = {}                                                  # Nama → (RGBA float, x, y, root, tip)
    sheet_rows = {}
    for part, layers in cfg['parts'].items():
        print('[%s]' % part)
        L = resolve(part, layers)
        srcs = [os.path.join(cfg['src'], e['id'] + '.png') for e in L if not e.get('mirror')]
        miss = [s for s in srcs if not os.path.isfile(s)]
        if miss:
            sys.exit('描かせた絵がありません（先に hairdraw.py draw を）: ' + ' '.join(miss))
        up = upscale2(srcs, os.path.join(out, '_2x'))
        for e in L:
            if e.get('mirror'):
                continue
            x0, y0, x1, y1 = e['ebox']; w, h = x1 - x0, y1 - y0
            g = np.asarray(Image.open(up[os.path.join(cfg['src'], e['id'] + '.png')]).convert('RGBA')).astype(np.float32)
            img = premult_resize(g, (w, h))
            dx = dy = 0
            if e.get('align', True):
                ref = np.asarray(crop_base(base, e['ebox'], (w, h), bg)).astype(np.float32)
                dx, dy, v = find_shift(img, ref, int(e.get("align_r", 24)))
                print('  %-12s %s  ずれ %+d,%+d（色が合う割合 %.2f）' % (e['name'], e['id'], dx, dy, v))
            if dx or dy:
                img = cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (w, h))
            # "patch_base": [{"poly": [[x, y], ...], "feather": pixel, "white": 230, "white_grow": 9, "inpaint_r": 9, "shift": [dx, dy], "ring_px": 0}] (3x koordinat lukisan. Kalau tidak ditulis, tidak akan berfungsi):
            # Ganti area tersebut dengan gambar gambar referensi (00_base_3x) (pada gambar yang Anda gambar, akar dan garis tepi ikat rambut telah memudar dan hilang).
            # Objek putih yang bukan rambut (wajah putih dari jepit dan garis luarnya. Area yang lebih terang dari putih digelembungkan oleh piksel white_grow) diisi dengan warna rambut di sekitarnya.
            #(Rambut berlanjut ke bagian belakang jepit rambut. Biaya pemasangan). Untuk lapisan cermin, ini bekerja dalam bentuk terbalik.
            for pb in e.get('patch_base') or []:
                mk = np.zeros((h, w), np.uint8)
                cv2.fillPoly(mk, [np.round(np.array(pb['poly'], np.float32) - [x0, y0]).astype(np.int32)], 255, lineType=cv2.LINE_AA)
                mf = mk.astype(np.float32) / 255
                if float(pb.get('feather', 2)) > 0:
                    mf = cv2.GaussianBlur(mf, (0, 0), float(pb.get('feather', 2)))
                bc = np.asarray(crop_base(base, e['ebox'], (w, h), bg)).astype(np.float32)
                ba = np.zeros((h, w), np.float32)
                bA = np.asarray(base)[..., 3].astype(np.float32)
                yy0, xx0 = max(0, y0), max(0, x0)
                ba[yy0 - y0:min(bA.shape[0], y1) - y0, xx0 - x0:min(bA.shape[1], x1) - x0] = bA[yy0:min(bA.shape[0], y1), xx0:min(bA.shape[1], x1)] / 255
                # Isikan semua benda berwarna putih, termasuk yang berada di luar area (jika hanya mengisi area saja maka warna putih akan mengalir dari putih tepat di luar area ke area yang Anda isi).
                # Jangan gunakan latar belakang (bagian transparan dari gambar referensi) sebagai petunjuk warna isian.
                wht = (bc.min(-1) > float(pb.get('white', 230))) & (ba > 0.5)
                # Hanya wajah putih besar (wajah jepit rambut). Cahaya putih tipis pada tepi outline tidak dapat disisipkan pada benda berwarna putih (jika disisipkan maka outline menjadi bergerigi dan terkelupas)
                nW, lW, sW, _ = cv2.connectedComponentsWithStats(wht.astype(np.uint8), connectivity=4)
                wht = np.isin(lW, [k for k in range(1, nW) if sW[k, cv2.CC_STAT_AREA] >= int(pb.get('white_area', 1500))])
                if int(pb.get('ring_px', 0)) > 0:
                    # ring_px (0 jika tidak ditulis): Garis gelap di sekitar permukaan putih (tepi jepit rambut) juga terisi (hingga piksel ini).
                    # Jika tidak dimasukkan, warna ungu di sekitar tepinya akan mengalir ke tempat Anda menguburnya, dan jika jepit rambut bergerak sedikit, gumpalan ungu akan terlihat di sekitarnya.
                    rk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(pb['ring_px']) + 1,) * 2)
                    lumb = bc @ np.array([0.299, 0.587, 0.114], np.float32)
                    wht = wht | ((cv2.dilate(wht.astype(np.uint8), rk) > 0) & (lumb < float(pb.get('ring_lum', 160))) & (ba > 0.5))
                wht = cv2.dilate(wht.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(pb.get('white_grow', 9)) + 1,) * 2)) > 0
                fill = cv2.inpaint(np.clip(bc, 0, 255).astype(np.uint8), (wht | (ba < 0.5)).astype(np.uint8), int(pb.get('inpaint_r', 9)), cv2.INPAINT_TELEA).astype(np.float32)
                bc = np.where(wht[..., None], fill, bc); ba = np.where(wht, 1.0, ba)
                if pb.get('shift'):
                    # shift: [dx, dy] (0 jika tidak ditulis): Menggeser gambar dari gambar referensi yang akan disalin (sejajarkan persis dengan garis gambar yang digambar pada sambungannya)
                    Ms = np.float32([[1, 0, float(pb['shift'][0])], [0, 1, float(pb['shift'][1])]])
                    bc = cv2.warpAffine(bc, Ms, (w, h), borderMode=cv2.BORDER_REPLICATE); ba = cv2.warpAffine(ba, Ms, (w, h))
                # Dalam rentang tersebut, ganti gambar yang digambar dengan gambar gambar standar (jangan tumpang tindih. Bagian dasar gambar yang sudah pudar tidak akan tersisa)
                pa = ba * mf
                na = pa + img[..., 3] / 255 * (1 - mf)
                img[..., :3] = np.where(na[..., None] > 1e-4, (bc * pa[..., None] + img[..., :3] * (img[..., 3:4] / 255) * (1 - mf[..., None])) / np.maximum(na[..., None], 1e-4), img[..., :3])
                img[..., 3] = na * 255
            # "erase": [{"poly": [[x, y], ...], "feather": pixel}] (koordinat gambar 3x. Jangan dihapus kecuali tertulis): Membuat area lapisan yang digambar menjadi transparan
            #(Mengintip dari jepit rambut, menambahkan akar, dll.) Untuk lapisan cermin, kerjanya dalam bentuk terbalik.
            for er in e.get('erase') or []:
                mk = np.zeros((h, w), np.uint8)
                cv2.fillPoly(mk, [np.round(np.array(er['poly'], np.float32) - [x0, y0]).astype(np.int32)], 255, lineType=cv2.LINE_AA)
                mf = mk.astype(np.float32) / 255
                if er.get('feather', 8) > 0:
                    mf = cv2.GaussianBlur(mf, (0, 0), float(er.get('feather', 8)))
                img[..., 3] *= 1 - mf
            # "trim_top": {"px": piksel, "feather": piksel, "x": [x0, x1]} (kecuali tertulis): Untuk setiap kolom, turunkan tepi atas sebesar px (ke dalam sepanjang kebulatan bentuk).
            # Piksel bulu di tepi atas secara bertahap menjadi transparan. Mencegah tepi atas pangkal (belakang kepala) mengintip keluar dari atas pangkal ubun-ubun kepala dalam garis ganda bila melihat ke bawah.
            tt = e.get('trim_top')
            if tt:
                a_ = img[..., 3]; px_, fe_ = float(tt.get('px', 50)), max(1.0, float(tt.get('feather', 20)))
                xr_ = tt.get('x', [x0, x1])
                yy_ = np.arange(h, dtype=np.float32)[:, None]
                top_ = np.where((a_ > 128).any(0), np.argmax(a_ > 128, axis=0), h).astype(np.float32)[None, :]
                ramp_ = np.clip((yy_ - (top_ + px_)) / fe_, 0, 1)
                cols_ = (np.arange(w) + x0 >= xr_[0]) & (np.arange(w) + x0 < xr_[1])
                img[..., 3] = np.where(cols_[None, :], a_ * ramp_, a_)
            if not (img[..., 3] > 128).any():
                sys.exit('%s: 描かせた絵に、不透明な所がありません' % e['name'])
            root, tip = auto_axis(img[..., 3], x0, y0)
            root = [float(v) for v in e['root']] if e.get('root') else root
            tip = [float(v) for v in e['tip']] if e.get('tip') else tip
            placed[e['name']] = (img, x0, y0, root, tip, e)
        for e in L:
            if not e.get('mirror'):
                continue
            src = placed.get(e['mirror']['of'])
            if not src:
                sys.exit('%s: mirror の of（%s）が、ありません（mirror でない、同じ部分の層の名前を書きます）' % (e['name'], e['mirror']['of']))
            img, x0, y0, root, tip, se = src
            ax = float(e['mirror'].get('axis', cfg['center_x']))
            w = img.shape[1]
            nx0 = int(round(2 * ax - (x0 + w)))                     # Piksel x → 2・sumbu − x − 1. Ujung kiri adalah 2・sumbu − (x0 + w)
            mi = img[:, ::-1].copy()
            mr = [2 * ax - root[0], root[1]]; mt = [2 * ax - tip[0], tip[1]]
            ee = dict(se, **{k: v for k, v in e.items() if k not in ('mirror',)}); ee['id'] = se['id'] + '_m'
            placed[e['name']] = (mi, nx0, y0, e.get('root') or mr, e.get('tip') or mt, ee)
            print('  %-12s %s を、x=%.0f で左右に返した' % (e['name'], e['mirror']['of'], ax))
        # Urutan susun: z, jika sama, urutan penulisannya
        names = [e['name'] for e in sorted(L, key=lambda e: (e['z'], e['order']))]
        bases = [n for n in names if placed[n][5].get('role') == 'base']
        if len(bases) > 1:
            sys.exit('%s: role "base" の層は、1 つだけにします（%s）' % (part, '・'.join(bases)))
        if part == 'front' and bases and isinstance(cfg.get('base_clip_gaps'), dict):
            clip_base_gaps(placed, bases[0], [n for n in names if n not in bases], cfg['base_clip_gaps'], out)
        ents = []
        for n in names:
            img, x0, y0, root, tip, e = placed[n]
            a = img[..., 3]
            ys, xs = np.where(a > 2)
            cx0, cy0, cx1, cy1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
            fn = e['id'] + '.png'
            Image.fromarray(np.clip(img[cy0:cy1, cx0:cx1], 0, 255).astype(np.uint8)).save(os.path.join(out, fn))
            ent = {'name': n, 'file': fn, 'x': int(x0 + cx0), 'y': int(y0 + cy0)}
            if e.get('role') == 'base':
                if part == 'front':
                    man['front_base'] = ent
                else:
                    man['back_cap'] = dict(ent, name='後頭部')        # Basis belakang adalah "oksiput" (masukkan model dengan nama ini saat mengekspor)
                continue
            ent.update({'g': e.get('g', 'back' if part == 'back' else 'side'), 'root': [round(v, 2) for v in root], 'tip': [round(v, 2) for v in tip], 'd': 0.0})
            if isinstance(e.get('wrap'), (int, float)):
                ent['wrap'] = float(e['wrap'])                       # HairWrap untuk setiap jumbai (jika tidak ditentukan, hairWrap model)
            ents.append(ent)
        man[part] = ents
        sheet_rows[part] = names
        print('  重ね順（奥 → 手前）: %s' % ' → '.join(names))
    json.dump(man, open(os.path.join(out, 'hair_locks.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # Gambar konfirmasi: Setiap lapisan (nama, z, g, sumbu gemetar)
    f = font(26)
    for part, names in sheet_rows.items():
        tiles = []
        for n in names:
            img, x0, y0, root, tip, e = placed[n]
            t = np.full(img.shape[:3][:2] + (3,), bg, np.float32)
            al = img[..., 3:4] / 255; t = img[..., :3] * al + t * (1 - al)
            im = Image.fromarray(t.astype(np.uint8)); d = ImageDraw.Draw(im)
            if e.get('role') != 'base':
                r = (root[0] - x0, root[1] - y0); p = (tip[0] - x0, tip[1] - y0)
                d.line([r, p], fill=(230, 0, 0), width=6); d.ellipse([r[0] - 12, r[1] - 12, r[0] + 12, r[1] + 12], fill=(230, 0, 0))
            s = 360.0 / max(im.size); im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
            tile = Image.new('RGB', (380, 430), (255, 255, 255)); tile.paste(im, ((380 - im.width) // 2, 60))
            ImageDraw.Draw(tile).text((8, 6), '%s\nz %s  %s' % (n, e.get('z'), 'base' if e.get('role') == 'base' else e.get('g')), fill=(0, 0, 0), font=f)
            tiles.append(np.asarray(tile))
        Image.fromarray(np.hstack(tiles)).save(os.path.join(out, '_layers_sheet_%s.png' % part))
    # Gambar yang tumpang tindih: Belakang (belakang → depan) → depan (belakang → depan) di atas warna latar belakang. Sejajarkan dengan rambut di sekitar gambar referensi
    H, W = baseA.shape[:2]
    comp = np.zeros((H, W, 4), np.float32)
    for part in ('back', 'front'):
        for n in sheet_rows.get(part, []):
            img, x0, y0, *_ = placed[n]
            h, w = img.shape[:2]
            sx0, sy0 = max(0, -x0), max(0, -y0); dx0, dy0 = max(0, x0), max(0, y0)
            dx1, dy1 = min(W, x0 + w), min(H, y0 + h)
            if dx1 <= dx0 or dy1 <= dy0:
                continue
            s_ = img[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0]; a = s_[..., 3:4] / 255
            comp[dy0:dy1, dx0:dx1, :3] = s_[..., :3] * a + comp[dy0:dy1, dx0:dx1, :3] * (1 - a)
            comp[dy0:dy1, dx0:dx1, 3:4] = np.maximum(comp[dy0:dy1, dx0:dx1, 3:4], s_[..., 3:4])
    ys, xs = np.where(comp[..., 3] > 8)
    bx = [max(0, xs.min() - 60), max(0, ys.min() - 60), min(W, xs.max() + 60), min(H, ys.max() + 60)]
    def on_bg(A):
        a = A[..., 3:4] / 255
        return A[..., :3] * a + np.array(bg, np.float32) * (1 - a)
    left = on_bg(baseA)[bx[1]:bx[3], bx[0]:bx[2]]; mid = on_bg(comp)[bx[1]:bx[3], bx[0]:bx[2]]
    diff = np.clip(np.abs(left - mid).max(-1, keepdims=True) * 2, 0, 255).repeat(3, -1)
    sh = Image.fromarray(np.hstack([left, mid, diff]).astype(np.uint8))
    if sh.width > 3600:
        sh = sh.resize((3600, int(sh.height * 3600 / sh.width)), Image.LANCZOS)
    sh.save(os.path.join(out, '_layers_overlay.png'))
    print('->', os.path.join(out, 'hair_locks.json'))
    print('確認の絵:', os.path.join(out, '_layers_sheet_<部分>.png'), os.path.join(out, '_layers_overlay.png'))


if __name__ == '__main__':
    main()
