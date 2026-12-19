"""首の上の孤立した枠と目の離れた点を探す。意匠の可能性は目視で判断。"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def neck_frame(rgba):
    if not rgba.size:
        return None
    opaque = rgba[..., 3] >= 128
    if opaque.mean() > .25:
        return None
    dark = opaque & (rgba[..., :3].mean(axis=2) < 120)
    _, labels, stats, _ = cv2.connectedComponentsWithStats(dark.astype(np.uint8))
    for i, (_, _, w, h, area) in enumerate(stats[1:], 1):
        if w > .55 * rgba.shape[1] and h >= 40 and area < .2 * w * h:
            return labels == i
    return None


def inspect(model, folder, out, report):
    layers = {v["name"]: v for v in model["layers"]}
    parts = Path(folder) / "parts"
    neck = layers.get("首")
    body = layers.get("シャツ") or layers.get("胴")
    if neck and body:
        x, y = neck["x"] - body["x"], neck["y"] - body["y"]
        with Image.open(parts / body["src"]) as im:
            roi = np.array(im.crop((x - 25, y, x + neck["w"] + 25, y + neck["h"] // 2)).convert("RGBA"))
        frame = neck_frame(roi)
        if frame is not None:
            roi[frame] = (255, 0, 0, 255)
            Image.fromarray(roi).save(Path(out) / "neck_ghost.png")
            report.add(1, "WARN", "neck", "胴に首の輪郭線の候補", "neck_ghost.png の赤い線と首振りを確認。neck_line_lum / neck_line_black を調整")
    suspects = []
    for name, layer in layers.items():
        if not name.startswith("目キー_") or not name.endswith("R"):
            continue
        with Image.open(parts / layer["src"]) as im:
            mask = np.array(im.convert("RGBA"))[..., 3] >= 128
        count, labels, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
        if count < 3:
            continue
        main = 1 + np.argmax(stats[1:, 4])
        distance = cv2.distanceTransform((labels != main).astype(np.uint8), cv2.DIST_L2, 5)
        for i, (x, y, w, h, area) in enumerate(stats[1:], 1):
            if 15 <= area < stats[main, 4] * .05:
                box = np.s_[y:y+h, x:x+w]
                if distance[box][labels[box] == i].min() >= 20:
                    suspects.append(name)
                    break
    if suspects:
        report.add(1, "WARN", "islands", "目の離れた点: " + "・".join(suspects),
                   "_eyec_ref.png と該当キーを比較。まつげや光なら残す")
