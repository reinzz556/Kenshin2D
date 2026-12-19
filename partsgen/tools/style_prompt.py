"""参照の役割と描き味を分離。生成方式の変換より前に呼ぶ。"""

ROLES = ("common", "skin", "eye", "mouth", "hair", "body")
PARTS = {
    "skin": "35 36", "eye": "22 23 24 25 26 30 31 33 61 63 65 67",
    "mouth": "62 64 66 68", "hair": "03 03b 04 05 09 10 hair",
    "body": "11",
}
RULES = {
    "skin": "輪郭の連続性と筆圧の強弱を両立する。元にない外周一周のぼかし影や光沢を加えない。",
    "eye": "まつげと虹彩縁の太さ、二重の線の濃さ、反射の大きさは見本通り。ガラス玉のような光沢を足さない。",
    "mouth": "口角と中央の線幅の違い、肌に対する線の濃さを保つ。",
    "hair": "色と線質は承認画を基準にする。ガイドの着色を写さない。毛先の抜きと影色を守り、暖色化や房ごとの立体影を足さない。",
}


def validate(plan):
    notes = plan.get("style_notes", {})
    if not isinstance(plan.get("style_review", False), bool):
        return ["creation.style_review は true / false"]
    if not isinstance(notes, dict) or any(
        k not in ROLES or not isinstance(v, list)
        or any(not isinstance(s, str) or not s.strip() for s in v)
        for k, v in notes.items()
    ):
        return ["creation.style_notes は " + " / ".join(ROLES) + " ごとの文字列の一覧"]
    return []


def apply(conf, number, prompt):
    plan = conf.get("creation") or {}
    if not (plan.get("style_review") or "style_notes" in plan):
        return prompt
    errors = validate(plan)
    if errors:
        raise ValueError(errors[0])
    notes = plan.get("style_notes", {})
    role = next((k for k, ids in PARTS.items() if number in ids.split()), None)
    if not role:
        job = ((conf.get("extras") or {}).get("jobs") or {}).get(number, {})
        role = job.get("style_role")
        if role is not None and role not in ROLES[1:]:
            raise ValueError(f"{number}: style_role を確認")
    guide = ["描く範囲と除外指定を守る。見本にない要素を加えない。拡大しても線幅と部位の幅の比、線色、塗りの質感を維持。"]
    guide.extend(notes.get("common", []))
    if role:
        if role in RULES:
            guide.append(RULES[role])
        guide.extend(notes.get(role, []))
    elif number in ("00", "00f", "01"):
        for k in ROLES[1:]:
            if number != "01" or k != "hair":
                guide.extend(notes.get(k, []))
    return prompt.rstrip() + "\n\n" + "\n".join(guide) + "\n"
