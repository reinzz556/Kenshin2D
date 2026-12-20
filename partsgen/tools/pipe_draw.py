# -*- coding: utf-8 -*-
"""pipeline.py の、絵を描かせる・取り込む（draw・prep・ingest・try）と、描かせるときに渡す見本の絵。
リファクタリング C5 で pipeline.py から分けた（式は前と同じ）。使い方は pipeline.py の先頭"""
import sys, os, json, glob, shutil, subprocess, threading, time
from pipe_common import HERE, PARTSGEN, ROOT, PY, JOBS, SQUARE, MODEL_ENV, MODEL_ENV_RAW, KEY_PROMPTS, prompt_path, setup, run, need
import kenv, genlib, fullref
import reference_plan
from charfmt import with_defaults, unknown_keys, style_defaults


# ---------------------------------------------------------------- draw
# Cara mencari Codex, memulai, menyimpan dan import gambar sebelumnya, dll sama dengan hairdraw.py (genlib.py)


def eye_ref(o):
    """瞳の差分を描かせるときの見本: 髪なしの絵の片目を大きく切り出す（char.json の eyeL.box は 3 倍の絵での座標）"""
    from PIL import Image
    dst = os.path.join(o.work, "_eye_ref.png")
    box = (o.conf.get("eyeL") or {}).get("box")
    if not box:
        sys.exit("char.json に eyeL.box がありません（瞳の差分は、目の箱を決めた後に描かせます）")
    big = os.path.join(o.work, "01_base_nohair_3x.png")
    if os.path.isfile(big):
        im = Image.open(big).convert("RGB").crop(tuple(box))
    else:
        im = Image.open(os.path.join(o.work, "01_base_nohair.png")).convert("RGB")
        im = im.crop(tuple(int(round(v / 3)) for v in box)).resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS)
    s = 1040.0 / im.width
    im.resize((1040, int(round(im.height * s))), Image.LANCZOS).save(dst)


def eyec_ref(o):
    """閉じた目・片目の涙・目のキーの形のシートを描かせるときの見本: 髪なしの絵の、画面左の目のまわりを、横 3:縦 2 で切り出して 1536×1024 にする
    （大きさは char.json の eyec_ref_scale = 目の箱の幅の何倍か。"format": 2 の初期値は 1.4（上まつげのはねが、上のふちに触れないように）。位置は eyec_ref_shift = [dx, dy]。既定は、瞳の中心がまん中）。
    描かせる絵は、この見本と同じキャンバス・同じ位置に描かせる。切り出した範囲は _eyec_ref.json に残し、build2.py が、
    その範囲へ縮めて置く（画面右の目へは、左右を返して置く）。位置を合わせて小さく描かせるより、ずれが小さい"""
    from PIL import Image
    box = (o.conf.get("eyeL") or {}).get("box")
    man = os.path.join(o.work, "face", "manifest.json")
    if not box or not os.path.isfile(man):
        sys.exit("目の箱（char.json の eyeL.box）と face/manifest.json が要ります（PY face の後に描かせます）")
    notes = json.load(open(man, encoding="utf-8"))["notes"]
    e = notes["eye_L"]
    cx, cy = e["box"][0] + e["iris_circle_in_box"][0], e["box"][1] + e["iris_circle_in_box"][1]
    w = int(round((box[2] - box[0]) * float(o.conf.get("eyec_ref_scale", 1.25)) / 6)) * 6          # Lebar yang mudah dibuat 3:2
    h = w * 2 // 3
    # Bagian tengah kisaran adalah pusat pupil. Jika bayangan mempunyai sudut mata yang panjang, maka keseluruhan mata akan lebih dekat ke sudut luar mata dibandingkan dengan pupil, sehingga sudut dalam mata yang lain akan termasuk dalam area tersebut.
    # Geser rentang menggunakan eyec_ref_shift [dx, dy] (3 kali piksel gambar. Jika tidak ditulis, [0, 0]) di char.json (ke arah sudut luar mata, atur dx ke negatif)
    sx, sy = [int(round(float(v))) for v in (o.conf.get("eyec_ref_shift") or [0, 0])]
    crop = [int(round(cx - w / 2)) + sx, int(round(cy - h / 2)) + sy, int(round(cx - w / 2)) + sx + w, int(round(cy - h / 2)) + sy + h]
    warnings = list(reference_plan.crop_warnings(crop, dict(o.conf, eyeR=notes.get("eye_R"))))
    im = Image.open(os.path.join(o.work, "01_base_nohair_3x.png")).convert("RGBA").crop(tuple(crop))
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255)); bg.alpha_composite(im)
    bg.convert("RGB").resize((1536, 1024), Image.LANCZOS).save(os.path.join(o.work, "_eyec_ref.png"))
    json.dump({"box": crop, "center": [cx, cy]}, open(os.path.join(o.work, "_eyec_ref.json"), "w"))

    if warnings:
        print("注意: " + "・".join(warnings) + "。_eyec_ref.png を見て eyec_ref_shift / scale を調整してください。")
        if o.conf.get("creation") and not (o.refs_only or o.dry_run or o.accept_crop):
            sys.exit("見本を確認し、問題ないときだけ --accept-crop を指定してください。")


