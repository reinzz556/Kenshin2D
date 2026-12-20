# -*- coding: utf-8 -*-
"""eyeedge.py <probe の出力.jsonl> <モデルのフォルダ（model.json のある所）> [--json output.json] [--ketat]

Saat Anda menggerakkan wajah, ini menunjukkan seberapa jauh posisi mata (bagian putih mata, bulu mata bagian atas, bulu mata bagian bawah, dan sudut luar mata) dan alis ke dalam dari garis luar wajah** untuk setiap postur dan untuk setiap mata.
Tambahkan OK, WARN (lihat dan putuskan), dan FIX (perbaiki).
  Margin = Contour - Tepi luar bagian (dalam piksel dalam koordinat model). **− berarti tepi luar berada di luar kontur**.
  R = mata di sebelah kiri layar (dibandingkan kontur kiri), L = mata di sebelah kanan layar (dibandingkan kontur kanan). Ukur juga dari depan (yaw=0), tepat di bawah, dan tepat di atas (sebelumnya hanya mata belakang yang menghadap ke samping).

Cara menggunakan (dengan Keshin2D):
  simpul partsgen/tools/ref/probe.mjs usagi "yaw=0&pgrid=1" "yaw=30&pgrid=1" "yaw=0&pitch=-25&pgrid=1" … > p.jsonl
  ./.venv/Scripts/python.exe -I partsgen/tools/ref/eyeedge.py p.jsonl models/usagi [--json eyeedge.json] [--strict]
  (Biasanya pipeline.py verifikasi menjalankan probe.mjs dengan sikap 15 dan menyebutnya.)

Cara mengukur:
  - Jika Anda menambahkan &pgrid=1 ke probe.mjs, mesin (?probe=1 di js/avatar.js) akan memberi tahu Anda di mana memproyeksikan titik kisi di sekitar mata dan alis Anda di layar berdasarkan postur tubuh Anda saat ini.
    (Putih mata = pergerakan mata, bulu mata, bulu mata bagian bawah, sudut luar garis mata = pergerakan mata + sudut luar bulu mataX (tune.lash), alis = pergerakan alis).
    Di sini, ambil piksel di tepi luar gambar bagian (model/<名前>/parts/) untuk setiap baris, salin menggunakan kisi, dan bandingkan dengan garis tepi pada ketinggian yang sama.
  - Garis tanpa pgrid (keluaran probe sebelumnya) hanya mengukur bagian putih mata dengan perkiraan yang sama seperti sebelumnya (tepi luar bagian putih mata = bagian tengah pupil + perbesaran lebar × pupil ke sudut luar).
  - Apakah "terlihat" saat digambar di luar garis tepi ditentukan oleh topeng mesin (js/render.js): Bagian putih mata/pupil selalu hanya berada di dalam garis luar (bagian yang menonjol terpotong dan terkelupas).
    Bulu mata bagian atas digambar di luar garis tepi ketika tune.lash > 0. Jika eyeLineClip di model.json benar, garis bulu mata bawah dan sudut luar hanya akan digambar di dalam garis tepi.
    Kalau tidak, sama saja dengan bulu mata bagian atas. Selalu gambar alis di luar garis luarnya. Saya tidak akan melihat ke sini untuk melihat apakah itu disembunyikan oleh rambut (lihat lembar verifikasi).

Penilaian (usagi dan akuma tidak diperbaiki, dan kuro yang matanya menonjol di luar garis besar diputuskan untuk diperbaiki):
  Mata putih: Margin depan kurang dari 15 → PERINGATAN. Dalam postur apapun, jumlah kontur yang hilang lebih dari 20 → PERINGATAN, lebih dari 35 → PERBAIKI
  Garis bulu mata bawah/sudut mata (saat menggambar di luar garis tepi): 10 atau lebih di luar garis tepi → FIX ("eyeLineClip": true atau tune.lash 0)
  Bulu mata bagian atas (tune.lash > 0): 35 atau lebih di luar garis luar → FIX (tune.lash 0, downMax/yawMax)
  Alis: Di luar kontur 20 atau lebih → PERINGATAN
  --strict: Keluar dari kode 1 jika ada setidaknya satu FIX

Yaw dan pitch URL sama dengan mesin, dan disesuaikan dengan sudut sebenarnya di batas atas orientasi model (yawMax, upMax, downMax of tune in model.json)
(yaw=30 adalah batas atas kiri dan kanan penuh, pitch=25 adalah batas atas, pitch=-25 adalah batas bawah).
Perkiraan bagaimana lebar mata menyusut (garis tanpa pgrid.zx dari makeGroup. Mata mesin adalah 0,55) jika Anda mengganti mesin."""
import sys, os, json, math, argparse
import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")

