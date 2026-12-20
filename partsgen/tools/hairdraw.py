# -*- coding: utf-8 -*-
"""hairdraw.py <キャラ名> <段階> [Bagian...] Gambar dan susun rambut dalam "lapisan yang tumpang tindih" (1 lapisan = 1 lapisan) (Langkah 5b dari WORKFLOW.md)

Tahapan (dalam urutan ini):
  kunci Mintalah siswa menggambar gambar lengkap (key visual) dari karakter dengan gaya rambut yang terorganisir. Sebelum membuat bagian rambut, tentukan gaya rambut berdasarkan gambaran keseluruhan.
                  Teks instruksinya adalah chars/<キャラ名>/prompts/hair_key.txt. 00_base_3x.png (output kelas atas PY) dan kotak/ukuran rambut.belakang char.json diperlukan.
  guide <部分> Untuk setiap layer, buat sampel yang memotong rentang gambar referensi (00_base_3x.png.hair.layer_ref: "key" jika itu adalah visual kunci) dan tanda yang menunjukkan layer yang akan digambar dengan warna merah muda terang.
                  (Saya tidak akan membiarkan Anda menggambarnya. Lihat dulu untuk mengonfirmasi)
  draw <部分> Menggambar layer satu per satu (tidak menggambar layer cermin). Petunjuknya adalah codex/hair_layer.txt
  prep [Target...] Siapkan hanya sampel, landmark, instruksi, dan job.json ke hair/jobs/<名前>/ (untuk pembuatan gambar eksternal/bawaan seperti Antigravity. Target adalah kunci / depan / belakang)
  menyerap <名前>=<画像>... Impor gambar yang dibuat oleh pembuatan gambar eksternal/bawaan ke hair/src/<名前>.png (hapus transparansi kunci kroma satu warna, hapus, dan penyesuaian ukuran jika perlu)
Pilihan: --work <フォルダ> (folder kerja untuk satu karakter. Sama seperti pipeline.py), --dry-run (key/draw: siapkan hanya instruksi dan gambar yang akan diteruskan di hair/jobs/, jangan menggambar).
  --bg・--size・--force-key (persiapan・menelan). Saat menggambar ulang/mengimpor, simpan gambar sebelumnya ke hair/_tries/<名前>_try<番号>.png
  Tempatkan layer yang digambar dengan kunci dan buatlah menjadi hair/layers/hair_locks.json (hairlayers.py). Hapus juga bagian pangkal depan yang terlihat ke dahi (hair_base_clip_gaps)
Bagian-bagiannya adalah depan (rambut depan: pangkal ubun-ubun, poni, rambut samping) dan belakang (rambut belakang). Lapisan tersebut adalah hair.<部分>.lapisan char.json (untuk detailnya, hairlayers.py dan char.json dari stationery, usagi, dan akuma).
Langkah-langkah membuat rambut dengan rambut panjang (desain, bagian, peta, belahan, celah, hairlocks.py, hairclumps.py, metode sebelumnya) telah dihilangkan pada langkah 4.
Folder kerjanya adalah <キャラの作業フォルダ>/hair (src: gambar yang digambar, grp: landmark, lapisan: selesai). Lokasi folder kerja adalah kenv.py (dapat diubah dengan variabel lingkungan KESHIN2D_WORK)."""
import sys, os, json, glob, shutil, subprocess, threading, time, copy
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
HERE = os.path.dirname(os.path.abspath(__file__))
PARTSGEN = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import style_prompt
import reference_plan
from pathlib import Path
import kenv, imgutil, genlib                          # Cara mencari, memulai, menyimpan, dan mengimpor Codex sama dengan pipeline.py (genlib.py)
CODEX = os.path.join(HERE, 'codex')
DRY_RUN = False                                      # --dry-run: Siapkan hanya instruksi dan gambar untuk diteruskan ke rambut/pekerjaan/<名前>/, jangan digambar.
WORK = None                                          # --work: Folder kerja untuk satu karakter (jalur hanya dengan karakter alfanumerik. Sama seperti --work di pipeline.py)


