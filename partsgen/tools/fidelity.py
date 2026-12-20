# -*- coding: utf-8 -*-
"""Susun gambar asli, gambar referensi (00_base), dan wajah model yang dibuat secara berdampingan dengan ukuran yang sama (untuk melihat apakah menyerupai gambar aslinya).

  fidelity.py <作業フォルダ> <char.json> [nama model | kunci | penuh]

Keluaran: <作業フォルダ>/_check/fidelity.png
  Atas: Seluruh kepala (gambar asli | 00_base | depan model). Saat Anda menulis kunci, alih-alih model, ide visual kunci rambut (hair/src/key_*.png)
  Baris bawah: Pembesaran area mata, hidung, dan mulut

Item di char.json (berfungsi tanpa keduanya, tetapi untuk karakter baru, tulis keduanya di tahap 1. Jika Anda membuat rasio tinggi dan lebar sama, keduanya akan sejajar dengan ukuran yang sama):
  "src_face_box": [x0, y0, x1, y1] Kisaran kepala (termasuk rambut dan aksesoris rambut) pada gambar asli (src.png).
                                      Jika gambar aslinya adalah gambar setting (gambar seluruh badan atau punggung), tulislah area wajah yang close-up. Jika tidak, gambaran keseluruhannya
                                      (Pada saat itu, "mata, hidung, dan mulut yang diperbesar" dari gambar asli tidak akan muncul.)
  "base_face_box": [x0, y0, x1, y1] Rentang kepala dalam 00_base (1024×1536). Jika tidak, dari build.seed_head dan hair.head_r,
                                      Jika Anda tidak memilikinya, tentukan dari bagian atas gambar (seed_head dan head_r di template adalah nilai karakter model, jadi
                                      Pada tahap 1, Anda pintar)
Jika rentangnya tidak tertulis, tunjukkanlah (buatlah gambar seperti sebelumnya).

Bila menulis lengkap, bandingkan kepala dan badan (_check/fidelity_full.png): Gambar asli (posisi sampel diberikan ke 00f. Jika bukan 2:3, akan ada margin), gambar referensi seluruh badan 00f,
Susunlah dua gambar yang tumpang tindih menggunakan koordinat 1024 x 1536 yang sama. 00f memungkinkan Anda menggambar karakter dengan posisi dan ukuran yang sama dengan sampel, jadi jika tidak aktif, kepala dan badannya akan berubah.
  "src_head_y": [Bagian atas rambut, ujung dagu] y pada gambar aslinya (src.png). Saat Anda menulis, gambarlah garis merah untuk setiap kepala untuk memperlihatkan kepala dan badan gambar aslinya.
  "full_head_y": [Bagian atas rambut, ujung dagu] y di 00f_full.png (1024×1536). Saat menulis, gambarlah skala biru untuk setiap kepala 00f dan gambar kepala dan badan 00f.
                                          (Jika Anda menggambar ulang, tulis ulang. Jangan sertakan telinga anjing atau ahoge dalam kedua kasus tersebut. Bacalah menggunakan skala grid.py.)

Pemeriksaan (audit/pengambilan gambar) untuk melihat apakah lukisan sudah roboh akan tetap lolos meskipun berbeda dengan gambar aslinya. Lihatlah gambar ini dan jawablah pertanyaan di bawah ini satu per satu."""
import sys, os, json, subprocess, shutil
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
CELL = 900
CHECKLIST = [
    "鼻: 形・大きさ・色（元に無い白い点や影が付いていないか）",
    "髪の色: 明るさと色合い（黒が茶色になっていないか、など）。ハイライトの色",
    "前髪の形: 毛先のそろい方（ぱっつん／とがった房）、すき間、分け目の位置",
    "横髪・後ろ髪の長さと外形。結んだ髪・アホ毛・おくれ毛",
    "瞳: 色、濃淡の向き、瞳孔と光の形、描き込みの量",
    "まつげ・二重・眉: 太さ、色、はねの向き",
    "顔の輪郭と、目・鼻・口の位置の比率（目の大きさ、目と目の間、あごの長さ）",
    "肌の色、頬の赤み、ほくろ等の印の位置（左右を取り違えていないか）",
    "髪飾りの形・色・位置",
    "服の色と模様（えり、リボン、編み目など）",
]