# Ambang batas (piksel koordinat model)
WHITE_FRONT_WARN = 15.0
WHITE_CUT_WARN, WHITE_CUT_FIX = 20.0, 35.0
UNDER_OUT_FIX = 10.0
LASH_OUT_FIX = 35.0
BROW_OUT_WARN = 20.0
ZX = 0.55                                   # makeEye di js/eyes.js: makeGroup(…, 0,65 * R0, 0,55, …)


def edge_x(pts, y, right):
    """輪郭（画面の座標）の、高さ y での x。pts = [xl, yl, xr, yr] の列。読めなければ None"""
    P = [(p[3], p[2]) if right else (p[1], p[0]) for p in pts]
    best = None
    for (y0, x0), (y1, x1) in zip(P, P[1:]):
        if (y0 - y) * (y1 - y) <= 0 and y0 != y1:
            x = x0 + (x1 - x0) * (y - y0) / (y1 - y0)
            if best is None or (right and x > best) or (not right and x < best):
                best = x
    return best


def outer_profile(mdir, layer, right, step=2):
    """パーツの絵の、外の側（right なら右）の端の画素を、行ごとに [(x, y)]（モデルの座標）で返す。無ければ []"""
    p = os.path.join(mdir, "parts", layer["src"])
    if not os.path.isfile(p):
        return []
    a = np.asarray(Image.open(p).convert("RGBA"))[..., 3] > 128
    out = []
    for yy in range(0, a.shape[0], step):
        xs = np.nonzero(a[yy])[0]
        if len(xs):
            out.append((layer["x"] + (xs.max() + 1 if right else xs.min()), layer["y"] + yy))
    return out


def grid_map(g, x, y):
    """エンジンの格子（{x0, y0, st, nx, ny, p}）で、点 (x, y) を画面へ写す（双一次の補間）。格子の外なら None"""
    fx, fy = (x - g["x0"]) / g["st"], (y - g["y0"]) / g["st"]
    if fx < 0 or fy < 0 or fx > g["nx"] - 1 or fy > g["ny"] - 1:
        return None
    i0, j0 = min(int(fx), g["nx"] - 2), min(int(fy), g["ny"] - 2)
    tx, ty = fx - i0, fy - j0
    P = g["p"]

    def at(i, j):
        k = (j * g["nx"] + i) * 2
        return P[k], P[k + 1]
    a, b, c, d = at(i0, j0), at(i0 + 1, j0), at(i0, j0 + 1), at(i0 + 1, j0 + 1)
    X = (a[0] * (1 - tx) + b[0] * tx) * (1 - ty) + (c[0] * (1 - tx) + d[0] * tx) * ty
    Y = (a[1] * (1 - tx) + b[1] * tx) * (1 - ty) + (c[1] * (1 - tx) + d[1] * tx) * ty
    return X, Y


def worst_margin(prof, g, pts, right):
    """パーツの外の端の点を写して、輪郭との余裕（− は外）のいちばん小さい値。測れなければ None"""
    side = 1 if right else -1
    best = None
    for x, y in prof:
        m = grid_map(g, x, y)
        if m is None:
            continue
        cx = edge_x(pts, m[1], right)
        if cx is None:
            continue
        v = (cx - m[0]) * side
        if best is None or v < best:
            best = v
    return best


