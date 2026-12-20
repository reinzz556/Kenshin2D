# Panduan kerja untuk AI

Panduan ini untuk AI coding yang bekerja di repositori ini (Keshin2D Unlimited, versi yang dibuat dari Keshin2D karya rotejin). Cara memakai untuk orang ada di `README.md`.

Repositori ini punya 2 tujuan.

1. Menjalankan gambar karakter sebagai avatar 2D di browser (`index.html` · `js/`. WebGL2. Modelnya `model.json` dan `parts/*.png` di `models/<nama>/`).
2. **Membuat model karakter dari 1 gambar karakter** (`partsgen/`. Gambar tiap bagian dibuat dengan pembuat gambar, lalu dipotong dan ditata dengan alat, lalu diekspor).

Pengguna mungkin bukan ahli gambar dan bukan programmer. Tulis laporan dalam bahasa yang dipakai pengguna (bahasa Indonesia yang mudah dipahami), dan tulis dengan jelas apa yang sudah dicek dan apa yang belum dicek.

## Daftar isi

- [Lingkungan dan aturan](#lingkungan-dan-aturan)
- [Membuat karakter baru](#membuat-karakter-baru)
- [Cara memeriksa setelah mengubah](#cara-memeriksa-setelah-mengubah)
- [Cara memeriksa tampilan](#cara-memeriksa-tampilan)
- [Jebakan](#jebakan)

## Lingkungan dan aturan

- **Menjalankan**: `python tools/serve.py` (`start.bat` · `start.sh`). Ada opsi `--model <nama>` · `--port <nomor>` · `--no-browser`. `index.html` yang dibuka langsung tidak jalan (browser memblokir pemuatan dari file).
- **Python** dijalankan di lingkungan virtual (`.venv`) dengan opsi `-I` (`./.venv/Scripts/python.exe -I partsgen/tools/pipeline.py …`. Di luar Windows pakai `./.venv/bin/python`). Viewer, `tools/serve.py`, dan `tools/check_repo.py` cukup memakai pustaka standar.
- **Model bawaan ada 5: `usagi` · `usagi_agy` · `akuma` · `kuro` · `shiro`.** `models/<nama>/` diekspor oleh alat (`pipeline.py model <nama>`) dari `partsgen/chars/<nama>/char.json`. Jangan diubah dengan tangan (perbaikannya di `char.json`). Ekspor butuh folder kerja yang berisi gambar hasil pembuatan gambar (tidak ada di repositori. Gambar aslinya 4 buah. `usagi_agy` memakai bersama `src.png` milik `usagi`). **Gambar kelima model punya syarat sendiri, terpisah dari MIT program (bagian "Lisensi" di README).**
- **Model, pengaturan, dan bat startup buatan sendiri jangan dimasukkan ke git** (dikecualikan di `.gitignore`: `models/<nama>/` · `partsgen/chars/<nama>/` · `start_<nama>.bat`). Catatan kerja 5 model bawaan (`partsgen/chars/<nama>/*.md`), gambar perbandingan akuma (`_redesign/`), salinan kuro sebelum diperbaiki (`char_before_*.json`), dan prompt versi sebelumnya juga jangan dimasukkan.
- **Jangan push ke repositori induk (`origin` = `rotejin/Keshin2D` milik rotejin).**
- **Isi `vendor/` jangan diubah** (barang luar yang dibundel. Checksum-nya tidak cocok lagi).
- **Versi format**: tulis `"format": 2` di `char.json` (tanpa itu alat berhenti). Item yang tidak ditulis mendapat nilai awal Unlimited (`partsgen/tools/build/format2_defaults.json`. Seluruh tubuh, gerakan lembut, dan finishing wajah yang ditetapkan dengan usagi) lewat `partsgen/tools/charfmt.py`. Format Keshin2D asli (mode kompatibel) sudah dihapus.
  - **Gaya ekspresi**: kalau ditulis `"style": "cool"`, di atasnya ditumpuk `partsgen/tools/build/format2_style_cool.json` (ekspresi, mulut, alis, dan gerakan bergaya cool yang ditetapkan dengan kuro), prompt lembar mulut memakai `partsgen/tools/codex/styles/cool/`, dan demo acak memakai naskah gaya cool. Kalau tidak ditulis atau `"cute"`, hasilnya sama seperti sebelumnya (`usagi` dan `akuma` tidak menulisnya). Saat menambah gaya, ekspor dan gambar karakter yang tidak menulis gaya jangan berubah.
- **Gerakan baru baru berlaku kalau ditulis di pengaturan model.** Kalau tidak ditulis, gerakan dan hasil ekspor harus sama seperti sebelumnya (pastikan `usagi` tidak berubah dengan cara di bawah). Gerakan yang dijadikan standar baru dimasukkan ke `format2_defaults.json` setelah dicek.
- **Nama dan nilai khusus karakter jangan ditulis di alat (`partsgen/tools/`) atau mesin (`js/`).** Tulis hanya di `char.json`. Pasca-proses layer adalah `layer_ops` (1 proses = 1 fungsi di `partsgen/tools/build/ops/<jenis>.py`), benda berayun adalah `"preset"` (`partsgen/tools/build/physics_presets.json`).
- **Kalau menambah item baru di `char.json`, tambahkan namanya ke `partsgen/tools/build/char_keys.json`.** Nama yang tidak ada diberitahukan sebagai "item tidak dikenal" saat ekspor (supaya salah tulis ketahuan. Tidak menghentikan proses). `tools/check_repo.py` memeriksa nama yang dibaca alat belum didaftarkan, dan nama tidak dikenal di 5 `char.json` bawaan. Nama di dalam `tune` · `eyeTune` · `bodyY` dan `op` di `layer_ops` dibaca dari mesin (`js/presets.js` dll.) dan `build/ops/`, jadi tidak perlu ditulis.
- **Encoding dan akhir baris**: UTF-8 (tanpa BOM) · LF. `.bat` hanya huruf dan angka · CRLF (cmd.exe bisa salah membaca karakter lain). `.ps1` dengan BOM · CRLF.
- Kalau mengubah dokumen, samakan `README.md` dan `README.en.md`. Kalau mengubah cara membuat atau cara memeriksa, perbaiki juga `partsgen/WORKFLOW.md` (alur utama) · bab terkait di `partsgen/workflow/` · `MASTER_PROMPT.md` · `KNOWHOW.md` · templat (`partsgen/chars/_template/`).
- Commit dilakukan setelah diminta pengguna.
- Alat pengambilan gambar (yang memakai Chrome) **jangan dijalankan 2 sekaligus**. Setelah selesai, pastikan tidak ada proses yang tersisa (`partsgen/tools/procs.ps1`). **Jangan menutup browser yang biasa dipakai pengguna.**
- Pembuatan gambar (Codex, pembuat gambar bawaan Antigravity, dll.) memakai kuota dan pemakaian pengguna. Sebelum membuat gambar, sampaikan perkiraan jumlah dan waktu.
- Pembuatan gambar mendukung 2 jalur: ① **cara Codex CLI** (`pipeline.py draw` · `hairdraw.py key` / `draw`), ② **cara pembuat gambar eksternal/bawaan** (Antigravity dll. `pipeline.py check --backend external` · `pipeline.py prep` → pembuatan gambar → `pipeline.py ingest`, untuk rambut `hairdraw.py <nama> prep` → pembuatan gambar → `ingest`. PNG transparan asli dipakai langsung; untuk alat yang hasilnya tanpa transparansi seperti JPEG, `partsgen/tools/imgutil.py` menghapus latar satu warna dengan chroma key, menghapus sisa warna, dan menyesuaikan ukuran. Latar putih atau abu-abu terang bisa ikut menghapus rambut putih, jadi tidak dihapus otomatis dan proses berhenti). Proses bersama kedua cara ada di `partsgen/tools/genlib.py`. File prompt ditulis untuk Codex, lalu `prep` menyesuaikan kalimatnya untuk cara eksternal/bawaan (`genlib.external_prompt`).

## Membuat karakter baru

`partsgen/MASTER_PROMPT.md` adalah prompt yang diberikan pengguna. Baca dulu semuanya sesuai bagian "Yang dibaca pertama" di sana: `partsgen/WORKFLOW.md` (alur utama) dan `partsgen/KNOWHOW.md` (standar kualitas dan cara memeriksa). Cara membuat, nilai, cara memeriksa, gejala, dan perbaikan per bagian ada di 8 bab `partsgen/workflow/`, dibaca saat tahap dan bagian itu tiba (bab mana yang dibaca ada di "Daftar bab" pada `WORKFLOW.md`).

- Titik awal pengaturan adalah `partsgen/chars/_template/` (`"format": 2`). Contohnya `partsgen/chars/usagi/` (`char.json` · `prompts/` · gambar asli `src.png`. Seluruh tubuh dan lembut) dan `partsgen/chars/akuma/` (seluruh tubuh dengan kaki ditambahkan · sayap dan ekor · taring · penyelarasan otomatis `auto_calib`). Untuk gaya cool (`"style": "cool"`), contohnya `partsgen/chars/kuro/` (telinga kucing · `"preset"` untuk ahoge · ekor tebal `type: "tail"`). Karakter seluruh tubuh mengikuti bagian "Seluruh tubuh" di `partsgen/workflow/04b_fullbody.md` (kaki ditambahkan · dibagi per sendi · `legIK` · nilai awal benda berayun).
- Nama seperti `kurage02` dan `chiwa` di panduan adalah nama dari Keshin2D asli dan karakter yang dibuat saat pengembangan (tidak ada di repositori ini). Nilai dan riwayat di sana dibaca sebagai contoh.
- Sisa yang harus dikerjakan dan diputuskan ada di `pipeline.py todo <nama karakter>` (daftarnya di `partsgen/tools/build/todo.json`). Kunci mata dan mulut diambil dengan `pipeline.py key <nama karakter>`, dan tambahan `keyshape.py` sesuai gambar ditulis di `key_extract` pada `char.json` (bukan skrip tulisan tangan di folder kerja). Untuk membandingkan usulan pakai `pipeline.py try`, dan setiap bagian pakai `pipeline.py snapshot <nama karakter> <catatan>`.
- Kesiapan dicek dengan `pipeline.py check` (kalau memakai pembuat gambar bawaan seperti Antigravity, pakai `pipeline.py check --backend external`). Alatnya hanya sudah dicek di Windows.
- Sebelum titik henti 2, jalankan `pipeline.py verify <nama karakter> --full`, buat FIX di `_verify/report.txt` menjadi 0, dan lihat semua 6 lembar di `_verify/sheets/` (06 adalah gambar rambut digoyang kiri-kanan) (tahap 7 di `partsgen/WORKFLOW.md`).
- Di titik yang diputuskan manusia (apakah gambar acuan terlihat seperti karakter itu. Usulan desain rambut. Rasa saat digerakkan), berhenti, tunjukkan gambar, dan minta dipilihkan.

## Cara memeriksa setelah mengubah

| Yang diubah | Yang diperiksa |
|---|---|
| Apa saja | `python tools/check_repo.py` semuanya ok (JSON · kelengkapan gambar model · checksum · tautan dokumen · startup server. Tidak memakai browser) |
| Viewer dan mesin (`index.html` · `js/`) | `node partsgen/tools/uicheck.mjs usagi <folder output>` dan `akuma` · `kuro` · `shiro` · `usagi_agy` semuanya ok (42 item. Operasi layar dijalankan sungguhan di Chrome headless. Kameranya kamera palsu untuk uji Chrome, jadi bisa dicek di PC tanpa kamera). Uji unit mesin (tanpa browser) ada di `node partsgen/tools/<nama>.mjs`: arah nilai "tubuh" kamera `bodypose_check` · tabel opsi URL `urlopts_check` · hitungan pose tubuh `pose_check` · benda berayun `physics_check` · tabel `ST` yang dibagi antar file (`js/state.js`) `state_check` (dijalankan tahap 1 `release_check.py` dan `ci.yml`), tampilan diambil dengan `bt=yaw:1,shL:1` dll. di URL |
| Gerakan mesin | Sebelum dan sesudah diubah, ambil pose tetap 5 model bawaan, lalu bandingkan pikselnya (`partsgen/tools/regress.py shoot <model> <output>` → `compare <sebelum> <sesudah>`. Acak memakai `seed=1` jadi urutannya tetap; 3 gambar `demo_*` juga ikut, jadi semua 64 gambar harus sama) |
| Alat (`partsgen/tools/`) | Ekspor ulang 5 model bawaan dengan nama lain (`pipeline.py model usagi usagi_t` dll.), lalu bandingkan per file dengan `models/<nama>/` (hanya bisa di PC yang punya folder kerja. `models/<nama>_t/` dan `start_<nama>_t.bat` percobaan dihapus setelahnya). `pipeline.py calib <nama>` juga untuk mencocokkan angka dengan gambar acuan |

Rinciannya di "Tes regresi" pada `partsgen/workflow/06_verify_regression.md`.

Pemeriksaan di atas bisa dijalankan berurutan sekaligus dengan `python tools/release_check.py` (hasilnya jadi 1 tabel. Pengambilan gambar satu per satu. Ekspor percobaan dihapus meskipun gagal). `--quick` hanya yang selesai dalam beberapa detik (sintaks JS · `check_repo.py` · kebersihan git · `calib`). Sebelum publikasi, jalankan semuanya tanpa `--quick` sampai ok.

## Cara memeriksa tampilan

- **Daftar opsi URL** ada di `js/urlopts.js` (nama · tipe · nilai awal · arti). Kalau menambah opsi di mesin, tambahkan juga ke tabel itu (`node partsgen/tools/urlopts_check.mjs` mencocokkannya).
- **Gambar berhenti**: ambil gambar dengan arah dan ekspresi dikunci lewat opsi URL (`partsgen/tools/regress.py shoot` dengan `--poses "nama=opsi;nama=opsi"`. Opsinya ditulis seperti `yaw=-30&pitch=-25&exp=笑顔&hair=1&sim=4`). Karena bisa terlewat di daftar kecil, lihat 1 gambar dengan ukuran 800 piksel atau lebih.
- **Gerakan**: rekam dalam waktu nyata lalu lihat (`node partsgen/tools/ref/livecap.mjs <model> <output> <naskah>`. Naskahnya `mouse` · `expr` · `talk` · `idle` atau JSON).
- **Benda berayun**: hitung berapa kali berayun dan berapa detik sampai berhenti dengan angka (`livecap.mjs --probe` → `partsgen/tools/ref/physstat.py`).
- **Benda tempelan** (anting · hiasan rambut · telinga) dilihat pangkalnya dengan perbesaran 7x atau 16x (`zoom=7&cx=…&cy=…`).
- Yang bisa dilihat AI hanya frame berhenti. Terakhir, minta pengguna menjalankannya langsung dan melihatnya.

## Jebakan

Yang benar-benar pernah terjadi.

- **Gambar yang diambil dengan `sim=detik` menggambar frame terakhir pada waktu 0.** Di frame tepat setelah ekspresi diganti, hanya mulut yang terlihat terbuka penuh (bukan gerakan sungguhan). Perubahan di tengah dan gerak mulut direkam dengan `livecap.mjs`.
- **Gambar dari GPU dan gambar dari render software (`AVATAR_SHOOT_SW=1`) sedikit berbeda di piksel tepi.** Dua pasang yang dibandingkan pikselnya diambil dengan cara yang sama.
- **`uicheck.mjs` di lingkungan tanpa GPU bisa gagal di item yang bergantung waktu** (di render software jumlah framenya kurang. "Layar terus bergerak", "mencoba menggoyangkan wajah", dll.). Tidak dijalankan di pemeriksaan setiap push GitHub Actions (`ci.yml`). Di pemeriksaan manual (`cross-platform.yml`. Linux dan macOS), hasil lulus ditentukan hanya dari item yang tidak bergantung waktu.
- **Kamera palsu uji Chrome, kalau dibuka lalu ditutup sekali, sekitar 1 dari 2 kali jadi tidak terlihat di seluruh Chrome itu** ("Requested device not found". Tidak kembali walau tab baru atau ditunggu). Pemeriksaan yang membuka kamera 2 kali harus memulai ulang Chrome sebelum percobaan kedua (`uicheck.mjs` sudah begitu). Dulu ini disalahpahami sebagai "gagal karena PC ini tidak punya kamera".
- **Di macOS dan Linux yang sudah dicek hanya viewer** (pemeriksaan manual di atas. Chrome tanpa layar dan tanpa GPU). Alat pembuat karakter (`partsgen/`) baru dicek di Windows. Di Linux tanpa font Jepang, huruf panel menjadi □.
- **Nilai penyesuaian disimpan di browser dan lebih diutamakan daripada nilai awal model.** Kalau pengguna bilang "belum benar" atau "tidak berlaku", periksa di layar pengguna, bukan di Chrome bersih untuk pengambilan gambar ("Kembalikan semua selera ke nilai awal" mengembalikan ke nilai awal).
- **`pipeline.py model <karakter> <nama lain>` juga membuat `start_<nama lain>.bat`.** Ekspor percobaan dihapus bersama folder modelnya.
- **`--box` di `fidscale.py` harus persegi.** Kalau memanjang, hanya gambar acuan yang diregangkan sehingga perbandingan salah dibaca.
- **Python yang ditulis langsung di shell Windows membuat output bahasa Jepang jadi karakter rusak** (tambahkan `sys.stdout.reconfigure(encoding="utf-8")`). Menulis skrip panjang berbahasa Jepang di heredoc Git Bash bisa gagal. Tulis skrip ke file dulu, baru jalankan.
- **Nama gambar model harus cocok sampai huruf besar-kecil.** Di Windows bisa jalan, tetapi di GitHub Pages dll. tidak terbaca (`tools/check_repo.py` memeriksanya).
- **"Alat semuanya ok" bukan berarti tampilannya lulus.** Periksa ulang 1 per 1 gambar untuk setiap arah dan ekspresi, apakah ada yang terasa aneh bagi orang yang baru pertama melihat (`partsgen/KNOWHOW.md`).