def brow_ref(o):
    """眉を清書させるときの見本: 髪なしの絵の、画面左の眉を大きく切り出す（char.json の build.brow_L は 3 倍の絵での座標）"""
    from PIL import Image
    box = (o.conf.get("build") or {}).get("brow_L")
    if not box:
        sys.exit("char.json に build.brow_L がありません（眉は、眉の箱を決めた後に描かせます）")
    mx, my = int((box[2] - box[0]) * 0.12), int((box[3] - box[1]) * 0.6)
    box = [box[0] - mx, box[1] - my, box[2] + mx, box[3] + my]
    big = os.path.join(o.work, "01_base_nohair_3x.png")
    if os.path.isfile(big):
        im = Image.open(big).convert("RGB").crop(tuple(box))
    else:
        im = Image.open(os.path.join(o.work, "01_base_nohair.png")).convert("RGB")
        im = im.crop(tuple(int(round(v / 3)) for v in box)).resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS)
    s = 1040.0 / im.width
    im.resize((1040, int(round(im.height * s))), Image.LANCZOS).save(os.path.join(o.work, "_brow_ref.png"))


def ear_ref(o):
    """耳を清書させるときの見本: 髪なしの絵の、画面左の耳を大きく切り出す（範囲は、切り出し済みの face/11_ears.png から取る）"""
    import numpy as np
    from PIL import Image
    p = os.path.join(o.work, "face", "11_ears.png")
    if not os.path.isfile(p):
        sys.exit("face/11_ears.png がありません（耳は、face の段階の後に描かせます）")
    a = np.asarray(Image.open(p).convert("RGBA"))[..., 3] > 127
    a[:, a.shape[1] // 2:] = False
    ys, xs = np.where(a)
    w, h = xs.max() - xs.min(), ys.max() - ys.min()
    box = (int(xs.min() - 0.25 * w), int(ys.min() - 0.15 * h), int(xs.max() + 0.6 * w), int(ys.max() + 0.15 * h))
    im = Image.open(os.path.join(o.work, "01_base_nohair_3x.png")).convert("RGB").crop(box)
    s = 1000.0 / im.height
    im.resize((int(round(im.width * s)), 1000), Image.LANCZOS).save(os.path.join(o.work, "_ear_ref.png"))


def head_ref(o):
    """頭を清書させるときの見本: 髪なしの絵の頭を大きく切り出す（範囲は、切り出し済みの face/10_head.png から取る）"""
    import numpy as np
    from PIL import Image
    p = os.path.join(o.work, "face", "10_head.png")
    if not os.path.isfile(p):
        sys.exit("face/10_head.png がありません（頭は、face の段階の後に描かせます）")
    a = np.asarray(Image.open(p).convert("RGBA"))[..., 3] > 127
    ys, xs = np.where(a)
    w, h = xs.max() - xs.min(), ys.max() - ys.min()
    box = (int(xs.min() - 0.22 * w), int(ys.min() - 0.06 * h), int(xs.max() + 0.22 * w), int(ys.max() + 0.12 * h))
    im = Image.open(os.path.join(o.work, "01_base_nohair_3x.png")).convert("RGBA").crop(box)
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255)); bg.alpha_composite(im)
    s = 1400.0 / im.height
    bg.convert("RGB").resize((int(round(im.width * s)), 1400), Image.LANCZOS).save(os.path.join(o.work, "_head_ref.png"))


