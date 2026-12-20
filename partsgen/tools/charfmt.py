# -*- coding: utf-8 -*-
"""Masukkan nilai awal untuk setiap versi ("format") char.json (Keshin2D Unlimited).

  "format": 2 Cara menulis Tidak Terbatas. Masukkan nilai dari build/format2_defaults.json ke dalam item yang tidak ditulis.
                 (Seluruh tubuh, gerakan halus, penyelesaian wajah, mulut kamera. Nilai ditentukan oleh USAGI).
  "style": "keren" Gaya ekspresi wajah (ditulis bersama dengan "format": 2). Pembuatan lapisan/format2_style_cool.json di atas format2_defaults.json
                 (Tipe keren: mulut berbentuk perahu lonjong, gigi ganda di satu sisi, alis tidak membentuk garis melengkung, gerakan tenang. Nilai ditentukan oleh kuro).
                 Kalau tidak tertulis/"imut", cukup format2_defaults.json (sama seperti sebelumnya). Jika Anda tidak tahu nilainya, berhentilah dan beri tahu saya.
  Jangan menulis, menghentikan dan memberi tahu (cara penulisan sebelumnya = mode kompatibilitas yang tidak memasukkan nilai awal telah dihapus ketika dipisahkan dari sistem Rotejin).

Alat yang membaca char.json (common.py, build.py, eye.py, extras.py, pipeline.py) lolos with_defaults segera setelah membacanya.

Nama item yang tidak dikenal (seperti nama yang salah eja, dll., tidak berfungsi dan tidak mengatakan apa-apa) diambil oleh unknown_keys (pipeline.py akan memberi tahu Anda, itu tidak akan menghentikan Anda).
Nama yang dikenal: build/char_keys.json di atas. Di dalam tune, eyeTune, dan bodyY adalah mesinnya (js/). op di layer_ops adalah nama file build/ops/."""
import os, re, glob, json, copy, difflib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
DEFAULTS_PATH = os.path.join(HERE, "build", "format2_defaults.json")
# Gaya ekspresi wajah ("gaya" di char.json). "imut" adalah format2_defaults.json itu sendiri. Selebihnya, overlay build/format2_style_<名前>.json
STYLES = ("cute", "cool")
STYLE_PATH = os.path.join(HERE, "build", "format2_style_%s.json")
KEYS_PATH = os.path.join(HERE, "build", "char_keys.json")


def known_keys():
    """{"top": 一番上の名前, "tune"・"eyeTune"・"bodyY": 中の名前, "op": layer_ops の op の名前}。中の名前は、使う所（エンジン・道具）から読む"""
    # Baca juga folder di bawah js/ (nama relatif terhadap js/. presets.js tepat di bawah tetap "presets.js")
    js = {os.path.relpath(p, os.path.join(ROOT, "js")).replace(os.sep, "/"): open(p, encoding="utf-8").read()
          for p in glob.glob(os.path.join(ROOT, "js", "**", "*.js"), recursive=True)}

    def preset(name):     # ekspor const <name> di js/presets.js = [ { kunci: '…', … }, … ];
        m = re.search(r"export const %s = \[(.*?)\n\];" % name, js.get("presets.js", ""), re.S)
        return set(re.findall(r"key: '(\w+)'", m.group(1))) if m else set()
    body = set()
    for t in js.values():
        body |= set(re.findall(r"(?:BODY_Y|model\.bodyY)\.(\w+)", t))
    ops = {f[:-3] for f in os.listdir(os.path.join(HERE, "build", "ops")) if f.endswith(".py") and not f.startswith("_")} | {"hair"}
    return {"top": set(json.load(open(KEYS_PATH, encoding="utf-8"))["top"]), "tune": preset("TUNE"), "eyeTune": preset("EYE_TUNE"), "bodyY": body, "op": ops}


def unknown_keys(char, known=None):
    """char（読んだままの char.json）の、知らない項目の名前の一覧（「名前（もしかして …）」の文字列）。_ で始まる名前と note は見ない"""
    K = known or known_keys()
    out = []

    def check(names, pool, prefix=""):
        for k in names:
            if isinstance(k, str) and (k.startswith("_") or k == "note"):
                continue
            if k not in pool:
                near = difflib.get_close_matches(str(k), sorted(pool), n=1, cutoff=0.75)
                out.append(prefix + str(k) + ("（もしかして %s）" % (prefix + near[0]) if near else ""))
    if not isinstance(char, dict):
        return out
    check(char, K["top"])
    for sec in ("tune", "eyeTune", "bodyY"):
        if isinstance(char.get(sec), dict):
            check(char[sec], K[sec], sec + ".")
    ops = char.get("layer_ops")
    if isinstance(ops, list):
        check([o.get("op") for o in ops if isinstance(o, dict)], K["op"], "layer_ops の op: ")
    return out


def format2_defaults():
    d = json.load(open(DEFAULTS_PATH, encoding="utf-8"))
    return {k: v for k, v in d.items() if not k.startswith("_")}


def style_defaults(style):
    """表情のスタイルごとの初期値。書かない（None）・"cute" は format2_defaults() のまま。
    "cool" などは、format2_defaults() の項目を、format2_style_<名前>.json の同じ項目で、まるごと入れ替える
    （merged で合わせると、かわいい系の expr の「ハート」「むぅ」や exprAlt が残る）。知らない値は止まる"""
    if style is None or style == "cute":
        return format2_defaults()
    if style not in STYLES:
        raise SystemExit("char.json の \"style\" が %r です。書けるのは %s のどれか（書かなければ cute）" % (style, "・".join(STYLES)))
    base = format2_defaults()
    over = json.load(open(STYLE_PATH % style, encoding="utf-8"))
    for k, v in over.items():
        if not k.startswith("_"):
            base[k] = copy.deepcopy(v)
    return base


def merged(default, value):
    """書いた値と初期値を合わせた値。中が {…} どうしなら、書いた中の項目だけ入れ替える（並びは初期値の順、足した項目はそのあと）"""
    if isinstance(default, dict) and isinstance(value, dict):
        out = copy.deepcopy(default)
        out.update(value)
        return out
    return value


def with_defaults(char):
    """char（読んだ char.json）に、版ごとの初期値を入れて返す（同じ dict を書き換える）。null と書いた項目は、null のまま（使わない）。
    設定ファイルが無い（空の {}）ときは、そのまま返す"""
    if not isinstance(char, dict) or not char:
        return char
    if char.get("format") != 2:
        raise SystemExit("char.json に \"format\": 2 がありません（または知らない版 %r）。Unlimited の書き方のキャラは \"format\": 2 と書きます"
                         "（partsgen/chars/_template/char.json と同じ）" % (char.get("format"),))
    # "style" tetap di char hanya ketika ditulis (jika tidak ditulis, tidak ada yang ditambahkan = sama seperti sebelumnya)
    for k, v in style_defaults(char.get("style")).items():
        if k not in char:
            char[k] = copy.deepcopy(v)
        elif char[k] is not None:
            char[k] = merged(v, char[k])
    return char
