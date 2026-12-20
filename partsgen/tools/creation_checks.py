"""新規制作の宣言、出力、確認記録を照合する。既存モデルに設定は追加しない。"""
import hashlib
import json
import math
import style_prompt
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]


def plan_errors(plan):
    if not isinstance(plan, dict) or plan.get("scope") not in ("full", "bust"):
        return ["creation.scope を full / bust から選ぶ"]
    errors = style_prompt.validate(plan)
    box = plan.get("hair_sample")
    if box is not None and not (isinstance(box, list) and len(box) == 4
            and all(type(x) is int for x in box) and 0 <= box[0] < box[2] and 0 <= box[1] < box[3]):
        errors.append("hair_sample は 00_base の [左,上,右,下]")
    legs = plan.get("legs")
    if plan["scope"] == "full":
        if legs not in ("ik", "static", "none") or (legs != "ik" and not plan.get("reason")):
            errors.append("脚は ik、固定・脚なしなら static / none と reason を指定")
    elif legs != "none":
        errors.append("胸像なら legs は none")
    features = plan.get("features")
    if not isinstance(features, list):
        errors.append("必須の特徴を features に列挙（該当なしは []）")
    else:
        for f in features:
            if not (isinstance(f, dict) and f.get("label") and isinstance(f.get("layers"), list)
                    and f["layers"] and all(isinstance(x, str) and x.strip() for x in f["layers"])):
                errors.append("各特徴に label と layers の一覧が必要")
    if not isinstance(plan.get("traits", []), list) or not all(isinstance(v, str) for v in plan.get("traits", [])):
        errors.append("traits に保つ特徴を文字列の一覧で指定")
    return errors


def structure(conf, model, folder):
    plan = conf.get("creation")
    if "creation" not in conf:
        return []
    errors = plan_errors(plan)
    if errors:
        return errors
    layers = {v["name"]: v for v in model.get("layers", [])}
    required = set()
    # Jika buka/tutup tidak ada pada salah satu sisi js/keyshape.js, maka bulu mata pada sisi tersebut tidak dapat ditarik.
    if "keyEye" in model or any(name.startswith("目キー_") for name in layers):
        for side in "LR":
            keys = (model.get("keyEye") or {}).get(side) or {}
            for state in ("open", "closed"):
                name = f"目キー_{state}{side}"
                required.add(name)
                key = keys.get(state) or {}
                if not all(key.get(field) for field in ("T", "B", "L")):
                    errors.append(f"5c: {name} の線がない。PY key の抽出結果を確認")
    if plan["scope"] == "full":
        pivot, end = model.get("bodyPivot"), model.get("yMax")
        if not (isinstance(pivot, (float, int)) and isinstance(end, (float, int))
                and 0 < pivot < end and end == conf.get("body_ymax")):
            errors.append("6a: body_ymax・bodyPivot・yMax を確認")
        if plan["legs"] == "ik":
            joints = model.get("legIK") or {}
            parts = [(joints.get(side) or {}).get(key) for side in "LR" for key in ("thigh", "shin")]
            if all(parts) and len(set(parts)) != 4:
                errors.append("6a: 左右の太ももとひざ下の参照が重複")
            for side in "LR":
                leg = joints.get(side)
                if not leg:
                    errors.append(f"6a: legIK.{side} がない")
                    continue
                for part in ("thigh", "shin"):
                    if not leg.get(part):
                        errors.append(f"6a: legIK.{side}.{part} がない")
                    else:
                        required.add(leg[part])
                for key in ("hip", "knee", "ankle"):
                    p = leg.get(key)
                    if not (isinstance(p, list) and len(p) == 2
                            and all(isinstance(v, (float, int)) and math.isfinite(v) for v in p)
                            and 0 <= p[0] <= model.get("size", [math.inf])[0]
                            and 0 <= p[1] <= (end or 0)):
                        errors.append(f"6a: legIK.{side}.{key} 座標を確認")
    for f in plan["features"]:
        required.update(f["layers"])
        for name in f["layers"]:
            if f.get("motion") and not any(p.get("type") == f["motion"] and name in p.get("layers", [])
                                           for p in model.get("physics", [])):
                errors.append(f"6b: {name} と {f['motion']} の接続がない")
    for name in sorted(required):
        try:
            with Image.open(Path(folder) / "parts" / layers[name]["src"]) as im:
                if im.convert("RGBA").getbbox():
                    continue
        except (KeyError, OSError):
            pass
        errors.append(f"6a: {name} の絵がないか透明")
    return errors


def fingerprint(paths):
    h = hashlib.sha256()
    for p in sorted(paths):
        if not p.is_file() or not p.stat().st_size:
            return None
        h.update(p.as_posix().encode() + b"\0")
        h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def output(folder):
    return fingerprint([folder / "model.json", *(folder / "parts").glob("*.png")])


def full_inputs(work):
    files = []
    for name in ("00_base", "00f_full"):
        files.append(work / (name + ".png"))
        large = work / (name + "_3x.png")
        if large.is_file():
            files.append(large)
    return fingerprint(files)


def fit_current(work):
    info = load(work / "_full_fit.json")
    return bool(info.get("T") and info.get("inputs") and info["inputs"] == full_inputs(work))


def style_paths(work):
    return [work/"_check"/("00_style_compare."+ext) for ext in ("png", "json")]