def extra_ref(o, n):
    """追加の絵の見本: もとの絵（3 倍）の指定の範囲を、灰色の背景に重ねて大きく切り出す。範囲と倍率は _ref_<番号>.json に残す（place で使う）"""
    import numpy as np
    from PIL import Image
    r = o.extra[n]["ref"]
    src = os.path.join(o.work, r["from"] + "_3x.png")
    if not os.path.isfile(src) and os.path.isfile(os.path.join(o.work, r["from"] + ".png")):
        src = os.path.join(o.work, r["from"] + ".png")     # Gambar demi penempatan (seperti "48_body_nopants_placed". Sebelumnya berhenti di sini)
    if not os.path.isfile(src):
        sys.exit("見本のもとの絵がありません: " + src)
    im = Image.open(src).convert("RGBA")
    box = r.get("box")
    if not box:
        a = np.asarray(im)[..., 3] > 8
        ys, xs = np.where(a)
        box = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
    pad = r.get("pad", 0.04)
    mx, my = int((box[2] - box[0]) * pad), int((box[3] - box[1]) * pad)
    if r.get("beyond"):
        # beyond: true (Jika tidak ditulis, potong sesuai rentang gambar aslinya): Rentangnya dapat meluas ke luar gambar aslinya (seperti di bawah). Area yang menonjol menjadi warna latar belakang.
        #(Bila menggambar sesuatu yang tidak ada pada gambar aslinya = kaki seluruh badan sebagai kelanjutannya)
        box = [box[0] - mx, box[1] - my, box[2] + mx, box[3] + my]
    else:
        box = [max(0, box[0] - mx), max(0, box[1] - my), min(im.width, box[2] + mx), min(im.height, box[3] + my)]
    c = im.crop(tuple(box))
    bg = Image.new("RGBA", c.size, tuple(r.get("bg", [128, 128, 128])) + (255,)); bg.alpha_composite(c)
    s = float(r.get("long", 1400)) / max(c.size)
    ref = bg.convert("RGB").resize((int(round(c.width * s)), int(round(c.height * s))), Image.LANCZOS)
    ref.save(os.path.join(o.work, "_ref_%s.png" % n))
    json.dump({"box": box, "scale": s, "from": r["from"]}, open(os.path.join(o.work, "_ref_%s.json" % n), "w"))
    if r.get("guides"):
        # panduan (jika tidak ditulis maka tidak akan dibuat): [{"y": 3 kali gambar y, "color": [r, g, b]} atau {"x": …}]. Berikan gambar tersendiri dengan garis skala yang digambar sebagai sampel.
        #(<見本の名前>_guide.png. Garis yang menentukan panjang benda yang akan digambar, seperti telapak kaki dan tinggi lutut.) Sampel yang digunakan untuk penyelarasan (tanpa garis) dapat dibiarkan apa adanya.
        from PIL import ImageDraw
        g = ref.copy(); d = ImageDraw.Draw(g)
        for ln in r["guides"]:
            col = tuple(ln.get("color", [255, 0, 0])); w = int(ln.get("width", 3))
            if "y" in ln:
                y = (ln["y"] - box[1]) * s; d.line([(0, y), (g.width, y)], fill=col, width=w)
            if "x" in ln:
                x = (ln["x"] - box[0]) * s; d.line([(x, 0), (x, g.height)], fill=col, width=w)
        g.save(os.path.join(o.work, "_ref_%s_guide.png" % n))
    for xr in o.extra[n].get("extra_refs") or []:
        # extra_refs (jika tidak ditulis): [{"name": nama dalam direktif, "file": gambar folder kerja, "box": [x0, y0, x1, y1] (piksel) atau "box_rel" (persentase),
        # "panjang": sisi panjang, "bg": warna latar belakang}]. Selain contoh positioning, berikan contoh desain (pembesaran kaki dan sepatu dari gambar asli src.png, dan seluruh badan).
        xi = Image.open(os.path.join(o.work, xr["file"])).convert("RGBA")
        xb = xr.get("box") or ([int(round(v * (xi.width if i % 2 == 0 else xi.height))) for i, v in enumerate(xr["box_rel"])] if xr.get("box_rel") else [0, 0, xi.width, xi.height])
        xc = xi.crop(tuple(xb))
        xbg = Image.new("RGBA", xc.size, tuple(xr.get("bg", [128, 128, 128])) + (255,)); xbg.alpha_composite(xc)
        xs_ = float(xr.get("long", 1024)) / max(xc.size)
        xbg.convert("RGB").resize((int(round(xc.width * xs_)), int(round(xc.height * xs_))), Image.LANCZOS).save(os.path.join(o.work, "_xref_%s_%s.png" % (n, xr["name"])))