REF_BG = (157, 184, 160)   # Nilai awal warna latar belakang sampel rambut (hair.ref_bg di char.json. Sama dengan nilai awal di hairlayers.py)

class Ctx:
    def __init__(self, char):
        self.char = char
        self.chardir = os.path.join(PARTSGEN, 'chars', char)
        cfg = os.path.join(self.chardir, 'char.json')
        if not os.path.isfile(cfg):
            sys.exit('キャラの設定がありません: ' + cfg)
        self.conf = json.load(open(cfg, encoding='utf-8'))
        self.hair = self.conf.get('hair') or sys.exit('char.json に "hair" がありません')
        # Warna latar belakang sampel gambar yang sudah selesai (chara.png). hair.ref_bg di char.json: [R, G, B] (abu-abu kehijauan jika tidak ditulis [157, 184, 160]. Sama seperti hairlayers.py).
        # Dengan nilai awal sebelumnya yaitu putih, garis luar rambut putih dan perak (ujung dan rambut terbang) menyatu dengan latar belakang dan tidak dapat dibaca dari sampel (usagi, akuma, dan kuro semuanya tertulis).
        # Untuk karakter yang rambutnya mendekati warna ini, tuliskan warna yang tidak ada pada gambar karakter tersebut (warna lebih gelap dari rambut dan lebih terang dari pakaian) (workflow/02_hair_layers.md)
        self.ref_bg = tuple(int(v) for v in self.hair.get('ref_bg', REF_BG))
        self.work = WORK or kenv.char_work(char)
        self.hd = os.path.join(self.work, 'hair')
        self._light_checked = False
        for d in ('src', 'grp', 'jobs'):
            os.makedirs(os.path.join(self.hd, d), exist_ok=True)

    def src(self, name):
        return os.path.join(self.hd, 'src', name + '.png')

    def check_light_hair(self):
        """髪のあたり（後ろ髪の範囲）に、髪の見本の背景色（hair.ref_bg）に近い色が多いときに知らせる（止めない）。
        背景に近い色の髪は、見本の上で外形（毛先・はねた毛）が背景に溶けて読めない（workflow/02_hair_layers.md）"""
        if self._light_checked or 'box' not in (self.hair.get('back') or {}):
            return
        self._light_checked = True
        p = os.path.join(self.work, '00_base_3x.png')
        if not os.path.isfile(p):
            return
        x0, y0, x1, y1 = [int(round(v)) for v in self.hair['back']['box']]
        im = Image.open(p).convert('RGBA')
        r = genlib.near_ratio(np.asarray(im.crop((max(0, x0), max(0, y0), min(im.width, x1), min(im.height, y1)))), self.ref_bg)
        if r >= 0.2:
            print('注意: 髪のあたりの %d%% が、髪の見本の背景色 %s に近い色です。見本の上で、髪の外形が背景に溶けて読めないおそれがあります。'
                  'char.json の hair.ref_bg に、キャラの絵に無い色（髪より暗く、服より明るい色）を [R, G, B] で書きます' % (round(r * 100), list(self.ref_bg)))

    def crop(self, stem, part, bg):
        """3 倍の絵の、その部分の範囲を、背景色に重ねて切り出す"""
        pc = self.hair[part]
        p = os.path.join(self.work, stem + '_3x.png')
        if not os.path.isfile(p):
            sys.exit('3 倍の絵がありません（先に PY upscale <キャラ名> を）: ' + p)
        self.check_light_hair()
        im = Image.open(p).convert('RGBA')
        b = Image.new('RGBA', im.size, tuple(bg) + (255,)); b.alpha_composite(im)
        # Rentangnya mungkin meluas ke luar gambar (isi bagian luarnya dengan warna latar belakang). Karakter yang rambutnya membentang sepanjang lebar gambar atau mencapai tepi atas gambar (rambut tergerai lebar, rambut tumpul tinggi),
        # Jika Anda mengambil 10% margin, area tersebut akan melampaui gambar. Jika Anda membiarkan pemotongan PIL, bagian yang menonjol akan menjadi hitam dan pita hitam akan muncul pada gambar yang digambar.
        x0, y0, x1, y1 = [int(round(v)) for v in pc['box']]
        out = Image.new('RGBA', (x1 - x0, y1 - y0), tuple(bg) + (255,))
        out.paste(b, (-x0, -y0))
        return out.convert('RGB').resize(tuple(pc['size']), Image.LANCZOS)