def font(size):
    for p in (r"C:\Windows\Fonts\meiryo.ttc", r"C:\Windows\Fonts\YuGothM.ttc", r"C:\Windows\Fonts\msgothic.ttc"):
        if os.path.isfile(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default()


def on_white(im):
    im = im.convert("RGBA")
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
    return Image.alpha_composite(bg, im).convert("RGB")


def crop_box(im, box):
    """絵の外へ出る範囲は白で埋めて切り出す。"""
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    out = Image.new("RGB", (x1 - x0, y1 - y0), (255, 255, 255))
    out.paste(im, (-x0, -y0))
    return out


def fit(im, cell=CELL):
    """縦横比を保って、cell×cell の白いコマに収める。"""
    s = min(cell / im.width, cell / im.height)
    r = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    out = Image.new("RGB", (cell, cell), (255, 255, 255))
    out.paste(r, ((cell - r.width) // 2, (cell - r.height) // 2))
    return out


def face_zoom(head):
    """頭の切り出しから、目・鼻・口のあたり（横 18〜82%、縦 42〜88%）を取り出す。"""
    w, h = head.size
    return head.crop((round(w * 0.18), round(h * 0.42), round(w * 0.82), round(h * 0.88)))


def figure_rows(im, bg):
    """キャラの縦の範囲（一番上の行, 一番下の行）。bg が None なら不透明な所、色なら背景との差の大きい所"""
    import numpy as np
    a = np.asarray(im.convert("RGBA")).astype(np.int16)
    m = (a[..., 3] > 128) if bg is None else ((np.abs(a[..., :3] - np.array(bg)).max(axis=2) > 40) & (a[..., 3] > 128))
    ys = np.where(m.sum(axis=1) > max(2, im.width // 400))[0]
    return (int(ys[0]), int(ys[-1])) if len(ys) else (0, im.height - 1)


def full_sheet(work, conf):
    """頭身の見比べ（fidelity full）。返す: 出力のパス"""
    import fullref
    srcp = os.path.join(work, "src.png"); fp = os.path.join(work, "00f_full.png")
    for q in (srcp, fp):
        if not os.path.isfile(q):
            sys.exit("絵がありません: " + q)
    src = Image.open(srcp); full = Image.open(fp).convert("RGBA")
    bg = fullref.bg_color(src)
    pad = conf.get("full_pad")
    pad = fullref.needs_pad(*src.size) if pad is None else bool(pad)
    ref, (ox, oy) = fullref.pad_to(src) if pad else (src.convert("RGBA"), (0, 0))
    W, H = full.size
    k = H / float(ref.height)                                   # Contoh → koordinat 00f
    ref = on_white(ref).resize((max(1, round(ref.width * k)), H), Image.LANCZOS)
    ref_c = Image.new("RGB", (W, H), (255, 255, 255)); ref_c.paste(ref, ((W - ref.width) // 2, 0))
    dx = (W - ref.width) / 2.0
    fw = on_white(full)
    top0, bot0 = figure_rows(src, bg); top1, bot1 = figure_rows(full, None)
    st, sb = oy * k + top0 * k, oy * k + bot0 * k             # Bagian atas dan bawah karakter pada gambar asli (koordinat 00f)
    over = Image.blend(ref_c, fw, 0.5)
    panels = [("元の絵（00f に渡した見本の位置）", ref_c), ("全身の基準画像 00f", fw), ("重ねた絵（ずれ = 大きさ・位置の違い）", over)]
    pad_px = 46; gap = 12; f = font(26)
    S = Image.new("RGB", (3 * W + 4 * gap, H + pad_px + gap), (255, 255, 255)); dr = ImageDraw.Draw(S)
    lines = []
    sh = conf.get("src_head_y"); fh = conf.get("full_head_y")
    if sh:
        t, u = oy * k + sh[0] * k, (sh[1] - sh[0]) * k
        y = t
        while y <= H:
            lines.append(y); y += u
    for i, (label, im) in enumerate(panels):
        x = gap + i * (W + gap)
        dr.text((x + 4, 6), label, fill=(0, 0, 0), font=f)
        S.paste(im, (x, pad_px))
        for y in (st, sb):
            dr.line([(x, pad_px + y), (x + W, pad_px + y)], fill=(40, 90, 230), width=2)
        for j, y in enumerate(lines):
            dr.line([(x, pad_px + y), (x + W, pad_px + y)], fill=(220, 0, 0), width=2)
            if i == 0:
                dr.text((x + 6, pad_px + y + 2), str(j), fill=(220, 0, 0), font=f)
        if i == 1 and fh:
            u1 = float(fh[1] - fh[0]); y = float(fh[0]); j = 0
            while y <= H:
                dr.line([(x + W - 60, pad_px + y), (x + W, pad_px + y)], fill=(0, 120, 255), width=5)
                dr.text((x + W - 90, pad_px + y + 2), str(j), fill=(0, 120, 255), font=f)
                y += u1; j += 1
    os.makedirs(os.path.join(work, "_check"), exist_ok=True)
    outp = os.path.join(work, "_check", "fidelity_full.png")
    S.save(outp)
    print(outp, S.size)
    print("キャラの縦の範囲（00f の座標・耳の先から足の先）: 元の絵 %d〜%d（高さ %d）・00f %d〜%d（高さ %d。元の絵の %.0f%%）"
          % (st, sb, sb - st, top1, bot1, bot1 - top1, 100.0 * (bot1 - top1) / max(1.0, sb - st)))
    if sh:
        print("元の絵の頭身: %.1f（髪のてっぺん %d・あご先 %d・足の先 %d。src.png の座標。赤い線が頭 1 つごと）"
              % ((bot0 - sh[0]) / float(sh[1] - sh[0]), sh[0], sh[1], bot0))
    else:
        print("注意: char.json に src_head_y（元の絵の [髪のてっぺん, あご先]）がありません。頭 1 つごとの線は引いていません")
    if fh:
        print("00f の頭身: %.1f（髪のてっぺん %d・あご先 %d・足の先 %d。青い目盛り）" % ((bot1 - fh[0]) / float(fh[1] - fh[0]), fh[0], fh[1], bot1))
    else:
        print("00f の頭身は、char.json に full_head_y（00f の [髪のてっぺん, あご先]）を書くと出ます")
    print("見ること: 重ねた絵で、頭・首輪や襟・すそ・ひざ・足の先の高さが、元の絵と合っているか。ポーズ・服のしわ・塗りの密度が、元の絵から落ちていないか")
    return outp


def eye_deltas(a, b):
    """顔の左右端・あごを基準に、画面左・右の瞳のずれを顔幅比で返す。"""
    def normalized(points):
        left, right, chin = points["face"]
        if right <= left:
            raise ValueError("顔の左端・右端を確認してください")
        return [((x - left) / (right - left), (y - chin) / (right - left))
                for x, y in (points["L"], points["R"])]
    return [[round(100 * (x - u), 2), round(100 * (y - v), 2)]
            for (u, v), (x, y) in zip(normalized(a), normalized(b))]


def eye_sheet(work, conf):
    marks = (conf.get("creation") or {}).get("landmarks") or {}
    previous = None
    rows = []
    lines = []
    for stem in ("src", "00f_full", "00_base", "01_base_nohair"):
        path = os.path.join(work, stem + ".png")
        if not os.path.isfile(path):
            continue
        im = on_white(Image.open(path))
        draw = ImageDraw.Draw(im)
        points = marks.get(stem)
        if points:
            left, right, chin = points["face"]
            draw.line((left, chin, right, chin), fill="blue", width=2)
            for side in ("L", "R"):
                x, y = points[side]
                draw.ellipse((x-5, y-5, x+5, y+5), outline="red", width=2)
            if previous:
                key, before = previous
                lines.append([key, stem, eye_deltas(before, points)])
            previous = stem, points
        if stem == "01_base_nohair":
            manifest = os.path.join(work, "face", "manifest.json")
            if os.path.isfile(manifest):
                with open(manifest, encoding="utf-8") as f:
                    notes = json.load(f)["notes"]
                detected = {}
                for side in ("L", "R"):
                    e = notes["eye_" + side]
                    box = e["box"]
                    dx, dy = e["iris_circle_in_box"][:2]
                    x = (box[0]+dx if side == "L" else box[2]-dx) / 3
                    y = (box[1]+dy) / 3
                    detected[side] = [x, y]
                    draw.rectangle([v/3 for v in box], outline="green", width=2)
                    draw.ellipse((x-3, y-3, x+3, y+3), fill="green")
                if points:
                    detected["face"] = points["face"]
                    lines.append([stem, "face", eye_deltas(points, detected)])
        if points:
            width = right - left
            im = im.crop((left-.1*width, chin-1.2*width, right+.1*width, chin))
        rows.append((stem, im))
    sheet = Image.new("RGB", (len(rows)*CELL, CELL+35), "white")
    for i, (name, im) in enumerate(rows):
        ImageDraw.Draw(sheet).text((i*CELL, 2), name, fill="black", font=font(24))
        sheet.paste(fit(im), (i*CELL, 35))
    out = os.path.join(work, "_check")
    os.makedirs(out, exist_ok=True)
    sheet.save(os.path.join(out, "eyes.png"))
    with open(os.path.join(out, "eyes.json"), "w", encoding="utf-8") as f:
        json.dump({"points": marks, "delta_percent_LR": lines}, f, indent=1)
    for before, after, delta in lines:
        for side, (dx, dy) in zip(("左", "右"), delta):
            if abs(dx) < 1 and abs(dy) < 1:
                continue
            if after == "face":
                print(f"画面{side}の瞳: 検出枠と虹彩中心を確認。ずれがあれば eyeL / eyeR を調整して PY face をやり直す")
            else:
                horizontal = ("左" if dx > 0 else "右") + f"へ顔幅の{abs(dx)}%" if abs(dx) >= 1 else ""
                vertical = ("上" if dy > 0 else "下") + f"へ顔幅の{abs(dy)}%" if abs(dy) >= 1 else ""
                print(f"{before} → {after} が同じ正面・同じ視線なら修正候補: "
                      f'--correct "画面{side}の瞳中心を{horizontal} {vertical}戻す。目の形を維持"')
    print("目の比較 _check/eyes.png。顔幅比 % [画面左, 右] 各 [横, 縦]:", lines or "比較点未指定。目視確認")


def main():
    work, cfgp = sys.argv[1], sys.argv[2]
    model = sys.argv[3] if len(sys.argv) > 3 else ""
    conf = json.load(open(cfgp, encoding="utf-8")) if os.path.isfile(cfgp) else {}
    if model == "full":
        full_sheet(work, conf)
        return
    panels = []

    srcp = os.path.join(work, "src.png")
    if not os.path.isfile(srcp):
        sys.exit("元の絵がありません: " + srcp)
    if conf.get("creation"):
        eye_sheet(work, conf)
    src = on_white(Image.open(srcp))
    notes = []                                  # Catatan bila rentang kepala tidak digambar (buatlah gambar seperti sebelumnya)
    if conf.get("src_face_box"):
        panels.append(("元の絵", crop_box(src, conf["src_face_box"])))
    else:
        panels.append(("元の絵（全体。char.json に src_face_box を書くと頭だけになる）", src))
        notes.append("char.json に src_face_box がありません。元の絵は全体のまま並べ、目鼻口の拡大は出しません"
                     "（src.png の中の、頭 = 髪・髪飾りまで入る範囲を [x0, y0, x1, y1] で書く）")

    basep = os.path.join(work, "00_base.png")
    if os.path.isfile(basep):
        base = on_white(Image.open(basep))
        bb = conf.get("base_face_box")
        if not bb:
            seed = (conf.get("build") or {}).get("seed_head"); r = (conf.get("hair") or {}).get("head_r")
            if seed and r:                      # Keduanya 3 kali lipat nilai pada gambar
                cx, cy, r = seed[0] / 3.0, seed[1] / 3.0, r / 3.0
                bb = [cx - 1.75 * r, cy - 1.5 * r, cx + 1.75 * r, cy + 2.1 * r]
                notes.append("char.json に base_face_box がありません。00_base の頭は、build.seed_head と hair.head_r から決めた範囲で切り出しました"
                             "（ひな形のままなら、手本のキャラの値です。頭が切れていたら、00_base.png の中の頭の範囲を base_face_box に書く）")
            else:
                bb = [base.width * 0.15, 0, base.width * 0.85, base.width * 0.70]
                notes.append("char.json に base_face_box がありません。00_base の頭は、絵の上のほうを切り出しました（頭が切れていたら、base_face_box を書く）")
        panels.append(("基準画像 00_base", crop_box(base, bb)))

    if model == "key":
        # Draf visual kunci untuk rambut (Kunci HD menggambar rambut/src/key_*.png. Gambar area yang dipotong di sekitar kepala 00_base)
        import glob
        for kp in sorted(glob.glob(os.path.join(work, "hair", "src", "key_*.png"))):
            panels.append(("髪のキービジュアル " + os.path.basename(kp)[:-4], on_white(Image.open(kp))))
        if len(panels) < 3:
            print("キービジュアルの案がありません（HD key を先に走らせる）")
    elif model and os.path.isfile(os.path.join(HERE, "..", "..", "models", model, "model.json")):
        tmp = os.path.join(work, "_check", "_fid")
        pose = "front=hair=1&yaw=0&zoom=1.3&cx=1500&cy=640&sim=4"
        rc = subprocess.run([sys.executable, "-I", os.path.join(HERE, "regress.py"), "shoot", model, tmp, "--poses", pose, "--size", "1100"],
                            capture_output=True).returncode
        shot = os.path.join(tmp, "front.png")
        if rc == 0 and os.path.isfile(shot):
            panels.append(("モデル（正面）", Image.open(shot).convert("RGB").copy()))
        else:
            print("モデルの撮影に失敗しました（元の絵と 00_base だけ並べます）")
        shutil.rmtree(tmp, ignore_errors=True)

    n = len(panels); pad = 46; f = font(26)
    S = Image.new("RGB", (n * CELL + (n + 1) * 12, 2 * (CELL + pad) + 12), (255, 255, 255)); dr = ImageDraw.Draw(S)
    for i, (label, im) in enumerate(panels):
        x = 12 + i * (CELL + 12)
        dr.text((x + 4, 6), label, fill=(0, 0, 0), font=f)
        S.paste(fit(im), (x, pad))
        if i == 0 and not conf.get("src_face_box"):
            continue                                        # Jika Anda hanya memiliki seluruh gambar aslinya, jangan diperbesar.
        dr.text((x + 4, pad + CELL + 6), label + " ・目鼻口の拡大", fill=(0, 0, 0), font=f)
        S.paste(fit(face_zoom(im)), (x, 2 * pad + CELL))
    os.makedirs(os.path.join(work, "_check"), exist_ok=True)
    outp = os.path.join(work, "_check", "fidelity.png")
    S.save(outp)
    print(outp, S.size)
    for t in notes:
        print("注意: " + t)
    print("この絵を見て、元の絵との違いを、次の項目ごとに言葉で答える（「同じ」「違う: どこがどう違うか」）。違いは、直すか、ユーザーに見せて判断してもらう:")
    for i, c in enumerate(CHECKLIST, 1):
        print("  %2d. %s" % (i, c))


if __name__ == "__main__":
    main()
