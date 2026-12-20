# Keshin2D Unlimited v2

<p align="center"><strong>Bahasa Indonesia</strong> | <a href="README.en.md">README.en.md</a></p>

<p align="center"><strong>Avatar 2D yang menjalankan gambar karakter di browser. Anda juga bisa membuat model karakter sendiri dari 1 gambar.</strong></p>
<p align="center"><strong>A 2D avatar that runs in your browser, with tools to build your own model from one character picture.</strong></p>

<p align="center">
  <a href="https://github.com/sa2kiryo/Keshin2D-Unlimited/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/sa2kiryo/Keshin2D-Unlimited/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-blue">
  <img alt="Runs in the browser: WebGL2" src="https://img.shields.io/badge/Browser-WebGL2-0078D6">
  <img alt="Runs offline" src="https://img.shields.io/badge/Runs-offline-brightgreen">
  <a href="https://x.com/kakowara24"><img alt="X: @kakowara24" src="https://img.shields.io/badge/X-%40kakowara24-000000?logo=x&logoColor=white"></a>
</p>

<p align="center">
  <img src="docs/images/keyvisual.jpg" width="100%" alt="Keshin2D Unlimited ver2 — kiri: Hitam, kanan: Putih">
</p>

Gambar yang sudah dipisah menjadi bagian-bagian dideformasi sebagai mesh dengan WebGL2, lalu arah wajah, pandangan, kedipan, ekspresi, mulut, serta ayunan rambut dan hiasan digambar setiap frame. Tidak perlu software pemodelan khusus. Untuk menjalankannya, cukup Python dan browser.