def record_request(c, name, prompt, inputs, backend):
    if not (c.conf.get('creation') or {}).get('style_review'):
        return None
    job = Path(c.hd)/'jobs'/name
    rows = [(k, (job/k).relative_to(c.work).as_posix(),
             {'paint': '承認画の線と色', 'guide': '位置のみ'}.get(k, '形の見本')) for k in inputs]
    return reference_plan.record(c, name, job, prompt, rows, backend)


def run_jobs(c, jobs, par=4, need_alpha=True, sizes=None):
    """jobs: [(出力の名前, 指示文, {渡す名前: PIL の絵})]。同時に par 個まで。出来た絵は hair/src/<名前>.png。
    need_alpha・sizes（{名前: (幅, 高さ)}）は、描けた絵の確かめに使う（genlib.check_drawn。知らせるだけ）"""
    if os.environ.get('HAIR_ONLY'):                 # HAIR_ONLY=front_in_1,back_in_0: Gambar ulang gambar itu saja
        jobs = [j_ for j_ in jobs if j_[0] in os.environ['HAIR_ONLY'].split(',')]
    exe = None if DRY_RUN else genlib.codex_exe(); res = {}; sem = threading.Semaphore(par)
    sizes = sizes or {}

    def one(name, prompt, ins):
        with sem:
            job = os.path.join(c.hd, 'jobs', name)
            shutil.rmtree(job, ignore_errors=True); os.makedirs(job)
            names = []
            for nm, im in ins.items():
                im.save(os.path.join(job, nm + '.png')); names.append(nm + '.png')
            request = record_request(c, name, prompt, ins, 'dry' if exe is None else 'codex')
            if exe is None:
                open(os.path.join(job, 'prompt.txt'), 'w', encoding='utf-8', newline='\n').write(prompt)
                res[name] = '用意だけ（描かせていない）: ' + job; return
            t0 = time.time()
            genlib.run_codex(exe, job, prompt, names, 420)
            got = os.path.join(job, name + '.png')
            if os.path.isfile(got):
                dst = c.src(name)
                genlib.archive_try(dst, os.path.join(c.hd, '_tries'), name)   # Saat mengulangi, pertahankan gambar sebelumnya (<名前>_try<番号>.png)
                shutil.copy(got, dst)
                reference_plan.link_result(request, dst)
                im = Image.open(dst).convert('RGBA')
                n = cv2.connectedComponentsWithStats((np.asarray(im)[..., 3] > 128).astype(np.uint8))[0] - 1
                genlib.save_check(im, os.path.join(c.hd, '_check'), name + '.png')
                res[name] = '%3d 秒  大きさ %s  塊 %d' % (time.time() - t0, im.size, n)
                warn = genlib.check_drawn(dst, need_alpha, sizes.get(name))
                if warn:
                    res[name] += '\n    注意: ' + '・'.join(warn)
            else:
                res[name] = '%3d 秒  失敗（記録: %s）' % (time.time() - t0, os.path.join(job, 'out.txt'))

    th = [threading.Thread(target=one, args=j) for j in jobs]
    for t in th: t.start()
    for t in th: t.join()
    for name, _, _ in jobs:
        print('%-16s %s' % (name, res.get(name)))
    if not DRY_RUN:
        print('緑の背景に重ねた確認画像:', os.path.join(c.hd, '_check'))


def tpl(name, **kw):
    s = open(os.path.join(CODEX, name), encoding='utf-8').read()
    for k, v in kw.items():
        s = s.replace('{' + k + '}', str(v))
    return s