def alpha_report(path, check_dir):
    import numpy as np
    from PIL import Image
    im = Image.open(path)
    if im.mode != "RGBA":
        return "%s  大きさ %s  透過なし（%s）" % (os.path.basename(path), im.size, im.mode)
    a = np.asarray(im)[..., 3]
    ys, xs = np.where(a > 128)
    genlib.save_check(im, check_dir, os.path.basename(path))
    half = int(((a > 8) & (a < 247)).sum())
    box = "%d,%d-%d,%d" % (xs.min(), ys.min(), xs.max(), ys.max()) if len(xs) else "なし"
    return "%s  大きさ %s  不透明 %.1f%%  半透明 %.2f%%  範囲 %s" % (os.path.basename(path), im.size, 100.0 * (a > 128).mean(), 100.0 * half / a.size, box)


def draw_one(o, exe, n, res, dest=None, tag=""):
    """番号 n の絵を Codex に描かせる。dest: 描けた絵を置く所（try の案。書かなければ、作業フォルダの正式な名前に置き、前の絵は _tries/ へ）"""
    out, ins = JOBS[n]
    pr = prompt_path(o, n)
    if not pr and not o.source_only:
        res[n] = "指示文がありません: chars/%s/prompts/prompt_%s.txt" % (o.char, n); return
    # Gantikan {OUT} pada direktif dengan nama yang akan disimpan (sehingga direktif umum dapat digunakan kembali untuk gambar dengan nomor berbeda)
    prompt = (open(pr, encoding="utf-8").read().replace("{OUT}", out) if pr else "")
    rows = _inputs(o, n)
    prompt = reference_plan.compose(o, n, prompt, rows)
    job = os.path.join(o.work, "_jobs", "j" + n + tag)
    shutil.rmtree(job, ignore_errors=True); os.makedirs(job)
    names = []
    for name, stem, _ in _inputs(o, n):
        src = os.path.join(o.work, stem + ".png")
        if not os.path.isfile(src):
            res[n] = "入力の絵がありません: " + src; return
        shutil.copy(src, os.path.join(job, name + ".png")); names.append(name + ".png")
    request = reference_plan.record(o, n, job, prompt, rows, "dry" if exe is None else "codex")
    if exe is None:                                   # --dry-run : Siapkan saja instruksi dan gambar yang akan disampaikan (jangan disuruh menggambar)
        open(os.path.join(job, "prompt.txt"), "w", encoding="utf-8", newline="\n").write(prompt)
        res[n] = "用意だけ（描かせていない）: " + job; return
    t0 = time.time(); note = ""
    if genlib.run_codex(exe, job, prompt, names, o.timeout):   # Instruksi yang diberikan adalah job/prompt.txt (untuk perekaman)
        note = "（%d 秒で打ち切り）" % o.timeout
    got = os.path.join(job, out + ".png")
    if not os.path.isfile(got):
        # Sekalipun proyek dihentikan, gambarnya mungkin tetap ada di sisi Codex.
        c = [p for p in glob.glob(os.path.join(os.path.expanduser("~"), ".codex", "generated_images", "**", "*.png"), recursive=True) if os.path.getmtime(p) >= t0]
        if len(c) == 1 and len(res["_ns"]) == 1 and not dest:
            shutil.copy(c[0], got); note += "（Codex 側に残っていた絵を使った）"
        elif c:
            note += "（Codex 側に %d 枚残っています。見て選んでください: %s）" % (len(c), os.path.dirname(c[0]))
    if os.path.isfile(got):
        old = dest or os.path.join(o.work, out + ".png")
        if not dest:
            _archive_existing(o, out)
        shutil.copy(got, old)
        reference_plan.link_result(request, old)
        res[n] = "%3d 秒 %s %s" % (time.time() - t0, note, alpha_report(old, os.path.join(o.work, "_check")))
        # Periksa gambar yang digambar dengan mata yang sama dengan yang ditelan (jangan diubah gambarnya, biarkan saja)
        need_alpha, expected = _job_spec(o, n)
        warn = genlib.check_drawn(old, need_alpha, expected)
        if warn:
            res[n] += "\n    注意: " + "・".join(warn)
    else:
        res[n] = "%3d 秒 失敗 %s  記録: %s" % (time.time() - t0, note, os.path.join(job, "out.txt"))


