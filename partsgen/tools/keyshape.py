# -*- coding: utf-8 -*-
"""差分シートのコマを「キーの形」にする（絵 + まぶた・口の線）。エンジンは、キーとキーの間を、線の変形でつなぐ（絵は入れ替えない）。

  keyshape.py eye   <作業フォルダ> <シートの絵> <縦x横 例 3x3> <コマの名前,…（使わないコマは -）> <見本の範囲.json> <髪なしの 3 倍の絵>
  keyshape.py mouth <作業フォルダ> <シートの絵> <縦x横> <コマの名前,…> <見本の範囲.json> <髪なしの 3 倍の絵>

  eye:   瞳を描かせていない目のシート（tools/codex/key_eye1.txt・key_eye2.txt）。
         出力 <作業フォルダ>/key/eye_<名前>.png（まつげだけの透過の絵。見本と同じ範囲）と、key/eye.json
         （名前ごとの、上まつげの帯の上のふち T・下のふち B・下まぶたの線 L。見本の範囲を CW×CH に置いたときの画素。列は xa〜xb）。
         開いた目のコマ（open）から eye_under.png（下まつげ）・eye_corner.png（目尻・目頭の線と、目尻の影）、
         半目のコマ（o50。無ければ o70・smileNarrow・o20）から eye_crease.png（二重の線。eye.json の crease.key に、取ったコマの名前）。
  mouth: 口のシート（tools/codex/sheet_mouth.txt・key_mouth2.txt）。
         出力 key/mouth_<名前>.png（口だけの透過の絵）と、key/mouth.json（名前ごとの、口の外形の上の線 U・下の線 Lo を N 点で。左右の口角 xa・xb。
         open は、口の中が見える形かどうか）。
  確認用: key/_eye_check_<シート名>.png・key/_mouth_check_<シート名>.png（左: そろえたコマ、右: 緑の背景に重ねた絵 + 取り出した線）。

同じ種類のシートを何枚か続けて処理すると、json に足していく（同じ名前は上書き）。

  --lash-fill <面積>（eye だけ。書かなければ前と同じ）: 濃いまつげの帯に、まわりを囲まれた小さな穴（面積が、CW×CH の上でこの画素数まで）を、帯に入れる。
         目尻のはねの中に、赤みのある暗い影が描かれた絵柄では、その影が「濃いまつげ」の色の条件から外れて、帯の中の穴になり、
         モデルで、黒いはねの中に肌色の点が見える（1500 で埋まった例がある）。
  --dark-static（eye だけ。書かなければ前と同じ）: 黒い輪郭線・耳の線（見本の中の、細くてコマのふちまで続く濃い線）を、まつげから外す。
         輪郭線を黒で描く絵柄で、目尻のはねが輪郭線とつながり、線が取れないとき。
  --white-shade（eye だけ。書かなければ前と同じ）: 白目の上の、薄い紫がかった灰色の影（まつげの帯の下）も、白目に入れる。
         影が少し赤みを帯びていると（例: (202,184,195)）、白目の色の条件から外れ、白目の上のふち B が、影と白の境目（平らな線）になる。
         モデルで、帯と白目の間に肌色のすき間が開き、影は動かない灰色のまだらとして残った
  --lower-rim <高さ>（eye だけ。書かなければ前と同じ）: 白目の下のふちの線（下まぶたの線）の全体を、下まつげの絵（eye_under.png）に入れる
         （開いた目のコマの、白目のすぐ下、この画素数までにある、肌よりはっきり暗い所。黒も赤茶も。CW×CH の上で。例 8）。
         下まぶたの線のうち、黒い所は、開いた目のキーの絵（上まつげ）に入り、赤茶の所だけが、下まつげの絵に入る。
         笑って細めた目は、別のキーの絵に替わり、下まぶたが上がって瞳を切るので、線が無いと、瞳と白目が、まっすぐ切れて見える。
         下まつげの絵は、下まぶたの線について動くので、ここに線の全体があれば、どの目の形でも、瞳の下に線が付く
  --white-warm <差>（eye だけ。書かなければ 16 = 前と同じ）: 白目と見なす色の、色味の幅（R と、G・B の小さい方の差が、この値未満）。
         見本（髪なしの絵）の白目がクリーム色のキャラ（例: (254,241,226) は差 28。肌は 60 前後）は、--dark-static で、白目が見つからず、
         瞳の光が白目に選ばれて、まつげの帯と瞳のふちの全部が「白目から離れた、動かない線」になる（まつげの帯が、ほとんど消える）。
         白目の差と、肌の差の間の値にする（例 40）。probe.py で、白目と肌の RGB を測って決める
  --white-by-lash（eye だけ。書かなければ前と同じ）: 白目は、濃いまつげの帯の近く（20 画素以内）にある塊だけにする。
         眉が、明るい灰色・白（白い髪のキャラ。例 (169,168,179)）だと、眉が「色味のない明るい色」に入り、白目の無いコマ（閉じた目）で、
         眉が白目に選ばれて、「線が取れません」になる
  --white-min <明るさ>（eye だけ。書かなければ 150 = 前と同じ）: 白目と見なす明るさ（R・G・B のいちばん小さい値）の下限。
         白目の上、まつげの帯のすぐ下に、灰色の影（濃淡）が描いてある絵柄では、影の暗い所が、白目にも帯にも入らず、白目と帯の間のすき間になる。
         すき間が 4 画素を超えたコマは、「線が取れません」になる（見開いた目・困った目）。影のいちばん暗い所より小さく、帯（84 未満）より大きい値にする（例 100）
  --white-diff <差>（eye だけ。書かなければ 14 = 前と同じ）: 白目と見なす、肌の色との差（R・G・B の差のいちばん大きい値）の下限。
         肌が、白に近い、彩度の低い色のキャラ（例 (220,198,200)）では、白目の上の灰色の影が、白 → 灰色へ変わる途中で、肌と同じ明るさを通る
         （例 (207,203,204) は、肌との差 13）。そこが白目から外れて、影の暗い側が、白目から切り離され、白目と帯の間のすき間になる。
         肌と白目は、色味（--white-warm）で分かれているので、差の下限を小さくしてよい（例 6）。--white-min と一緒に使う
  --red-margin <明るさの差>（eye だけ。書かなければ 28 = 前と同じ）: 赤茶の線（下まつげ・下まぶたの線・目尻の線・二重の線）と見なす、肌より暗い幅。
         まぶたのまわりに、淡いピンクの影（ぼかした濃淡）を塗る絵柄では、影まで「赤茶の線」に入り、下まつげの絵（eye_under.png）に、
         影の切れ端が、ピンクの帯として付く（白目から 27 画素以内の所だけが入るので、形が、途中で切れる）。まつげの帯の目頭側にも、ピンクのかけらが付く。
         線（例: 明るさ 153）は入り、淡い影（例: 170〜185）は入らない値にする（肌の明るさ 204 で、例 45）
  --soft-lines（eye だけ。書かなければ前と同じ）: 下まつげの絵（eye_under.png）と、目尻の絵（eye_corner.png）を、色のしきい値で切り抜いた形ではなく、
         「その形のまわり（9 画素 広げて、ふちをぼかした範囲）を、肌より暗いぶんだけ不透明にした絵」にする。まぶたのまわりを、ぼかした濃淡で塗る絵柄
         （厚塗り）では、下まぶたの影・目尻の影が、線と同じくらい暗く、しきい値で切ると、影のふちが、角ばった枠・ちぎれた帯として絵に入る
         （--red-margin を動かしても、まわりとの差で線だけを取っても、きれいに取れなかった）。線は、はっきり、影は、なだらかに薄れる絵になる。
         白目と、まつげの帯（そのふちの 2 画素）は、入れない。--lower-rim と一緒に使う（白目のすぐ下の線は、--lower-rim が入れる）
  --lash-rb <差>（eye だけ。書かなければ 30 = 前と同じ）: 濃いまつげと見なす色の、赤みの幅（R − B が、この値未満）。
         道具は、まつげの帯を「暗くて（明るさ 84 未満）、赤みのない色（R − B が 30 未満 = 紫がかった黒）」で見分ける（輪郭線が赤茶の絵柄で、線と分けるため）。
         まつげが、赤茶がかった黒（例 (52,32,36)〜(66,25,21)。帯の画素の半分が、R − B 30 以上）の絵柄では、帯が、ちぎれた切れ端になる
         （「線が取れません」は出ないのに、帯の太さが 2〜13 しか無い。確認の絵 _eye_check で、帯が、まだらに欠けている）。
         シートの、帯と、目尻の影の画素（明るさ 84 未満）の R − B の 95% が入る値にする（例 90）。輪郭線も黒〜赤茶がかった黒の絵柄なので、--dark-static と一緒に使う。
         --lash-rb・--lash-lum を付けると、帯に入らなかった暗い画素（下まぶたの線の濃い所・下まつげのとげの芯）は、赤茶の線（下まつげの絵）として扱う
  --lash-lum <明るさ>（eye だけ。書かなければ 84 = 前と同じ）: 濃いまつげと見なす明るさの上限。
         上まつげの帯の中に、灰色のつや（帯より明るい、色味のない灰色の面。例 (119,107,113) = 明るさ 110）が描いてある絵柄では、つやが、帯の穴になる。
         帯に、まわりを囲まれた穴は --lash-fill で埋まるが、目を細めたコマでは、つやが、帯の下のふち（白目の側）まで届いて、穴が白目の側へ開き、
         埋まらない（帯の太さが 2〜5 になる。開いた目・閉じた目のコマだけ、太さが 47 前後で取れる）。つやの明るさより大きく、白目の上の影（例 194）より
         小さい値にする（例 125）。つやの中の白い点は、--lash-fill で埋める。--lash-rb・--dark-static と一緒に使う
  --static-min <面積>（eye だけ。--dark-static と一緒に。書かなければ 0 = 前と同じ）: 見本の中の「白目から離れた、濃い塊」のうち、この画素数より小さい物は、
         動かない線にしない。目尻のはねのそばの短い毛・下まつげの点が、白目から離れた小さな塊になり、広げて、シートの帯から四角く抜かれる
         （はねの付け根に、四角い欠けができる）。眉のふち・耳の線・鼻の影（動かない線にしたい物）は、ずっと大きい
  （初期値）帯の太さをならすとき、目頭・目尻の端の細さを、内側へ広げない。前は、両側 ±22 列の最小でならしていたので、端の 22 列で、帯の上のふちが
         落ちて、目を細めると、目頭でまつげの先が「カクッ」と折れた（akuma・kuro）。
  --legacy-edge-erode（eye だけ）: 前の、両側 ±22 列の最小でならす。前に取ったキー（usagi）を、同じに作り直すときだけ使う。
  --no-edge-erode: 今は初期値なので、付けても何も変わらない（前の手順書のコマンドのため、受け取る）。
  --edge-floor <割合>（eye だけ。書かなければ 0 = 前と同じ）: 帯の太さを、まん中の太さのこの割合より細くしない（端の 5% は、その半分まで）。
         目頭の端を削らなくても、まばたきの途中で、目頭が小さく折れるとき（akuma 0.45）。目の絵の目頭の先が、細く二股に描いてある絵柄で効く。
         走らせたあとに出る「目頭の段」の数字が多いとき（注意が出る）に付けて、取り直す（0.45〜0.6）。
  --crease-key <名前>（eye だけ。書かなければ前と同じ = o50・o70・smileNarrow・o20 の順に、取れた最初のコマ）: 二重の線を、このコマから取る。
  --white-y <0〜1>（eye だけ。--dark-static と一緒に使う。書かなければ前と同じ）: 白い眉の絵柄。見本で、中心がこの高さ（コマの高さに対する割合。上が 0）より上にある白い塊を、白目と見なさない。
  --crease-dark（eye だけ。--dark-static と一緒に使う。書かなければ前と同じ）: 黒い（濃いまつげと同じ色の）二重の線も、二重の線として取る。
         道具は、二重の線を「明るい赤〜ピンクの線」として探す。黒い線で描いた二重は、まつげの帯から 15 画素より離れると、まつげにも、
         赤茶の線にも入らず、取れなかった（kuro: 半目のコマで帯の 27〜30 画素 上。開いた目では、帯に近い左半分だけが、まつげの絵に
         切れ端で残り、右の淡いピンクの影は、下まつげの絵に入って、下まぶたと一緒に動いた）。取れたときは、まつげの絵から、
         帯の上のふちより上に浮いている、帯と離れた黒い塊（二重の線の切れ端）を外す
  --lash-top（eye だけ。書かなければ前と同じ）: 濃いまつげの塊は、コマの上のふちに触れていても残す。道具は、コマのふちに触れる塊を
         目の外の物（輪郭線・耳）として捨てる。開いた目・見開いた目で、まつげのはねがコマの上のふちまで届く絵柄では、帯ごと捨てられて
         「線が取れません」になる（akuma: 開いた目・見開いた目。まつげに入った画素が 400 ほどしか無い）。--lash-rb と一緒に使う
  --mouth-join <画素>（mouth だけ。書かなければ 0 = 前と同じ）: 口は、色のある塊のうち、いちばん大きい 1 つを使う。閉じた口の線が、まん中で切れている絵柄
         （左右 2 本の線。usagi）では、片側の線しか取れない（確認の絵 _mouth_check で、閉じた口が半分だけになる）。いちばん大きい塊と、横にこの画素以内で並び、
         高さが重なる塊も、同じ口に入れ、切れ目の列は、両側の線の高さをまっすぐつなぐ。切れ目の幅より大きく、口から離れた唇のつや・鼻の影までは届かない値にする（例 40）
  --mouth-open <名前,名前>（mouth だけ。書かなければ前と同じ）: 高さで決めずに「中が見える口」（open）にするコマ。道具は、高さ 34 画素より大きい口だけを
         中が見える口にする。すっきりした浅い口の絵柄（kuro の「う」30・small 33）では、中が見えるのに線だけの口になり、話している途中で、その絵がすぐには出ず、
         閉じた口と半々に溶けて、口の中が薄く透ける。走らせたときの「線」「開」の表示と _mouth_check の絵で、中の見える口が「線」になっていないかを見て付ける
"""
import sys, os

sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# Isinya adalah common keyshape_common.py・eye keyshape_eye.py・mouth keyshape_mouth.py (C5 yang difaktorkan ulang. Sebelumnya, file ini adalah satu)
import keyshape_common as K
from keyshape_eye import do_eye
from keyshape_mouth import do_mouth

if __name__ == "__main__":
    if "--lash-fill" in sys.argv:
        i_ = sys.argv.index("--lash-fill"); K.LASH_FILL = int(sys.argv[i_ + 1]); del sys.argv[i_:i_ + 2]
    if "--dark-static" in sys.argv:
        K.DARK_STATIC = True; sys.argv.remove("--dark-static")
    if "--white-shade" in sys.argv:
        K.WHITE_SHADE = True; sys.argv.remove("--white-shade")
    if "--lower-rim" in sys.argv:
        i_ = sys.argv.index("--lower-rim"); K.LOWER_RIM = int(sys.argv[i_ + 1]); del sys.argv[i_:i_ + 2]
    if "--white-warm" in sys.argv:
        i_ = sys.argv.index("--white-warm"); K.WHITE_WARM = float(sys.argv[i_ + 1]); del sys.argv[i_:i_ + 2]
    if "--white-by-lash" in sys.argv:
        K.WHITE_BY_LASH = True; sys.argv.remove("--white-by-lash")
    if "--red-margin" in sys.argv:
        i_ = sys.argv.index("--red-margin"); K.RED_MARGIN = float(sys.argv[i_ + 1]); del sys.argv[i_:i_ + 2]
    if "--white-diff" in sys.argv:
        i_ = sys.argv.index("--white-diff"); K.WHITE_DIFF = float(sys.argv[i_ + 1]); del sys.argv[i_:i_ + 2]
    if "--white-min" in sys.argv:
        i_ = sys.argv.index("--white-min"); K.WHITE_MIN = float(sys.argv[i_ + 1]); del sys.argv[i_:i_ + 2]
    if "--soft-lines" in sys.argv:
        K.SOFT_LINES = True; sys.argv.remove("--soft-lines")
    if "--static-min" in sys.argv:
        i_ = sys.argv.index("--static-min"); K.STATIC_MIN = int(sys.argv[i_ + 1]); del sys.argv[i_:i_ + 2]
    if "--static-thick" in sys.argv:
        i_ = sys.argv.index("--static-thick"); K.STATIC_THICK = int(sys.argv[i_ + 1]); del sys.argv[i_:i_ + 2]
    if "--mouth-fill" in sys.argv:
        K.MOUTH_FILL = True; sys.argv.remove("--mouth-fill")
    if "--lash-rb" in sys.argv:
        i_ = sys.argv.index("--lash-rb"); K.LASH_RB = float(sys.argv[i_ + 1]); del sys.argv[i_:i_ + 2]
    if "--lash-lum" in sys.argv:
        i_ = sys.argv.index("--lash-lum"); K.LASH_LUM = float(sys.argv[i_ + 1]); del sys.argv[i_:i_ + 2]
    if "--lash-top" in sys.argv:
        K.LASH_TOP = True; sys.argv.remove("--lash-top")
    if "--edge-floor" in sys.argv:
        i_ = sys.argv.index("--edge-floor"); K.EDGE_FLOOR = float(sys.argv[i_ + 1]); del sys.argv[i_:i_ + 2]
    if "--no-edge-erode" in sys.argv:
        sys.argv.remove("--no-edge-erode")   # Nilai saat ini adalah nilai awal (karena ini adalah perintah dari manual prosedur sebelumnya, jangan lakukan apa pun setelah menerimanya)
    if "--legacy-edge-erode" in sys.argv:
        K.NO_EDGE_ERODE = False; sys.argv.remove("--legacy-edge-erode")
    if "--white-y" in sys.argv:
        i_ = sys.argv.index("--white-y"); K.WHITE_Y = float(sys.argv[i_ + 1]); del sys.argv[i_:i_ + 2]
    if "--crease-dark" in sys.argv:
        K.CREASE_DARK = True; sys.argv.remove("--crease-dark")
    if "--crease-key" in sys.argv:
        i_ = sys.argv.index("--crease-key"); K.CREASE_KEY = sys.argv[i_ + 1]; del sys.argv[i_:i_ + 2]
    if "--mouth-join" in sys.argv:
        i_ = sys.argv.index("--mouth-join"); K.MOUTH_JOIN = int(sys.argv[i_ + 1]); del sys.argv[i_:i_ + 2]
    if "--mouth-open" in sys.argv:
        i_ = sys.argv.index("--mouth-open"); K.MOUTH_OPEN = set(sys.argv[i_ + 1].split(",")); del sys.argv[i_:i_ + 2]
    if len(sys.argv) < 8 or sys.argv[1] not in ("eye", "mouth"):
        sys.exit(__doc__)
    (do_eye if sys.argv[1] == "eye" else do_mouth)(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5].split(","), sys.argv[6], sys.argv[7])
