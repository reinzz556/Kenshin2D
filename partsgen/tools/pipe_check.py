# -*- coding: utf-8 -*-
"""pipeline.py の、確かめと記録（check・install-upscaler・status・shots・audit・fullfit・calib・fidelity・verify・snapshot・todo）。
リファクタリング C5 で pipeline.py から分けた（式は前と同じ）。使い方は pipeline.py の先頭"""
import sys, os, json, glob, shutil, subprocess, threading, time
from pipe_common import HERE, PARTSGEN, ROOT, PY, JOBS, SQUARE, MODEL_ENV, MODEL_ENV_RAW, KEY_PROMPTS, prompt_path, setup, run, need
import kenv, genlib
from charfmt import with_defaults, unknown_keys, style_defaults


def shots(o):
    name = (o.args[0] if o.args else o.char)
    sys.exit(subprocess.run(PY + [os.path.join(HERE, "regress.py"), "shoot", name, os.path.join(o.work, "_shots")]).returncode)


def audit(o):
    name = (o.args[0] if o.args else o.char)
    sys.exit(subprocess.run(PY + ["-X", "utf8", os.path.join(HERE, "parts_audit.py"), os.path.join(ROOT, "models", name), os.path.join(o.work, "_audit")]).returncode)


def fullfit(o):
    """全身の基準画像（00f_full）と基準画像（00_base）の重ね合わせ（倍率と位置）を求める（extras.py --fullfit）。PY upscale のあと、止まる所 1 で見る"""
    sys.exit(subprocess.run(PY + [os.path.join(HERE, "extras.py"), o.work, "--fullfit"]).returncode)


def calib(o):
    name = (o.args[0] if o.args else o.char)
    sys.exit(subprocess.run(PY + [os.path.join(HERE, "base_calib.py"), o.char, name, o.work]).returncode)


def verify(o):
    """動かしたときの破綻を、まとめて確かめる（verify_model.py）。モデルは変えない"""
    name = (o.args[0] if o.args else o.char)
    cmd = PY + [os.path.join(HERE, "verify_model.py"), o.char, name, o.work] + (["--full"] if o.full else []) + (["--strict"] if o.strict else [])
    sys.exit(subprocess.run(cmd).returncode)


def snapshot(o):
    import snaptodo
    snaptodo.snapshot(o, o.args)


def todo(o):
    import snaptodo
    snaptodo.todo(o, o.args)


def fidelity(o):
    """元の絵に似ているかを見るための、並べた絵を作る。モデルがまだ無ければ、元の絵と 00_base だけ並べる"""
    name = (o.args[0] if o.args else o.char)
    sys.exit(subprocess.run(PY + [os.path.join(HERE, "fidelity.py"), o.work, o.cfg, name]).returncode)


def status(o):
    print("作業フォルダ: " + o.work)
    print("表情のスタイル: %s" % ((o.conf or {}).get("style") or "cute（書いていない）"))
    for k, (stem, _) in JOBS.items():
        a = os.path.isfile(os.path.join(o.work, stem + ".png")); b = os.path.isfile(os.path.join(o.work, stem + "_3x.png"))
        pr = prompt_path(o, k)
        sd = os.path.dirname(pr) if pr else ""
        where = "－" if not pr else ("○" if sd == os.path.join(o.chardir, "prompts") else
                                     "○（共通 %s: %s）" % (os.path.basename(sd), os.path.basename(pr)) if os.path.dirname(sd) == os.path.join(HERE, "codex", "styles") else
                                     "○（共通の %s）" % os.path.basename(pr))
        print("  %-3s %-22s 絵 %s  3倍 %s  指示文 %s" % (k, stem, "○" if a else "－", "○" if b else ("　" if k in SQUARE else "－"), where))
    for d in ("eye", "face", "model_out"):
        print("  %-10s %s" % (d, "○" if os.path.isdir(os.path.join(o.work, d)) else "－"))


def check(o):
    """キャラを作るのに要るものが、そろっているかを確かめる（足りない物と、入れ方を出す）"""
    bad = []
    say = lambda ok, text, need=True: (print(("ok   " if ok else ("NG   " if need else "--   ")) + text), (bad.append(text) if not ok and need else None))
    v = sys.version_info
    say(v >= (3, 10), "Python %d.%d.%d（%s。3.10 以上）" % (v[0], v[1], v[2], sys.executable))
    for mod, pip_name in (("numpy", "numpy"), ("cv2", "opencv-python"), ("PIL", "pillow")):
        try:
            m = __import__(mod)
            say(True, "%s %s" % (pip_name, getattr(m, "__version__", "")))
        except ImportError:
            say(False, "%s が入っていません → python -m pip install -r tools/requirements.txt" % pip_name)
    node = shutil.which("node")
    nv = ""
    if node:
        rc, nv = run([node, "--version"])
        nv = nv.strip()
    try:
        major = int(nv.lstrip("v").split(".")[0])
    except ValueError:
        major = 0
    say(major >= 22, "Node.js %s（確認の撮影に使う。22 以上）" % (nv or "が見つかりません → https://nodejs.org/"))
    rc, out = run([node, "-e", "import('./partsgen/tools/chromeclose.mjs').then((m) => console.log(m.CHROME || ''))"], cwd=ROOT) if node else (1, "")
    chrome = out.strip().splitlines()[-1] if rc == 0 and out.strip() else ""
    say(bool(chrome), "Chrome / Edge: " + (chrome or "見つかりません → 環境変数 AVATAR_CHROME に実行ファイルを指定"))
    need_codex = getattr(o, "backend", "codex") != "external"
    exe = kenv.codex_exe()
    if exe:
        try:
            rc, out = run([exe, "--version"])
        except OSError as e:
            rc, out = 1, str(e)
        say(rc == 0, "Codex CLI: %s（%s）" % (exe, out.strip().splitlines()[-1] if out.strip() else "版が分かりません"), need=need_codex)
    else:
        msg = ("Codex CLI なし（--backend external: Antigravity など外部・内蔵の画像生成を prep / ingest で使う）"
               if not need_codex else
               "Codex CLI が見つかりません → 環境変数 CODEX_EXE に指定（Antigravity など内蔵の画像生成を使う場合は --backend external で不要）")
        say(False, msg, need=need_codex)
    work, why = kenv.work_base_info()
    say(bool(work), "作業フォルダの置き場所: %s（%s）" % (work, why) if work else why)
    try:
        import upscale
        root, exe = upscale.find_root()
        say(True, "Real-ESRGAN: " + exe)
    except SystemExit:
        say(False, "Real-ESRGAN が見つかりません → pipeline.py install-upscaler で取ってくる（約 50MB）か、partsgen/UPSCALER.md の手順で置く")
    print()
    print("足りない物: %d 個" % len(bad) if bad else "全部そろっています。")
    sys.exit(1 if bad else 0)


def install_upscaler(o):
    import upscale
    upscale.install()
    sys.exit(0)
