# -*- coding: utf-8 -*-
"""Cara menentukan lokasi berbeda untuk setiap PC (folder kerja, folder sementara, Codex CLI). pipeline.py, hairdraw.py, dan lainnya menggunakan metode keputusan yang sama.

Lokasi folder kerja (induk folder masing-masing karakter) ditentukan dalam urutan berikut:
  1. Variabel lingkungan KESHIN2D_WORK (Jadikan jalur hanya karakter alfanumerik)
  2. Windows: %LOCALAPPDATA%\\keshin2d_work OS lain: ~/keshin2d_work
  3. Jika jalur pada langkah 2 berisi karakter Jepang (misalnya, nama pengguna Windows adalah bahasa Jepang):
     Windows: %PUBLIC%\\keshin2d_work (biasanya C:\\Users\\Public\\keshin2d_work) → %SystemDrive%\\keshin2d_work
     OS lain: /var/tmp/keshin2d_work
Alasan untuk hanya menggunakan karakter alfanumerik adalah karena OpenCV (cv2.imread/imwrite) dan Real-ESRGAN tidak dapat membaca jalur bahasa Jepang.
Repositori itu sendiri dapat ditempatkan di jalur yang menyertakan karakter atau spasi Jepang (alat membaca dan menulis gambar di folder kerja).

Alat ini berjalan dengan -I (tidak membaca pengaturan atau file lain di folder saat ini), jadi pengguna harus melakukannya
Lakukan sys.path.insert(0, <このフォルダ>) lalu impor kenv."""
import glob, os, shutil, sys, tempfile

NAME = "keshin2d_work"


def is_ascii(p):
    try:
        p.encode("ascii")
        return True
    except UnicodeEncodeError:
        return False


def _usable(p):
    try:
        os.makedirs(p, exist_ok=True)
        return os.access(p, os.W_OK)
    except OSError:
        return False


def work_base_info():
    """(置き場所, どう決まったかの一言) を返す。使える場所が無ければ (None, 理由)"""
    env = os.environ.get("KESHIN2D_WORK")
    if env:
        p = os.path.abspath(env)
        if not is_ascii(p):
            return None, "環境変数 KESHIN2D_WORK のパスに、日本語などの文字が入っています（英数字だけのパスにしてください）: " + p
        return (p, "環境変数 KESHIN2D_WORK") if _usable(p) else (None, "環境変数 KESHIN2D_WORK のフォルダを作れません: " + p)
    if sys.platform == "win32":
        first = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), NAME)
        rest = [os.path.join(b, NAME) for b in (os.environ.get("PUBLIC"), (os.environ.get("SystemDrive") or "C:") + os.sep) if b]
    else:
        first = os.path.join(os.path.expanduser("~"), NAME)
        rest = [os.path.join("/var/tmp", NAME)]
    first = os.path.abspath(first)
    if is_ascii(first) and _usable(first):
        return first, "既定の場所"
    for p in rest:
        p = os.path.abspath(p)
        if is_ascii(p) and _usable(p):
            return p, "既定の場所（%s）は、日本語などの文字が入るか、書き込めないので、こちらを使う" % first
    return None, "英数字だけのパスで、書き込める作業フォルダが見つかりません。環境変数 KESHIN2D_WORK に、英数字だけのパスのフォルダを指定してください（既定の場所: %s）" % first


def work_base():
    p, why = work_base_info()
    if not p:
        sys.exit(why)
    return p


def char_work(char):
    """そのキャラの作業フォルダ（<置き場所>/<キャラ名>）"""
    return os.path.join(work_base(), char)


def tmp_dir(prefix):
    """英数字だけのパスの一時フォルダを作って返す（使い終わったら、呼んだ側が消す）。
    ふつうは OS の一時フォルダ。そのパスに日本語などが入るとき（Windows のユーザー名が日本語、など）は、作業フォルダの置き場所の _tmp の中"""
    if is_ascii(tempfile.gettempdir()):
        return tempfile.mkdtemp(prefix=prefix)
    d = os.path.join(work_base(), "_tmp")
    os.makedirs(d, exist_ok=True)
    return tempfile.mkdtemp(prefix=prefix, dir=d)


def codex_exe():
    """Codex CLI の実行ファイル（見つからなければ None）。
    環境変数 CODEX_EXE → Codex アプリ（Windows）に同梱の物 → PATH の codex の順に探す"""
    if os.environ.get("CODEX_EXE"):
        return os.environ["CODEX_EXE"]
    c = glob.glob(os.path.join(os.environ.get("LOCALAPPDATA", ""), "OpenAI", "Codex", "bin", "*", "codex.exe")) if os.environ.get("LOCALAPPDATA") else []
    if c:
        return max(c, key=os.path.getmtime)          # Pada saat pembuatan, pembuatan gambar tidak berfungsi pada versi yang diinstal dengan npm.
    return shutil.which("codex")
