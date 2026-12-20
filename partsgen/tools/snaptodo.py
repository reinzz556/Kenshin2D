# -*- coding: utf-8 -*-
"""Isi dari pipeline.py snapshot/todo (rekam saat membuat karakter dan daftar item yang tersisa).

  snapshot <キャラ名> [Memo...] char.json dan hasil verifikasi (_check/calib.txt・_verify/report.txt・model_out.log)
                                  Salin ke _snap/<日時>[_memo]/ di folder kerja Anda. Keluarkan item char.json yang telah berubah dari salinan sebelumnya,
                                  Tambahkan satu baris ke _log/intervene.md di folder kerja (catatan yang dimodifikasi. Saya akan menambahkan klasifikasinya nanti)
  snapshot <キャラ名> --list Daftar transkrip (tanggal dan waktu, catatan, item diubah dari salinan sebelumnya)
  todo <キャラ名> Keluarkan sisa daftar hal yang harus dilakukan/putuskan (build/todo.json).
                                  Item yang diketahui telah selesai (item di char.json/files di folder kerja) dapat dilihat oleh alat tersebut.
  todo <キャラ名> selesai <番号>... Tandai item yang Anda lihat sebagai "selesai" (_todo.json di folder kerja). Hapus dengan membatalkan <番号>..."""
import datetime, io, json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TODO_PATH = os.path.join(HERE, "build", "todo.json")
SNAP_FILES = ["_check/calib.txt", "_verify/report.txt", "model_out.log"]


# ---------------------------------------------------------------- snapshot
def _flat(d, pre=""):
    """{"a": {"b": 1}} → {"a.b": 1}（中が {…} の所だけ、. でつなぐ。リストは、そのまま 1 つの値）"""
    out = {}
    for k, v in (d or {}).items():
        if isinstance(v, dict) and v:
            out.update(_flat(v, pre + k + "."))
        else:
            out[pre + k] = v
    return out


def changed_keys(a, b):
    """char.json の a（前）と b（あと）で、変わった項目の名前（足した +・消した −・変えた ~）"""
    fa, fb = _flat(a), _flat(b)
    out = ["+" + k for k in fb if k not in fa] + ["−" + k for k in fa if k not in fb] + ["~" + k for k in fb if k in fa and fa[k] != fb[k]]
    return out


def _snaps(work):
    d = os.path.join(work, "_snap")
    return sorted(os.path.join(d, x) for x in os.listdir(d) if os.path.isfile(os.path.join(d, x, "char.json"))) if os.path.isdir(d) else []


