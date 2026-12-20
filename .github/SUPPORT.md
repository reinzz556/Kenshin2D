# Bantuan / Support

Karena proyek ini dibuat oleh perorangan, balasan dan perbaikan dilakukan sejauh mampu.

## Yang sebaiknya dibaca dulu

- "[Kalau ada masalah](#kalau-ada-masalah)" di bawah
- [README bagian "Operasi layar"](../README.md#operasi-layar)
- Kalau membuat karakter baru: [partsgen/README.md](../partsgen/README.md)

## Kalau ada masalah

### Muncul peringatan Windows saat menjalankan dari ZIP

Karena file berasal dari internet, saat membuka `start.bat` bisa muncul peringatan seperti "Windows melindungi PC Anda". Sebelum mengekstrak ZIP, klik kanan ZIP → **Properti** → centang **Unblock** di bawah → **OK**, lalu ekstrak. Peringatan itu tidak akan muncul lagi.

### Muncul "Python 3.8 or later was not found."

Python belum terpasang atau versinya terlalu lama. Pasang dari <https://www.python.org/downloads/>, lalu buka `start.bat` lagi.

### Tidak ada yang tampil, atau tetap di "Memuat gambar…"

- Pastikan Anda tidak membuka `index.html` secara langsung (kalau alamatnya diawali `file:///`, berarti dibuka langsung). Buka dengan `start.bat`, `start.sh`, atau `python tools/serve.py`.
- Menutup jendela hitam (server) membuat tampilan tidak bisa dimuat. Biarkan tetap terbuka.
- Kalau di bawah "Cara menggerakkan" pada panel muncul "WebGL2 tidak bisa dipakai", browser Anda tidak mendukungnya. Buka dengan Google Chrome atau Microsoft Edge.

### Kamera tidak berfungsi

Menekan "Kamera" membuat browser meminta izin memakai kamera. Kalau ditolak, izinkan lagi lewat ikon di kiri bilah alamat. Kalau di bawah "Cara menggerakkan" pada panel muncul "Kamera tidak bisa dimulai", periksa juga apakah aplikasi lain sedang memakai kamera.

### Mulut tidak bergerak dengan mikrofon

Mencentang "Gerakkan mulut dengan mikrofon" membuat browser meminta izin memakai mikrofon. Kalau bilah suara di kanan bergerak tetapi mulut hanya bergerak sedikit, naikkan ukurannya di "Sesuaikan selera" → "Gerak mulut mikrofon". Kalau bentuk mulut tidak cocok dengan suara, pakai "Latih suara" di tempat yang sama.

### Gerakan menjadi aneh, atau ingin mengembalikan penyesuaian

"Kembalikan semua selera ke nilai awal" di bagian paling bawah "Sesuaikan selera" mengembalikan ke nilai awal karakter itu. Posisi dan ukuran kembali dengan mengklik dua kali layar.

### Model buatan sendiri tidak muncul di kolom

- Pastikan `models/<nama>/model.json` ada.
- Kalau dibuka dengan `start.bat`, `start.sh`, atau `python tools/serve.py`, model muncul otomatis. Di tempat yang hanya menaruh file (GitHub Pages, dll.), tambahkan 1 baris nama di `models/index.json`.

### Di Linux, huruf panel menjadi □

Font Jepang belum terpasang. Pasang font Jepang seperti Noto Sans CJK (`sudo apt install fonts-noto-cjk` di Ubuntu/Debian). Gambar dan gerakan tidak terpengaruh.

## Pertanyaan · Laporan masalah

Pilih templat yang cocok di [Issue](https://github.com/sa2kiryo/Keshin2D-Unlimited/issues/new/choose).

- **Laporan masalah**: tidak terbuka, gerakan atau tampilan aneh
- **Konsultasi membuat karakter**: tidak berjalan lancar saat membuat karakter dengan alat `partsgen/`
- **Permintaan**: ingin fitur seperti ini

Jangan menulis kerentanan di Issue; laporkan dengan cara di [Kebijakan keamanan](SECURITY.md).

## Kontak ke pembuat

Kontak yang tidak cocok untuk Issue: <https://unlimited.prompton.io/> atau X pembuatnya ([@kakowara24](https://x.com/kakowara24)). Untuk masalah dan pertanyaan, mohon sebisa mungkin lewat Issue supaya orang lain yang mengalami hal sama bisa melihatnya.

## Yang perlu ditulis

- OS (contoh: Windows 11 24H2)
- Browser dan versinya (di Chrome: ︙ kanan atas → Bantuan → Tentang Google Chrome)
- Model apa (Kelinci / Iblis / model buatan sendiri)
- Cara membuka (`start.bat` · `start.sh` · `tools/serve.py` / halaman yang ditaruh di GitHub Pages dll. / browser source OBS)
- Diambil lewat ZIP atau `git clone`
- Apa yang terjadi dan langkahnya. Pesan yang muncul (jendela hitam `start.bat`, baris di bawah "Cara menggerakkan" pada panel, konsol browser)

## Yang tidak bisa dijawab

- Cara memakai Codex atau agen coding AI, harganya, perbedaan paketnya (lihat panduan masing-masing)
- Hasil gambar yang dihasilkan itu sendiri (hasil pembuatan gambar berbeda tiap kali)
- Menjalankan alat di luar Windows (belum diuji)

Issue bisa dilihat siapa saja. Sebelum menempel tangkapan layar atau file, pastikan tidak ada data pribadi atau gambar yang belum jelas boleh dibagikan.

## English

Support is best-effort. Please check [Troubleshooting](#troubleshooting) below first, then open an [issue](https://github.com/sa2kiryo/Keshin2D-Unlimited/issues/new/choose) with your operating system, browser and version, the model you used, how you opened it (`start.bat`, a page on static hosting such as GitHub Pages, or OBS) and the steps to reproduce. Questions in English are welcome. Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md). For anything else, contact the author at <https://unlimited.prompton.io/> or on X: [@kakowara24](https://x.com/kakowara24).

### Troubleshooting

#### Windows shows a warning when I start it from the ZIP

The files came from the internet, so opening `start.bat` may show a warning such as "Windows protected your PC". Before extracting, right-click the ZIP → **Properties** → tick **Unblock** at the bottom → **OK**, then extract. The warning no longer appears.

#### It says "Python 3.8 or later was not found."

Python is missing or too old. Install it from <https://www.python.org/downloads/> and open `start.bat` again.

#### Nothing appears, or it stays at "Memuat gambar…" (loading images)

- Check that you did not open `index.html` directly (the address would start with `file:///`). Start it with `start.bat`, `start.sh` or `python tools/serve.py`.
- Closing the black console window stops the server. Keep it open.
- If the line under "Cara menggerakkan" (how to move) says "WebGL2 tidak bisa dipakai" (WebGL2 is not available), your browser does not support it. Use Google Chrome or Microsoft Edge.

#### The webcam does not work

Pressing "Kamera" (camera) makes the browser ask for permission to use the camera. If you declined, allow it again from the icon at the left of the address bar. If the line under "Cara menggerakkan" says "Kamera tidak bisa dimulai" (could not start the camera), also check that no other app is using the camera.

#### The mouth does not move with the microphone

Turning on "Gerakkan mulut dengan mikrofon" makes the browser ask for permission to use the microphone. If the volume bar moves but the mouth barely does, raise the size under "Sesuaikan selera" → "Gerak mulut mikrofon". If the shapes do not match your voice, use "Latih suara" in the same place.

#### The motion went wrong, or I want my tuning reset

"Kembalikan semua selera ke nilai awal" at the bottom of "Sesuaikan selera" restores the model's defaults. Double-click the view to reset the position and size.

#### My new model is not in the selector

- Check that `models/<name>/model.json` exists.
- When started with `start.bat`, `start.sh` or `python tools/serve.py`, it appears automatically. On static hosting such as GitHub Pages, add a line with its name to `models/index.json`.

#### On Linux the panel text shows as boxes (□)

No Japanese font is installed. Install one such as Noto Sans CJK (`sudo apt install fonts-noto-cjk` on Ubuntu or Debian). The artwork and the motion are not affected.
