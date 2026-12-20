# Keshin2D Unlimited v2

<p align="center"><a href="README.md">README.md</a> | <strong>README.en.md</strong></p>

<p align="center"><strong>Avatar 2D yang berjalan di browser, dengan alat untuk membuat model sendiri dari 1 gambar karakter.</strong></p>

<p align="center">
  <a href="https://github.com/sa2kiryo/Keshin2D-Unlimited/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/sa2kiryo/Keshin2D-Unlimited/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-blue.svg">
  <img alt="Runs in the browser: WebGL2" src="https://img.shields.io/badge/Browser-WebGL2-0078D6">
  <img alt="Runs offline" src="https://img.shields.io/badge/Runs-offline-brightgreen">
  <a href="https://x.com/kakowara24"><img alt="X: @kakowara24" src="https://img.shields.io/badge/X-%40kakowara24-000000?logo=x&logoColor=white"></a>
</p>

<p align="center">
  <img src="docs/images/keyvisual.jpg" width="100%" alt="Keshin2D Unlimited ver2 — Hitam di kiri dan Putih di kanan">
</p>

Keshin2D Unlimited ("keshin", 化身, dalam bahasa Jepang berarti avatar) mendeformasi gambar karakter yang sudah dipisah per bagian dengan mesh WebGL2 setiap frame: arah wajah, pandangan, kedipan, ekspresi, bentuk mulut, serta ayunan rambut dan hiasan. Tidak perlu software pemodelan khusus. Untuk menjalankannya cukup Python dan browser.

