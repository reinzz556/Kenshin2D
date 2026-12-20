# -*- coding: utf-8 -*-
"""Bagian umum dari pembuatan gambar. Digunakan oleh pipeline.py (draw, prep, ingest) dan hairdraw.py (key, draw, prep, ingest).

Ada dua metode pembuatan gambar (AGENTS.md):
  codex Buatlah gambar Codex CLI. Instruksi ditulis untuk Codex (simpan di folder kerja dan laporkan lokasinya)
  eksternal Pembuatan gambar eksternal/bawaan (seperti Antigravitasi). Siapkan sampel, instruksi, dan job.json menggunakan prep, dan impor gambar yang digambar menggunakan ingest.

Inilah yang telah saya kumpulkan:
  ・Cari dan mulai Codex (codex_exe・run_codex)
  ・Cara memilih warna latar belakang untuk persiapan (choose_prep_bg) ・Warna latar belakang yang direkomendasikan untuk job.json (job_recommended_bg)
  ・Teks instruksi yang akan disampaikan menggunakan metode eksternal/bawaan (external_prompt): Hapus bahasa yang hanya untuk Codex (simpan di folder kerja/lokasi laporan) dan tambahkan informasi latar belakang.
    Jangan mengubah file direktif (saat menggambar dengan Codex, berikan direktif yang sama seperti sebelumnya)
  - Memeriksa gambar yang digambar (check_drawn): Melihat gambar yang digambar dengan Codex dengan pandangan yang sama seperti saat mengimpornya (rasio aspek, transparansi, pola kotak-kotak, lubang dalam). Saya tidak akan mengubah gambarnya (beri tahu saja)
  ・Menyimpan gambar sebelumnya saat mengulang (archive_try) ・Gambar konfirmasi ditumpangkan pada latar belakang hijau (save_check)
  ・Impor (ingest_file): Periksa rasio aspek → imgutil.ingest_image → Simpan gambar sebelumnya → Ganti
  ・Pemberitahuan rambut yang mendekati warna latar belakang sampel rambut (near_ratio): Ketika ada banyak warna yang mendekati hair.ref_bg (nilai awal adalah abu-abu-hijau) di sekitar rambut. Sisakan juga rasio rambut terang (light_ratio) (rambut putih tidak dapat terbaca pada sampel dengan latar belakang putih)"""
import os, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import kenv


# ---------------------------------------------------------------- Codex
def codex_exe():
    """Codex CLI の実行ファイル。見つからなければ止める（探し方は kenv.codex_exe）"""
    exe = kenv.codex_exe()
    if not exe:
        sys.exit("Codex CLI が見つかりません。環境変数 CODEX_EXE に codex の実行ファイルを指定してください。")
    return exe


def run_codex(exe, job, prompt, in_names, timeout):
    """job フォルダで Codex に 1 枚描かせる（in_names: job フォルダの中の、渡す絵のファイル名）。
    記録は job/prompt.txt（渡した指示文）と job/out.txt（Codex の出力）。打ち切られたら True を返す"""
    open(os.path.join(job, "prompt.txt"), "w", encoding="utf-8", newline="\n").write(prompt)
    args = []
    for nm in in_names:
        args += ["-i", nm]
    try:
        with open(os.path.join(job, "out.txt"), "wb") as log:
            subprocess.run([exe, "exec", "--skip-git-repo-check", "-s", "workspace-write", "-C", job] + args + ["-"],
                           input=prompt.encode("utf-8"), stdout=log, stderr=subprocess.STDOUT, cwd=job, timeout=timeout)
        return False
    except subprocess.TimeoutExpired:
        return True


