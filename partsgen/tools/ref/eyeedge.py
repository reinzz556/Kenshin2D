# -*- coding: utf-8 -*-
"""eyeedge.py <probe の出力.jsonl> <モデルのフォルダ（model.json のある所）> [--json 出力.json] [--strict]

顔を動かしたとき、**目（白目・上まつげ・下まつげ・目尻の線）と眉が、顔の輪郭より、どれだけ内側にあるか**を、姿勢ごと・両目ごとに出し、
OK・WARN（見て決める）・FIX（直す）を付ける。
  余裕 = 輪郭 − パーツの外の端（モデルの座標の画素）。**− は、外の端が輪郭の外**。
  R = 画面左の目（左の輪郭と比べる）、L = 画面右の目（右の輪郭と比べる）。正面（yaw=0）・真下・真上も測る（前は、横を向いた奥の目だけだった）。

使い方（Keshin2D で）:
  node partsgen/tools/ref/probe.mjs usagi "yaw=0&pgrid=1" "yaw=30&pgrid=1" "yaw=0&pitch=-25&pgrid=1" … > p.jsonl
  ./.venv/Scripts/python.exe -I partsgen/tools/ref/eyeedge.py p.jsonl models/usagi [--json eyeedge.json] [--strict]
  （ふつうは pipeline.py verify が、15 の姿勢で probe.mjs を走らせて、これを呼ぶ）

測り方:
  - probe.mjs に &pgrid=1 を付けると、エンジン（js/avatar.js の ?probe=1）が、目と眉のまわりの格子の点を、今の姿勢で画面のどこへ写すかを出す
    （白目 = 目の動き、まつげ・下まつげ・目尻の線 = 目の動き＋目尻のはね lashX（tune.lash）、眉 = 眉の動き）。
    ここで、パーツの絵（models/<名前>/parts/）の、外の側の端の画素を行ごとに取り、その格子で写して、同じ高さの輪郭と比べる。
  - pgrid の無い行（前の probe の出力）は、前と同じ近似（白目の外の端 = 瞳の中心 + 幅の倍率 × 瞳から目尻まで）で、白目だけ測る。
  - 輪郭の外に描かれて「見える」かは、エンジンのマスクで決まる（js/render.js）: 白目・瞳は、いつも輪郭の中だけ（はみ出す分は、切れて欠ける）。
    上まつげは tune.lash > 0 のとき輪郭の外にも描く。下まつげ・目尻の線は、model.json の eyeLineClip が true なら輪郭の中だけ、
    そうでなければ上まつげと同じ。眉は、いつも輪郭の外にも描く。髪で隠れるかは、ここでは見ない（verify のシートで見る）。

判定（usagi・akuma が FIX にならず、目が輪郭の外へ飛び出していた kuro が FIX になるように決めた）:
  白目: 正面の余裕が 15 未満 → WARN。どの姿勢でも、輪郭で欠ける量が 20 を超える → WARN、35 を超える → FIX
  下まつげ・目尻の線（輪郭の外にも描くとき）: 輪郭の外へ 10 以上 → FIX（"eyeLineClip": true か tune.lash 0）
  上まつげ（tune.lash > 0）: 輪郭の外へ 35 以上 → FIX（tune.lash 0、downMax・yawMax を下げる）
  眉: 輪郭の外へ 20 以上 → WARN
  --strict: FIX が 1 つでもあれば、終了コード 1

URL の yaw・pitch は、エンジンと同じに、モデルの向きの上限（model.json の tune の yawMax・upMax・downMax）で、実際の角度に直る
（yaw=30 が左右の上限いっぱい、pitch=25 が上、pitch=-25 が下の上限いっぱい）。
目の幅の縮み方の近似（pgrid の無い行。エンジンの makeGroup の zx。目は 0.55）は、エンジンを変えたら、合わせる。
"""
import sys, os, json, math, argparse
import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")

# しきい値（モデルの座標の画素）
WHITE_FRONT_WARN = 15.0
WHITE_CUT_WARN, WHITE_CUT_FIX = 20.0, 35.0
UNDER_OUT_FIX = 10.0
LASH_OUT_FIX = 35.0
BROW_OUT_WARN = 20.0
ZX = 0.55                                   # js/eyes.js の makeEye: makeGroup(…, 0.65 * R0, 0.55, …)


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
    YAW_MAX, UP_MAX, DOWN_MAX = float(T.get("yawMax", 20)), float(T.get("upMax", 5)), float(T.get("downMax", 5))   # 無いときの値は、エンジン（js/avatar.js の TUNE）の既定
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
                # 前と同じ近似（白目だけ）: 瞳の中心 + 幅の倍率 × 瞳から目尻まで。瞳の高さと、下まぶた（40 画素下）で測る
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
        # 顔のパーツの位置（両目のまん中からの横のずれ ÷ 両目の間隔。鼻・口・あご先）
        try:
            mx = (r["e"]["R"][0] + r["e"]["L"][0]) / 2
            po["rel"] = {"nose": round((r["nose"][0] - mx) / E, 3), "mouth": round((r["mouth"][0] - mx) / E, 3), "chin": round((r["chin"][0] - mx) / E, 3)}
        except (KeyError, TypeError):
            pass
        poses.append(po)
    # 判定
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