def key(c, part):
    """髪型を整理した、キャラクターの完成絵（キービジュアル）を描かせる。髪のパーツを作る前に、顔・帽子・服と合わせた全体の絵で、髪型を決める。
    （髪だけの絵を、前と後ろで別々に描かせてからパーツにしたら、塗り・動き・パーツ分けは良くても、髪型の全体としてのまとまりが足りなかった）
    HAIR_KEY_N=2 で、案を 2 枚。出来た絵は hair/src/key_1.png …（範囲は、後ろ髪の範囲 = 頭のまわりの全体）"""
    if part != 'back':
        return
    kp = os.path.join(c.chardir, 'prompts', 'hair_key.txt')
    if not os.path.isfile(kp):
        sys.exit('指示文がありません: ' + kp)
    pr = style_prompt.apply(c.conf, 'hair', open(kp, encoding='utf-8').read())
    if '{OUT}' not in pr:
        sys.exit('hair_key.txt に {OUT} がありません。保存する名前を {OUT}.png と書いてください（同じ指示文で、案を key_1・key_2 … と描かせます）')
    chara = c.crop('00_base', 'back', c.ref_bg)
    jobs = [('key_%d' % (i + 1), pr.replace('{OUT}', 'key_%d' % (i + 1)), {'chara': chara}) for i in range(int(os.environ.get('HAIR_KEY_N', 2)))]
    run_jobs(c, jobs, need_alpha=False, sizes={j[0]: tuple(c.hair['back']['size']) for j in jobs})














# ---------------------------------------------------------------- lapisan (metode layering.hair.<部分>.layers)
ROLE_LAYER = {
    ('front', 'base'): '### このパーツの役目: 頭頂の土台（揺れない）\n頭の上をおおう、髪の面の土台です。この上に、前髪・横の房が重なります。ピンクの範囲いっぱいを、つながった 1 枚の髪の面として描きます。'
                       '角・ケモ耳・帽子・髪飾りなどの小物は描かず、その下に隠れていた髪を、まわりと同じ絵柄で補って描きます。下の端は、前髪の毛先どうしのすき間（おでこが見える高さ）より上で終わらせ、前髪の根元の裏だけで、輪郭線を引かず、透明へやわらかく消します（おでこまで伸ばしません）。輪郭線を描くのは、頭の外側（上・左右）だけです。',
    ('back', 'base'): '### このパーツの役目: 後頭部と背中の土台（揺れない）\n頭の後ろと、首・肩の後ろをおおう、後ろ髪の土台です。この上に、後ろの房が重なります（大きく揺れても、背景の穴が開かないための土台）。'
                      'ピンクの範囲いっぱいを、つながった 1 枚の髪の面として描きます。顔・首・服・角・ケモ耳・帽子・髪飾りなどの小物の裏に隠れていた所も、髪で補って描きます。下の端は、ピンクの範囲の下の端（服の裏に隠れる高さ）で、ゆるい波の形で自然に終わらせます。',
    ('front', 'clump'): '### このパーツの役目: 揺れる房 1 つ（顔より手前）\n根元を支点に、1 つの房として揺れます。房の全体を、ちぎれず、つながった 1 つの形で描きます。',
    ('back', 'clump'): '### このパーツの役目: 揺れる房 1 つ（顔と体より奥）\n根元を支点に、1 つの房として揺れます。房の全体を、ちぎれず、つながった 1 つの形で描きます。',
}


def layer_list(c, part):
    sys.path.insert(0, HERE)
    import hairlayers
    return hairlayers, hairlayers.resolve(part, c.hair[part]['layers'])


