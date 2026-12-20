# -*- coding: utf-8 -*-
"""キャラクター画像 1 枚から、動かせるモデルを作るまでの各段階を実行する。

  pipeline.py check [--backend codex|external]
                                           キャラを作るのに要るもの（Python のライブラリ・Node.js・Chrome・Codex CLI・Real-ESRGAN）がそろっているか
                                           （Antigravity など外部・内蔵の画像生成を使うときは --backend external で Codex CLI なしでも確認できる）
  pipeline.py install-upscaler             拡大に使う Real-ESRGAN を、配布元から取ってきて置く（1 回だけ。約 50MB。upscale.py --install）
  pipeline.py draw    <キャラ名> <番号>...     Codex CLI に絵を描かせる（複数指定すると同時に走らせる）
  pipeline.py prep    <キャラ名> <番号>...     見本と指示文だけを _jobs/j<番号>/ に用意する（Antigravity など外部・内蔵の画像生成向け。Codex は起動しない）
  pipeline.py ingest  <キャラ名> <番号>=<画像>...  外部・内蔵の画像生成で作った絵を取り込む（必要なら単色クロマキー透過抜き・デスピル・サイズ合わせを行う）
  pipeline.py upscale <キャラ名>               作業フォルダの絵を 3 倍に拡大する（Real-ESRGAN）
  pipeline.py place   <キャラ名> [番号...]     追加で描かせた絵（揺れ物など。char.json の extras）を、もとの絵の中の位置へ置く
  pipeline.py face    <キャラ名>               髪なしの絵から、顔・目・耳を切り出す
  pipeline.py model   <キャラ名> [モデル名]    モデルを書き出す。成功したときだけ models/<モデル名> を差し替える
  pipeline.py shots   <キャラ名> [モデル名]    決まった姿勢を一括で撮る（regress.py shoot）
  pipeline.py audit   <キャラ名> [モデル名]    各パーツを単体で緑の背景に出す（parts_audit.py）。作業フォルダの _audit/
  pipeline.py fullfit <キャラ名>               全身の基準画像（00f）と基準画像（00）の重ね合わせ（倍率と位置）を求める。_full_fit.json・_check/full_fit.png
  pipeline.py calib   <キャラ名> [モデル名]    基準画像とモデルを、数字で照らし合わせる（base_calib.py。目の高さ・瞳とまぶた・閉じた目・二重の線・口・おでこ）。
                                           モデルは変えない。作業フォルダの _check/calib.txt
  pipeline.py fidelity <キャラ名> [モデル名]   元の絵・00_base・モデルの顔を同じ大きさで並べる（fidelity.py）。作業フォルダの _check/fidelity.png
  pipeline.py fidelity <キャラ名> full         元の絵と全身の基準画像（00f）を、同じキャンバスの位置で並べ、頭 1 つごとの線を引く（頭身の見比べ）。
                                           _check/fidelity_full.png（頭の高さは char.json の src_head_y・full_head_y）
  pipeline.py review  <キャラ名> <base|eyes|style|final|warn番号> <確認結果>   目視結果を記録する
  pipeline.py ready   <キャラ名>               新規制作の完了条件と、再確認が必要な項目を出す
  pipeline.py verify  <キャラ名> [モデル名] [--full] [--strict]
                                           動かしたときの破綻を、まとめて確かめる（verify_model.py。止まる所 2 の前に必ず通す）。
                                           止めた絵と数字・15 の姿勢で目と眉のはみ出し・拡大のシート 6 枚（--full で、動きの段・揺れ物・画面の操作も）。
                                           作業フォルダの _verify/report.txt。--strict: FIX があれば終了コード 1
  pipeline.py status  <キャラ名>               作業フォルダに、どの絵があるかを出す
  pipeline.py key     <キャラ名> [eye] [mouth] [--dry-run] [--out <フォルダ>]
                                           目・口のシート（61〜64）から、キーを取る（keyshape.py を char.json の key_extract の順に）。
                                           前のキーは _tries/key_try<k>/ へ。--dry-run: 走らせる指定だけ出す
  pipeline.py snapshot <キャラ名> [メモ] [--list]
                                           char.json と確かめの結果を _snap/<日時>/ に写す。前の写しから変わった項目を出し、_log/intervene.md に 1 行足す
  pipeline.py try     <キャラ名> <番号> [--count N | --from <画像>... | --pick <k>]
                                           案を描かせて（Codex で N 枚・外部の方式の絵を取り込み）、1 枚の見比べの絵にする（_try/<番号>/compare.png）。
                                           正式な絵は、--pick で選ぶまで変えない
  （draw・prep・try の 00f・00）            どの絵をもとに描かせるか（元の絵か、前に描いた絵か）を出す。--from-src: 前に描いた絵
                                           （job_inputs の front1 など。描かせた絵と同じ中身の物）を渡さず、元の絵から描き直す。
                                           00f は、元の絵が 2:3 でなければ、元の絵を縮めずに 2:3 のまん中に置いた見本（_src_full.png）を
                                           src.png として渡す（char.json の "full_pad": false で、元の絵をそのまま渡す）
  pipeline.py todo    <キャラ名> [done|undo <番号>...]
                                           やること・決めることの一覧（tools/build/todo.json）の残り。済んだ印は作業フォルダの _todo.json

キャラごとのものは partsgen/chars/<キャラ名>/ に置く:
  char.json   色の条件、目の箱と折れ線、上限などの初期値
  prompts/    Codex への指示文（prompt_<番号>.txt）。無い番号は tools/codex/ の共通の指示文を使う
              （21〜36 は prompt_<番号>.txt、キーの形のシート 61〜68 は key_eye1・key_eye2・sheet_mouth・key_mouth2）。
              指示文の中の {OUT} は、その絵の出力の名前（例 65_key_eye1b）に置き換えて渡す

作業フォルダは、既定で %LOCALAPPDATA%\\keshin2d_work\\<キャラ名>（Windows 以外は ~/keshin2d_work/<キャラ名>）。
OpenCV と Real-ESRGAN は日本語のパスを読めないので、英数字だけのパスにする。既定の場所に日本語などが入るとき
（Windows のユーザー名が日本語、など）は、道具が、英数字だけの別の場所を選ぶ（決め方は kenv.py。check が場所を出す）。
置き場所ごと変えるのは、環境変数 KESHIN2D_WORK（どの道具にも効く）。--work は、この道具だけ、キャラ 1 体のフォルダを変える。
"""
import sys, os, argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# Isinya adalah file untuk setiap peran (refactoring C5. Sebelumnya, ada satu file ini): common pipe_common.py・pipe_draw.py untuk menggambar・
# Perakitan dan ekspor pipe_build.py・Key pipe_key.py・Periksa dan catat pipe_check.py
from pipe_common import setup
from pipe_draw import eye_ref, eyec_ref, brow_ref, ear_ref, head_ref, extra_ref, full_src_ref, alpha_report, draw_one, try_, _archive_existing, _job_spec, _prepare_refs, draw, prep, ingest
from pipe_build import upscale, place, face, model
from pipe_key import key_spec, key
from pipe_check import shots, audit, fullfit, calib, verify, snapshot, todo, fidelity, status, check, install_upscaler

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["ready", "review", "check", "install-upscaler", "draw", "prep", "ingest", "upscale", "place", "face", "model", "shots", "audit", "calib", "fullfit", "fidelity", "verify", "status", "key", "snapshot", "todo", "try"])
    ap.add_argument("char", nargs="?")
    ap.add_argument("args", nargs="*")
    ap.add_argument("--work", help="キャラ 1 体の作業フォルダ（英数字だけのパス）。置き場所ごと変えるのは、環境変数 KESHIN2D_WORK")
    ap.add_argument("--timeout", type=int, default=420, help="draw: 1 枚を打ち切るまでの秒数")
    ap.add_argument("--force", action="store_true", help="upscale: 拡大済みでも作り直す")
    ap.add_argument("--dry-run", action="store_true", help="draw: 渡す指示文と絵だけを _jobs/j<番号>/ に用意し、描かせない（指示文を確かめる）。key: 走らせる指定だけ出す")
    ap.add_argument("--refs-only", action="store_true", help="draw: 見本の絵（_ref_<番号>.png・目盛りの線・extra_refs）だけを作り、描かせない（描かせる前に見て確かめる）")
    ap.add_argument("--backend", choices=["codex", "external"], default="codex", help="check: 画像生成の方式（external = Antigravity など外部・内蔵の画像生成を prep / ingest で使う）")
    ap.add_argument("--bg", default="auto", help="prep / ingest: 単色背景の指定（auto / green / magenta / blue / #RRGGBB / R,G,B / none）")
    ap.add_argument("--size", default=None, help="ingest: リサイズ先を明示（例: 1024x1536）")
    ap.add_argument("--force-key", action="store_true", help="ingest: 透過 PNG でも透過を捨ててクロマキーで抜き直す")
    ap.add_argument("--full", action="store_true", help="verify: 動きの段・揺れ物・画面の操作も確かめる（1〜2 分 余分にかかる）")
    ap.add_argument("--strict", action="store_true", help="verify: FIX があれば終了コード 1")
    ap.add_argument("--out", help="key: キーを取るフォルダ（その中の key/。今のキーと比べるとき。書かなければ作業フォルダ）")
    ap.add_argument("--list", action="store_true", help="snapshot: 写しの一覧")
    ap.add_argument("--count", type=int, default=3, help="try: Codex に描かせる案の枚数（同時に走る。1 枚ずつ使用量を使う）")
    ap.add_argument("--from", dest="from_", nargs="+", help="try: 外部・内蔵の画像生成で描いた案の画像")
    ap.add_argument("--pick", help="try: 正式な絵にする案の番号")
    ap.add_argument("--from-src", action="store_true", help="draw・prep・try の 00f・00: job_inputs に前に描いた絵（front1 など）があっても渡さず、元の絵から描き直す")
    ap.add_argument("--source-only", action="store_true", help="00f・00 を元絵1枚だけから清書")
    ap.add_argument("--correct", help="00f・00・01 で直す箇所を1つ指定")
    ap.add_argument("--accept-crop", action="store_true", help="目の見本の警告を目視確認済み")
    ap.add_argument("--stage", help="todo の段階（6a など）")
    ap.add_argument("--all", action="store_true", help="todo で済みも表示")
    o = ap.parse_args()
    if o.cmd == "check":
        check(o)
    if o.cmd == "install-upscaler":
        install_upscaler(o)
    if not o.char:
        ap.error("キャラ名を指定してください（例: pipeline.py %s mychara）" % o.cmd)
    setup(o)
    if o.cmd in ("ready", "review"):
        import creation_checks
        sys.exit(creation_checks.command(o))
    {"draw": draw, "prep": prep, "ingest": ingest, "upscale": upscale, "place": place, "face": face, "model": model, "shots": shots, "audit": audit, "calib": calib, "fullfit": fullfit, "fidelity": fidelity, "verify": verify, "status": status, "key": key, "snapshot": snapshot, "todo": todo, "try": try_}[o.cmd](o)
