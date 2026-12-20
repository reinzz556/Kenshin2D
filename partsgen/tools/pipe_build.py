# -*- coding: utf-8 -*-
"""pipeline.py の、組み立てと書き出し（upscale・place・face・model）。
リファクタリング C5 で pipeline.py から分けた（式は前と同じ）。使い方は pipeline.py の先頭"""
import sys, os, json, glob, shutil, subprocess, threading, time
from pipe_common import HERE, PARTSGEN, ROOT, PY, JOBS, SQUARE, MODEL_ENV, MODEL_ENV_RAW, KEY_PROMPTS, prompt_path, setup, run, need
import kenv, genlib
from charfmt import with_defaults, unknown_keys, style_defaults


# ---------------------------------------------------------------- upscale / face / model
def upscale(o):
    files = [os.path.join(o.work, v[0] + ".png") for k, v in JOBS.items() if k not in SQUARE]
    files = [f for f in files if os.path.isfile(f)]
    if not files:
        sys.exit("拡大する絵がありません: " + o.work)
    sys.exit(subprocess.run(PY + [os.path.join(HERE, "upscale.py")] + files + (["--force"] if o.force else [])).returncode)


def place(o):
    """追加で描かせた絵（extras.jobs）を、もとの絵の中の位置へ置く（extras.py）。"upscale": true の絵は、先に Real-ESRGAN で 3 倍にする。
    番号を書かなければ、全部を置く。ただし、キーの形のシート（"sheet": true。keyshape.py が使う絵で、置く物ではない）は除く"""
    for n in o.args:
        if n not in o.extra:
            sys.exit("char.json の extras.jobs に、その番号がありません: %s（ある番号: %s）" % (n, " ".join(sorted(o.extra)) or "なし"))
    ns = [n for n in (o.args or sorted(n for n in o.extra if not o.extra[n].get("sheet")))
          if o.extra[n].get("mirror") or os.path.isfile(os.path.join(o.work, o.extra[n]["out"] + ".png"))]
    ns.sort(key=lambda n: 1 if o.extra[n].get("mirror") else 0)          # Jika Anda ingin menggunakan gambar dengan sisi kiri dan kanan dibalik, Anda dapat menggunakannya setelah menempatkan gambar aslinya.
    if not ns:
        sys.exit("置く絵がありません（char.json の extras.jobs と、draw で描かせた絵）")
    ups = [os.path.join(o.work, o.extra[n]["out"] + ".png") for n in ns if o.extra[n].get("upscale") and not o.extra[n].get("mirror")]
    if ups:
        rc = subprocess.run(PY + [os.path.join(HERE, "upscale.py")] + ups + (["--force"] if o.force else [])).returncode
        if rc:
            sys.exit(rc)
    rc = subprocess.run(PY + [os.path.join(HERE, "extras.py"), o.work] + ["%s=%s" % (n, o.extra[n]["out"]) for n in ns]).returncode
    print("もとの絵と比べた確認画像: " + os.path.join(o.work, "_check", "p_<番号>.png"))
    sys.exit(rc)


# Bat untuk startup (klik dua kali untuk membuka model ini. Panggil saja start.bat di dalam).
# Konten harus berupa alfanumerik saja (jika Anda memasukkan karakter Jepang, command prompt akan salah membacanya)
START_BAT = '@echo off\r\nrem Open the model "{name}" (see start.bat)\r\ncall "%~dp0start.bat" --model {name} %*\r\n'


def face(o):
    base, nohair = need(o, "00_base"), need(o, "01_base_nohair")
    ed, fd = os.path.join(o.work, "eye"), os.path.join(o.work, "face")
    os.makedirs(ed, exist_ok=True); os.makedirs(fd, exist_ok=True)
    for s in "LR":
        c = o.conf.get("eye" + s)
        if not c:
            sys.exit("char.json に eye%s（box と polys）がありません。grid.py で拡大図を見て置いてください" % s)
        rc, out = run(PY + [os.path.join(HERE, "eye.py"), nohair, ed, s] + [str(v) for v in c["box"]] + [json.dumps(c.get("polys", []))])
        print(out.strip()[-400:])
        if rc:
            sys.exit("eye.py が失敗しました（%s）" % s)
    # Jika ada gambar lama dari bagian yang tidak lagi dibuat karena perubahan pengaturan (seperti pewarnaan bibir 17_lip), ekspor akan mengambilnya. Hapus sebelum membangun kembali
    for p in glob.glob(os.path.join(fd, "*.png")):
        os.remove(p)
    rc, out = run(PY + [os.path.join(HERE, "build.py"), base, nohair, ed, fd])
    print(out.strip()[-600:])
    if rc:
        sys.exit("build.py が失敗しました")
    print("確認: %s の eyeL_sheet.png・eyeR_sheet.png、%s の各パーツ" % (ed, fd))