def layer_guides(c, part):
    """層ごとの見本（chara）と目印（guide）。hair/grp/layer_<id>_chara.png・_guide.png と、一覧 hair/grp/_layer_guides_<部分>.png"""
    hl, L = layer_list(c, part)
    p = os.path.join(c.work, '00_base_3x.png')
    if not os.path.isfile(p):
        sys.exit('基準画像（3 倍）がありません: ' + p)
    c.check_light_hair()
    base = Image.open(p).convert('RGBA')
    if c.hair.get('layer_ref') == 'key':
        # hair.layer_ref: "key" (jika tidak ditulis, gambar referensi = sama seperti sebelumnya): Gunting contoh layer dari visual kunci yang dipilih (hair/src/key.png).
        # Key visual digambar pada area rambut belakang (hair.back.box), jadi pindahkan ke koordinat tiga kali gambar sebelum dipotong.
        # Mintalah siswa menyalin gaya rambut yang dipilih (gumpalan, warna) ke dalam gambar berlapis (akuma). Penyelarasan (kunci HD) saat penempatan dilakukan dengan menggunakan gambar referensi.
        if not os.path.isfile(c.src('key')):
            sys.exit('hair.layer_ref が "key" ですが、キービジュアルがありません: ' + c.src('key'))
        kb = c.hair['back']['box']
        k = Image.open(c.src('key')).convert('RGBA').resize((int(kb[2] - kb[0]), int(kb[3] - kb[1])), Image.LANCZOS)
        kbase = Image.new('RGBA', base.size, tuple(c.ref_bg) + (255,))
        kbase.alpha_composite(k, (int(kb[0]), int(kb[1]))) if kb[0] >= 0 and kb[1] >= 0 else kbase.paste(k, (int(kb[0]), int(kb[1])))
        base = kbase
        print('層の見本: キービジュアル（hair/src/key.png）から切り出す')
    tiles = []; f = hl.font(24); res = {}
    for e in L:
        if e.get('mirror'):
            print('%-14s 描かせない（%s を x=%s で左右に返す）' % (e['name'], e['mirror']['of'], e['mirror'].get('axis', c.hair.get('center_x'))))
            continue
        chara = hl.crop_base(base, e['ebox'], e['size'], c.ref_bg)
        guide = hl.guide_image(chara, e)
        chara.save(os.path.join(c.hd, 'grp', 'layer_%s_chara.png' % e['id'])); guide.save(os.path.join(c.hd, 'grp', 'layer_%s_guide.png' % e['id']))
        res[e['id']] = (chara, guide)
        t = guide.copy(); s_ = 520.0 / max(t.size); t = t.resize((int(t.width * s_), int(t.height * s_)), Image.LANCZOS)
        tile = Image.new('RGB', (540, 600), (255, 255, 255)); tile.paste(t, ((540 - t.width) // 2, 70))
        ImageDraw.Draw(tile).text((8, 4), '%s  (%s)\nz %s  %s  範囲 %s' % (e['name'], e['id'], e['z'], e['role'] if e['role'] == 'base' else e['g'], e['ebox']), fill=(0, 0, 0), font=f)
        tiles.append(np.asarray(tile))
        print('%-14s %s  描かせる大きさ %s  範囲（広げたあと） %s' % (e['name'], e['id'], e['size'], e['ebox']))
    if tiles:
        rows = [np.hstack(tiles[i:i + 5] + [np.full_like(tiles[0], 255)] * (5 - len(tiles[i:i + 5]))) for i in range(0, len(tiles), 5)]
        Image.fromarray(np.vstack(rows)).save(os.path.join(c.hd, 'grp', '_layer_guides_%s.png' % part))
        print('一覧:', os.path.join(c.hd, 'grp', '_layer_guides_%s.png' % part))
    return L, res


def layer_jobs(c, part):
    L, res = layer_guides(c, part)
    jobs = []
    for e in L:
        if e.get('mirror'):
            continue
        chara, guide = res[e['id']]
        paint = c.hair.get('layer_ref') == 'key' and (c.conf.get('creation') or {}).get('style_review')
        pr = tpl('hair_layer.txt', OUT=e['id'], NAME=e['name'], W=e['size'][0], H=e['size'][1],
                 COUNT=3 if paint else 2, PAINT="paint" if paint else "chara",
                 ROLE=ROLE_LAYER[(part, 'base' if e['role'] == 'base' else 'clump')], NOTE=e.get('note') or '（とくになし）')
        inputs = {'chara': chara, 'guide': guide}
        if paint:
            import hairlayers
            with Image.open(os.path.join(c.work, '00_base_3x.png')) as base:
                inputs['paint'] = hairlayers.crop_base(base.convert('RGBA'), e['ebox'], e['size'], c.ref_bg)
        jobs.append((e['id'], style_prompt.apply(c.conf, 'hair', pr), inputs))
    return jobs, {e['id']: tuple(e['size']) for e in L if not e.get('mirror')}


def layer_draw(c, part):
    jobs, sizes = layer_jobs(c, part)
    run_jobs(c, jobs, need_alpha=True, sizes=sizes)


def prep_jobs(c, jobs, need_alpha=True, bg_spec='auto', sizes=None):
    """外部・内蔵の画像生成（Antigravity など）向けに、見本画像・指示文・job.json を hair/jobs/<名前>/ へ用意する（Codex は起動しない）"""
    if os.environ.get('HAIR_ONLY'):
        jobs = [j_ for j_ in jobs if j_[0] in os.environ['HAIR_ONLY'].split(',')]
    bg_arg = genlib.choose_prep_bg(c.work, bg_spec, need_alpha)
    sizes = sizes or {}
    for name, prompt, ins in jobs:
        # Perbaiki bahasa hanya untuk Codex (simpan ke folder kerja/lokasi laporan) (genlib.external_prompt)
        pr_out, left = genlib.external_prompt(prompt)
        if left:
            print('注意: 指示文に、Codex だけに向けた言い方が残っています（外部・内蔵の画像生成では、読みかえてください）: ' + ' / '.join(x[:50] for x in left))
        if need_alpha:
            has_green = ('#00ff00' in pr_out.lower())
            pr_out = pr_out + imgutil.bg_prompt_note(bg_arg, has_existing_green=has_green, avoid_ref_bg=True)
        sz = sizes.get(name)
        in_paths, pfile = genlib.write_job(os.path.join(c.hd, 'jobs', name), pr_out, ins, {
            'name': name,
            'need_alpha': need_alpha,
            'output_preference': 'transparent_png_first' if need_alpha else 'rgb',
            'expected_size': list(sz) if sz else None,
            'recommended_bg': bg_arg if need_alpha else 'none',
            'fallback_bg': bg_arg if need_alpha else 'none',
            'dest': c.src(name),
        })
        record_request(c, name, pr_out, ins, 'external')
        print('%-16s %s  サイズ:%s  入力:%s' % (
            name, ('透過PNG優先(不可時:%s)' % bg_arg) if need_alpha else '透過不要(key)',
            '%dx%d' % tuple(sz) if sz else '見本どおり',
            ', '.join(in_paths.values())))
        print('    指示文: %s' % pfile)
    print('生成できたら取り込み: hairdraw.py %s ingest <名前>=<生成画像のパス> ...' % c.char)


def layer_prep(c, part, bg_spec='auto'):
    jobs, sizes = layer_jobs(c, part)
    prep_jobs(c, jobs, need_alpha=True, bg_spec=bg_spec, sizes=sizes)


def key_prep(c):
    kp = os.path.join(c.chardir, 'prompts', 'hair_key.txt')
    if not os.path.isfile(kp):
        sys.exit('指示文がありません: ' + kp)
    pr = style_prompt.apply(c.conf, 'hair', open(kp, encoding='utf-8').read())
    if '{OUT}' not in pr:
        sys.exit('hair_key.txt に {OUT} がありません。保存する名前を {OUT}.png と書いてください（同じ指示文で、案を key_1・key_2 … と描かせます）')
    chara = c.crop('00_base', 'back', c.ref_bg)
    sz = tuple(c.hair['back']['size'])
    n_key = int(os.environ.get('HAIR_KEY_N', 2))
    jobs = [('key_%d' % (i + 1), pr.replace('{OUT}', 'key_%d' % (i + 1)), {'chara': chara}) for i in range(n_key)]
    prep_jobs(c, jobs, need_alpha=False, bg_spec='none', sizes={j[0]: sz for j in jobs})


def ingest_hair(c, items, bg_spec='auto', size_spec=None, force_key=False):
    """外部・内蔵の画像生成で作った髪の絵を hair/src/<名前>.png へ取り込む（key* は透過なし、各層は自動透過抜き＋デスピル）"""
    if not items:
        sys.exit('取り込む絵を <名前>=<画像パス> の形で指定してください（例: hairdraw.py mychara ingest f_top=path/to/img.jpg）')
    try:
        override_size = imgutil.parse_size(size_spec)
        imgutil.parse_bg(bg_spec)
    except ValueError as e:
        sys.exit(str(e))
    # Lapisan cermin tidak memiliki id (hairlayers.resolve). Ingat berdasarkan nama (name) dan nama layer asli (mirror.of)
    layer_sizes, mirror_layers, id_of_name = {}, {}, {}
    for part in ('front', 'back'):
        if part in c.hair and c.hair[part].get('layers'):
            _, L = layer_list(c, part)
            for e in L:
                if e.get('mirror'):
                    m = e['mirror']
                    if e.get('name'):
                        mirror_layers[e['name']] = m.get('of') if isinstance(m, dict) else m
                    continue
                layer_sizes[e['id']] = tuple(e['size'])
                if e.get('name'):
                    id_of_name[e['name']] = e['id']
    for item in items:
        if '=' not in item:
            sys.exit('<名前>=<画像パス> の形で指定してください: ' + item)
        name, src_path = item.split('=', 1)
        is_key = (name == 'key' or (name.startswith('key_') and name[4:].isdigit() and int(name[4:]) >= 1))
        if not is_key:
            if name in mirror_layers:
                of = mirror_layers[name]
                sys.exit('鏡写し（mirror）の層には取り込めません: %s（元の層 %s%s に取り込んでください）' % (
                    name, of, '（id: %s）' % id_of_name[of] if of in id_of_name else ''))
            if name not in layer_sizes:
                sys.exit('知らない名前です: %s（使える名前: key・key_<数>・%s）' % (name, '・'.join(sorted(layer_sizes)) or 'なし'))
        need_alpha = not is_key
        expected = (tuple(c.hair['back']['size']) if 'back' in c.hair and 'size' in c.hair['back'] else None) if is_key else layer_sizes[name]
        dst = c.src(name)
        fb_bg = genlib.job_recommended_bg(os.path.join(c.hd, 'jobs', name)) if (need_alpha and bg_spec == 'auto') else None
        request = reference_plan.pending(c, name, hair=True)
        sz, note = genlib.ingest_file(name, src_path, dst, need_alpha, expected, override_size, bg_spec, force_key, tuple(c.ref_bg), fb_bg,
                                      lambda: genlib.archive_try(dst, os.path.join(c.hd, '_tries'), name), 'hairlayers.py の位置合わせが崩れる')
        im = Image.open(dst).convert('RGBA')
        reference_plan.link_result(request, dst)
        n_cc = cv2.connectedComponentsWithStats((np.asarray(im)[..., 3] > 128).astype(np.uint8))[0] - 1
        genlib.save_check(im, os.path.join(c.hd, '_check'), name + '.png')
        print('%-16s [%s]  大きさ %s  塊 %d' % (name, note, sz, n_cc))
    print('緑の背景に重ねた確認画像:', os.path.join(c.hd, '_check'))


def layer_locks(c):
    h = c.hair
    cfg = {'out': 'layers', 'center_x': h['center_x'], 'ref_bg': list(c.ref_bg),
           'base': os.path.join(c.work, '00_base_3x.png'), 'src': os.path.join(c.hd, 'src'),
           'parts': {part: h[part]['layers'] for part in ('front', 'back') if part in h and h[part].get('layers')}}
    # Tarik keluar bagian alas depan yang terlihat ke dahi (hair_base_clip_gaps di char.json. Nilai awal "format": 2 {"margin": 24, "feather": 12}. Null, belum selesai)
    sys.path.insert(0, HERE)
    from charfmt import with_defaults
    bcg = with_defaults(copy.deepcopy(c.conf)).get('hair_base_clip_gaps')
    if isinstance(bcg, dict):
        cfg['base_clip_gaps'] = bcg
    p = os.path.join(c.hd, 'hairlayers.json')
    json.dump(cfg, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    sys.exit(subprocess.run([sys.executable, '-I', os.path.join(HERE, 'hairlayers.py'), p]).returncode)


# ---------------------------------------------------------------- locks


def locks(c):
    """描かせた層を置いて、hair/layers/hair_locks.json にする（hairlayers.py）。房で作る髪の手順（前の作り方）は、段階 4 で外した"""
    h = c.hair
    if not any(part in h and h[part].get('layers') for part in ('front', 'back')):
        sys.exit('char.json の hair.front・hair.back に "layers" がありません（髪は、重ねる層の方式で作ります。WORKFLOW.md の段階 5b）')
    layer_locks(c)


if __name__ == '__main__':
    argv = list(sys.argv[1:])
    bg_spec, size_spec, force_key = 'auto', None, False
    if '--bg' in argv:
        i_ = argv.index('--bg')
        if i_ + 1 >= len(argv):
            sys.exit('--bg の後ろに背景色を指定してください（auto / green / magenta / blue / #RRGGBB / R,G,B / none）')
        bg_spec = argv[i_ + 1]
        del argv[i_:i_ + 2]
    if '--size' in argv:
        i_ = argv.index('--size')
        if i_ + 1 >= len(argv):
            sys.exit('--size の後ろに大きさを指定してください（例: 1024x1536）')
        size_spec = argv[i_ + 1]
        del argv[i_:i_ + 2]
    if '--force-key' in argv:
        argv.remove('--force-key')
        force_key = True
    if '--dry-run' in argv:
        argv.remove('--dry-run')
        DRY_RUN = True
    if '--work' in argv:
        i_ = argv.index('--work')
        if i_ + 1 >= len(argv):
            sys.exit('--work の後ろに、キャラ 1 体の作業フォルダ（英数字だけのパス）を指定してください')
        WORK = os.path.abspath(argv[i_ + 1])
        del argv[i_:i_ + 2]
        if not kenv.is_ascii(WORK):
            sys.exit('作業フォルダのパスに日本語などが入っています。--work には、英数字だけのパスを指定してください: ' + WORK)
    if len(argv) < 2:
        sys.exit(__doc__)
    c = Ctx(argv[0]); st = argv[1]; rest = argv[2:]
    if st == 'locks':
        locks(c)
    elif st == 'ingest':
        ingest_hair(c, rest, bg_spec=bg_spec, size_spec=size_spec, force_key=force_key)
    elif st == 'prep':
        targets = rest or [p for p in ('front', 'back') if p in c.hair]
        for t in targets:
            if t == 'key':
                key_prep(c)
            elif t in ('front', 'back'):
                if not c.hair[t].get('layers'):
                    sys.exit('char.json の hair.%s に "layers" がありません（髪は、重ねる層の方式で作ります）' % t)
                layer_prep(c, t, bg_spec=bg_spec)
            else:
                sys.exit('prep の対象は key・front・back のどれかです: ' + t)
    else:
        parts = rest or [p for p in ('front', 'back') if p in c.hair]
        for part in parts:
            if st == 'key':
                key(c, part)
            elif st in ('guide', 'draw'):
                if not c.hair[part].get('layers'):
                    sys.exit('char.json の hair.%s に "layers" がありません（髪は、重ねる層の方式で作ります）' % part)
                (layer_guides if st == 'guide' else layer_draw)(c, part)
            else:
                sys.exit('知らない段階: %s（使えるのは key・guide・draw・prep・ingest・locks）' % st)
