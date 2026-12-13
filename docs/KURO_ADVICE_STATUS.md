# kuro の直しの指示書 11 本の、取り込みの状態（リファクタリング D4）

`partsgen/chars/kuro/` にある、ほかの AI が書いた直しの指示書（git に入れていない）が、どこまで道具・エンジン・初期値・手順書に入ったかの表です。
2026-12-13 に、指示書の見出しと、そこに出てくる項目の名前が、`js/`・`partsgen/tools/`・初期値（`format2_defaults.json`・`format2_style_cool.json`・`physics_presets.json`）・手順書（`WORKFLOW.md`・`partsgen/workflow/`・`KNOWHOW.md`）にあるかを調べて作りました。**指示書の 1 行ずつを照らし合わせてはいません**（名前で確かめた）。

分け方:

- ① 道具・エンジン・初期値に入れた（新しいキャラでも効く）
- ② まだ入れていない。3 段目（または 1 段目の E）で入れる
- ③ 手順書に書いた（`char.json` に書く項目として）
- ④ kuro だけの物（kuro の `char.json` の値・kuro の絵の描き直し）

| 指示書 | 中身 | ① 入れた所 | ② 残り | ③ 手順書 | ④ kuro だけ |
|---|---|---|---|---|---|
| `ADJUSTMENT_ADVICE.md` | 目が輪郭からはみ出す・新しいモデルの破綻を漏れなく見つける確かめのルート | `verify_model.py`（`PY verify`。15 の姿勢の目と眉のはみ出し・拡大のシート 6 枚）・`ref/eyeedge.py` | — | 段階 7（本筋）・`workflow/06_verify_regression.md` | kuro の `tune` の向きの上限 |
| `BODY_TRACKING_SPEC.md` | カメラの「体」（体の向き・肩・傾き・重心） | エンジン（`js/`。`bt=yaw:1,shL:1` などで撮れる）・`bodypose_check.mjs`。ひねりは、あとで 3 つの入力とも小さくした | — | `AGENTS.md`（確かめ方） | — |
| `COOL_BROW_ADVICE.md` | クール系の眉をハの字にしない・眉間を寄せた横棒 | エンジンの `browTune`・`browPinch`、`format2_style_cool.json` | — | todo（`t28`） | — |
| `COOL_EXPR_ADVICE.md` | クール系の表情セット・目つき・動き | `"style": "cool"`（`format2_style_cool.json`・`partsgen/tools/codex/styles/cool/`・おまかせの台本） | — | `workflow/03_eye_mouth_keys.md`「表情のスタイル」 | kuro の口シートの描き直し |
| `EYE_INNER_KINK_ADVICE.md` | 目頭のまつげが「カクッ」と折れる | `keyshape.py`（目頭の段の数字・`--edge-floor`・目頭のふちを初期値で削らない）・`base_calib.py` の「4 目頭の段」・verify のシート 04 の片目の拡大 | — | `workflow/03_eye_mouth_keys.md` | kuro の目のキーの取り直し（指定は `key_extract`） |
| `FIX_3SPOTS_ADVICE.md` | 前髪のすき間のもや・首のはみ出し・下まつげと二重の線 | `bang_shadow.split`・`hair_base_trim`（初期値）・`keyshape.py --crease-dark` | — | `neck_fit`・`neck_grow`（todo の `t39`・`workflow/05_char_json.md`） | kuro の首と目の値 |
| `FLUFFY_TAIL_SPEC.md` | ふさふさのしっぽの揺れ | 揺れ方 `type: "tail"`・名前つきの初期値 `fluffy_tail`・`hangBody` | しっぽの背骨（`spine`）を絵から自動で取る（3 段目） | `workflow/04_physics_props.md` | kuro のしっぽの `spine` の座標 |
| `MOUTH_FIX_ADVICE.md` | 口の開き・上下の位置・カメラの口・ニコリ | `key_mouth_adjust`・カメラの口（`camMouth`）・`base_calib.py` の「7 口」 | 閉じた口の高さを、自動の合わせ（`auto_calib`）で決める（3 段目。今は C4 で知らせるだけ） | `workflow/03_eye_mouth_keys.md` | kuro の `key_mouth_adjust`・`key_mouth_scale` |
| `MOUTH_IKEMEN_REMAKE.md` | クール系の口シートの描き直し（1 回目） | — | — | — | v2 で置き換えた（1 回目の口は使っていない） |
| `MOUTH_IKEMEN_REMAKE_V2.md` | クール系の口シートの描き直し（横長の舟形・片側の八重歯） | `codex/styles/cool/` の口の指示文・`base_calib.py` の cool の口の幅の目安（1.25〜1.65 倍） | — | `workflow/03_eye_mouth_keys.md`「クールな少年の口」 | kuro の 62・64 の絵 |
| `STYLE_BRANCH_SPEC.md` | 表情のスタイルを `char.json` の `"style"` で切り替える | `charfmt.py`（`style_defaults`）・`format2_style_cool.json`・指示文の置き場所 | — | todo（`t01`）・`workflow/03_eye_mouth_keys.md` | — |

## 指示書をまたいで、まだ初期値に入っていない物（② 1 段目の E で入れる）

リファクタリング計画（`docs/REFACTOR_V2_PLAN.md`）の 2-6 の表と同じ。3 体のうち 2〜3 体が書いているのに、初期値に無い物:

- `hair.ref_bg`（髪の見本の背景色）・`key_eye_trim`・`keyEyeCreaseSmooth`・`eye_open_simple`・`head_fit_jaw`
- 揺れ物の名前つきの初期値に、立ったケモ耳とアホ毛が無い（kuro では手で書いた）

決まったこと（計画の 8 章の 7）: 2 段目（shiro）の前に入れる。usagi・akuma・kuro は、今の値を `char.json` に書いて固定し、書き出しが変わらないことを確かめる。