def model(o):
    name = (o.args[0] if o.args else o.char)
    nohair, front, back = need(o, "01_base_nohair"), need(o, "03_front_hair"), need(o, "04_back_hair")
    opt = lambda stem: (os.path.join(o.work, stem + "_3x.png") if os.path.isfile(os.path.join(o.work, stem + "_3x.png")) else "none")
    env = dict(os.environ)
    used = []
    for k, stem in MODEL_ENV.items():
        p = os.path.join(o.work, stem + "_3x.png")
        if os.path.isfile(p):
            env[k] = p; used.append(stem)
    for k, stem in MODEL_ENV_RAW.items():
        p = os.path.join(o.work, stem + ".png")
        if os.path.isfile(p):
            env[k] = p; used.append(stem)
    env["EXTRAS_DIR"] = o.work
    kd = os.path.join(o.work, "key")                                     # Bentuk kunci (output dari keyshape.py, tahap 5c). Gerakkan mata dan mulut dengan ini (tidak akan tertulis kalau tidak punya)
    if not (os.path.isfile(os.path.join(kd, "eye.json")) and os.path.isfile(os.path.join(kd, "mouth.json"))):
        sys.exit("キーの形（作業フォルダの key/eye.json と key/mouth.json）がありません。段階 5c（目と口の差分シート → keyshape.py）を先に行います。"
                 "清書した閉じ目・式で描く口（前の作り方）は、段階 4 で外しました")
    env["KEY_DIR"] = kd; used.append("key")
    hl = os.path.join(o.work, "hair", "layers", "hair_locks.json")         # Rambut berlapis (output dari hairdraw.py locks = hairlayers.py)
    if os.path.isfile(hl) and (o.conf.get("hair_locks", True)):
        env["HAIR_LOCKS"] = hl; used.append("hair_locks")
    outd = os.path.join(o.work, "model_out")
    shutil.rmtree(outd, ignore_errors=True); os.makedirs(outd)
    rc, out = run(PY + ["-X", "utf8", os.path.join(HERE, "build2.py"), nohair, front, back, opt("05_twintails"), opt("06_mouth_open"), os.path.join(o.work, "face"), outd], env=env)
    open(os.path.join(o.work, "model_out.log"), "w", encoding="utf-8").write(out)
    if rc or not os.path.isfile(os.path.join(outd, "model.json")):
        print(out.strip()[-1500:])
        sys.exit("失敗しました（モデルは差し替えていません）")
    dst = os.path.join(ROOT, "models", name)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = dst + ".new"
    shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    shutil.copytree(os.path.join(outd, "parts"), os.path.join(tmp, "parts")); shutil.copy(os.path.join(outd, "model.json"), tmp)
    shutil.rmtree(dst, ignore_errors=True); os.rename(tmp, dst)
    from pathlib import Path
    import creation_checks
    creation_checks.stamp(o, Path(dst))
    bat = os.path.join(ROOT, "start_%s.bat" % name)
    if not os.path.isfile(bat):
        open(bat, "w", encoding="ascii", newline="").write(START_BAT.replace("{name}", name))
    print("OK -> %s（%d パーツ）  使った絵: %s" % (name, len(os.listdir(os.path.join(dst, "parts"))), " ".join(used)))
    for l in out.splitlines():
        if l.startswith(("head ratio", "scale", "face y0", "iris", "neckdown", "extras")):
            print("  " + l)
    print("重ねた絵: " + os.path.join(outd, "_composite.png"))