def sources(work, cfg):
    files = [cfg, *work.glob("[0-9]*.png"), *work.glob("src.png"), *work.glob("_full_fit.json"),
             *work.glob("_eyec_ref.*"), *work.glob("_placed*.json")]
    config = load(cfg)
    if (config.get("creation") or {}).get("style_review"):
        files.extend((work/"hair/src").glob("*.png"))
    jobs = (config.get("extras") or {}).get("jobs") or {}
    files.extend(work / (j["out"] + ".png") for j in jobs.values()
                 if j.get("out") and (work / (j["out"] + ".png")).is_file())
    for sub in ("face", "hair/layers", "key", "extras"):
        files.extend(p for p in (work / sub).rglob("*") if p.suffix.lower() in (".png", ".json"))
    return fingerprint(files)


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(json.dumps(data, ensure_ascii=False, indent=1).encode())


def stamp(o, folder):
    if "creation" in o.conf:
        work = Path(o.work)
        save(work / "_log" / (folder.name + ".build.json"),
             {"sources": sources(work, Path(o.cfg)), "output": output(folder)})


def load(path):
    return json.loads(path.read_bytes()) if path.is_file() else {}


def assess(o):
    work, cfg = Path(o.work), Path(o.cfg)
    name = o.char
    folder = ROOT / "models" / name
    errors = plan_errors(o.conf.get("creation"))
    if errors:
        return errors, {}
    base = [work / v for v in ("src.png", "00_base.png", "01_base_nohair.png")]
    original = cfg.parent / "src.png"
    if original.is_file() and base[0].is_file() and original.read_bytes() != base[0].read_bytes():
        errors.append("作業用 src.png がキャラの元絵と違う")
    if o.conf["creation"]["scope"] == "full":
        base.extend([work / "00f_full.png", work / "_full_fit.json"])

    plan = o.conf["creation"]
    landmarks = json.dumps([plan.get(k) for k in ("scope", "traits", "landmarks")], sort_keys=True).encode()
    def reviewed(files):
        value = fingerprint(files)
        return hashlib.sha256(landmarks + value.encode()).hexdigest() if value else None

    evidence = {"base": reviewed(base), "eyes": None}
    if work.joinpath("_check/eyes.png").is_file():
        evidence["eyes"] = reviewed(base + [work / "face/manifest.json", work / "_eyec_ref.png",
                                             work / "_eyec_ref.json", work / "_check/eyes.png"])
    if evidence["eyes"]:
        params = [o.conf.get(k) for k in ("eyeL", "eyeR", "eyec_ref_shift", "eyec_ref_scale")]
        evidence["eyes"] = hashlib.sha256((evidence["eyes"] + json.dumps(params, sort_keys=True)).encode()).hexdigest()
    if plan["scope"] == "full" and not fit_current(work):
        evidence["base"] = None
    if not evidence["base"]:
        errors.append("段階1: src・00・01、全身なら00fと fullfit が必要")
    if not evidence["eyes"]:
        errors.append("段階5: face と目の見本を確認")
    model = load(folder / "model.json")
    if not model:
        return errors + ["段階6: PY model で書き出す"], evidence
    errors.extend(structure(o.conf, model, folder))
    built = load(work / "_log" / (name + ".build.json"))
    current = output(folder)
    src = sources(work, cfg)
    if not current or not src or built != {"sources": src, "output": current}:
        errors.append("設定・素材・出力の対応が未確認。PY model を再実行")
    path = work / "_verify/report.json"
    report = load(path)
    sheets = [Path(p) for p in report.get("sheets", [])]
    items = report.get("items", [])
    if (report.get("char") != name or report.get("model") != name
            or report.get("output") != current or report.get("sources") != src
            or report.get("phases") != ["1", "2", "3", "4"] or report.get("FIX") != 0
            or len(set(sheets)) != 6 or not fingerprint(sheets)
            or report.get("sheet_hash") != fingerprint(sheets)
            or not any(v["key"] == "calib" for v in items)):
        errors.append("段階7: 最新の PY verify --full --strict と6シートが必要")
    else:
        extra = []
        if plan.get("style_review"):
            extra = style_paths(work)
            digest = fingerprint(extra)
            if not digest or report.get("style_hash") != digest:
                errors.append("段階7: 絵柄比較が未作成または変更済み。PY verify --full --strict")
                return errors, evidence
            evidence["style"] = fingerprint([path, *extra])
        evidence["final"] = fingerprint([path, *sheets, *extra])
        for i, v in enumerate(items):
            if v["level"] == "WARN":
                key = f"warn{i}"
                evidence[key] = evidence["final"]
                print(key, v["msg"])
    return errors, evidence


def command(o):
    try:
        if o.cmd == "ready" and getattr(o, "args", []):
            print("ready は同名の出力を確認します。PY ready キャラ名")
            return 2
        errors, evidence = assess(o)
        path = Path(o.work) / "_log/review.json"
        reviews = load(path)
        if o.cmd == "review":
            key, *note = o.args or [""]
            if not evidence.get(key) or not " ".join(note).strip() or (key == "final" and errors):
                print("PY review 名前 base|eyes|style|final|warn番号 確認結果（該当する資料が必要）")
                print(*errors, sep="\n")
                return 1
            reviews[key] = {"hash": evidence[key], "note": " ".join(note)}
            save(path, reviews)
            print("確認を記録:", key)
            return 0
        errors.extend("目視未確認: PY review " + o.char + " " + k + " 確認結果"
                      for k, v in evidence.items() if not v or reviews.get(k, {}).get("hash") != v)
        print("\n".join(errors) or "止まる所2へ。利用者に実際に動かしてもらう")
        return int(bool(errors))
    except (OSError, ValueError, KeyError, TypeError) as e:
        print("資料を確認できません:", e)
        return 2