def try_(o):
    """案を何枚か描かせて、1 枚の見比べの絵にする（正式な絵は変えない）。作業フォルダの _try/<番号>/。
      try <キャラ> <番号> [--count N]           Codex に N 枚（同時に）描かせる（--dry-run: 渡す物だけ用意）
      try <キャラ> <番号> --from <画像>...      外部・内蔵の画像生成で描いた案を取り込む（ingest と同じ透過抜き・サイズ合わせ）
      try <キャラ> <番号> --pick <k>            案 k を正式な絵にする（前の絵は _tries/ へ。3 倍の絵は消す = PY upscale をやり直す）"""
    if len(o.args) != 1 or o.args[0] not in JOBS:
        sys.exit("番号を 1 つ指定してください（例: pipeline.py try mychara 00 --count 3）")
    n = o.args[0]; out = JOBS[n][0]
    td = os.path.join(o.work, "_try", n)
    if o.pick:
        src = os.path.join(td, "%s.png" % o.pick)
        if not os.path.isfile(src):
            sys.exit("案がありません: " + src)
        _archive_existing(o, out)
        shutil.copy(src, os.path.join(o.work, out + ".png"))
        print("案 %s を %s.png にした（前の絵は _tries/）。この絵から先の段階を、やり直す" % (o.pick, out)); return
    os.makedirs(td, exist_ok=True)
    k0 = 1 + max([int(f[:-4]) for f in os.listdir(td) if f[:-4].isdigit() and f.endswith(".png")] or [0])
    need_alpha, expected = _job_spec(o, n)
    if o.from_:
        import imgutil
        try:
            override_size = imgutil.parse_size(o.size); imgutil.parse_bg(o.bg)
        except ValueError as e:
            sys.exit(str(e))
        for i, f in enumerate(o.from_):
            dst = os.path.join(td, "%d.png" % (k0 + i))
            _, note = genlib.ingest_file("%s 案 %d" % (n, k0 + i), f, dst, need_alpha, expected, override_size, o.bg, o.force_key,
                                         (255, 255, 255), None, lambda: None, "後段の位置合わせや切り出しが崩れる")
            print("案 %d [%s] %s" % (k0 + i, note, dst))
    else:
        _prepare_refs(o, [n])
        _say_inputs(o, n)
        exe = None if o.dry_run else genlib.codex_exe()
        rs = [{"_ns": [n] * o.count} for i in range(o.count)]
        th = [threading.Thread(target=draw_one, args=(o, exe, n, rs[i]), kwargs={"dest": os.path.join(td, "%d.png" % (k0 + i)), "tag": "_try%d" % (k0 + i)})
              for i in range(o.count)]
        for t in th: t.start()
        for t in th: t.join()
        for i, r in enumerate(rs):
            print("案 %d %s" % (k0 + i, r.get(n)))
        if o.dry_run:
            return
    sheet = genlib.compare_sheet([("now", os.path.join(o.work, out + ".png"))] +
                                 [(f[:-4], os.path.join(td, f)) for f in sorted(os.listdir(td), key=lambda x: (len(x), x)) if f[:-4].isdigit() and f.endswith(".png")],
                                 os.path.join(td, "compare.png"), need_alpha)
    print("見比べの絵: %s（選んだら: PY try %s %s --pick <案の番号>）" % (sheet, o.char, n))


def _archive_existing(o, out):
    """やり直しのときは、前の絵を _tries/ へ退避し、古い 3 倍拡大の絵を消す"""
    if genlib.archive_try(os.path.join(o.work, out + ".png"), os.path.join(o.work, "_tries"), out):
        big = os.path.join(o.work, out + "_3x.png")
        if os.path.isfile(big):
            os.remove(big)


FROM_SRC = ("00f", "00")      # Gambar tempat --from-src berfungsi (gambar referensi)


