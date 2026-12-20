# -*- coding: utf-8 -*-
# tahap build2.py: Lakukan pasca-pemrosesan lapisan (layer_ops dari char.json) sebelum rambut. Bagian setelah rambut adalah s85_layer_ops_post.py
# build2.py dijalankan secara berurutan di lokasi bernama sama (global) dengan tahapan lainnya (tidak berjalan secara independen di sini).
#
# layer_ops: Daftar tunggal operasi pasca-pemrosesan sesuai urutan pelaksanaannya. Satu proses adalah satu fungsi (op_<名前>(pengaturan, nomor)) di build/ops/<名前>.py.
#   "layer_ops": [
# {"op": "underlay", "layer": "torso", "under": ["lengan kiri", "lengan kanan"], ...},
# {"op": "joint_split", "dari": "lengan kiri", "atas": "lengan kiri atas", "bawah": "lengan bawah kiri", "potong": [[x, y], ...]},
# {"op": "skin_match", "layers": ["Lengan Bawah Kiri", "Lengan Bawah Kanan"]},
# {"op": "hair"}, ← Di sini, rangkai helai rambut dan rambut berlapis (s80_hair.py)
# {"op": "layer_cut_top", "layer": "berbasis kontur", "y": 800}
#   ]
# Jika {"op": "hair"} tidak ditulis, maka akan dilakukan di tempat yang sama seperti sebelumnya untuk setiap jenis pemrosesan (OPS_PRE_KINDS sebelum rambut, OPS_POST_KINDS setelah rambut).
# Angka (argumen kedua dari fungsi) adalah urutan (mulai dari 0) di antara proses-proses yang bertipe sama. Gunakan untuk nama gambar konfirmasi (_check/split_0.png, dll.).
# Cara penulisan yang sebelumnya (menulis underlay, split,... pada item tersendiri untuk tiap tipe) tidak akan terbaca lagi (jika ditulis akan berhenti dan memberitahukan. Tulis ulang menjadi layer_ops).

OPS_PRE_KINDS = ("underlay", "split", "joint_split", "layer_cut_curve", "layer_inpaint", "skin_match", "sclera_soft", "layer_peel")
OPS_POST_KINDS = ("layer_cut_top", "hat_parts", "layer_order")
LAYER_OP_FUNCS = {}                 # Jenis → Fungsi (didaftarkan oleh ops/<種類>.py)


def load_layer_ops_():
    """ops/ の処理を読み込む（_common.py が先 = 名前の順）"""
    for f in sorted(os.listdir(os.path.join(STAGE_DIR, "ops"))):
        if f.endswith(".py"):
            p = os.path.join(STAGE_DIR, "ops", f)
            exec(compile(open(p, encoding="utf-8").read(), p, "exec"), globals())


def layer_ops_list_(char):
    """char.json から、(髪より前の処理, 髪のあとの処理) を作る。どちらも [(種類, 設定, 番号), ...]"""
    legacy = [k for k in OPS_PRE_KINDS + OPS_POST_KINDS if k in char]
    if legacy:
        sys.exit("char.json: 前の書き方の %s は、もう読みません。layer_ops に、行う順に {\"op\": \"<種類>\", ...} で書き直します（WORKFLOW.md の「レイヤーの後処理を、行う順に並べる」）" % "・".join(legacy))
    ops = list(char.get("layer_ops") or [])
    bad = [o.get("op") for o in ops if o.get("op") != "hair" and o.get("op") not in LAYER_OP_FUNCS]
    if bad:
        sys.exit("char.json の layer_ops: 知らない処理 %s（使えるのは %s と hair）" % ("・".join(map(str, bad)), "・".join(sorted(LAYER_OP_FUNCS))))
    n_hair = sum(1 for o in ops if o.get("op") == "hair")
    if n_hair > 1:
        sys.exit('char.json の layer_ops: {"op": "hair"} は 1 つだけ書けます')
    count, pre, post = {}, [], []
    after_hair = False
    for o in ops:
        k = o["op"]
        if k == "hair":
            after_hair = True
            continue
        n = count.get(k, 0)
        count[k] = n + 1
        (post if (after_hair if n_hair else k in OPS_POST_KINDS) else pre).append((k, o, n))
    # Nilai awal untuk menghaluskan bagian tepi bagian putih mata (sclera_soft_default di char.json. Termasuk dalam nilai awal "format": 2).
    # Karakter (usagi) yang menulis sclera_soft di layer_ops hanya melakukan itu (tidak melakukannya dua kali). Karakter yang tidak digunakan adalah "sclera_soft_default": null
    ssd = char.get("sclera_soft_default")
    if isinstance(ssd, dict) and not any(k == "sclera_soft" for k, _, _ in pre + post):
        n = count.get("sclera_soft", 0)
        count["sclera_soft"] = n + 1
        pre.append(("sclera_soft", dict(ssd, op="sclera_soft"), n))
    return pre, post


def run_layer_ops_(ops):
    for kind, o, n in ops:
        LAYER_OP_FUNCS[kind](o, n)


load_layer_ops_()
LAYER_OPS_PRE, LAYER_OPS_POST = layer_ops_list_(CHAR)
run_layer_ops_(LAYER_OPS_PRE)
