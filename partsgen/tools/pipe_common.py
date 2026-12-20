# -*- coding: utf-8 -*-
"""pipeline.py の共通の部分: 場所・描かせる絵の表（JOBS など）・キャラの設定の読み込み（setup）・子の処理を走らせる（run）。
リファクタリング C5 で pipeline.py から分けた（式は前と同じ）。JOBS・SQUARE は setup が中身を足す（入れ物は 1 つ。どのファイルからも同じ物）"""
import sys, os, json, glob, shutil, subprocess, threading, time, argparse

sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
PARTSGEN = os.path.dirname(HERE)
ROOT = os.path.dirname(PARTSGEN)            # Keshin2D
PY = [sys.executable, "-I"]
sys.path.insert(0, HERE)
import kenv, genlib
from charfmt import with_defaults, unknown_keys, style_defaults

# nomor -> (nama keluaran, masukan {nama dalam arahan: gambar folder kerja})
JOBS = {
    "00f": ("00f_full", {"src": "src"}),     # Gambar referensi seluruh tubuh (dari ujung kepala sampai ujung kaki. Awal tahap 1. Koordinat penempatan sampel pada 00 dan benda di luar 00)
    "00": ("00_base", {"src": "src"}),
    "01": ("01_base_nohair", {"base": "00_base"}),
    "03": ("03_front_hair", {"base": "00_base", "nohair": "01_base_nohair"}),
    "03b": ("03b_front_hair_only", {"front": "03_front_hair"}),
    "04": ("04_back_hair", {"base": "00_base", "nohair": "01_base_nohair"}),
    "05": ("05_twintails", {"base": "00_base", "nohair": "01_base_nohair"}),
    "09": ("09_bangs_only", {"hair": "03b_front_hair_only"}),
    "10": ("10_side_hair_only", {"hair": "03b_front_hair_only"}),
    "11": ("11_neck_down", {"nohair": "01_base_nohair"}),
    "12": ("12_hat", {"base": "00_base", "nohair": "01_base_nohair"}),
    "13": ("13_ornament", {"base": "00_base", "nohair": "01_base_nohair"}),
    "21": ("21_sweat", {"nohair": "01_base_nohair"}),
    "22": ("22_iris_heart", {"eye": "_eye_ref"}),
    "23": ("23_iris_star", {"eye": "_eye_ref"}),
    "24": ("24_iris_swirl", {"eye": "_eye_ref"}),
    "25": ("25_iris_dark", {"eye": "_eye_ref"}),
    "26": ("26_tears_eye", {"eye": "_eyec_ref"}),
    "30": ("30_iris_base", {"eye": "_eye_ref"}),
    "31": ("31_eye_frame", {"eye": "_eye_ref"}),
    "33": ("33_brow", {"brow": "_brow_ref"}),
    "35": ("35_ear", {"ear": "_ear_ref"}),
    "36": ("36_head", {"head": "_head_ref"}),
}
SQUARE = {"22", "23", "24", "25", "26", "30", "31", "33", "35", "36"}           # Gambar tanpa perataan (juga tidak diperbesar)
# Gambar diteruskan ke build2.py sebagai variabel lingkungan
MODEL_ENV = {"FRONT_ONLY": "03b_front_hair_only", "BANGS_ONLY": "09_bangs_only", "SIDE_ONLY": "10_side_hair_only",
             "NECKDOWN": "11_neck_down", "HAT": "12_hat", "ORNAMENT": "13_ornament", "SWEAT": "21_sweat"}
MODEL_ENV_RAW = {"HEAD": "36_head", "BROW": "33_brow", "EAR": "35_ear", "IRIS_BASE": "30_iris_base", "EYE_FRAME": "31_eye_frame", "IRIS_HEART": "22_iris_heart", "IRIS_STAR": "23_iris_star", "IRIS_SWIRL": "24_iris_swirl", "IRIS_DARK": "25_iris_dark",
                 "TEARS_EYE": "26_tears_eye"}
# Instruksi umum pada lembar berbentuk kunci (tahap 5c). Jika chars/<キャラ名>/prompts/prompt_<番号>.txt tidak ada, gunakan ini
# (61-64 dan opsi kedua 65-68 adalah direktif yang sama. Nama yang akan disimpan diteruskan dengan mengganti {OUT} di direktif.)
KEY_PROMPTS = {"61": "key_eye1.txt", "65": "key_eye1.txt", "63": "key_eye2.txt", "67": "key_eye2.txt",
               "62": "sheet_mouth.txt", "66": "sheet_mouth.txt", "64": "key_mouth2.txt", "68": "key_mouth2.txt"}