def _full_pad_on(o):
    """00f に、元の絵の代わりに余白つきの見本（_src_full.png）を渡すか。char.json の "full_pad"（書かなければ、元の絵が 2:3 でないとき）"""
    v = (o.conf or {}).get("full_pad")
    if v is not None:
        return bool(v)
    p = os.path.join(o.work, "src.png")
    if not os.path.isfile(p):
        return False
    from PIL import Image
    return fullref.needs_pad(*Image.open(p).size)


def full_src_ref(o):
    """00f の見本: 元の絵を縮めずに 2:3 のキャンバスのまん中に置いた絵（_src_full.png）を作る（fullref.pad_to）。要らなければ何もしない"""
    if not _full_pad_on(o):
        return None
    from PIL import Image
    p = os.path.join(o.work, "src.png")
    if not os.path.isfile(p):
        sys.exit("元の絵がありません: " + p)
    im = Image.open(p)
    out, _ = fullref.pad_to(im)
    dst = os.path.join(o.work, "_src_full.png")
    out.save(dst)
    print("00f の見本: 元の絵 %dx%d を、縮めずに 2:3 のキャンバス %dx%d のまん中に置いた（%s。src.png として渡す。やめるなら char.json に \"full_pad\": false）"
          % (im.size[0], im.size[1], out.size[0], out.size[1], os.path.basename(dst)))
    return dst


def _inputs(o, n):
    """番号 n の絵に渡す絵: [(指示文の中での名前, 作業フォルダの絵, 種類)]。
    00f の src は、元の絵が 2:3 でなければ、余白つきの見本（_src_full）に替える。--from-src（00f・00）なら、前に描いた絵を外す"""
    outs = [v[0] for v in JOBS.values()]
    rows = []
    for name, stem in JOBS[n][1].items():
        if stem == "src":
            if n == "00f" and _full_pad_on(o):
                rows.append((name, "_src_full", "元の絵・2:3 の余白つき"))
            else:
                rows.append((name, stem, "元の絵"))
            continue
        if n == "00" and stem == "00f_full":
            rows.append((name, stem, "全身の基準画像 00f")); continue
        drawn = fullref.is_drawn(o.work, stem, outs)
        if drawn and getattr(o, "from_src", False) and n in FROM_SRC:
            continue
        rows.append((name, stem, "前に描いた絵" if drawn else "見本"))
    if n in FROM_SRC and (getattr(o, "source_only", False) or getattr(o, "from_src", False)
                          or o.conf.get("creation")):
        if getattr(o, "source_only", False):
            rows = []
        if not any(s in ("src", "_src_full") for _, s, _ in rows):
            stem = "_src_full" if n == "00f" and _full_pad_on(o) else "src"
            rows = [("src", stem, "元の絵")] + [r for r in rows if r[0] != "src"]
    return rows


def _say_inputs(o, n, indent=""):
    """どの絵をもとに描かせるかを出す（基準画像 00f・00 だけ。元の絵からか、前に描いた絵からか）"""
    if n not in FROM_SRC:
        if getattr(o, "from_src", False):
            print("%s%s: --from-src は 00f と 00 だけに効きます（この絵では、何も変えません）" % (indent, n))
        return
    rows = _inputs(o, n)
    prev = [r[1] for r in rows if r[2] == "前に描いた絵"]
    base = ("前に描いた絵（%s）を直す" % "・".join(prev)) if prev else "元の絵から描く"
    note = ""
    if getattr(o, "from_src", False):
        kept = [r[1] for r in rows]
        gone = [stem for stem in JOBS[n][1].values() if stem not in kept and stem != "src"]
        note = ("（--from-src: 前に描いた絵 %s は渡さない）" % "・".join(gone)) if gone else "（--from-src）"
    print("%s%s もと: %s%s。渡す絵: %s" % (indent, n, base, note, "  ".join("%s.png <- %s.png（%s）" % r for r in rows)))


def _job_spec(o, n):
    """番号 n のジョブの (need_alpha, expected_size) を返す"""
    is_sheet = bool((o.extra.get(n) or {}).get("sheet"))
    need_alpha = not is_sheet
    if is_sheet or n == "26":
        expected = (1536, 1024)
    elif n not in SQUARE:
        expected = (1024, 1536)
    else:
        expected = None
    return need_alpha, expected


