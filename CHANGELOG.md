# Riwayat perubahan / Changelog

Perubahan utama proyek ini dicatat di sini.

## [2.0.0] - 2026-12-19 — Keshin2D Unlimited ver2

- **Menambah gaya ekspresi `cool`** (gaya tampan). Di Putih dan Hitam, Anda bisa mencoba alis, mulut, ekspresi, dan gerakan acak versi baru.
- Menambah Putih (`shiro`), Hitam (`kuro`), dan Kelinci v2 (`usagi_agy`). Sekarang ada 5 model bawaan termasuk Kelinci dan Iblis.
- **Gerakan tubuh bagian atas bisa ditambahkan lewat webcam.** Kalau "Tubuh" dinyalakan di "Pelacakan" pada panel, arah tubuh, bahu, dan kemiringan menempel ke avatar. Video kamera tidak ditampilkan di layar; hanya titik yang terbaca yang digambar di jendela kecil kanan bawah.
- Persiapan dan pengambilan contoh untuk pembuat gambar eksternal sudah dirapikan. Ditambah prosedur perakitan seluruh tubuh, bentuk mata dan mulut, serta pemeriksaan gambar.
- Saat ekspor, hanya area tiap bagian yang disimpan, dan pemeriksaan sebelum publikasi diperluas ke semua model bawaan.

## [1.0.0] - 2026-12-03 — Keshin2D Unlimited ver1

Rilis publik pertama Keshin2D Unlimited. Versi ini dipisahkan dari Keshin2D 0.1.0 (di bawah).

- Model seluruh tubuh, gerakan lembut, dan finishing wajah dijadikan standar (nilai awal `"format": 2` di `char.json`).
- Mesin (`js/`) dan alat ekspor (`partsgen/tools/build/`) dibagi ke file sesuai perannya. Pasca-proses layer memakai `layer_ops`, benda berayun memakai nilai awal bernama (`"preset"`).
- Model bawaan menjadi Kelinci (`usagi`) dan Iblis (`akuma`) (kurage02 dan chiwa asli tidak disertakan).
- Cara lama yang tidak dipakai keduanya dihapus: gambar mata tertutup dan mata yang digerakkan di tengah frame, mulut digambar dengan rumus (`mouthVector`), rambut 1 helai = 1 layer, dan prosedur rambut dengan ikatan (`hairlocks.py` · `hairclumps.py` · `hairseeds.py` · `hairpick.py` · `haircover.py`). Mata dan mulut sekarang hanya bentuk kunci, rambut hanya layer bertumpuk (model tanpa bentuk kunci tidak bisa dibuka).
- Ekspresi standar menjadi mulut bulat lembut, mata lembut, dan 12 ekspresi. Ditambah `pipeline.py calib` untuk mencocokkan gambar acuan dengan model dalam angka, serta `auto_calib` yang menentukan nilai mengikuti gambar acuan saat ekspor.
- Ditambah `tools/release_check.py` untuk menjalankan pemeriksaan sebelum publikasi sekaligus (sintaks JS · pemeriksaan repositori · kebersihan git · `calib` · perbandingan ekspor · 64 pose · operasi layar · sisa proses pengambilan gambar).
- Ditambah `extras.jobs.<nomor>.bg_key` (menghapus latar satu warna) dan `patch` (mengganti hanya sebagian gambar asli) untuk finishing gambar tambahan. Tali hoodie Iblis sekarang bisa dibuat ulang hanya dengan alat.
- Menghapus prompt cara lama yang tidak dipakai (desain rambut, ikatan, air mata di seluruh wajah, gambar mata tertutup dan mata tersenyum) serta jalur dan item rambut yang tidak dipakai di alat ekspor (`hair_drop` · `bangs_tip_y`, dll.) (ekspor 2 model tidak berubah). Lokasi file mesin di panduan disesuaikan dengan susunan setelah dipisah.
- Kalau ada nama item `char.json` yang tidak dikenal (misalnya salah tulis), saat ekspor sekarang diberitahukan bersama nama yang mirip (daftar nama tingkat atas ada di `partsgen/tools/build/char_keys.json`. `tools/check_repo.py` memeriksa pengaturan bawaan dan nama yang belum didaftarkan).

## Versi asal / Original

Di bawah ini catatan [Keshin2D](https://github.com/rotejin/Keshin2D) karya rotejin.

## [0.1.0] - 2026-11-25

Rilis publik pertama.

### Viewer

- Avatar 2D yang menjalankan gambar karakter di browser (WebGL2). Arah wajah · pandangan · kedipan · 22 ekspresi · mulut · ayunan rambut dan hiasan.
- 3 cara gerak: mouse, webcam (MediaPipe bawaan. Jalan tanpa internet), dan acak (adegan mandiri sekitar 14 detik).
- Gerak mulut mikrofon (bentuk mulut berubah mengikuti vokal suara) dan demo gerak mulut.
- Panel kontrol 3 tingkat (layar biasa · sesuaikan selera · untuk pembuat karakter). Model diganti di kolom paling atas panel.
- URL untuk browser source OBS (transparan · tanpa panel · dengan nilai penyesuaian).
- Tanpa komunikasi ke luar. Nilai penyesuaian disimpan di browser.
- Dijalankan dengan `start.bat` · `start.sh` · `python tools/serve.py` (cukup pustaka standar Python). Juga jalan di tempat yang hanya menaruh file (GitHub Pages, dll.).

### Model bawaan

- Kurage-chan (`kurage02`) dan Chiwa-chan (`chiwa`). Keduanya MIT License.
- Chiwa dibuat dari 1 gambar dengan alat dan prosedur repositori ini dari awal sampai akhir (catatan di `partsgen/chars/chiwa/NOTES.md`).

### Alat pembuat karakter (partsgen)

- Panduan, prompt, dan alat untuk membuat model dari 1 gambar karakter dengan pembuat gambar (Codex CLI) dan alat (dicek di Windows).
- Mata dan mulut digerakkan dari "bentuk kunci" yang dibuat dari lembar selisih gambar. Rambut digerakkan dengan bagian ikatan besar. Benda berayun seperti hiasan, topi, dan telinga hewan.
- Alat pemeriksaan: uji otomatis operasi layar (40 item), pengambilan pose tetap dan perbandingan piksel, perekaman waktu nyata, dan alat penghitung ayunan.

### Dokumen dan verifikasi

- README (Jepang dan Inggris), panduan membuat karakter baru (Jepang), dan panduan untuk agen coding AI (`AGENTS.md`).
- Kebijakan keamanan, dukungan, ajakan ikut pengembangan, serta templat Issue dan Pull Request.
- Pemeriksaan repositori (`tools/check_repo.py`) dan pemeriksaan otomatis di GitHub Actions.

[2.0.0]: https://github.com/sa2kiryo/Keshin2D-Unlimited/releases/tag/v2.0.0
[1.0.0]: https://github.com/sa2kiryo/Keshin2D-Unlimited/releases/tag/v1.0.0
[0.1.0]: https://github.com/rotejin/Keshin2D/releases/tag/v0.1.0
