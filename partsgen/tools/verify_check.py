"""生成・撮影を行わない新規制作の回帰テスト。"""
import copy
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import creation_checks as checks
from fidelity import eye_deltas, eye_sheet
from part_checks import neck_frame
import pipe_draw
import reference_plan


class CreationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.work = self.root / "work"
        self.folder = self.root / "models/sample"
        (self.folder / "parts").mkdir(parents=True)
        self.work.mkdir()
        self.conf = {"body_ymax": 100, "creation": {"scope": "full", "legs": "ik", "traits": [],
                     "features": [{"label": "尾", "layers": ["tail"], "motion": "tail"}]}}
        self.o = SimpleNamespace(conf=self.conf, char="sample", cfg=str(self.root / "char.json"),
                                 work=str(self.work), source_only=True, correct="目尻を戻す")
        checks.save(Path(self.o.cfg), self.conf)
        self.model = {"bodyPivot": 40, "yMax": 100, "physics": [{"type": "tail", "layers": ["tail"]}],
                      "legIK": {}, "layers": []}
        for side in "LR":
            self.model["legIK"][side] = dict(thigh=side+"1", shin=side+"2",
                                             hip=[4, 40], knee=[5, 60], ankle=[4, 95])
        for name in ["L1", "L2", "R1", "R2", "tail"]:
            self.model["layers"].append({"name": name, "src": name+".png"})
            Image.new("RGBA", (4, 4), "black").save(self.folder / "parts" / (name+".png"))

    def test_missing_closed_eye(self):
        for side in "LR":
            keys = self.model.setdefault("keyEye", {}).setdefault(side, {})
            for state in ("open", "closed"):
                keys[state] = dict(T=[1], B=[2], L=[2])
                self.model["layers"].append(dict(name=f"目キー_{state}{side}", src="L1.png"))
        self.assertFalse(checks.structure(self.conf, self.model, self.folder))
        del self.model["keyEye"]["L"]["closed"]
        self.model["layers"].pop()
        errors = checks.structure(self.conf, self.model, self.folder)
        self.assertTrue(any("closedL" in msg for msg in errors))
        self.assertTrue(any("closedR" in msg for msg in errors))

    def test_full(self):
        self.assertFalse(checks.structure(self.conf, self.model, self.folder))
        self.assertFalse(checks.structure({}, self.model, self.folder))
        self.assertTrue(checks.plan_errors({"scope": "full", "legs": "none", "features": []}))
        self.assertFalse(checks.plan_errors({"scope": "full", "legs": "static",
                                             "reason": "座り姿", "features": []}))
        for key in ("bodyPivot", "legIK", "physics", "layers"):
            broken = copy.deepcopy(self.model)
            del broken[key]
            self.assertTrue(checks.structure(self.conf, broken, self.folder), key)
        Image.new("RGBA", (4, 4)).save(self.folder / "parts/R2.png")
        self.assertTrue(checks.structure(self.conf, self.model, self.folder))
        self.conf["creation"].update(scope="bust", legs="none", features=[])
        self.assertFalse(checks.structure(self.conf, {}, self.folder))

    def test_ready(self):
        with patch.object(checks, "ROOT", self.root):
            self.assertTrue(checks.assess(self.o)[0])
            checks.save(self.folder / "model.json", self.model)
            for name in ("src.png", "00_base.png", "01_base_nohair.png", "00f_full.png",
                         "_full_fit.json", "_check/eyes.png", "face/manifest.json", "_eyec_ref.png", "_eyec_ref.json"):
                checks.save(self.work / name, {"test": True})
            checks.save(self.work / "_full_fit.json", {"T": [[1,0,0],[0,1,0]], "inputs": checks.full_inputs(self.work)})
            self.assertTrue(checks.fit_current(self.work))
            checks.stamp(self.o, self.folder)
            sheets = [self.work / f"sheet_{i}.png" for i in range(6)]
            for p in sheets:
                Image.new("RGB", (10, 10)).save(p)
            report = dict(checks.load(self.work / "_log/sample.build.json"), char="sample",
                          model="sample", phases=list("1234"), FIX=0, sheets=list(map(str, sheets)),
                          items=[dict(key="calib", level="OK")], sheet_hash=checks.fingerprint(sheets))
            path = self.work / "_verify/report.json"
            checks.save(path, report)
            errors, evidence = checks.assess(self.o)
            self.assertFalse(errors, errors)
            self.o.cmd = "ready"
            self.assertEqual(checks.command(self.o), 1)
            checks.save(self.work / "_log/review.json", {k:dict(hash=v, note="確認") for k,v in evidence.items()})
            self.assertEqual(checks.command(self.o), 0)
            checks.save(path, dict(report, WARN=1, items=[dict(key="calib", level="WARN", msg="確認")]))
            self.assertEqual(checks.command(self.o), 1)
            self.o.cmd = "review"
            self.o.args = ["warn0", "意図した表情"]
            self.assertEqual(checks.command(self.o), 0)
            self.o.args = ["final", "6枚の確認"]
            self.assertEqual(checks.command(self.o), 0)
            self.o.cmd, self.o.args = "ready", []
            self.assertEqual(checks.command(self.o), 0)
            self.conf["creation"]["style_review"] = True
            checks.save(Path(self.o.cfg), self.conf)
            checks.stamp(self.o, self.folder)
            report.update(checks.load(self.work / "_log/sample.build.json"))
            checks.save(path, report)
            self.assertTrue(checks.assess(self.o)[0])
            image, info = checks.style_paths(self.work)
            checks.save(info, {})
            Image.new("RGB", (20, 20)).save(image)
            report["style_hash"] = checks.fingerprint([image, info])
            checks.save(path, report)
            errors, evidence = checks.assess(self.o)
            self.assertFalse(errors)
            self.assertIn("style", evidence)
            checks.save(info, {"changed": True})
            self.assertTrue(checks.assess(self.o)[0])
            checks.save(info, {})
            checks.save(path, dict(report, phases=["1"]))
            self.assertTrue(checks.assess(self.o)[0])
            checks.save(path, report)
            (self.work / "00_base.png").write_bytes(b"new")
            self.assertFalse(checks.fit_current(self.work))
            self.assertTrue(checks.assess(self.o)[0])

    def test_style_prompt(self):
        from genlib import external_prompt
        from style_prompt import apply
        plan = self.conf["creation"]
        self.assertEqual(apply(self.conf, "36", "original"), "original")
        plan["style_notes"] = {"common": ["筆圧を維持"], "eye": ["淡い虹彩"], "hair": ["紫の影"]}
        for n in ("61", "65", "30", "31"):
            p = reference_plan.compose(self.o, n, "test", [])
            self.assertIn("淡い虹彩", external_prompt(p)[0])
            self.assertNotIn("紫の影", p)
        self.assertIn("紫の影", apply(self.conf, "hair", "test"))
        self.assertNotIn("淡い虹彩", apply(self.conf, "36", "test"))
        self.assertIn("筆圧を維持", apply(self.conf, "48", "test"))
        plan["style_notes"]["typo"] = []
        self.assertTrue(checks.plan_errors(plan))

    def test_style_metrics(self):
        import style_checks as sc
        warm = Image.new("RGB", (100, 100), (250, 228, 232))
        self.assertIsNone(sc.hair_color(Image.new("RGB", (100,100), "white")))
        m = dict(hair=dict(base=sc.hair_color(warm), part=sc.hair_color(warm)),
                 cheek=dict(base=[12, 13], part=[12, 14]))
        self.assertFalse(list(sc.warnings(m)))
        m["hair"]["part"] = sc.hair_color(Image.new("RGB", (100,100), (255, 220, 230)))
        m["cheek"]["part"] = [18, 19]
        self.assertEqual(len(list(sc.warnings(m))), 2)
        m["hair"]["base"] = None
        self.assertEqual(len(list(sc.warnings(m))), 1)
        for name in ("src", "00_base", "front"):
            warm.save(self.work/(name+".png"))
        self.conf["creation"]["landmarks"] = {n: {"face": [30,70,83]} for n in ("src","00_base")}
        digest = sc.compare(self.work, self.conf, self.work/"front.png", m)
        self.assertEqual(digest, checks.fingerprint(checks.style_paths(self.work)))

    def test_references(self):
        with patch.dict(pipe_draw.JOBS, {"00": ("00_base", {"full": "00f_full", "front": "front1"})}):
            rows = pipe_draw._inputs(self.o, "00")
            self.assertEqual([v[1] for v in rows], ["src"])
            prompt = reference_plan.compose(self.o, "00", "full.png を修正", rows)
            self.assertIn("目尻を戻す", prompt)
            self.assertNotIn("full.png", prompt)
            src = self.work / "src.png"
            src.write_bytes(b"ref")
            reference_plan.record(self.o, "00", self.work, prompt, rows, "external")
            job = self.work / "j00"
            job.mkdir()
            (job / "src.png").write_bytes(b"ref")
            req = reference_plan.record(self.o, "00", job, prompt, rows, "external")
            self.assertEqual(reference_plan.pending(self.o, "00"), req)
            src.write_bytes(b"changed")
            with self.assertRaises(SystemExit):
                reference_plan.pending(self.o, "00")

    def test_eyes(self):
        a = {"face": [20, 120, 120], "L": [50, 60], "R": [90, 60]}
        b = dict(a, L=[55, 60], R=[95, 60])
        self.assertEqual(eye_deltas(a, b), [[5, 0], [5, 0]])
        self.assertEqual(eye_deltas(a, dict(b, L=a["L"])), [[0, 0], [5, 0]])
        for stem in ("src", "00_base"):
            Image.new("RGB", (150, 150)).save(self.work / (stem+".png"))
        eye_sheet(str(self.work), {"creation": {"landmarks": {"src": a, "00_base": b}}})
        self.assertTrue((self.work / "_check/eyes.png").exists())
        boxes = dict(eyeL=dict(box=[1, 1, 10, 10]), eyeR=dict(box=[15, 1, 25, 10]),
                     build=dict(nose=[11, 9, 14, 20]))
        self.assertEqual(len(list(reference_plan.crop_warnings([2, 0, 17, 16], boxes))), 3)

    def test_neck(self):
        im = np.zeros((100, 100, 4), np.uint8)
        im[:80, (10, 90), 3] = 255
        im[0, 10:91, 3] = 255
        self.assertIsNotNone(neck_frame(im))
        im[:80, 10:91, 3] = 255
        self.assertIsNone(neck_frame(im))


if __name__ == "__main__":
    unittest.main()