Keshin2D Unlimited dibuat dari [Keshin2D](https://github.com/rotejin/Keshin2D) karya rotejin (MIT License), dengan model seluruh tubuh, gerakan lembut, dan finishing wajah sebagai standar. Model bawaan, yaitu Kelinci (`usagi`), Kelinci v2 (`usagi_agy`), Iblis (`akuma`), Hitam (`kuro`), dan Putih (`shiro`), adalah model seluruh tubuh yang masing-masing dibuat dari 1 gambar karya pembuatnya dengan alat dan prosedur di repositori ini.

Panel kontrol dan dokumen pembuatan karakter menggunakan bahasa Indonesia. Halaman ini menjelaskan fungsi kontrolnya.

## Yang diperlukan

- **Python 3.8 atau lebih baru** (cukup pustaka standar, tidak perlu memasang apa pun; diuji di 3.10 dan 3.12)
- **Browser yang mendukung WebGL2** (diuji di Google Chrome dan Microsoft Edge; Firefox dan Safari belum diuji)
- **Sistem operasi**: dibuat dan diuji langsung di Windows. **Di macOS dan Linux, pemeriksaan dilakukan di mesin GitHub Actions (Chrome tanpa layar, tanpa GPU): startup dengan `start.sh`, penggambaran, dan pemeriksaan kontrol lulus di sana.** Belum dicoba langsung oleh orang di desktop Mac atau Linux sungguhan

Untuk membuat karakter sendiri, Anda juga perlu:

- Python 3.10 atau lebih baru (`numpy`, `opencv-python`, `pillow`) dan Node.js 22 atau lebih baru
- **Pembuat gambar (salah satu dari berikut)**:
  - **Codex CLI** (OpenAI; perlu paket OpenAI. Diuji dengan bawaan aplikasi Codex untuk Windows)
  - **Agen coding dengan pembuat gambar bawaan** (seperti Antigravity; jalan tanpa Codex CLI lewat `pipeline.py prep` / `ingest` dan `hairdraw.py prep` / `ingest`)
- Real-ESRGAN untuk memperbesar gambar (perlu GPU yang mendukung Vulkan; tidak dibundel, tetapi 1 perintah persiapan mengambilnya dari penyedia. Lihat [partsgen/UPSCALER.md](partsgen/UPSCALER.md))
- Agen coding AI seperti Claude Code atau Antigravity untuk mengerjakan langkah-langkahnya

## Coba model bawaan dulu

Ambil file lewat **Code → Download ZIP** di halaman ini lalu ekstrak, atau `git clone` repositorinya. Lalu jalankan dari folder tersebut:

| OS | Cara menjalankan |
|---|---|
| Windows | Klik dua kali `start.bat` |
| macOS, Linux | Jalankan `./start.sh` di terminal (atau `sh start.sh` kalau tidak bisa dieksekusi; unduhan ZIP kadang menghilangkan izin eksekusi) |
| Semua | `python tools/serve.py` (di sebagian sistem `python3`) |

Browser terbuka dan menampilkan Kelinci (`usagi`). Google Chrome dipakai kalau terpasang; kalau tidak, browser bawaan.
Jendela yang terbuka (konsol hitam) adalah server lokal kecil. Untuk berhenti, tekan Ctrl+C di jendela itu atau tutup jendelanya.

- **Ganti model**: pilih salah satu model bawaan (Kelinci, Kelinci v2, Iblis, Hitam, Putih) atau model buatan sendiri dari pilihan di atas panel. Untuk langsung membuka model tertentu, jalankan `start.bat --model <nama>` (`./start.sh --model <nama>`).
- Port yang dipakai adalah 5066. Kalau sudah terpakai, dipakai port kosong berikutnya (sampai 20 port ke atas). Bisa juga dengan `--port N`.
- Membuka `index.html` dengan klik dua kali tidak jalan, karena browser memblokir pemuatan dari file. Selalu jalankan seperti cara di atas.

![Layar biasa](docs/images/viewer.jpg)

## Yang bisa dilakukan

- **3 cara gerak**: mouse (karakter menoleh ke kursor), webcam (mengikuti wajah), dan adegan mandiri otomatis
- **Ekspresi** (22 di mesin; tiap karakter memilih yang dipakai, Kelinci dan Hitam 12; Hitam dan Putih memakai set gaya cool) dan gerak mulut mikrofon (bentuk mulut mengikuti vokal yang diucapkan)
- **Seluruh tubuh dan gerakan lembut**: tubuh memantul naik-turun, pinggang dan kaki mengikuti, tubuh berputar; rambut, telinga kelinci, rok dan petticoat, lengan, dan pita berayun (di Iblis: sayap, ekor, dan tali hoodie; di Hitam: telinga kucing, ahoge, ekor tebal, dan rantai), kekuatannya bisa diatur
- Output transparan untuk browser source **OBS**
- **Karakter baru dari 1 gambar**, memakai pembuat gambar dan alat bawaan ([Buat karakter sendiri](#buat-karakter-sendiri))
- Video webcam dan suara mikrofon diproses hanya di dalam browser. Tidak ada yang dikirim ke luar
- Video webcam sendiri tidak pernah ditampilkan di layar, jadi wajah Anda tidak akan tersorot saat siaran. Jendela kecil di kanan bawah hanya menggambar titik dan garis yang terbaca (wajah biru, tubuh hijau, tangan merah). Tutup dengan ✕, dan tampilkan lagi lewat "Tampilkan pemeriksaan kamera di kanan bawah" di panel
- Setiap jenis pelacakan kamera (wajah, tubuh, tangan) bisa dinyalakan dan dimatikan di "Pelacakan" pada panel. Setiap kali menekan "Kamera", hanya wajah yang menyala. Makin banyak dinyalakan, makin berat (angka "baca ○ ms" di jendela kecil adalah waktu pelacakan per frame). Pelacakan tangan untuk saat ini hanya digambar di jendela kecil dan belum menggerakkan avatar
- Kalau "Tubuh" dinyalakan, tubuh bagian atas menggerakkan avatar: badan menoleh sedikit, bahu naik (satu atau dua-duanya), miring, bergeser ke samping, dan turun; semuanya dijaga halus. Pose yang Anda tahan sekitar 0,3 detik setelah dinyalakan menjadi acuan "depan", jadi menghadaplah ke kamera selama itu (jendela kecil menampilkan "Menyelaraskan arah depan tubuh…"). Setelah duduk dengan posisi lain, "Sejajarkan arah depan tubuh" menjadikan pose saat ini acuan. Kalau tubuh keluar dari gambar, avatar perlahan kembali ke pose depan

## Model bawaan

<p align="center">
  <img src="docs/images/shiro.png" width="31%" alt="Putih">
  <img src="docs/images/kuro.png" width="31%" alt="Hitam">
  <img src="docs/images/usagi_agy.png" width="31%" alt="Kelinci v2">
</p>

**Baru di v2** — Pilih **Putih** (`shiro`) atau **Hitam** (`kuro`) dan coba "Otomatis" (demo) untuk gaya `cool` baru. Gaya ini mengubah ekspresi, alis, mulut, dan naskah demo. Untuk membuat model sendiri dengan gaya ini, tulis `"style": "cool"` di `char.json`. Biarkan kosong untuk gaya `cute` seperti semula.

**Putih (`shiro`)** memadukan rambut putih dan telinga berdiri dengan rambut ekor samping yang panjang. Lihat `models/shiro/` dan `partsgen/chars/shiro/`.

**Kelinci v2 (`usagi_agy`)** adalah model kedua yang dibuat dari gambar yang sama dengan Kelinci. Ganti di antara keduanya pada panel. Lihat `models/usagi_agy/` dan `partsgen/chars/usagi_agy/`. Keduanya memakai bersama `partsgen/chars/usagi/src.png`.

**Kelinci (`usagi`)** — model seluruh tubuh. Telinga kelinci, rok dan petticoat putih, lengan (bahu dan siku), serta pita dada dan lengan berayun; tubuh memantul lembut. Kelinci di jepit rambutnya kadang melirik dan berkedip.

- Model: `models/usagi/`
- Pengaturan (`char.json`), prompt pembuat gambar (`prompts/`), dan gambar asli (`src.png`): `partsgen/chars/usagi/` (contoh yang diikuti saat membuat karakter baru)
- Gambar Kelinci punya syarat sendiri, terpisah dari MIT program ([Lisensi](#lisensi)).

**Iblis (`akuma`)** — model seluruh tubuh. Sayap, ekor, dan tali hoodie berayun; 1 taring kecil terlihat saat mulut terbuka. Tinggi mata, posisi mata tertutup, ukuran mulut, dan garis kelopak diselaraskan otomatis dengan gambar asli saat ekspor (`"auto_calib": true` di `char.json`).

<p align="center">
  <img src="docs/images/akuma.jpg" width="640" alt="Ekspresi dan arah Iblis bawaan">
</p>

- Model: `models/akuma/`
- Pengaturan, prompt, dan gambar asli: `partsgen/chars/akuma/` (contoh karakter seluruh tubuh dengan kaki tambahan dan contoh `auto_calib`)
- Gambar Iblis juga karya Kakko, dengan syarat sama seperti gambar Kelinci (terpisah dari MIT program; [Lisensi](#lisensi)).

**Hitam (`kuro`)** — model seluruh tubuh dengan ekspresi gaya cool (`"style": "cool"` di `char.json`: 12 ekspresi seperti senyum tipis, seringai, tatapan separuh tertutup, dan malu) serta mulut, alis, dan naskah demo gaya cool. Telinga kucing, ahoge, ekor tebal (3 pegas berantai yang bergelombang S), rantai leher dan celana, serta pita lengan berayun. Seperti Iblis, tinggi mata dan nilai sejenis diselaraskan dengan gambar asli saat model diekspor.

- Model: `models/kuro/`
- Pengaturan, prompt, dan gambar asli: `partsgen/chars/kuro/` (contoh gaya ekspresi `cool`, ekor tebal `type: "tail"`, dan nilai awal bernama `"preset"` untuk telinga berdiri dan ahoge)
- Gambar Hitam juga karya Kakko, dengan syarat sama seperti gambar Kelinci dan Iblis (terpisah dari MIT program; [Lisensi](#lisensi)).

## Kontrol

Panel di kiri punya 3 tingkat. Untuk pemakaian sehari-hari, cukup yang paling atas.

**Layar biasa**

| Kontrol (label di panel) | Fungsinya |
|---|---|
| Pilihan model (atas) | Ganti model: Kelinci, Kelinci v2, Iblis, Hitam, Putih bawaan, dan model buatan sendiri (kalau hanya 1 model, namanya yang tampil) |
| Cara gerak | Mouse = mengikuti kursor, Kamera = mengikuti wajah dengan webcam, Otomatis = mengulang adegan mandiri sekitar 14 detik. Menekan "Mouse" juga mengembalikan ekspresi |
| Gerakkan mulut dengan mikrofon | Menggerakkan mulut dengan suara; bentuknya mengikuti vokal. Batang di kanan menunjukkan kekuatan suara |
| Demo gerak mulut | Menampilkan mulut yang sedang bicara tanpa suara |
| Ekspresi | 22 termasuk Normal. 8 yang sering dipakai ada di atas dan tombol angka 1–8; sisanya di "Ekspresi lain" |
| Latar | Terang, gelap, putih, hijau (chroma key), atau transparan |
| Posisi | Seret untuk memindahkan, gulir untuk mengubah ukuran, klik dua kali untuk kembali |
| Sembunyikan | Menyembunyikan panel (tombol H juga bisa). Gerakkan mouse untuk memunculkan tombol ☰ di kiri atas lagi |

**Sesuaikan selera**, dibuka dengan mengkliknya

| Item | Fungsinya |
|---|---|
| Selera gerakan | Ayunan rambut dan hiasan, gerakan tubuh (napas dan ayunan), serta pantulan mata, sebagai persentase nilai awal model. "Santai" / "Biasa" / "Lincah" mengatur ketiganya sekaligus. Kalau nilai diubah, wajah digoyang sekali untuk menunjukkan hasilnya |
| Atur per hiasan | Mengatur tiap hiasan model (pita, rantai, anting, dll.) satu per satu. Daftarnya tergantung model |
| Batas arah | 9 tombol arah mengunci wajah di batas arah itu, jadi Anda bisa mengatur batas kiri-kanan, atas, bawah, dan kemiringan sambil melihatnya |
| Gerak mulut mikrofon | Ukuran mulut, ambang suara pelan, dan tinggi suara. Kalau bentuk mulut tidak cocok dengan suara, pakai "Latih suara" yang memandu lima vokal |
| Ukuran mulut vokal | Menekan vokal menghentikan mulut di bentuk itu, jadi Anda bisa mengatur bukaan, lebar, dan tingginya |

**Untuk pembuat karakter** berisi nilai rinci untuk menentukan nilai awal model. Tidak perlu dibuka untuk pemakaian sehari-hari.

Nilai penyesuaian dan posisi disimpan di browser (per model; port yang berbeda punya penyimpanan berbeda). "Kembalikan semua selera ke nilai awal" mengembalikan ke nilai awal model.

### Memakai di OBS

Tekan **Salin URL untuk OBS** di bagian bawah panel untuk mendapat URL yang membawa posisi, cara gerak, dan nilai penyesuaian saat ini. Tempelkan ke URL browser source "Browser" di OBS, dan biarkan servernya tetap berjalan.
Nilai penyesuaian hanya ada di browser Anda, dan OBS punya penyimpanan sendiri, jadi nilainya diteruskan lewat URL ini. Salin dan tempel lagi setelah mengubah penyesuaian.

URL terpendek yang bisa ditulis sendiri adalah (`model=` adalah nama model):

"`text
http://127.0.0.1:5066/index.html?model=usagi&ui=0&bg=transparent
"`

`ui=0` menyembunyikan panel dan `bg=transparent` membuat latar transparan. Atur lebar dan tinggi sesuai adegan Anda.

**Belum diuji di dalam OBS**, termasuk apakah pelacakan mouse, webcam, dan mikrofon jalan di dalam browser source OBS.
Kalau tidak jalan, Anda bisa membukanya di browser biasa dengan `bg=green`, menangkap jendela itu, lalu menghapus latar hijaunya.

### Opsi URL

Tambahkan setelah `index.html? `, dipisah dengan `&`.

| Opsi | Contoh | Arti |
|---|---|---|
| `model` | `model=usagi` | Model yang dibuka (nama folder di `models/`; `usagi` kalau tidak diisi) |
| `hair` | `hair=0` | Menyembunyikan rambut (untuk memeriksa wajah; ditampilkan secara bawaan) |
| `ui` | `ui=0` | Menyembunyikan panel kontrol |
| `bg` | `bg=transparent` | Latar (`room`, `dark`, `white`, `green`, `transparent`) |
| `mode` | `mode=demo` | Cara gerak (`mouse`, `camera`, `demo` = adegan mandiri) |
| `exp` | `exp=笑顔` | Ekspresi, dengan nama Jepangnya; model ditahan di ekspresi itu |
| `yaw`, `pitch`, `roll` | `yaw=20` | Arah wajah kiri-kanan, atas-bawah, dan kemiringan dalam derajat; model ditahan di sana |
| `cx`, `cy`, `zoom` | `zoom=2&cy=800` | Pusat tampilan dan ukuran (posisi yang disimpan lalu diabaikan) |

Slider di bawah "Untuk pembuat karakter" juga bisa diatur dengan nama (misalnya `yawMax=25`; namanya ada di `PARAMS` dan `TUNE` di `js/presets.js`). `set=`, yang membawa semua nilai penyesuaian, dibuat oleh tombol URL OBS.

## Buat karakter sendiri

Templat baru memberikan petunjuk garis dan warna per bagian saat pembuatan gambar. Pemeriksaan akhir membandingkan gambar asli, acuan yang disetujui, dan model jadi berdampingan. Templat baru mencatat bingkai seluruh tubuh atau potongan dada, kaki, dan bagian wajib sebelum pembuatan gambar. Kalau pengeditan merusak wajah atau menambah gangguan, Anda bisa mulai lagi hanya dari gambar asli. Pemeriksaan model baru juga menandai kunci mata terbuka dan tertutup yang hilang untuk menampilkan bulu mata. Lihat [pemeriksaan saat membuat](partsgen/WORKFLOW.md) dan [panduan gambar acuan](partsgen/workflow/01_base.md). Untuk mata sempit, Anda bisa menelusuri tiap bukaan mata terpisah kalau deteksi otomatis ikut memasukkan kulit.

Dari 1 gambar karakter, pembuat gambar (Codex CLI, atau agen dengan pembuat gambar bawaan seperti Antigravity) mengerjakan ulang bagian-bagiannya, lalu alat bawaan memotong, menata, dan mengekspor model.

1. **Persiapan**
   Ikuti "Persiapan" di [partsgen/README.md](partsgen/README.md) untuk menyiapkan lingkungan Python, Real-ESRGAN, dan pembuat gambar (Codex CLI, atau pembuat gambar bawaan/eksternal yang dicek dengan `pipeline.py check --backend external`; jalur bawaan sudah diuji menyeluruh sampai ekspresi tambahan, fisika telinga, bentuk kunci mata dan mulut, rambut berlayer lewat `HD ingest`/`HD locks`, dan penggambaran WebGL2 — lihat [partsgen/README.md](partsgen/README.md) untuk rinciannya).
2. **Berikan gambar dan nama ke agen**
   Buka agen coding AI (seperti Claude Code atau Antigravity) di folder ini. Tempel prompt dari [partsgen/MASTER_PROMPT.md](partsgen/MASTER_PROMPT.md) dan ubah **hanya 2 baris: lokasi gambar dan nama yang diinginkan (huruf dan angka)**.
3. **Putuskan di titik henti**
   Agen berhenti untuk Anda di 3 titik: apakah gambar acuan terlihat seperti karakter Anda, desain rambut mana yang dipakai, dan bagaimana rasanya saat digerakkan. Sisanya dikerjakan agen.

Model jadi masuk ke `models/<nama>/` dan dibuka dari pilihan di atas panel atau dengan `start.bat --model <nama>`.

- **Belum terbukti bahwa 1 prompt selalu memberi kualitas yang sama.** Semua karakter sejauh ini dibuat sambil alat dan prosedurnya terus diperbaiki. Kesalahan dan perbaikannya sudah masuk ke prosedur, tetapi belum ada karakter baru yang dijalankan dari awal hanya dengan prosedur yang sudah diperbaiki (yang sudah dicek tertulis di awal `partsgen/MASTER_PROMPT.md`).
- Gambar hasil pembuat gambar berbeda setiap kali, jadi hasilnya juga bervariasi. Agen hanya bisa memeriksa frame berhenti, jadi nilai gerakannya dengan menjalankan model sendiri. Cukup ceritakan dengan kata-kata sendiri apa yang terasa salah.
- Alat pembuat karakter di `partsgen/` dibuat dan diuji di Windows. Belum diuji di macOS atau Linux (untuk sekadar menjalankan viewer, lihat "Yang diperlukan" di atas).
- Prompt, prosedur, dan catatan memakai bahasa Indonesia. Agen yang bisa membaca bahasa Indonesia bisa mengikutinya apa adanya.
- Gunakan gambar yang boleh Anda pakai.
- Pengaturan karakter baru (`partsgen/chars/<nama>/char.json`) memakai format Unlimited (`"format": 2`). Item yang tidak ditulis mendapat nilai awal seluruh tubuh, gerakan lembut, dan finishing wajah (lihat "Format Unlimited" di `partsgen/WORKFLOW.md`). Menulis `"style": "cool"` mengganti ke nilai awal dan prompt mulut gaya cool (mulut lebar, 1 taring di satu sisi, alis yang tidak membentuk "ハ", gerakan lebih tenang); biarkan kosong untuk gaya imut. Pengaturan format Keshin2D asli (tanpa `"format"`) tidak dibaca.

Pengaturan dan prompt Kelinci (`partsgen/chars/usagi/`) dan Iblis (`partsgen/chars/akuma/`) bawaan adalah contoh membuat karakter seluruh tubuh. Iblis punya kaki tambahan yang tidak ada di gambar aslinya dan memakai `auto_calib`. Untuk gaya cool, lihat `partsgen/chars/kuro/` dan `partsgen/chars/shiro/`.

## Dokumentasi

Semua dokumen di bawah memakai bahasa Indonesia.

| Tujuan | Baca |
| --- | --- |
| Membuat karakter sendiri (kebutuhan, persiapan, alur) | [partsgen/README.md](partsgen/README.md) |
| Prompt untuk diberikan ke agen | [partsgen/MASTER_PROMPT.md](partsgen/MASTER_PROMPT.md) |
| Alur utama: persiapan, tahap 0–8, dan daftar bab | [partsgen/WORKFLOW.md](partsgen/WORKFLOW.md) |
| Cara membuat tiap bagian, pengaturan, dan pemeriksaan dalam 8 bab: gambar acuan, rambut, mata dan mulut, seluruh tubuh, benda berayun, `char.json`, pemeriksaan, pembuat gambar eksternal | [partsgen/workflow/](partsgen/workflow/) |
| Standar kualitas, cara memeriksa, kegagalan dan perbaikan | [partsgen/KNOWHOW.md](partsgen/KNOWHOW.md) |
| Aturan untuk agen coding | [AGENTS.md](AGENTS.md) |
| Riwayat perubahan | [CHANGELOG.md](CHANGELOG.md) |
| Ikut mengembangkan | [CONTRIBUTING.md](.github/CONTRIBUTING.md) |
| Barang pihak ketiga dan lisensinya | [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) |

Susunan folder:

| Lokasi | Isi |
|---|---|
| `index.html`, `js/avatar.js` | Viewer dan mesin (pemuatan, perakitan, loop utama) |
| `js/presets.js`, `js/gl.js`, `js/rig.js`, `js/rig_leg.js` | Tabel parameter, WebGL, pose kepala dan tubuh, tekukan kaki |
| `js/eyes.js`, `js/mouth.js`, `js/sway.js`, `js/hair.js`, `js/physics/` (1 file per jenis), `js/pin_eyes.js`, `js/parts.js` | Mata dan alis, posisi mulut, ayunan rambut, helai rambut, fisika, mata hiasan, deformer per layer |
| `js/render.js`, `js/input/`, `js/ui.js` | Penggambaran, input (di dalam `input/`: kedipan dan pandangan `auto.js`, kamera `camera.js`, gerak mulut mikrofon `mic.js`, demo `demo.js`, digabung oleh `index.js`), panel kontrol |
| `js/bodypose.js` | Mengubah titik tubuh kamera menjadi arah tubuh, naiknya bahu, kemiringan, dan perpindahan berat (cek: `node partsgen/tools/bodypose_check.mjs`) |
| `js/pose.js` | Hitungan pose tubuh dan kepala yang tidak menyentuh layar (skala gerakan, pegas, target tubuh; cek: `node partsgen/tools/pose_check.mjs`) |
| `js/state.js` | Tabel state bersama (`ST`): file mana yang menulis dan membaca tiap field (cek: `node partsgen/tools/state_check.mjs`) |
| `js/urlopts.js`, `js/testhooks.js` | Tabel opsi URL dan cara membacanya (cek: `node partsgen/tools/urlopts_check.mjs`), serta hook yang dibaca alat pemeriksaan |
| `js/keyshape.js` | Menggerakkan mata dan mulut dengan deformasi bentuk kunci gambar |
| `js/lipsync.js` | Gerak mulut mikrofon (kekuatan suara dan vokal) |
| `models/<nama>/` | Model (`model.json` dan `parts/*.png`). Bawaan: `usagi`, `usagi_agy`, `akuma`, `kuro`, dan `shiro` |
| `models/index.json` | Daftar untuk pilihan model (`tools/serve.py` menambahkan model buatan sendiri otomatis) |
| `tools/serve.py` | Server lokal yang dipakai `start.bat` dan `start.sh` |
| `tools/check_repo.py` | Memeriksa kelengkapan dan konsistensi repositori |
| `tools/release_check.py` | Menjalankan pemeriksaan sebelum rilis berurutan dan merangkumnya dalam 1 tabel (`--quick` selesai dalam beberapa detik; jalannya lengkap butuh folder kerja karakter) |
| `vendor/mediapipe/` | Pelacakan wajah, tubuh, dan tangan webcam (MediaPipe Tasks Vision 0.10.14 serta model Face, Pose (lite), dan Hand Landmarker, dengan checksum di `SHASUMS256.txt`) |
| `partsgen/` | Alat dan dokumen membuat karakter baru; `partsgen/chars/` berisi templat (`_template`) dan pengaturan, prompt, serta gambar asli Kelinci, Kelinci v2, Iblis, Hitam, dan Putih |
| `docs/images/` | Gambar yang dipakai di halaman ini |

Juga jalan di hosting statis seperti GitHub Pages tanpa server. Dalam hal itu, pilihan model menampilkan model yang terdaftar di `models/index.json`.

## Memperbarui

Kalau Anda sudah punya model bernama `shiro`, `kuro`, atau `usagi_agy`, simpan dulu salinannya sebelum memperbarui. Simpan model sendiri di folder terpisah supaya tidak menimpa file bawaan.

**Kalau memakai git**: hentikan server (konsol hitam), jalankan `git pull`, lalu buka `start.bat`.

**Kalau memakai ZIP**: ekstrak ZIP baru ke folder lain dan salin model buatan sendiri (`models/<nama>/`) serta pengaturannya (`partsgen/chars/<nama>/`) dari folder lama ke lokasi yang sama.

Nilai penyesuaian disimpan di browser dan tetap jalan. Tidak ada yang dipasang, jadi untuk menghapusnya cukup hapus foldernya (nilai penyesuaian hilang saat data situs di browser dihapus).

## Pertanyaan dan laporan masalah

Buka [issue](https://github.com/sa2kiryo/Keshin2D-Unlimited/issues/new/choose) dan pilih templat. [SUPPORT.md](.github/SUPPORT.md) memuat perbaikan masalah umum dan daftar hal yang perlu ditulis. Jangan melaporkan kerentanan di issue publik; ikuti [SECURITY.md](.github/SECURITY.md).

Untuk hal lain, hubungi pembuatnya di <https://unlimited.prompton.io/> atau X: [@kakowara24](https://x.com/kakowara24).

Keshin2D asli dibuat oleh rotejin ([rotejin/Keshin2D](https://github.com/rotejin/Keshin2D)). Pertanyaan tentang Keshin2D Unlimited kirim ke sini, bukan ke rotejin.

## Tentang nama

化身 (keshin) adalah kata Jepang yang menjadi asal terjemahan "avatar" ke bahasa Inggris. Namanya diteruskan dari Keshin2D asli. Keshin2D Unlimited bukan produk Live2D Inc., dan tidak bisa memuat model Live2D (model di sini adalah `model.json` berformat repositori ini ditambah bagian PNG). Ini juga bukan alat resmi OpenAI, Anthropic, atau Google.

## Lisensi

- Program (`js/`, `tools/`, `partsgen/`, dan lainnya) memakai [MIT License](LICENSE) (hak cipta Keshin2D asli, rotejin, dipertahankan, dan hak cipta Kakko ditambahkan). Dua bagian memakai Apache License 2.0: file MediaPipe di `vendor/mediapipe/`, dan kode yang ditulis ulang dari rumus serta konstanta PuruPuru PNGTuber (pantulan mata di `js/sway.js` dan waktu kedipan di `js/input/auto.js`).
- **Gambar Kelinci, Kelinci v2, Iblis, Hitam, dan Putih** (gambar di `models/usagi/`, `models/usagi_agy/`, `models/akuma/`, `models/kuro/`, `models/shiro/`, `partsgen/chars/usagi/src.png`, `partsgen/chars/akuma/src.png`, `partsgen/chars/kuro/src.png`, `partsgen/chars/shiro/src.png`, dan gambar di `docs/images/`) adalah karya Kakko dengan syarat sendiri, terpisah dari MIT (syarat yang sama untuk kelimanya; lihat [Syarat pemakaian gambar karakter bawaan](#syarat-pemakaian-gambar-karakter-bawaan) di bawah).
- Barang pihak ketiga: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

### Syarat pemakaian gambar karakter bawaan

Kelinci, Kelinci v2, Iblis, Hitam, dan Putih bawaan (gambar dan model yang dibuat dari gambar itu) boleh dipakai dengan syarat berikut.

**Yang boleh dilakukan**

- menjalankan kelima model di Keshin2D Unlimited
- memakai kelima model di siaran pribadi (siaran yang dimonetisasi, dengan iklan, donasi, atau konten khusus anggota juga boleh)
- menyesuaikan di dalam Keshin2D Unlimited, seperti menambah ekspresi atau memperbaiki model (hanya untuk pemakaian pribadi)

**Yang tidak boleh dilakukan**

- mengambil gambarnya lalu mendistribusikan ulang
- mengubah karakter (kecuali penyesuaian pribadi di atas)
- memakainya secara komersial (monetisasi siaran pribadi di atas tidak dihitung)

**Saat mempublikasikan video atau tangkapan layar**

Kalau Anda mengunggah video atau tangkapan layar yang menampilkan salah satu dari kelima model ke YouTube, X, atau tempat lain, Anda wajib menulis "Keshin2D Unlimited". Tautan ke repositori GitHub (https://github.com/sa2kiryo/Keshin2D-Unlimited ) sangat dihargai.

Karakter yang Anda buat dari gambar sendiri adalah milik Anda (dengan tetap mematuhi hak gambar asli dan ketentuan pembuat gambar yang dipakai).