def _prepare_refs(o, ns):
    """指定した番号の絵に必要な見本画像を、作業フォルダに用意する（draw・prep の共通）"""
    for n in ns:
        if n not in JOBS:
            sys.exit("知らない番号です: %s（%s）" % (n, " ".join(JOBS)))
    if o.source_only:
        print("元絵1枚から再出発。通常の編集指示は使用せず prompt_<番号>_source.txt または共通の正面画指示を使用します。")
    if o.source_only and any(n not in FROM_SRC for n in ns):
        sys.exit("--source-only は 00f・00 専用です")
    if o.correct and (len(ns) != 1 or ns[0] not in ("00f", "00", "01")):
        sys.exit("--correct は 00f・00・01 のいずれか1枚に指定します")
    if "creation" in o.conf:
        from creation_checks import plan_errors
        errors = plan_errors(o.conf["creation"])
        if errors:
            sys.exit("段階0: " + "・".join(errors))
        if o.conf["creation"]["scope"] == "full" and "00" in ns and not os.path.isfile(os.path.join(o.work, "00f_full.png")):
            sys.exit("全身のため先に 00f を用意してください")
    if o.conf.get("creation") and len(set(ns).intersection(("00f", "00", "01"))) > 1:
        sys.exit("基準画像は前の段階の結果を確認してから、1枚ずつ作成してください")
    if len(ns) != len(set(ns)):
        sys.exit("同じ番号を同時には作れません")
    for n in ns:
        if n in FROM_SRC and not any(s in ("src", "_src_full") for _, s, _ in _inputs(o, n)):
            print("注意: 元絵が入力にありません。顔や画質が変わったときは --source-only で新規に清書してください。")
    if any(JOBS[n][1].get("eye") == "_eye_ref" for n in ns):
        eye_ref(o)
    if any(JOBS[n][1].get("eye") == "_eyec_ref" for n in ns):
        eyec_ref(o)
    # Lihatlah contoh gambar (_brow_ref, _ear_ref, _head_ref) daripada nama contohnya (alis, telinga, kepala). Saat Anda menulis "nama": "telinga" pada contoh gambar tambahan (pekerjaan tambahan),
    # Saya mencoba membuat sampel telinga manusia (membutuhkan wajah/11_ears.png), tetapi terhenti (gambar untuk menggambar telinga anjing. Karakter tanpa telinga manusia)
    if any(JOBS[n][1].get("brow") == "_brow_ref" for n in ns):
        brow_ref(o)
    if any(JOBS[n][1].get("ear") == "_ear_ref" for n in ns):
        ear_ref(o)
    if any(JOBS[n][1].get("head") == "_head_ref" for n in ns):
        head_ref(o)
    for n in ns:
        if n in o.extra:
            extra_ref(o, n)
    if "00f" in ns:
        full_src_ref(o)


def draw(o):
    ns = o.args
    if not ns:
        sys.exit("描かせる番号を指定してください（例: pipeline.py draw mychara 00）")
    _prepare_refs(o, ns)
    if getattr(o, "refs_only", False):
        for n in ns:
            print("%-3s 渡す絵: %s" % (n, "  ".join("%s.png <- %s.png（%s）" % r for r in _inputs(o, n))))
        print("見本だけを作りました（描かせていません）: " + o.work)
        return
    for n in ns:
        _say_inputs(o, n)
    exe = None if getattr(o, "dry_run", False) else genlib.codex_exe()
    res = {"_ns": ns}
    th = [threading.Thread(target=draw_one, args=(o, exe, n, res)) for n in ns]
    for t in th: t.start()
    for t in th: t.join()
    for n in ns:
        print("%-3s %s" % (n, res.get(n)))
    if any(n not in res or res[n].startswith(("入力の絵がありません", "指示文がありません")) or "秒 失敗" in res[n] for n in ns):
        sys.exit(1)
    if not getattr(o, "dry_run", False):
        print("緑の背景に重ねた確認画像: " + os.path.join(o.work, "_check"))