Keshin2D Unlimited adalah versi [Keshin2D](https://github.com/rotejin/Keshin2D) karya ろてじん (rotejin) (MIT License) yang menjadikan model seluruh tubuh, gerakan lembut, dan finishing wajah sebagai standar. Model bawaan "Kelinci", "Kelinci v2", "Iblis", "Hitam", dan "Putih" adalah model seluruh tubuh yang dibuat dari 1 gambar karya pembuatnya masing-masing, dengan alat dan prosedur di repositori ini.

## Yang diperlukan

- **Python 3.8 atau lebih baru** (cukup pustaka standar. Tidak perlu pemasangan tambahan. Diuji di 3.10 dan 3.12)
- **Browser yang mendukung WebGL2** (diuji di Google Chrome dan Microsoft Edge. Firefox dan Safari belum diuji)
- **OS**: dibuat dan diuji dengan menjalankannya langsung di Windows. **macOS dan Linux baru diuji sejauh startup dengan `start.sh` serta pemeriksaan tampilan dan operasi berjalan di lingkungan GitHub Actions (Chrome tanpa layar, tanpa GPU)**. Pengecekan manual oleh orang di layar Mac/Linux sungguhan belum dilakukan.

Untuk membuat karakter sendiri, diperlukan juga hal berikut (rincian di [partsgen/README.md](partsgen/README.md)).

- Python 3.10 atau lebih baru (`numpy`, `opencv-python`, `pillow`), Node.js 22 atau lebih baru
- **Lingkungan yang bisa membuat gambar (salah satu dari dua ini)**:
  - **Codex CLI** (OpenAI. Perlu kontrak dengan OpenAI. Diuji dengan yang dibundel aplikasi Codex di Windows)
  - **Agen coding dengan pembuat gambar bawaan** (Antigravity dan sejenisnya. Tanpa Codex CLI, bisa memakai `pipeline.py prep` / `ingest` dan `hairdraw.py prep` / `ingest`)
- Real-ESRGAN (untuk memperbesar gambar. Perlu GPU yang mendukung Vulkan. Tidak dibundel, tetapi bisa diambil dari situs distribusinya dengan 1 perintah persiapan. [partsgen/UPSCALER.md](partsgen/UPSCALER.md))
- Agen coding AI (Claude Code, Antigravity, dll. Untuk mengerjakan langkah-langkahnya)

## Coba dulu model bawaan

Ambil lewat **Code → Download ZIP** di halaman ini lalu ekstrak, atau `git clone`. Di dalam foldernya, jalankan salah satu berikut.

| OS | Cara menjalankan |
|---|---|
| Windows | Klik dua kali `start.bat` |
| macOS · Linux | Di terminal: `./start.sh` (kalau tidak bisa jalan, `sh start.sh`. Hasil ZIP kadang kehilangan izin eksekusi) |
| Semua | `python tools/serve.py` (di sebagian lingkungan namanya `python3`) |

Browser akan terbuka dan menampilkan Kelinci (`usagi`). Kalau ada Google Chrome, dibuka dengan Chrome; kalau tidak, dengan browser bawaan.
Jendela yang terbuka (layar hitam) adalah server kecil untuk tampilan. Untuk berhenti, tekan Ctrl+C di jendela itu atau tutup jendelanya.

- **Ganti model**: di kolom paling atas panel, Anda bisa berganti antara Kelinci, Kelinci v2, Iblis, Hitam, Putih bawaan atau model buatan sendiri. Untuk langsung membuka model lain, pakai `start.bat --model <nama>` (`./start.sh --model <nama>`).
- Port yang dipakai adalah 5066. Kalau sudah terpakai, dicari nomor kosong (sampai 20 nomor ke depan). Bisa juga ditentukan dengan `--port nomor`.
- Kalau `index.html` diklik dua kali dan dibuka langsung, tidak akan jalan (browser memblokir pemuatan dari file). Selalu buka dengan cara di atas.

![Tampilan biasa](docs/images/viewer.jpg)

## Yang bisa dilakukan

- **3 cara gerak**: Mouse (menoleh ke kursor) · Kamera (mengikuti gerakan wajah dengan webcam) · Otomatis (adegan mandiri)
- **Ekspresi** (22 buah di mesin. Karakter memilih yang dipakai. Kelinci dan Hitam 12 buah. Hitam dan Putih memakai ekspresi gaya cool) dan gerak mulut dengan mikrofon (bentuk mulut berubah sesuai vokal suara)
- **Seluruh tubuh dan gerakan lembut**: pantulan naik-turun tubuh, pinggang dan kaki, putaran tubuh. Ayunan rambut, telinga kelinci, rok, petticoat, lengan, pita (Iblis: sayap, ekor, tali hoodie. Hitam: telinga kucing, ahoge, ekor tebal, rantai) bisa diatur kekuatannya sesuai selera
- Bisa ditampilkan **transparan** di browser source **OBS**
- **Buat karakter baru dari 1 gambar** (dengan pembuat gambar dan alat bawaan. [Buat karakter sendiri](#buat-karakter-sendiri))
- Video kamera dan suara mikrofon diproses hanya di dalam browser. Tidak dikirim ke luar
- Video kamera itu sendiri tidak ditampilkan di layar (supaya wajah tidak tersorot saat siaran). Di jendela pemeriksaan kanan bawah, hanya titik dan garis yang terbaca yang digambar (wajah biru, tubuh hijau, tangan merah). Jendela kecil bisa ditutup dengan ✕, dan dimunculkan lagi lewat "Tampilkan pemeriksaan kamera di kanan bawah" di panel
- Yang dibaca kamera (wajah, tubuh, tangan) bisa dinyalakan atau dimatikan satu per satu di "Pelacakan" pada panel (setiap kali menekan "Kamera", kembali ke wajah saja). Makin banyak dinyalakan, makin berat (angka "baca ○ ms" di jendela kecil jadi patokan beratnya). Tangan saat ini hanya digambar di jendela pemeriksaan dan belum dipakai untuk gerakan avatar
- Kalau "Tubuh" dinyalakan, gerakan tubuh bagian atas menempel pada avatar: badan agak menoleh ke samping, bahu naik (satu sisi atau keduanya), tubuh bagian atas miring, bergeser kiri-kanan, turun. Semuanya bergerak tipis. Pose sekitar 0,3 detik setelah dinyalakan dijadikan patokan "depan", jadi tetaplah menghadap depan selama itu (di jendela kecil muncul "Menyelaraskan arah depan tubuh…"). Kalau duduk ulang, pakai "Sejajarkan arah depan tubuh" untuk menjadikan pose saat ini patokan. Kalau tubuh tidak terlihat lagi, perlahan kembali ke pose depan

## Model bawaan

<p align="center">
  <img src="docs/images/shiro.png" width="31%" alt="Putih">
  <img src="docs/images/kuro.png" width="31%" alt="Hitam">
  <img src="docs/images/usagi_agy.png" width="31%" alt="Kelinci v2">
</p>

**Fitur baru ver2**　Untuk mencoba gaya ekspresi tampan `cool`, pilih "Putih" atau "Hitam" di panel lalu ganti ke "Otomatis". Selain ekspresi, gerakan alis dan mulut serta naskah demo juga berubah. Untuk karakter sendiri, isi `"style": "cool"` di `char.json`. Kalau tidak diisi, jadi `cute` seperti sebelumnya.

**Hitam (`shiro`)** — model gaya cool dengan ciri rambut putih, telinga berdiri, dan rambut panjang diikat di samping. Model ada di `models/shiro/`, pengaturan dan prompt di `partsgen/chars/shiro/`.

**Kelinci v2 (`usagi_agy`)** — versi lain yang dibuat dari gambar yang sama dengan Kelinci. Bisa diganti dengan versi pertama di panel. Model ada di `models/usagi_agy/`, pengaturan dan prompt di `partsgen/chars/usagi_agy/`, dan gambar aslinya memakai bersama `partsgen/chars/usagi/src.png`.

**Kelinci (`usagi`)** — model seluruh tubuh. Telinga kelinci, rok dan petticoat putih, lengan (bahu dan siku), pita leher dan lengan berayun, dan tubuh memantul lembut naik-turun. Kelinci di hiasan rambutnya kadang melirik dan berkedip.

- Model: `models/usagi/`
- Pengaturan (`char.json`), prompt pembuat gambar (`prompts/`), gambar asli (`src.png`): `partsgen/chars/usagi/` (contoh saat membuat karakter baru)
- Syarat pemakaian gambar Kelinci berbeda dari MIT program ([Lisensi](#lisensi)).

**Iblis (`akuma`)** — model seluruh tubuh. Sayap, ekor, dan tali hoodie berayun; saat membuka mulut, 1 taring kecil mengintip. Tinggi mata, posisi mata tertutup, ukuran mulut, dan garis kelopak ditentukan otomatis mengikuti gambar asli saat ekspor (`"auto_calib": true` di `char.json`).

<p align="center">
  <img src="docs/images/akuma.jpg" width="640" alt="Ekspresi dan arah Iblis bawaan">
</p>

- Model: `models/akuma/`
- Pengaturan, prompt, gambar asli: `partsgen/chars/akuma/` (contoh karakter seluruh tubuh dengan kaki yang ditambahkan dan contoh penyelarasan otomatis)
- Gambar Iblis juga karya Kakko, dengan syarat sama seperti gambar Kelinci (berbeda dari MIT program. [Lisensi](#lisensi)).

**Hitam (`kuro`)** — model seluruh tubuh. Memakai ekspresi gaya cool (`"style": "cool"` di `char.json`: 12 buah, seperti senyum tipis, seringai, tatapan datar, malu) serta mulut, alis, dan naskah demo bergaya cool. Telinga kucing, ahoge, ekor tebal (bergelombang S dengan pegas 3 tingkat), rantai leher dan celana, serta pita lengan berayun. Tinggi mata dan lainnya diselaraskan otomatis saat ekspor, sama seperti Iblis.

- Model: `models/kuro/`
- Pengaturan, prompt, gambar asli: `partsgen/chars/kuro/` (contoh gaya ekspresi `cool`, ekor tebal `type: "tail"`, dan nilai awal bernama `"preset"` untuk telinga berdiri dan ahoge)
- Gambar Hitam juga karya Kakko, dengan syarat sama seperti gambar Kelinci dan Iblis (berbeda dari MIT program. [Lisensi](#lisensi)).

## Operasi layar

Panel kiri terbagi menjadi 3 bagian dari atas. Untuk pemakaian biasa, hanya bagian paling atas yang dipakai.

**Layar biasa**

| Operasi | Isi |
|---|---|
| Model | Ganti model di kolom paling atas (Kelinci, Kelinci v2, Iblis, Hitam, Putih bawaan dan model buatan sendiri. Kalau hanya 1 model, namanya yang tampil) |
| Cara gerak | Mouse (menoleh ke kursor) · Kamera (mengikuti gerakan wajah dengan webcam) · Otomatis (adegan mandiri sekitar 14 detik, berulang). Menekan "Mouse" juga mengembalikan ekspresi ke Normal |
| Gerakkan mulut dengan mikrofon | Menggerakkan mulut sesuai suara. Bentuk mulut juga berubah sesuai vokal (a i u e o). Kekuatan suara tampil di kanan |
| Demo gerak mulut | Menunjukkan mulut yang sedang bicara tanpa suara |
| Ekspresi | 22 buah termasuk Normal. 8 yang sering dipakai (termasuk Normal) berjajar di atas dan bisa diganti dengan tombol angka (1–8). Sisanya di "Ekspresi lain" |
| Latar | Warna terang · warna gelap · putih · hijau (kroma) · transparan |
| Posisi | Seret layar untuk memindahkan, gulir untuk ukuran, klik dua kali untuk kembali |
| Sembunyikan | Menyembunyikan panel kontrol (juga dengan tombol H). Setelah disembunyikan, gerakkan mouse dan tombol pemuncul panel (☰) muncul di kiri atas |

**Sesuaikan selera** (klik untuk membuka)

| Item | Isi |
|---|---|
| Selera gerakan | Ayunan rambut dan hiasan, gerakan tubuh (napas · ayunan), pantulan mata ditentukan sebagai persentase terhadap gerakan awal karakter (100% = awal). Bisa diganti sekaligus dengan "Santai · Biasa · Lincah". Kalau nilainya diubah, wajah digoyang untuk mencoba |
| Atur per hiasan | Hiasan yang terpasang pada karakter (pita, rantai, anting, dll.) bisa diatur satu per satu. Jumlah dan namanya berbeda per karakter |
| Batas arah | Menekan tombol 9 arah mengunci wajah di batas penuh arah itu. Saat terkunci, gerakkan batas kiri-kanan, atas, bawah, dan kemiringan |
| Gerak mulut mikrofon | Ukuran gerak mulut, abaikan suara pelan, tinggi suara. Kalau bentuk mulut tidak cocok dengan suara, pakai "Latih suara" (dipandu berurutan dari "a" sampai "o") |
| Ukuran mulut vokal | Menekan huruf vokal menghentikan mulut di bentuk itu. Atur bukaan, lebar, dan posisi atas-bawah |

**Untuk pembuat karakter**: item rinci untuk menentukan nilai awal karakter (gerakkan dengan tangan, nilai rinci gerakan wajah dan ayunan rambut, nilai per benda berayun, gerakan mata, "Ekspor nilai penyesuaian saat ini"). Kalau hanya ingin memakai, tidak perlu dibuka.

Nilai penyesuaian dan posisi disimpan di browser (per model. Kalau nomor port berubah, simpanannya berbeda). "Kembalikan semua selera ke nilai awal" mengembalikan ke nilai awal karakter itu.

### Memakai di OBS

Tekan "Salin URL untuk OBS" di bagian paling bawah panel, dan Anda mendapat URL berisi posisi, cara gerak, dan nilai penyesuaian saat ini. Tempelkan ke URL browser source "Browser" di OBS (biarkan servernya tetap berjalan).
Nilai penyesuaian hanya disimpan di browser, jadi diteruskan ke OBS (yang punya tempat simpan berbeda) lewat URL ini. Kalau penyesuaian diubah, salin dan tempel ulang sekali lagi.

Bentuk terpendek kalau ditulis sendiri adalah seperti ini (`model=` adalah nama model yang dipakai).

"`text
http://127.0.0.1:5066/index.html?model=usagi&ui=0&bg=transparent
"`

`ui=0` menyembunyikan panel kontrol, `bg=transparent` membuat latar transparan. Sesuaikan lebar dan tinggi dengan layar siaran.

**Gerakan di atas OBS belum diuji** (termasuk apakah pelacakan mouse, webcam, dan mikrofon bisa dipakai di dalam browser source OBS).
Kalau tidak jalan dengan baik, ada cara lain: buka di browser biasa dengan `bg=green` (latar hijau), lalu tangkap jendelanya dengan window capture dan buang latarnya dengan chroma key.

### Opsi URL

Tulis setelah `index.html? `, dipisah dengan `&`.

| Opsi | Contoh | Isi |
|---|---|---|
| `model` | `model=usagi` | Model yang dibuka (nama folder di `models/`. Kalau tidak diisi, `usagi`) |
| `hair` | `hair=0` | Tidak menggambar rambut (untuk memeriksa wajah. Kalau tidak diisi, rambut digambar) |
| `ui` | `ui=0` | Tidak menampilkan panel kontrol |
| `bg` | `bg=transparent` | Latar (`room` · `dark` · `white` · `green` · `transparent`) |
| `mode` | `mode=demo` | Cara gerak (`mouse` · `camera` · `demo` = otomatis) |
| `exp` | `exp=笑顔` | Ekspresi. Kalau diisi, ditampilkan terkunci di ekspresi itu |
| `yaw` · `pitch` · `roll` | `yaw=20` | Kiri-kanan, atas-bawah, kemiringan wajah (derajat). Kalau diisi, ditampilkan terkunci di arah itu |
| `cx` · `cy` · `zoom` | `zoom=2&cy=800` | Pusat dan ukuran tampilan (kalau diisi, tidak memakai posisi yang disimpan) |

Selain itu, item slider "Untuk pembuat karakter" juga bisa ditentukan dengan nama (contoh: `yawMax=25`. Namanya di `PARAMS` dan `TUNE` pada `js/presets.js`). `set=` untuk memberikan nilai penyesuaian sekaligus dibuat oleh "Salin URL untuk OBS".

## Buat karakter sendiri

Pada templat baru, saat membuat gambar diberi petunjuk garis dan warna per bagian, dan di akhir gambar asli, gambar acuan yang disetujui, dan model jadi diperiksa berdampingan. Pada templat baru, tentukan dulu seluruh tubuh atau potongan dada, kaki, dan bagian wajib. Kalau gambar ulang merusak wajah atau kualitas gambar, bisa mulai lagi hanya dari gambar asli. Pada pemeriksaan model baru, juga diperiksa ada tidaknya mata terbuka dan tertutup yang diperlukan untuk menampilkan bulu mata. Prosedurnya ada di [Pemeriksaan saat membuat](partsgen/WORKFLOW.md) dan [Cara memperbaiki gambar acuan](partsgen/workflow/01_base.md). Kalau mata sipit membuat putih mata sulit dibedakan dari kulit, bagian dalam kelopak bisa ditentukan terpisah kiri dan kanan.

Dari 1 gambar karakter, gambar bagian-bagiannya dirapikan dengan pembuat gambar (Codex CLI, atau agen dengan pembuat gambar bawaan seperti Antigravity), lalu dipotong dan ditata dengan alat bawaan, dan model diekspor.

1. **Siapkan**
   Siapkan lingkungan Python, Real-ESRGAN, dan lingkungan pembuat gambar (Codex CLI, atau pembuat gambar bawaan seperti Antigravity. Jalur eksternal/bawaan sudah diuji menyeluruh sampai ekspresi tambahan, telinga kelinci, kunci mata dan mulut, layer rambut `HD ingest`→`HD locks`, dan tampilan WebGL2. Rincian di [partsgen/README.md](partsgen/README.md)) seperti di bagian "Persiapan" pada [partsgen/README.md](partsgen/README.md) (bisa dicek dengan `pipeline.py check` atau `pipeline.py check --backend external`).
2. **Berikan lokasi gambar dan nama ke AI**
   Buka agen coding AI (Claude Code, Antigravity, dll.) di folder ini. Tempel prompt dari [partsgen/MASTER_PROMPT.md](partsgen/MASTER_PROMPT.md), lalu **ubah hanya 2 baris: lokasi gambar karakter dan nama yang diinginkan (huruf angka)**.
3. **Berhenti dan putuskan dengan melihat**
   Apakah gambar acuan terlihat seperti karakter itu. Usulan desain rambut. Rasa gerakan saat digerakkan. Di 3 titik ini agen berhenti dan memeriksa. Sisanya dikerjakan agen.

Model jadi masuk ke `models/<nama>/` dan bisa dibuka dari kolom paling atas panel atau `start.bat --model <nama>`.

- **Sampai tahap "1 instruksi selalu menghasilkan kualitas yang sama" belum teruji.** Semua karakter sejauh ini melewati proses sambil memperbaiki alat dan prosedur di tengah jalan. Tempat tersandung dan cara memperbaikinya sudah masuk prosedur, tetapi prosedur setelah perbaikan belum pernah dijalankan ulang dari awal untuk karakter baru (cakupan yang sudah diuji ada di awal `partsgen/MASTER_PROMPT.md`).
- Hasil pembuatan gambar berbeda tiap kali, jadi hasil akhirnya juga bervariasi. AI hanya bisa memeriksa frame yang berhenti, jadi rasa gerakannya mohon dicek dengan menjalankannya langsung. Kalau ada yang mengganggu, cukup sampaikan dengan kata-kata apa adanya (misalnya "terlihat tipis seperti kertas", "terasa tidak menempel di telinga").
- Alat pembuat karakter (`partsgen/`) dibuat dan diuji di Windows. Belum diuji di macOS/Linux (untuk sekadar menjalankan, seperti di "Yang diperlukan" di atas). Bisa dipakai juga di PC Windows dengan nama pengguna berbahasa Jepang.
- Gambar yang diberikan harus gambar yang boleh Anda pakai.
- Pengaturan karakter baru (`partsgen/chars/<nama>/char.json`) memakai format Unlimited (`"format": 2`). Item yang tidak ditulis mendapat nilai awal seluruh tubuh, gerakan lembut, dan finishing wajah (rincian di "Format Unlimited" pada `partsgen/WORKFLOW.md`). Kalau ditulis `"style": "cool"`, mendapat nilai awal dan prompt mulut gaya cool (mulut memanjang, 1 gigi taring di satu sisi, alis yang tidak membentuk "ハ", gerakan tenang) (kalau tidak ditulis, gaya imut). Pengaturan format Keshin2D asli (tanpa `"format"`) tidak terbaca.

Pengaturan dan prompt Kelinci (`partsgen/chars/usagi/`) dan Iblis (`partsgen/chars/akuma/`) bawaan adalah contoh saat membuat karakter seluruh tubuh. Iblis menambahkan kaki yang tidak ada di gambar asli dan memakai penyelarasan otomatis (`auto_calib`). Untuk karakter gaya cool, contohnya Hitam (`partsgen/chars/kuro/`) dan Putih (`partsgen/chars/shiro/`).

## Dokumentasi

| Tujuan | Yang dibaca |
| --- | --- |
| Membuat karakter sendiri (yang diperlukan · persiapan · alur) | [partsgen/README.md](partsgen/README.md) |
| Prompt untuk diberikan ke agen | [partsgen/MASTER_PROMPT.md](partsgen/MASTER_PROMPT.md) |
| Alur utama prosedur (persiapan · tabel tahap (tahap 0–8) · daftar bab) | [partsgen/WORKFLOW.md](partsgen/WORKFLOW.md) |
| Cara membuat, nilai, dan pemeriksaan per bagian (gambar acuan · rambut · mata dan mulut · seluruh tubuh · benda berayun · `char.json` · pemeriksaan · pembuat gambar eksternal: 8 bab) | [partsgen/workflow/](partsgen/workflow/) |
| Standar kualitas, cara pemeriksaan, kegagalan dan cara memperbaikinya | [partsgen/KNOWHOW.md](partsgen/KNOWHOW.md) |
| Aturan kerja untuk agen coding AI | [AGENTS.md](AGENTS.md) |
| Riwayat perubahan | [CHANGELOG.md](CHANGELOG.md) |
| Ikut mengembangkan | [CONTRIBUTING.md](.github/CONTRIBUTING.md) |
| Pihak ketiga yang dipakai dan lisensinya | [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) |

Susunan folder:

| Lokasi | Isi |
|---|---|
| `index.html`, `js/avatar.js` | Viewer dan mesin (pemuatan · perakitan · loop utama) |
| `js/presets.js` · `js/gl.js` · `js/rig.js` · `js/rig_leg.js` | Tabel parameter, WebGL, bentuk 3D serta pose kepala dan tubuh, tekuk kaki |
| `js/eyes.js` · `js/mouth.js` · `js/sway.js` · `js/hair.js` · `js/physics/` (file per jenis) · `js/pin_eyes.js` · `js/parts.js` | Mata dan alis, posisi mulut, ayunan rambut, helai rambut, benda berayun, mata hiasan rambut, cara gerak per layer |
| `js/render.js` · `js/input/` · `js/ui.js` | Penggambaran, input (di dalam `input/`: kedipan dan pandangan `auto.js` · kamera `camera.js` · gerak mulut mikrofon `mic.js` · demo `demo.js`, serta `index.js` yang menyatukan semuanya), panel kontrol |
| `js/bodypose.js` | Menghitung arah tubuh, naiknya bahu, kemiringan, dan perpindahan titik berat dari titik "tubuh" kamera (pemeriksaan: `node partsgen/tools/bodypose_check.mjs`) |
| `js/pose.js` | Bagian perhitungan pose tubuh dan kepala yang tidak menyentuh layar (faktor, pegas, nilai tujuan tubuh. Pemeriksaan: `node partsgen/tools/pose_check.mjs`) |
| `js/state.js` | Tabel nilai saat itu yang dibagi antar file (`ST`): file mana yang menulis, file mana yang membaca (pemeriksaan: `node partsgen/tools/state_check.mjs`) |
| `js/urlopts.js` · `js/testhooks.js` | Daftar dan cara baca opsi URL (pemeriksaan: `node partsgen/tools/urlopts_check.mjs`), jendela yang dibaca alat pemeriksaan |
| `js/keyshape.js` | Menggerakkan mata dan mulut dengan deformasi bentuk gambar (bentuk kunci) |
| `js/lipsync.js` | Gerak mulut mikrofon (kekuatan suara dan vokal) |
| `models/<nama>/` | Model (`model.json` dan `parts/*.png`). Bawaan: `usagi` · `usagi_agy` · `akuma` · `kuro` · `shiro` |
| `models/index.json` | Daftar model untuk kolom "pilih model" di panel (kalau dibuka dengan `tools/serve.py`, model buatan sendiri ditambahkan otomatis) |
| `tools/serve.py` | Server untuk tampilan (dipakai `start.bat` dan `start.sh`) |
| `tools/check_repo.py` | Pemeriksaan kelengkapan isi repositori |
| `tools/release_check.py` | Menjalankan semua pemeriksaan sebelum rilis berurutan (`--quick` hanya beberapa detik. Semua pemeriksaan di PC yang punya folder kerja karakter) |
| `vendor/mediapipe/` | Pelacakan wajah, tubuh, dan tangan webcam (MediaPipe Tasks Vision 0.10.14 dan model Face, Pose (versi ringan), Hand Landmarker. Checksum saat diambil ada di `SHASUMS256.txt`) |
| `partsgen/` | Alat dan prosedur membuat karakter baru. Di `partsgen/chars/` ada templat (`_template`) dan pengaturan, prompt, serta gambar asli Kelinci, Kelinci v2, Iblis, Hitam, Putih |
| `docs/images/` | Gambar yang dipakai di penjelasan ini |

Juga berjalan di tempat yang hanya menaruh file tanpa server (GitHub Pages, dll.). Dalam hal itu, model yang muncul di kolom pilih model adalah yang tertulis di `models/index.json`.

## Membuat versi baru

Kalau sudah membuat model bernama `shiro`, `kuro`, atau `usagi_agy`, simpan dulu ke tempat lain sebelum memperbarui. Saat menyalin, pastikan nama foldernya tidak bertabrakan dengan versi bawaan.

**Kalau mengambil dengan git**: hentikan server (layar hitam) → `git pull` → buka `start.bat`.

**Kalau mengambil dengan ZIP**: ekstrak ZIP baru ke folder lain, lalu salin model buatan sendiri (`models/<nama>/`) dan pengaturannya (`partsgen/chars/<nama>/`) dari folder lama ke lokasi yang sama.

Nilai penyesuaian disimpan di browser, jadi langsung dipakai. Tidak ada yang diinstal, jadi untuk berhenti cukup hapus foldernya (nilai penyesuaian hilang kalau "data situs" di browser dihapus).

## Pertanyaan · Laporan masalah

Tulis lewat [Issue](https://github.com/sa2kiryo/Keshin2D-Unlimited/issues/new/choose) dengan memilih templat. Cara memperbaiki kalau tidak jalan dan hal yang perlu ditulis ada di [SUPPORT.md](.github/SUPPORT.md). Jangan menulis kerentanan di Issue publik; laporkan dengan cara di [SECURITY.md](.github/SECURITY.md).

Kontak lain ke pembuatnya: <https://unlimited.prompton.io/> atau X ([@kakowara24](https://x.com/kakowara24)).

Pembuat Keshin2D asli yang menjadi dasar adalah ろてじん (rotejin) ([rotejin/Keshin2D](https://github.com/rotejin/Keshin2D)). Pertanyaan tentang Keshin2D Unlimited mohon ditujukan ke sini, bukan ke rotejin.

## Tentang nama

"Keshin (化身)" adalah terjemahan makna asli dari avatar dalam bahasa Inggris (アバター). Namanya diteruskan dari Keshin2D yang menjadi dasar. Keshin2D Unlimited bukan produk Live2D Inc. Model Live2D tidak bisa dimuat (modelnya adalah `model.json` berformat repositori ini dan PNG bagian-bagian). Juga bukan alat resmi OpenAI, Anthropic, atau Google.

## Lisensi

- Program (`js/`, `tools/`, `partsgen/`, dll.) memakai [MIT License](LICENSE) (hak cipta Keshin2D asli "ろてじん" dipertahankan, ditambah hak cipta Kakko). Ada 2 bagian berlisensi Apache License 2.0: MediaPipe yang dibundel di `vendor/mediapipe/`, dan bagian yang memakai ulang rumus serta konstanta PuruPuru PNGTuber (pantulan mata di `js/sway.js` dan waktu kedipan di `js/input/auto.js`).
- **Gambar Kelinci, Kelinci v2, Iblis, Hitam, Putih** (gambar di `models/usagi/`, `models/akuma/`, `models/kuro/`, `models/shiro/`, `models/usagi_agy/`, `partsgen/chars/usagi/src.png`, `partsgen/chars/akuma/src.png`, `partsgen/chars/kuro/src.png`, `partsgen/chars/shiro/src.png`, gambar di `docs/images/`) adalah karya Kakko dengan syarat berbeda dari MIT program (sama untuk kelima model. Lihat "[Syarat pemakaian gambar karakter bawaan](#syarat-pemakaian-gambar-karakter-bawaan)" di bawah).
- Pihak ketiga yang dipakai dan lisensinya: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

### Syarat pemakaian gambar karakter bawaan

Kelinci, Kelinci v2, Iblis, Hitam, Putih bawaan (gambar dan model yang dibuat dari gambar itu) bisa dipakai dengan syarat berikut.

**Yang boleh dilakukan**

- Menjalankan kelima model di Keshin2D Unlimited
- Memakai kelima model di siaran pribadi (siaran yang dimonetisasi lewat iklan, donasi, atau khusus anggota juga boleh)
- Menyesuaikan di dalam Keshin2D Unlimited, seperti menambah ekspresi atau memperbaiki model (hanya untuk pemakaian pribadi)

**Yang tidak boleh dilakukan**

- Mengambil gambarnya saja lalu mendistribusikan ulang
- Mengubah karakter (kecuali penyesuaian untuk pemakaian pribadi di atas)
- Memakai untuk komersial (kecuali monetisasi siaran pribadi di atas)

**Saat mempublikasikan video atau tangkapan layar**

Kalau mengunggah video atau tangkapan layar yang menampilkan salah satu dari kelima model ke YouTube atau X, tulis "Keshin2D Unlimited" (wajib). Tautan ke GitHub (https://github.com/sa2kiryo/Keshin2D-Unlimited ) juga sangat dihargai.

Karakter yang dibuat dari gambar sendiri adalah milik Anda (patuhi hak gambar asli dan ketentuan layanan pembuat gambar yang dipakai).

## English

Versi lain panduan ini ada di [README.en.md](README.en.md).
