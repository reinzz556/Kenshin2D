# -*- coding: utf-8 -*-
"""Buka Keshin2D di browser (dipakai oleh start.bat dan start.sh. Cukup pustaka standar Python 3.8 ke atas).

  python tools/serve.py [--model nama] [--port nomor] [--no-browser] [--query "opsi URL tambahan"]

- Folder ini disajikan di http://127.0.0.1:<nomor>/ lalu browser membuka index.html?model=<nama>.
- Kalau nomornya (bawaan 5066) sudah terpakai, cari nomor yang kosong (maksimal 20 nomor ke depan).
- Browser memakai Google Chrome kalau ada; kalau tidak ada, browser bawaan.
- Browser tidak diizinkan menyimpan cache (Cache-Control: no-store). Dengan python -m http.server,
  setelah js mesin diubah, browser bisa saja tetap memakai versi lama.
- Cara berhenti: tekan Ctrl+C di jendela ini, atau tutup jendelanya.
"""
import argparse, errno, functools, http.server, json, os, shutil, subprocess, sys, threading, webbrowser

import socket

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADDR_IN_USE = {errno.EADDRINUSE, 10013, 10048}   # 10048 / 10013: Windows "sedang dipakai" / "tidak bisa dipakai"


class Server(http.server.ThreadingHTTPServer):
    # SO_REUSEADDR di Windows bisa menempel ke port yang sedang dipakai proses lain (tidak bisa pindah ke nomor kosong).
    # Di Windows, pakai opsi yang membuat hanya 1 proses boleh memakai port itu (SO_EXCLUSIVEADDRUSE)
    allow_reuse_address = sys.platform != "win32"
    daemon_threads = True

    def server_bind(self):
        if sys.platform == "win32" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class NoStore(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json",
                      ".wasm": "application/wasm", ".task": "application/octet-stream", ".map": "application/json"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        # Daftar model (dibaca kotak pilih model di layar) dibuat setiap kali dari isi models/ (model buatan sendiri juga muncul)
        if self.path.split("?", 1)[0] == "/models/index.json":
            body = json.dumps({"models": list_models()}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def log_message(self, fmt, *args):   # Jangan catat setiap permintaan (hanya kesalahan)
        if len(args) > 1 and str(args[1])[:1] in "45":
            sys.stderr.write("  %s %s\n" % (args[1], args[0]))


def list_models():
    """Daftar model [{"name": nama folder, "label": nama tampilan}, ...].
    Urutan dan nama tampilan model bawaan diambil dari models/index.json (saat tidak memakai server ini = GitHub Pages dsb., file ini yang dibaca).
    Model lain di models/ (folder yang punya model.json) ditambahkan, diurutkan menurut nama."""
    models = os.path.join(ROOT, "models")
    have = lambda name: os.path.isfile(os.path.join(models, name, "model.json"))
    out = []
    try:
        with open(os.path.join(models, "index.json"), encoding="utf-8") as f:
            for m in json.load(f).get("models", []):
                if isinstance(m, dict) and isinstance(m.get("name"), str) and have(m["name"]):
                    out.append(m)
    except (OSError, ValueError, AttributeError):
        pass   # Kalau file daftar tidak ada atau tidak bisa dibaca, pakai hasil pemindaian folder saja
    seen = {m["name"] for m in out}
    if os.path.isdir(models):
        out += [{"name": d} for d in sorted(os.listdir(models)) if d not in seen and have(d)]
    return out


def find_chrome():
    """Cara menjalankan Google Chrome (None kalau tidak ditemukan)"""
    if sys.platform == "win32":
        for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"), os.environ.get("LOCALAPPDATA")):
            if base:
                p = os.path.join(base, "Google", "Chrome", "Application", "chrome.exe")
                if os.path.isfile(p):
                    return [p]
    elif sys.platform == "darwin":
        if os.path.isdir("/Applications/Google Chrome.app"):
            return ["open", "-a", "Google Chrome"]
    else:
        for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
            p = shutil.which(name)
            if p:
                return [p]
    return None


def open_browser(url):
    chrome = find_chrome()
    if chrome:
        try:
            subprocess.Popen(chrome + [url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return "Google Chrome"
        except OSError:
            pass
    webbrowser.open(url)
    return "Browser bawaan"


def bind(port):
    handler = functools.partial(NoStore, directory=ROOT)
    for p in range(port, port + 21):
        try:
            return Server(("127.0.0.1", p), handler)
        except OSError as e:
            if e.errno not in ADDR_IN_USE and getattr(e, "winerror", None) not in ADDR_IN_USE:
                raise
    sys.exit("Port %d sampai %d semuanya sedang dipakai. Pakai --port untuk memilih nomor lain." % (port, port + 20))


def main():
    for f in (sys.stdout, sys.stderr):
        try:
            f.reconfigure(encoding="utf-8", line_buffering=True)   # Kalau output dialihkan, tetap tampil cepat dan tanpa mojibake
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Buka Keshin2D di browser")
    ap.add_argument("--model", default="usagi", help="Model yang dibuka (nama folder di models/. Bawaan usagi)")
    ap.add_argument("--port", type=int, default=5066, help="Nomor port yang dipakai (bawaan 5066. Kalau terpakai, pakai nomor berikutnya)")
    ap.add_argument("--query", default="hair=1", help="Opsi tambahan untuk URL (bawaan hair=1)")
    ap.add_argument("--no-browser", action="store_true", help="Jangan buka browser")
    o = ap.parse_args()

    models = os.path.join(ROOT, "models")
    if not os.path.isfile(os.path.join(models, o.model, "model.json")):
        have = sorted(d for d in os.listdir(models) if os.path.isfile(os.path.join(models, d, "model.json"))) if os.path.isdir(models) else []
        sys.exit("Model \"%s\" tidak ada (models/%s/model.json). Model yang tersedia: %s" % (o.model, o.model, ", ".join(have) or "tidak ada"))

    srv = bind(o.port)
    port = srv.server_address[1]
    url = "http://127.0.0.1:%d/index.html?model=%s%s" % (port, o.model, ("&" + o.query) if o.query else "")
    print("Keshin2D sedang disajikan di: " + url)
    if not o.no_browser:
        threading.Timer(0.3, lambda: print("  Dibuka dengan " + open_browser(url))).start()
    print("Cara berhenti: tekan Ctrl+C di jendela ini, atau tutup jendelanya.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nSudah berhenti.")
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