def prep(o):
    """外部・内蔵の画像生成（Antigravity など）向けに、見本画像・指示文・job.json を _jobs/j<番号>/ へ用意する（Codex は起動しない）"""
    import imgutil
    ns = o.args
    if not ns:
        sys.exit("用意する番号を指定してください（例: pipeline.py prep mychara 00 01）")
    _prepare_refs(o, ns)
    specs = {n: _job_spec(o, n) for n in ns}
    bg_arg = genlib.choose_prep_bg(o.work, o.bg, any(v[0] for v in specs.values()))
    for n in ns:
        out, ins = JOBS[n]
        pr = prompt_path(o, n)
        if not pr and not o.source_only:
            sys.exit("指示文がありません: chars/%s/prompts/prompt_%s.txt" % (o.char, n))
        need_alpha, expected = specs[n]
        # File arahan ditulis untuk Codex. Perbaiki kata-kata untuk Codex saja, seperti menyimpan ke folder kerja dan melaporkan lokasi, dll. (genlib.external_prompt)
        rows = _inputs(o, n)
        prompt = reference_plan.compose(o, n, (open(pr, encoding="utf-8").read().replace("{OUT}", out) if pr else ""), rows)
        prompt, left = genlib.external_prompt(prompt)
        if left:
            print("注意: 指示文に、Codex だけに向けた言い方が残っています（外部・内蔵の画像生成では、読みかえてください）: " + " / ".join(x[:50] for x in left))
        if need_alpha:
            has_green = ("#00ff00" in prompt.lower())
            prompt += imgutil.bg_prompt_note(bg_arg, has_existing_green=has_green)
        inputs = {}
        for name, stem, _ in _inputs(o, n):
            src = os.path.join(o.work, stem + ".png")
            if not os.path.isfile(src):
                sys.exit("入力の絵がありません: " + src)
            inputs[name] = src
        in_paths, pfile = genlib.write_job(os.path.join(o.work, "_jobs", "j" + n), prompt, inputs, {
            "number": n,
            "out": out,
            "need_alpha": need_alpha,
            "output_preference": "transparent_png_first" if need_alpha else "rgb",
            "expected_size": list(expected) if expected else None,
            "recommended_bg": bg_arg if need_alpha else "none",
            "fallback_bg": bg_arg if need_alpha else "none",
            "dest": os.path.join(o.work, out + ".png"),
        })
        reference_plan.record(o, n, os.path.dirname(pfile), prompt, rows, "external")
        print("%-3s %-22s %s  サイズ:%s  入力:%s" % (
            n, out, ("透過PNG優先(不可時:%s)" % bg_arg) if need_alpha else "透過不要(シート)",
            "%dx%d" % expected if expected else "見本どおり",
            ", ".join(in_paths.values())))
        _say_inputs(o, n, "    ")
        print("    指示文: %s" % pfile)
    print("生成できたら取り込み: pipeline.py ingest %s <番号>=<生成画像のパス> ..." % o.char)


def ingest(o):
    """外部・内蔵の画像生成で作った絵を、作業フォルダの正式な名前へ取り込む（透過抜き・デスピル・サイズ合わせを自動で行う）"""
    import imgutil
    from PIL import Image
    if not o.args:
        sys.exit("取り込む絵を <番号>=<画像パス> の形で指定してください（例: pipeline.py ingest mychara 00=path/to/00.jpg）")
    try:
        override_size = imgutil.parse_size(o.size)
        imgutil.parse_bg(o.bg)
    except ValueError as e:
        sys.exit(str(e))
    for item in o.args:
        if "=" not in item:
            sys.exit("<番号>=<画像パス> の形で指定してください: " + item)
        n, src_path = item.split("=", 1)
        if n not in JOBS:
            sys.exit("知らない番号です: %s（%s）" % (n, " ".join(JOBS)))
        out, _ = JOBS[n]
        need_alpha, expected = _job_spec(o, n)
        dst = os.path.join(o.work, out + ".png")
        fb_bg = genlib.job_recommended_bg(os.path.join(o.work, "_jobs", "j" + n)) if (need_alpha and o.bg == "auto") else None
        request = reference_plan.pending(o, n)
        _, note = genlib.ingest_file(n, src_path, dst, need_alpha, expected, override_size, o.bg, getattr(o, "force_key", False),
                                     (255, 255, 255), fb_bg, lambda: _archive_existing(o, out), "後段の位置合わせや切り出しが崩れる")
        reference_plan.link_result(request, dst)
        print("%-3s [%s] %s" % (n, note, alpha_report(dst, os.path.join(o.work, "_check"))))
    print("緑の背景に重ねた確認画像: " + os.path.join(o.work, "_check"))
