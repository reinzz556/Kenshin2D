# Kebijakan keamanan / Security Policy

## Versi yang berlaku

Perbaikan dilakukan untuk rilis terbaru dan cabang `main`.

## Laporan kerentanan

**Jangan menulis rincian kerentanan di Issue publik.**

Laporkan secara privat lewat tab **Security** repositori ini → **Report a vulnerability** (GitHub Private vulnerability reporting).

Kalau cara itu tidak bisa, kirim pesan langsung (DM) ke X pembuatnya ([@kakowara24](https://x.com/kakowara24)).

Yang perlu ditulis:

- File atau fitur yang terpengaruh
- Langkah untuk mengulang masalah
- Perilaku yang diharapkan dan yang terjadi
- OS dan versi browser
- File untuk mengulang masalah, kalau aman dibagikan

## Cara kerja sistem ini (sisi keamanan)

### Viewer (`index.html`, `js/`)

- **Tidak berkomunikasi ke luar.** Yang dimuat hanya file di tempat yang sama (`js/`, `models/`, `vendor/`). Tidak memakai CDN luar.
- Video **webcam** hanya dipakai di dalam browser untuk mendeteksi arah wajah memakai MediaPipe bawaan (`vendor/mediapipe/`. Tidak diubah. Checksum di `vendor/mediapipe/SHASUMS256.txt`). Tidak merekam, menyimpan, atau mengirim. Browser hanya meminta izin saat "Kamera" ditekan.
- Suara **mikrofon** hanya dipakai di dalam browser untuk mendeteksi kekuatan suara dan vokal. Tidak merekam, menyimpan, atau mengirim.
- Yang disimpan hanya nilai penyesuaian dan posisi di penyimpanan browser (localStorage).
- `model=` di URL hanya menerima huruf angka, `_`, dan `-` (tidak bisa membuka folder di luar `models/`).

### Server untuk tampilan (`tools/serve.py`)

- Hanya memakai pustaka standar Python. **Hanya bisa diakses dari PC ini (127.0.0.1)**. Tidak bisa dibuka dari PC lain.
- Hanya membaca file di dalam folder repositori (tidak menulis atau menjalankan).
- Tidak membundel file eksekusi. `start.bat` dan `start.sh` hanya menjalankan `tools/serve.py` dengan Python yang ada di PC.

### Alat pembuat karakter (`partsgen/`)

Kalau hanya memakai viewer, alat ini tidak berjalan. Alat ini dijalankan di komputer sendiri saat membuat karakter baru.

- `pipeline.py install-upscaler` mengambil Real-ESRGAN dari situs distribusinya (rilis GitHub `xinntao/Real-ESRGAN`).
- Saat membuat gambar, alat ini menjalankan Codex CLI yang ada di PC dan memberikan gambar asli serta prompt (komunikasi dilakukan oleh Codex CLI, mengikuti ketentuan layanan OpenAI).
- Pengambilan gambar pemeriksaan menjalankan Chrome atau Edge di PC dengan profil khusus (di dalam folder kerja) tanpa layar. Profil browser yang biasa Anda pakai tidak dipakai.
- Gambar hasil pembuatan dan gambar pemeriksaan diletakkan di folder kerja di luar repositori.

## English

Please do not post vulnerability details in public issues. Use **Security → Report a vulnerability** (GitHub private vulnerability reporting) in this repository. If that is not possible, send a direct message to [@kakowara24](https://x.com/kakowara24) on X.

The viewer makes no outside network connections: it loads only files served from the same place (`js/`, `models/`, `vendor/`), and uses no CDN. Webcam frames are used only inside the browser, by the bundled, unmodified MediaPipe files, to estimate head pose; microphone audio is used only inside the browser for volume and vowel detection. Neither is recorded, stored or uploaded. Only tuning values and the view position are saved, in the browser's localStorage. `tools/serve.py` uses only the Python standard library, listens on 127.0.0.1 only and serves the repository folder read-only. No executables are bundled. The character tools in `partsgen/` run only when you make a new character: they can download Real-ESRGAN from its GitHub releases, start the Codex CLI installed on your PC, and start headless Chrome or Edge with a dedicated profile.
