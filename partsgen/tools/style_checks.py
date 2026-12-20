"""承認画と部品の差を測る。元の絵やモデルは変更しない。"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

import creation_checks as checks
from fidelity import crop_box, on_white, font


def hair_color(im):
    a = np.asarray(im.convert("RGBA"))
    rgb = a[:, :, :3].astype(np.float32)
    ok = (a[:, :, 3] >= 240) & (rgb @ [.299, .587, .114] > 215)
    ok &= (rgb.min(axis=2) < 250) & (np.ptp(rgb, axis=2) < 40)
    if ok.sum() < 100 or ok.mean() < .02:
        return None
    r, g, b = np.median(rgb[ok], axis=0)
    return [float(r-g), float(r-b)]


def cheek(im):
    a = np.asarray(im.convert("RGBA"))
    y, x = np.where(a[:, :, 3] >= 200)
    if len(x) < 500:
        return None
    a = a[y.min():y.max()+1, x.min():x.max()+1]
    mask = a[:, :, 3] >= 200
    d = cv2.distanceTransform(np.pad(mask.astype("uint8"), 1), cv2.DIST_L2, 5)[1:-1, 1:-1]
    d /= d.max()
    lum = a[:, :, :3] @ [.299, .587, .114]
    # Sisi kiri dan kanan bagian bawah kepala. Gunakan hanya bagian pipi saja, hindari bagian mata, mulut, hidung, dan garis kontur.
    h, w = mask.shape
    band = slice(int(h*.67), int(h*.76))
    values = []
    for side in (slice(0, w//2), slice(w//2, w)):
        dist, light = d[band, side], lum[band, side]
        rim = light[(dist >= .05) & (dist <= .14)]
        mid = light[(dist >= .26) & (dist <= .42)]
        if min(len(rim), len(mid)) < 30:
            return None
        values.append(float(np.median(mid) - np.median(rim)))
    return values


def warnings(metrics):
    for kind, limit, label in (("cheek", 4.5, "頬の外周が暗くなった候補"), ("hair", 6, "髪の明部の色差候補")):
        ref = metrics[kind].get("base")
        if ref is None:
            continue
        hits = []
        for stage, val in metrics[kind].items():
            if stage == "base" or val is None:
                continue
            delta = np.subtract(val, ref)
            score = min(delta) if kind == "cheek" else max(abs(delta))
            if score >= limit:
                hits.append(f"{stage} {delta.round(1).tolist()}")
        if hits:
            yield label + " 基準との差 " + "、".join(hits)


def measure(work, config, model, folder):
    layers = {v["name"]: Path(folder)/"parts"/v["src"] for v in model["layers"]}
    def read(path, fn, box=None):
        if path and path.is_file():
            with Image.open(path) as im:
                return fn(im.crop(box) if box else im)

    box = config["creation"].get("hair_sample")
    hair = {"base": read(work/"00_base.png", hair_color, box) if box else None}
    if box and config.get("hair", {}).get("layer_ref") == "key":
        spec = config["hair"]["back"]
        x, y, r, b = spec["box"]
        w, h = spec["size"]
        crop = [round((v*3-o)*s/span) for v, o, s, span in zip(box, [x,y]*2, [w,h]*2, [r-x,b-y]*2)]
        hair["key"] = read(work/"hair/src/key.png", hair_color, crop)
    for layer in config.get("hair", {}).get("front", {}).get("layers", []):
        name = layer["name"]
        hair["生成 " + name] = read(work/"hair/src"/(layer["id"]+".png"), hair_color)
        hair["出力 " + name] = read(layers.get(name), hair_color)
    face = {"base": read(work/"face/10_head.png", cheek),
            "36": read(work/"36_head.png", cheek), "出力": read(layers.get("輪郭ベース"), cheek)}
    return {"hair": hair, "cheek": face, "hair_sample": box}


def camera(model):
    face = model["curves"]["face"]
    radius = max(face["R"])
    if radius <= 0:
        raise ValueError("顔幅を確認")
    return face["cx"], face["y0"] + len(face["R"]) - radius*1.65, radius


def pose(model):
    x, y, r = camera(model)
    return f"hair=1&yaw=0&pitch=0&roll=0&cx={x}&cy={y}&zoom={1060/(r*2.5)}&gazeX=0&gazeY=0"


def panel(im, face):
    left, right, chin = face
    width = right-left
    if width <= 0:
        raise ValueError("顔幅を確認")
    cx = (left+right)/2
    box = [cx-.95*width, chin-1.95*width, cx+.95*width, chin+.25*width]
    return crop_box(on_white(im), box).resize((1520, 1760), Image.Resampling.LANCZOS)


def compare(work, config, shot, metrics):
    marks = config["creation"].get("landmarks", {})
    canvas = Image.new("RGB", (4560, 2460), "white")
    draw = ImageDraw.Draw(canvas)
    labels = ["元絵", "基準画", "モデル正面"]
    faces = {}
    for i, stem in enumerate(("src", "00_base", "front")):
        with Image.open(shot if i == 2 else work/(stem+".png")) as im:
            if i == 2:
                w = im.width
                face = [.3*w, .7*w, .83*w]
            else:
                if stem == "src" and config["creation"].get("source_face"):
                    face = config["creation"]["source_face"]
                elif stem not in marks:
                    raise ValueError("creation.landmarks に " + stem + " の顔幅と顎位置が必要")
                else:
                    face = marks[stem]["face"]
            faces[stem] = face
            p = panel(im, face)
        x = i*1520
        draw.text((x+20, 5), labels[i], fill="black", font=font(36))
        canvas.paste(p, (x, 60))
        for j, (name, u, v) in enumerate((("前髪",760,800), ("目",560,1110),
                                          ("口",760,1400), ("頬",485,1330))):
            dx, dy = x+(j%2)*760, 1820+(j//2)*320
            draw.text((dx+10, dy), name, fill="black", font=font(26))
            canvas.paste(p.crop((u-188,v-70,u+188,v+70)).resize((752,280)), (dx,dy+38))
    image, info = checks.style_paths(work)
    image.parent.mkdir(exist_ok=True)
    canvas.save(image)
    checks.save(info, dict(metrics, faces=faces, face_width=800,
                           inputs=checks.fingerprint([shot, work/"src.png", work/"00_base.png"])))
    return checks.fingerprint([image, info])
