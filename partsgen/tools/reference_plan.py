"""生成方式によらず、見本と修正箇所を明示する。"""
import hashlib
import json
import time
import style_prompt
from pathlib import Path


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def compose(o, n, prompt, rows):
    correction = getattr(o, "correct", None)
    if n not in ("00f", "00", "01"):
        return style_prompt.apply(getattr(o, "conf", {}), n, prompt)
    if getattr(o, "source_only", False):
        # Saat saya menghapus gambar sebelumnya, saya juga tidak meninggalkan petunjuk apa pun untuk mengedit gambar itu.
        custom = Path(o.chardir) / "prompts" / f"prompt_{n}_source.txt" if hasattr(o, "chardir") else None
        out = "00_base" if n == "00" else "00f_full"
        if custom and custom.is_file():
            prompt = custom.read_text(encoding="utf-8").replace("{OUT}", out)
        else:
            framing = ("頭頂・耳から太ももの上までを大きく収め、左右の腕と髪を切らない。"
                       if n == "00" else "耳・頭頂から両足の先まで余白を残す。見えない衣装や脚は自然に補う。")
            prompt = (f"画像生成ツール（image generation）を使って、src.png のキャラクターを正面から見た絵を 1 枚だけ描き、作業フォルダに {out}.png という名前で保存してください。\n"
                      "縦長 2:3（1024×1536）。人物1人、顔・体は傾けず正面、口は閉じる。"
                      + framing + "体格、髪型、装飾、衣装、絵柄は元絵に合わせる。\n"
                      "背景は透過にしてください。透過にできないときは単色の緑 #00FF00 で塗ってください。床・影・文字は禁止。")
    refs = "、".join(f"{name}.png（{role}）" for name, _, role in rows)
    guide = ["今回の入力は " + refs + " のみ。添付されていない過去案への言及は無視する。"]
    if n == "01":
        guide.append("承認済みの基準画から指定された物だけを外す。目頭・目尻・瞳・鼻・顎の位置と顔幅は動かさない。")
    else:
        guide.append("人物の特徴は元の絵を最優先。顔幅に対する左右の目の間隔・目尻の傾き・眉との距離・顎の形と配色を保つ。")
        if any(stem == "00f_full" for _, stem, _ in rows):
            guide.append("全身基準画は体格・衣装・配置の見本。顔の違いは元の絵に合わせる。")
        if getattr(o, "source_only", False):
            guide.append("元の絵から新規に清書する。ほかの案の合成や再編集は行わない。")
    guide.append("過去案の粒状ノイズ、圧縮跡、二重線は引き継がない。元絵の線幅と塗りの質感を保ち、過度なシャープ化やぼかしを避ける。")
    traits = (o.conf.get("creation") or {}).get("traits") or []
    if traits and not (n == "01" and (o.conf.get("creation") or {}).get("style_review")):
        guide.append("描く範囲で維持する特徴は " + "、".join(traits) + "。")
    if correction:
        guide.append("今回の修正は「" + correction + "」に限定。その他の比率・色・線は維持する。")
    return style_prompt.apply(o.conf, n, prompt.rstrip() + "\n\n" + "\n".join(guide) + "\n")


def record(o, n, job, prompt, rows, backend):
    folder = Path(o.work) / "_log" / "requests"
    folder.mkdir(parents=True, exist_ok=True)
    data = {"backend": backend, "job": Path(job).name, "number": n,
            "prompt": prompt, "sha256": hashlib.sha256(prompt.encode()).hexdigest(),
            "refs": [{"name": name, "stem": stem, "role": role,
                      "sha256": digest(Path(job) / (name + ".png"))}
                     for name, stem, role in rows]}
    if any(stem == "_src_full" for _, stem, _ in rows):
        data["original"] = digest(Path(o.work) / "src.png")
    target = folder / f"{time.time_ns()}_{Path(job).name}.json"
    target.write_bytes(json.dumps(data, ensure_ascii=False, indent=1).encode())
    return target


def link_result(request, output):
    if request:
        data = json.loads(request.read_bytes())
        data["output"] = digest(output)
        request.write_bytes(json.dumps(data, ensure_ascii=False, indent=1).encode())


def pending(o, n, hair=False):
    folder = Path(o.work) / "_log" / "requests"
    job = n if hair else "j" + n
    latest = max((p for p in folder.glob("*.json") if p.stem.partition("_")[2] == job), default=None)
    if latest:
        data = json.loads(latest.read_bytes())
        if data["backend"] == "external" and "output" not in data:
            if data.get("original") and digest(Path(o.work) / "src.png") != data["original"]:
                raise SystemExit("prep 後に余白を付ける前の元絵が変わりました。再度 prep してください。")
            for ref in data["refs"]:
                path = Path(o.work) / (ref["stem"] + ".png")
                if not path.is_file() or digest(path) != ref["sha256"]:
                    raise SystemExit("prep 後に見本が変わりました。再度 prep して照合してください。")
            return latest


def crop_warnings(crop, conf):
    x, y, r, b = crop
    box = conf["eyeL"]["box"]
    if not (x <= box[0] and y <= box[1] and r >= box[2] and b >= box[3]):
        yield "対象の目の枠が見本からはみ出す"
    for label, other in [("反対の目", (conf.get("eyeR") or {}).get("box")),
                         ("鼻", (conf.get("build") or {}).get("nose"))]:
        if not other:
            yield label + "の位置は未確認"
        elif max(x, other[0]) < min(r, other[2]) and max(y, other[1]) < min(b, other[3]):
            yield label + "の枠が見本に入る"