def _load(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return None


def snapshot(o, args):
    snaps = _snaps(o.work)
    if args[:1] == ["--list"] or getattr(o, "list", False):
        if not snaps:
            print("写しは、まだありません（%s）" % os.path.join(o.work, "_snap")); return
        prev = None
        for s in snaps:
            meta = _load(os.path.join(s, "meta.json")) or {}
            cur = _load(os.path.join(s, "char.json"))
            ch = changed_keys(prev, cur) if prev is not None and cur is not None else []
            print("%-28s %s%s" % (os.path.basename(s), meta.get("memo") or "", ("\n    変わった項目: " + "・".join(ch[:12]) + ("…（ほか %d）" % (len(ch) - 12) if len(ch) > 12 else "")) if ch else ""))
            prev = cur
        print("写し %d 個: %s" % (len(snaps), os.path.join(o.work, "_snap")))
        return
    if not os.path.isfile(o.cfg):
        sys.exit("char.json がありません: " + o.cfg)
    memo = " ".join(args).strip()
    now = datetime.datetime.now()
    name = now.strftime("%Y%m%d-%H%M%S") + (("_" + re.sub(r"[^0-9A-Za-z_-]+", "", memo.replace(" ", "_"))[:24]) if re.search(r"[0-9A-Za-z]", memo) else "")
    d = os.path.join(o.work, "_snap", name)
    os.makedirs(d)
    shutil.copy2(o.cfg, os.path.join(d, "char.json"))
    got = ["char.json"]
    for f in SNAP_FILES:
        p = os.path.join(o.work, f)
        if os.path.isfile(p):
            q = os.path.join(d, f.replace("/", "_"))
            shutil.copy2(p, q); got.append(os.path.basename(q))
    json.dump({"time": now.isoformat(timespec="seconds"), "memo": memo, "files": got}, open(os.path.join(d, "meta.json"), "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=1)
    ch = changed_keys(_load(os.path.join(snaps[-1], "char.json")), _load(o.cfg)) if snaps else []
    print("写した: %s（%s）" % (d, "・".join(got)))
    if snaps:
        print("前の写し（%s）から変わった項目: %s" % (os.path.basename(snaps[-1]), "・".join(ch) if ch else "なし"))
    # Catatan perubahan yang dilakukan (tuliskan tahapannya, bab yang Anda baca, apa yang Anda perbaiki, klasifikasi). Klasifikasikan A ke F dan tambahkan nanti.
    lg = os.path.join(o.work, "_log", "intervene.md")
    os.makedirs(os.path.dirname(lg), exist_ok=True)
    new = not os.path.isfile(lg)
    with io.open(lg, "a", encoding="utf-8", newline="\n") as f:
        if new:
            f.write("# %s の、手を入れた記録\n\n分類: A 描かせた絵の当たり外れ・B 初期値が足りない・C 道具が自動でしない・D 白いキャラだから・"
                    "E 手順書に無い・見つけられない・F そのキャラのデザイン\n\n" % o.char)
        f.write("- %s 写し %s。%s（変わった項目: %s）。段階: ・読んだ章: ・分類: \n" % (
            now.strftime("%Y-%m-%d %H:%M"), name, memo or "（メモなし）", "・".join(ch[:20]) if snaps else "最初の写し"))
    print("記録に 1 行足した（段階・読んだ章・分類を書き足す）: " + lg)


# ---------------------------------------------------------------- todo
def _has(conf, path):
    cur = conf
    for k in path.split("."):
        if not isinstance(cur, dict) or k not in cur or cur[k] is None:
            return False
        cur = cur[k]
    return True


def todo(o, args):
    T = json.load(open(TODO_PATH, encoding="utf-8"))["items"]
    ids = {e["id"] for e in T}
    sp = os.path.join(o.work, "_todo.json")
    st = _load(sp) or {"done": []}
    if args and args[0] in ("done", "undo"):
        bad = [a for a in args[1:] if a not in ids]
        if bad or not args[1:]:
            sys.exit("番号を指定してください（%s）。知らない番号: %s" % ("・".join(sorted(ids))[:80] + "…", "・".join(bad) or "なし"))
        s = set(st.get("done") or [])
        s = (s | set(args[1:])) if args[0] == "done" else (s - set(args[1:]))
        st["done"] = sorted(s)
        json.dump(st, open(sp, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
        print("%s: %s（%s）" % ("済みにした" if args[0] == "done" else "済みを外した", "・".join(args[1:]), sp))
        return
    raw = _load(o.cfg) or {}
    marked = set(st.get("done") or [])
    import creation_checks as checks
    from pathlib import Path
    order = "0 1 2 3 4 5 5c 5b 6 6a 6b 6c 7 8".split()
    def stages(e):
        return (e["stage"] or "共通").split("・")
    T.sort(key=lambda e: min(order.index(s) if s in order else len(order) for s in stages(e)))
    if o.stage == "3":
        print("段階3: PY upscale。基準画の変更後は拡大をやり直し、全身なら PY fullfit も再実行")
        return
    if o.stage:
        T = [e for e in T if o.stage in stages(e)]
        if not T:
            sys.exit("該当する段階がありません: " + o.stage)
    folder = checks.ROOT / "models" / o.char
    plan = raw.get("creation") or {}
    remaining = []
    for e in T:
        di = e.get("done_if") or {}
        ok = bool(di) and all(_has(raw, h) for h in di.get("has", [])) and all(os.path.isfile(os.path.join(o.work, f)) for f in di.get("files", []))
        state = "済み" if ok or e["id"] in marked else "残り"
        reason = ""
        if e["id"] == "plan":
            errors = checks.plan_errors(plan) if "creation" in raw else []
            state = "残り" if errors else "済み"
            reason = "・".join(errors)
        if e["id"] in ("t03", "t13"):
            if plan.get("scope") == "bust":
                state = "対象外"
            elif e["id"] == "t13":
                model = checks.load(folder / "model.json")
                if plan:
                    issues = checks.structure(raw, model, folder)
                    reason = "・".join(x for x in issues if not x.startswith("6b:"))
                    ok = bool(model) and not reason
                else:
                    ok = bool(raw.get("body_ymax") and model.get("bodyPivot") and model.get("legIK"))
                state = "済み" if ok else "残り"
            elif plan:
                state = "済み" if ok and checks.fit_current(Path(o.work)) else "残り"
        if state == "残り":
            remaining.append(e["id"])
        if o.all or state == "残り":
            print(f'{e["id"]} [{state}] {e["text"]}', reason)
    print("残り %d 件" % len(remaining), "次は " + remaining[0] if remaining else "最終確認は PY ready " + o.char)
