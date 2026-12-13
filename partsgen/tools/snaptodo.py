# -*- coding: utf-8 -*-
"""pipeline.py snapshot・todo の中身（キャラを作る途中の記録と、残りの一覧）。

  snapshot <キャラ名> [メモ...]   char.json と、確かめの結果（_check/calib.txt・_verify/report.txt・model_out.log）を、
                                  作業フォルダの _snap/<日時>[_メモ]/ に写す。前の写しから変わった char.json の項目を出し、
                                  作業フォルダの _log/intervene.md に 1 行足す（手を入れた記録。分類は、あとで書き足す）
  snapshot <キャラ名> --list      写しの一覧（日時・メモ・前の写しから変わった項目）
  todo <キャラ名>                 やること・決めることの一覧（build/todo.json）のうち、残りを出す。
                                  済んだと分かる項目（char.json に項目がある・作業フォルダにファイルがある）は、道具が見る
  todo <キャラ名> done <番号>...  見て決めた項目に「済み」の印を付ける（作業フォルダの _todo.json）。undo <番号>... で外す
"""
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
    # 手を入れた記録（2 段目の決まり。docs/REFACTOR_V2_PLAN.md の 4 章）。分類は A〜F を、あとで書き足す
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
    rest, auto, hand = [], [], []
    for e in T:
        di = e.get("done_if") or {}
        ok = bool(di) and all(_has(raw, h) for h in di.get("has", [])) and all(os.path.isfile(os.path.join(o.work, f)) for f in di.get("files", []))
        (auto if ok else hand if e["id"] in marked else rest).append(e)
    print("やること・決めることの一覧（%s）。%s: 済み %d（道具が見た %d・印を付けた %d）・残り %d\n" % (
        os.path.relpath(TODO_PATH, os.path.dirname(HERE)), o.char, len(auto) + len(hand), len(auto), len(hand), len(rest)))
    for e in rest:
        print("%s %s" % (e["id"], e["text"][:150] + ("…" if len(e["text"]) > 150 else "")))
    print("\n全文は %s。済んだ・このキャラには要らない項目は: PY todo %s done <番号>..." % (TODO_PATH, o.char))