def analyze(rows, mdir):
    m = json.load(open(os.path.join(mdir, "model.json"), encoding="utf-8"))
    C = m["curves"]
    E = C["eyeL"]["iris"][0] - C["eyeR"]["iris"][0]
    T = m.get("tune") or {}
    YAW_MAX, UP_MAX, DOWN_MAX = float(T.get("yawMax", 20)), float(T.get("upMax", 5)), float(T.get("downMax", 5))   # Jika tidak, nilainya adalah default mesin (TUNE dari js/avatar.js)
    lash_t = float(T.get("lash", 0) or 0)
    clip = bool(m.get("eyeLineClip"))
    by = {l["name"]: l for l in m["layers"]}
    prof = {}
    for k in ("R", "L"):
        right = k == "L"
        for part, nm in (("white", "白目"), ("lash", "目キー_open"), ("under", "目キー_under"), ("corner", "目キー_corner"), ("brow", "眉毛")):
            L = by.get(nm + k)
            prof[(k, part)] = outer_profile(mdir, L, right) if L else []
    poses = []
    for r in rows:
        if r.get("error"):
            poses.append({"q": r["q"], "error": r["error"]}); continue
        q = dict(kv.split("=", 1) for kv in r["q"].split("&") if "=" in kv)
        uy, up = float(q.get("yaw", 0)), float(q.get("pitch", 0))
        yaw = uy / 30.0 * YAW_MAX; pit = up / 25.0 * (UP_MAX if up > 0 else DOWN_MAX)   # js/avatar.js: yaw = F.yaw / 30 × yawMax …
        g = r.get("grid")
        if g:
            lash_t = float(g.get("lashTune", lash_t)); clip = bool(g.get("eyeLineClip", clip))
        po = {"q": r["q"], "yaw": uy, "pitch": up, "deg": [round(yaw, 1), round(pit, 1)]}
        for k in ("R", "L"):
            right = k == "L"
            d = {}
            if g:
                for part in ("white", "lash", "under", "corner"):
                    gg = g["eye"][k] if part == "white" else g["lash"][k]
                    v = worst_margin(prof[(k, part)], gg, r["pts"], right) if prof[(k, part)] else None
                    if v is not None:
                        d[part] = round(v, 1)
                if g.get("brow", {}).get(k) and prof[(k, "brow")]:
                    v = worst_margin(prof[(k, "brow")], g["brow"][k], r["pts"], right)
                    if v is not None:
                        d["brow"] = round(v, 1)
            else:
                # Perkiraan yang sama seperti sebelumnya (hanya bagian putih mata): pusat pupil + perbesaran lebar × pupil ke sudut luar mata. Ukur tinggi pupil dan kelopak mata bawah (40 piksel di bawah)
                c = C["eye" + k]; side = 1 if right else -1
                s = math.sin(math.radians(abs(yaw))); co = math.cos(math.radians(yaw))
                far = (yaw > 0) == right and yaw != 0
                sx = max(0.35, co - ZX * s) if far else co
                outer = c["xb"] if right else c["xa"]
                ex, ey = r["e"][k]
                xo = ex + sx * (outer - c["iris"][0])
                vs = []
                for dy in (0, 40):
                    cx = edge_x(r["pts"], ey + dy * math.cos(math.radians(pit)), right)
                    if cx is not None:
                        vs.append((cx - xo) * side)
                if vs:
                    d["white"] = round(min(vs), 1)
            po[k] = d
        # Posisi bagian wajah (deviasi horizontal dari tengah mata ± jarak antar mata; hidung, mulut, dagu)
        try:
            mx = (r["e"]["R"][0] + r["e"]["L"][0]) / 2
            po["rel"] = {"nose": round((r["nose"][0] - mx) / E, 3), "mouth": round((r["mouth"][0] - mx) / E, 3), "chin": round((r["chin"][0] - mx) / E, 3)}
        except (KeyError, TypeError):
            pass
        poses.append(po)
    # keputusan
    F = []

    def add(level, key, msg, hint):
        F.append({"level": level, "key": key, "msg": msg, "hint": hint})
    front = [p for p in poses if not p.get("error") and p["yaw"] == 0 and p["pitch"] == 0]
    if front:
        for k in ("R", "L"):
            v = front[0][k].get("white")
            if v is not None and v < WHITE_FRONT_WARN:
                add("WARN", "white_front_" + k, "正面で、%s の白目の外の端から輪郭まで %.1f 画素（%.0f 未満。顔の幅に対して目が大きい・外寄り）" % (k, v, WHITE_FRONT_WARN),
                    "動かしたとき欠けやすい。tune の downMax・yawMax を控えめに、tune.lash 0。輪郭と目の左右のずれも見る（head_fit_jaw）")
    for part, lab in (("white", "白目"), ("lash", "上まつげ"), ("under", "下まつげ"), ("corner", "目尻の線"), ("brow", "眉")):
        worst = None
        for p in poses:
            if p.get("error"):
                continue
            for k in ("R", "L"):
                v = p[k].get(part)
                if v is not None and (worst is None or v < worst[0]):
                    worst = (v, p["q"], k)
        if worst is None:
            continue
        v, q, k = worst
        out = -v
        if part == "white":
            if out > WHITE_CUT_FIX:
                add("FIX", "white_cut", "白目が、輪郭で %.1f 画素 欠ける（%s の %s。%.0f を超える）" % (out, q, k, WHITE_CUT_FIX),
                    "tune の downMax・yawMax を下げる、faceDown を上げる、eyeFit を下げる")
            elif out > WHITE_CUT_WARN:
                add("WARN", "white_cut", "白目が、輪郭で %.1f 画素 欠ける（%s の %s）" % (out, q, k), "シートで、目が短く見えないか確かめる")
        elif part == "lash":
            if lash_t > 0 and out >= LASH_OUT_FIX:
                add("FIX", "lash_out", "上まつげが、輪郭の外へ %.1f 画素 出る（%s の %s。tune.lash %.2f）" % (out, q, k, lash_t),
                    "tune.lash を 0 に（輪郭の中に切る）、または downMax・yawMax を下げる")
        elif part in ("under", "corner"):
            if lash_t > 0 and not clip and out >= UNDER_OUT_FIX:
                add("FIX", part + "_out", "%sが、輪郭の外へ %.1f 画素 出る（%s の %s。輪郭の外にも描く設定: tune.lash %.2f・eyeLineClip なし）" % (lab, out, q, k, lash_t),
                    '"eyeLineClip": true（char.json）か、tune.lash 0')
        elif part == "brow":
            if out >= BROW_OUT_WARN:
                add("WARN", "brow_out", "眉の端が、輪郭の外へ %.1f 画素 出る（%s の %s）" % (out, q, k), "髪で隠れるかをシートで見る。気になれば yawMax・downMax を下げる")
    order = {"FIX": 0, "WARN": 1}
    F.sort(key=lambda f: order.get(f["level"], 2))
    return {"model": os.path.basename(os.path.normpath(mdir)), "E": round(E, 1), "lash": lash_t, "eyeLineClip": clip,
            "tune": {k: T.get(k) for k in ("yawMax", "upMax", "downMax", "lash", "eyeFit", "faceDown")},
            "poses": poses, "findings": F,
            "summary": {"FIX": sum(f["level"] == "FIX" for f in F), "WARN": sum(f["level"] == "WARN" for f in F)}}