# ---------------------------------------------------------------- persiapan (metode eksternal/bawaan)
def choose_prep_bg(work, bg_spec, need_alpha):
    """prep で案内する単色背景の色。00_base（無ければ src）の色を見て、キャラに多い色を避ける。透過の要らない絵は 'none'"""
    import imgutil
    try:
        kind, name, _ = imgutil.parse_bg(bg_spec)
    except ValueError as e:
        sys.exit(str(e))
    if not need_alpha:
        return "none"
    probe = next((p for p in (os.path.join(work, "00_base.png"), os.path.join(work, "src.png")) if os.path.isfile(p)), None)
    if probe:
        rec, risks = imgutil.analyze_bg_safety(probe)
        if kind == "auto":
            if rec != "green":
                print("背景色の自動選択: キャラに緑の画素が多いため --bg %s を選びました（危険率 green:%.1f%% / magenta:%.1f%% / blue:%.1f%%）" % (
                    rec, risks["green"], risks["magenta"], risks["blue"]))
            return rec
        if kind == "preset" and name in risks and risks[name] >= 0.2:
            print("注意: キャラの色が --bg %s で抜ける恐れがあります（危険率 green:%.1f%% / magenta:%.1f%% / blue:%.1f%% → --bg %s を推奨）" % (
                name, risks["green"], risks["magenta"], risks["blue"], rec))
    return bg_spec if kind != "auto" else "green"


def job_recommended_bg(jobdir):
    """prep で書いた job.json の recommended_bg（無ければ None）"""
    import json
    jfile = os.path.join(jobdir, "job.json")
    if os.path.isfile(jfile):
        try:
            return json.load(open(jfile, encoding="utf-8")).get("recommended_bg")
        except (OSError, ValueError):
            pass
    return None


# Ubah bahasa yang hanya digunakan untuk Codex menjadi bahasa untuk metode eksternal dan bawaan (file arahan tetap untuk Codex).
# Terapkan dari atas ke bawah. (ekspresi reguler, penggantian). Hapus jika penggantinya adalah ""
_EXTERNAL_REWRITES = [
    # Cara menyimpan: "Simpan sebagai X.png di folder kerja" → "Simpan sebagai X.png" (Metode eksternal/bawaan tidak memiliki folder kerja tetap)
    (re.compile(r"作業フォルダに (\S+?\.png) という名前で保存"), r"\1 という名前で保存"),
    # Laporan akhir (untuk membaca keluaran Codex)
    (re.compile(r"^最後に、保存したファイルの場所[^\n]*報告してください。[^\n]*\n?", re.M), ""),
    # Kapan boleh menggunakan kode (saat Codex menyimpan dan mengganti nama gambar yang dihasilkan)
    (re.compile(r"コードを使ってよいのは、生成された画像ファイルを指定の名前で保存し直すときだけです。"), ""),
    # Gambar terlampir juga ada di folder kerja Anda (Codex dapat dibaca dari folder kerja Anda)
    (re.compile(r"作業フォルダにも同じものが (\S+?\.png) と (\S+?\.png) として置いてあります。"), ""),
    (re.compile(r"（作業フォルダにも同じものがあります）"), ""),
    (re.compile(r"。作業フォルダにも同じものがあります）"), "）"),
]
# Kata-kata untuk memberi tahu Anda jika kata-kata tersebut tetap ada bahkan setelah dikoreksi (untuk memperhatikan frasa baru)
_CODEX_ONLY_WORDS = ("作業フォルダ", "報告してください")


def external_prompt(prompt):
    """外部・内蔵の方式で渡す指示文（Codex だけに向けた言い方を直す）。(直した指示文, 残った Codex 向けの行のリスト) を返す"""
    s = prompt
    for rx, rep in _EXTERNAL_REWRITES:
        s = rx.sub(rep, s)
    s = re.sub(r"[ \t]+\n", "\n", s)
    left = [l.strip() for l in s.splitlines() if any(w in l for w in _CODEX_ONLY_WORDS)]
    return s, left


