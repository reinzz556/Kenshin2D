# -*- coding: utf-8 -*-
"""pipeline.py の、目・口のキーを取る（key）。
リファクタリング C5 で pipeline.py から分けた（式は前と同じ）。使い方は pipeline.py の先頭"""
import sys, os, json, glob, shutil, subprocess, threading, time
from pipe_common import HERE, PARTSGEN, ROOT, PY, JOBS, SQUARE, MODEL_ENV, MODEL_ENV_RAW, KEY_PROMPTS, prompt_path, setup, run, need
import kenv, genlib
from charfmt import with_defaults, unknown_keys, style_defaults


def key_spec(o):
    """目・口のキーの取り方（char.json の key_extract）。書かない所は、表情のスタイルの初期値（format2_defaults.json・format2_style_<名前>.json）。
    {"eye": {"options": [全部の段に付ける指定], "steps": [{"sheet": "61", "grid": "3x3", "names": "open,…", "options": [この段だけの指定],
    "keep_crease": true（この段では二重の線を取り直さない）}, …]}, "mouth": {…}}。eye・mouth の中は、書いた項目だけ入れ替わる"""
    raw = json.load(open(o.cfg, encoding="utf-8")) if os.path.isfile(o.cfg) else {}
    base = style_defaults(raw.get("style")).get("key_extract") or {}
    mine = raw.get("key_extract") or {}
    out = {}
    for kind in ("eye", "mouth"):
        s = dict(base.get(kind) or {}); s.update(mine.get(kind) or {})
        out[kind] = s
    return out


def key(o):
    """目・口のシート（61〜64）から、キーを取る（keyshape.py を、char.json の key_extract の順に走らせる）。
    前のキーは、作業フォルダの _tries/key_try<k>/ へ退ける。--out <フォルダ>: そのフォルダの key/ に取る（今のキーと比べるとき）"""
    kinds = [a for a in o.args if a in ("eye", "mouth")] or ["eye", "mouth"]
    spec = key_spec(o)
    dst = os.path.abspath(o.out) if o.out else o.work
    kd = os.path.join(dst, "key")
    nohair = os.path.join(o.work, "01_base_nohair_3x.png")
    plan = []
    for kind in kinds:
        for st in spec[kind].get("steps") or []:
            n = str(st["sheet"])
            if n not in JOBS:
                sys.exit("key_extract.%s の sheet %r が、char.json の extras.jobs にありません" % (kind, n))
            sheet = os.path.join(o.work, JOBS[n][0] + ".png")
            cmd = PY + [os.path.join(HERE, "keyshape.py"), kind, dst, sheet, st["grid"], st["names"], os.path.join(o.work, "_ref_%s.json" % n), nohair] \
                + [str(x) for x in (spec[kind].get("options") or []) + (st.get("options") or [])]
            plan.append((kind, n, st, cmd))
    for kind, n, st, cmd in plan:
        print("%-5s %s %s %s%s" % (kind, n, st["grid"], st["names"], ("  " + " ".join(cmd[10:])) if cmd[10:] else "") + ("  （二重の線は前の段のまま）" if st.get("keep_crease") else ""))
    if o.dry_run:
        return
    miss = sorted({p for c in plan for p in (c[3][5], c[3][8]) if not os.path.isfile(p)} | ({nohair} if not os.path.isfile(nohair) else set()))
    if miss:
        sys.exit("ありません: " + "・".join(miss))
    os.makedirs(kd, exist_ok=True)
    for kind in kinds:
        old = [f for f in os.listdir(kd) if f.startswith(kind) or f.startswith("_%s_check" % kind)]
        if old:
            k = 1
            while os.path.exists(os.path.join(dst, "_tries", "key_try%d" % k)) and os.path.exists(os.path.join(o.work, "_tries", "key_try%d" % k, old[0])):
                k += 1
            bk = os.path.join(dst, "_tries", "key_try%d" % k)
            os.makedirs(bk, exist_ok=True)
            for f in old:
                shutil.move(os.path.join(kd, f), os.path.join(bk, f))
            print("前の %s のキー %d 個を退けた: %s" % (kind, len(old), bk))
    for kind, n, st, cmd in plan:
        keep = None
        if st.get("keep_crease") and kind == "eye" and os.path.isfile(os.path.join(kd, "eye_crease.png")):
            keep = (open(os.path.join(kd, "eye_crease.png"), "rb").read(), json.load(open(os.path.join(kd, "eye.json"), encoding="utf-8")).get("crease"))
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        sys.stdout.write(r.stdout); sys.stderr.write(r.stderr)
        if r.returncode:
            sys.exit("keyshape.py が止まりました（%s %s）" % (kind, n))
        if keep:
            open(os.path.join(kd, "eye_crease.png"), "wb").write(keep[0])
            p = os.path.join(kd, "eye.json"); d = json.load(open(p, encoding="utf-8")); d["crease"] = keep[1]
            json.dump(d, open(p, "w"))
    print("キー: %s（次は PY model %s）" % (kd, o.char))