def show(res):
    print("E（正面の両目の間隔）= %.1f 画素   tune.lash %.2f   eyeLineClip %s" % (res["E"], res["lash"], res["eyeLineClip"]))
    print("余裕 = 輪郭 − 外の端（− は輪郭の外）。白目 / 上まつげ / 下まつげ / 目尻の線 / 眉")
    cols = ("white", "lash", "under", "corner", "brow")
    f = lambda v: "%7s" % ("—" if v is None else "%+.1f" % v)
    print("%-28s %-38s %-38s" % ("姿勢", "R（画面左の目）", "L（画面右の目）"))
    for p in res["poses"]:
        if p.get("error"):
            print("%-28s （%s）" % (p["q"], p["error"])); continue
        print("%-28s %s   %s" % (p["q"].replace("&pgrid=1", ""), "".join(f(p["R"].get(c)) for c in cols), "".join(f(p["L"].get(c)) for c in cols)))
    print()
    for x in res["findings"]:
        print("%-4s %s\n     → %s" % (x["level"], x["msg"], x["hint"]))
    s = res["summary"]
    print("FIX %d・WARN %d" % (s["FIX"], s["WARN"]) if (s["FIX"] or s["WARN"]) else "OK（目と眉は、どの姿勢でも輪郭の内側）")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("probe"); ap.add_argument("mdir")
    ap.add_argument("--json", help="結果を JSON で書く")
    ap.add_argument("--strict", action="store_true", help="FIX があれば終了コード 1")
    o = ap.parse_args()
    rows = [json.loads(l) for l in open(o.probe, encoding="utf-8") if l.strip()]
    res = analyze(rows, o.mdir)
    show(res)
    if o.json:
        json.dump(res, open(o.json, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    sys.exit(1 if (o.strict and res["summary"]["FIX"]) else 0)