def write_job(job, prompt, inputs, meta):
    """prep の job フォルダを作り直す。inputs: {指示文の中での名前: 絵のパス か PIL の絵}。meta に inputs・prompt を足して job.json に書く。
    返す: (入力のパスの辞書, 指示文のパス)"""
    import json
    shutil.rmtree(job, ignore_errors=True); os.makedirs(job)
    in_paths = {}
    for nm, src in inputs.items():
        dst = os.path.join(job, nm + ".png")
        if isinstance(src, str):
            shutil.copy(src, dst)
        else:
            src.save(dst)
        in_paths[nm] = dst
    pfile = os.path.join(job, "prompt.txt")
    open(pfile, "w", encoding="utf-8", newline="\n").write(prompt)
    meta = dict(meta)
    meta["inputs"] = in_paths
    meta["prompt"] = pfile
    order = ["number", "name", "out", "need_alpha", "output_preference", "expected_size", "recommended_bg", "fallback_bg", "inputs", "prompt", "dest"]
    meta = {k: meta[k] for k in order if k in meta}
    json.dump(meta, open(os.path.join(job, "job.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    return in_paths, pfile


# ---------------------------------------------------------------- Gambar digambar
def check_drawn(path, need_alpha, expected=None):
    """描けた絵を確かめる（絵は変えない）。気になる所の短い説明のリストを返す（無ければ空）"""
    import numpy as np
    from PIL import Image
    import imgutil
    notes = []
    with Image.open(path) as im:
        im.load()
        w, h = im.size
        if expected and not imgutil.check_aspect(w, h, expected[0], expected[1]):
            notes.append("縦横比が標準とちがう（%dx%d。標準 %dx%d）" % (w, h, expected[0], expected[1]))
        if need_alpha:
            if not imgutil.has_meaningful_alpha(im):
                rgb = np.asarray(im.convert("RGB"))
                notes.append("透過がない" + ("（背景が市松模様）" if imgutil.detect_checkerboard(rgb) else ""))
            else:
                a = np.asarray(im.convert("RGBA"))[..., 3]
                holes, hpx = imgutil.count_inner_holes(a)
                if holes > 0 and hpx >= 25:
                    notes.append("内側の穴 %d 箇所（%d px）" % (holes, hpx))
    return notes


def archive_try(dst, tries_dir, stem):
    """やり直しのときは、前の絵を <tries_dir>/<stem>_try<番号>.png へ退避する（無ければ何もしない）。退避した先のパスを返す"""
    if not os.path.isfile(dst):
        return None
    os.makedirs(tries_dir, exist_ok=True)
    k = 1
    while os.path.isfile(os.path.join(tries_dir, "%s_try%d.png" % (stem, k))):
        k += 1
    to = os.path.join(tries_dir, "%s_try%d.png" % (stem, k))
    shutil.move(dst, to)
    return to


def save_check(im, check_dir, name):
    """緑の背景に重ねた確認の絵を <check_dir>/v_<name> に保存する（im: PIL の RGBA）"""
    from PIL import Image
    os.makedirs(check_dir, exist_ok=True)
    b = Image.new("RGBA", im.size, (0, 200, 0, 255)); b.alpha_composite(im)
    b.convert("RGB").save(os.path.join(check_dir, "v_" + name))


# ---------------------------------------------------------------- Impor
def ingest_file(label, src_path, dst, need_alpha, expected, override_size, bg_spec, force_key, flatten_bg, fallback_bg, archive, why):
    """外部・内蔵の画像生成で作った絵を、dst へ取り込む。止まるときは sys.exit。
    expected: 標準の大きさ（縦横比を確かめる。override_size があれば、確かめずにその大きさにする）。archive(): 前の絵を退避する関数。
    why: 縦横比がちがうと、どこが崩れるか（知らせの文に入れる）。返す: (大きさ, 処理の説明)"""
    import imgutil
    from PIL import Image
    src_path = os.path.abspath(src_path)
    if not os.path.isfile(src_path):
        sys.exit("画像ファイルがありません: " + src_path)
    ts = override_size or expected
    if ts and not override_size:
        try:
            with Image.open(src_path) as im_chk:
                iw, ih = im_chk.size
        except (OSError, ValueError) as e:
            sys.exit("%s の取り込みに失敗しました: 画像として読めません（%s）: %s" % (label, e.__class__.__name__, src_path))
        if not imgutil.check_aspect(iw, ih, ts[0], ts[1]):
            sys.exit(
                "%s の縦横比が標準と異なります（入力 %dx%d、標準 %dx%d）。"
                "%sため取り込みを止めました。"
                "同じ縦横比で描き直すか、意図どおりなら --size %dx%d を指定してください" % (label, iw, ih, ts[0], ts[1], why, ts[0], ts[1])
            )
    tmp_dst = dst + ".ingest.tmp.png"
    try:
        sz, note = imgutil.ingest_image(
            src_path, tmp_dst, need_alpha=need_alpha, bg_spec=("none" if not need_alpha else bg_spec), target_size=ts,
            force_key=force_key, flatten_bg=flatten_bg, fallback_bg=fallback_bg,
        )
    except (imgutil.ChromaKeyError, ValueError, OSError) as e:
        if os.path.isfile(tmp_dst):
            os.remove(tmp_dst)
        sys.exit("%s の取り込みに失敗しました: %s" % (label, e))
    archive()
    os.replace(tmp_dst, dst)
    return sz, note


# ---------------------------------------------------------------- Rambut cerah
def light_ratio(rgba):
    """不透明な画素のうち、白っぽい（明るく、色みの少ない）画素の割合（0〜1）。rgba: (H, W, 4) の uint8"""
    import numpy as np
    a = rgba[..., 3] > 128
    if not a.any():
        return 0.0
    c = rgba[..., :3][a].astype(np.int16)
    light = (c.min(axis=1) >= 205) & ((c.max(axis=1) - c.min(axis=1)) <= 18)   # Putih/perak dengan sedikit warna (tidak berlaku untuk warna kulit karena ada semburat kemerahan)
    return float(light.mean())


def near_ratio(rgba, rgb, dist=48):
    """不透明な画素のうち、色 rgb（[R, G, B]）との RGB の距離が dist より近い画素の割合（0〜1）。rgba: (H, W, 4) の uint8"""
    import numpy as np
    a = rgba[..., 3] > 128
    if not a.any():
        return 0.0
    c = rgba[..., :3][a].astype(np.float32) - np.asarray(rgb, np.float32)[None, :]
    return float((np.sqrt((c * c).sum(axis=1)) < dist).mean())


# ---------------------------------------------------------------- coba (perbandingan proposal)
def compare_sheet(items, out_path, need_alpha, cell=768):
    """items: [(見出し, 絵のパス)]。無い絵は飛ばす。透過の絵は、緑の上に重ねる。横に並べた 1 枚を out_path に書いて、そのパスを返す"""
    from PIL import Image, ImageDraw
    ims = []
    for lab, p in items:
        if not os.path.isfile(p):
            continue
        im = Image.open(p).convert("RGBA")
        sc = cell / float(max(im.size))
        im = im.resize((max(1, round(im.width * sc)), max(1, round(im.height * sc))), Image.LANCZOS)
        bg = Image.new("RGBA", im.size, (0, 200, 0, 255) if need_alpha else (255, 255, 255, 255))
        ims.append((lab, Image.alpha_composite(bg, im).convert("RGB")))
    if not ims:
        sys.exit("並べる絵がありません")
    H = max(i.height for _, i in ims) + 40
    W = sum(i.width for _, i in ims) + 10 * (len(ims) + 1)
    sh = Image.new("RGB", (W, H), (60, 60, 60))
    d = ImageDraw.Draw(sh)
    x = 10
    for lab, im in ims:
        sh.paste(im, (x, 36))
        d.text((x + 4, 6), str(lab), fill=(255, 255, 255), font_size=26)
        x += im.width + 10
    sh.save(out_path)
    return out_path