def prompt_path(o, n):
    """その番号の指示文（無ければ None）。キャラ用 → 表情のスタイルの共通（codex/styles/<style>/。char.json の "style" が cute 以外のとき）
    → 共通の prompt_<番号>.txt → キーの形のシートの共通の指示文、の順。draw・prep・status は、みなここを通る"""
    cands = [os.path.join(o.chardir, "prompts", "prompt_%s.txt" % n)]
    st = (getattr(o, "conf", None) or {}).get("style")
    if st and st != "cute":
        cands.append(os.path.join(HERE, "codex", "styles", st, "prompt_%s.txt" % n))
        if n in KEY_PROMPTS:
            cands.append(os.path.join(HERE, "codex", "styles", st, KEY_PROMPTS[n]))
    cands.append(os.path.join(HERE, "codex", "prompt_%s.txt" % n))
    if n in KEY_PROMPTS:
        cands.append(os.path.join(HERE, "codex", KEY_PROMPTS[n]))
    return next((p for p in cands if os.path.isfile(p)), None)


def setup(o):
    o.chardir = os.path.join(PARTSGEN, "chars", o.char)
    o.cfg = os.path.join(o.chardir, "char.json")
    if o.work:
        o.work = os.path.abspath(o.work)
        if not kenv.is_ascii(o.work):
            sys.exit("作業フォルダのパスに日本語などが入っています。--work には、英数字だけのパスを指定してください: " + o.work)
    else:
        o.work = kenv.char_work(o.char)
    os.makedirs(o.work, exist_ok=True)
    raw = json.load(open(o.cfg, encoding="utf-8")) if os.path.isfile(o.cfg) else {}
    # Jika Anda tidak mengetahui nama suatu item (seperti nama yang salah eja), item tersebut tidak akan berfungsi dan tidak ada yang akan dikatakan, jadi beri tahu saya (jangan hentikan. unknown_keys di charfmt.py)
    unk = unknown_keys(raw)
    if unk:
        print("注意: char.json に、道具が知らない項目があります（書いても効きません。つづりを確かめます。新しい項目なら partsgen/tools/build/char_keys.json に足します）: "
              + "・".join(unk), flush=True)
    o.conf = with_defaults(raw)   # "format": Jika 2, masukkan nilai awal (charfmt.py)
    # Gambar tambahan untuk setiap karakter (mengguncang objek, dll). char.json extras.jobs = {angka: {"keluar": nama, "ref": {"nama": nama dalam teks instruksi, "dari": gambar asli, "kotak": rentang 3 kali gambar (atau seluruh gambar jika dihilangkan), "pad": persentase margin, "panjang": sisi panjang sampel}}}
    # Berikan contoh (bagian gambar asli yang diperbesar) dan cetak dalam ukuran besar, dan pada tahap tempat, letakkan pada posisi semula berdasarkan kesesuaian dengan contoh.
    o.extra = (o.conf.get("extras") or {}).get("jobs") or {}
    for n, j in o.extra.items():
        if j.get("mirror"):
            continue                                                         # Jangan biarkan mereka menggambar (gunakan gambar lain dengan memutarnya ke kiri dan ke kanan)
        ins = {j["ref"]["name"]: "_ref_" + n}
        if j["ref"].get("guides"):
            ins[j["ref"]["name"] + "_guide"] = "_ref_%s_guide" % n          # Sampel dengan garis skala yang digambar (saya tidak akan memberikannya kepada Anda jika Anda tidak menulisnya)
        for xr in j.get("extra_refs") or []:
            ins[xr["name"]] = "_xref_%s_%s" % (n, xr["name"])             # Sampel lain (bagian dari lukisan asli, dll. Saya tidak akan memberikannya kepada Anda kecuali Anda menuliskannya)
        JOBS[n] = (j["out"], ins)
        SQUARE.add(n)
    # Tambahkan atau ganti gambar yang Anda berikan pada gambar dengan nomor tetap. "job_inputs" di char.json: {"00": {"src": "src", "front": "front"}}
    # (Nama dalam instruksi: gambar folder kerja). Gunakan ini ketika hanya menggambar ulang pewarnaan menggunakan gambar standar yang disetujui sebagai sampel.
    for n, ins in (o.conf.get("job_inputs") or {}).items():
        if n in JOBS:
            JOBS[n] = (JOBS[n][0], dict(ins))
    # Jika Anda memiliki gambar referensi seluruh tubuh (00f_full), berikan ke 00 sebagai sampel (nama di petunjuk lengkap. 00 akan memperbesar bagian di atasnya tanpa mengubah proporsinya)
    if os.path.isfile(os.path.join(o.work, "00f_full.png")) and "full" not in JOBS["00"][1]:
        JOBS["00"] = (JOBS["00"][0], dict(JOBS["00"][1], full="00f_full"))
    os.environ["CHARCFG"] = o.cfg if os.path.isfile(o.cfg) else ""
    if not os.environ["CHARCFG"]:
        del os.environ["CHARCFG"]


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def need(o, stem):
    p = os.path.join(o.work, stem + "_3x.png")
    if not os.path.isfile(p):
        sys.exit("絵がありません（先に draw と upscale を）: " + p)
    return p
