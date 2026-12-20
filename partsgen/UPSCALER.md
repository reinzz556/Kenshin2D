# Siapkan Real-ESRGAN untuk pembesaran (3x)

Langkah melipatgandakan gambar yang digambar (1024 x 1536) (3072 x 4608) adalah sebagai berikut. `partsgen/tools/upscale.py` akan menghubungi Real-ESRGAN.
Tidak diperlukan Photoshop.

## Apa yang sedang kamu lakukan?

1. Real-ESRGAN(`realesrgan-ncnn-vulkan`, model `realesrgan-x4plus-anime`) untuk melipatgandakannya.
2. Kecilkan hingga 3 kali ukurannya dengan Lanczos.
3. Untuk gambar dengan transparansi, perbesar warna dan opacity secara terpisah dan cocokkan. Isi warna piksel transparan dengan warna terdekat terlebih dahulu (sehingga warna hitam atau putih tidak luntur di tepinya).

Ukuran ubinnya adalah 128 (sehingga tetap berfungsi meskipun GPU memiliki memori lebih sedikit).

## Hal-hal yang harus dipersiapkan

- GPU yang mendukung Vulkan (juga berfungsi dengan GPU internal).
- `realesrgan-ncnn-vulkan` file dan model yang dapat dieksekusi.

### Ambil secara otomatis (disarankan)

"`bash
./.venv/Scripts/python -I partsgen/tools/pipeline.py install-upscaler      # ./.venv/bin/python untuk non-Windows
"`

- Sumber distribusi (GitHub)`xinntao/Real-ESRGAN` v0.2.5.0) untuk OS tersebut, centang checksum (SHA-256), dan centang hanya yang akan Anda gunakan (file yang dapat dieksekusi, DLL-nya, model). `realesrgan-x4plus-anime`) di lokasi folder kerja. `_tools/realesrgan-ncnn-vulkan`(standarnya adalah `%LOCALAPPDATA%\keshin2d_work\_tools\…`. (tidak ada di repositori).
- Checksum adalah nilai item yang diambil pada 24-11-2026. `partsgen/tools/upscale.py` Itu dicatat di Jika salah, hentikan tanpa menempatkannya (dalam hal ini, "Letakkan dengan tangan" di bawah).
- **Dikonfirmasi untuk Windows. Untuk macOS/Linux, saya sudah memeriksa isi zip dan checksumnya, tetapi tidak berhasil. **

### Tempatkan dengan tangan

Buat folder dengan format berikut.

"`text
realesrgan-ncnn-vulkan/
  realesrgan-ncnn-vulkan.exe      (di luar Windows: realesrgan-ncnn-vulkan)
  models/
    realesrgan-x4plus-anime.bin
    realesrgan-x4plus-anime.param
"`

Dimana mendapatkannya:<https://github.com/xinntao/Real-ESRGAN/releases>di v0.2.5.0 dari `realesrgan-ncnn-vulkan-20220424-<OS>.zip`.
memperluasnya `models/realesrgan-x4plus-anime.bin`·`.param` Jika tidak ada `upscale.py` Tapi tidak lagi tertulis "Tidak ditemukan", jadi saya mengambil modelnya secara terpisah dan menaruhnya di sana.
**Dikonfirmasi untuk Windows. Saya belum memeriksa OS lain. **

## Bagaimana cara mengetahui lokasi

`upscale.py` Cari dalam urutan berikut.

1. Variabel lingkungan `REALESRGAN_ROOT`
2. `partsgen/upscaler.json` dari `"root"`(`upscaler.example.json` Salin dan tulis ulang ke lokasi di PC Anda. Karena ini per PC, saya tidak bisa memasukkannya ke git. `.gitignore` selesai)
3. `partsgen/vendor/realesrgan-ncnn-vulkan`(Anda dapat meletakkannya di sini. `.gitignore` selesai)
4. Menentukan lokasi folder kerja `_tools/realesrgan-ncnn-vulkan`(`install-upscaler`)

Saat menempatkannya dengan tangan, gunakan jalur yang hanya berisi karakter alfanumerik (jalur yang berisi bahasa Jepang mungkin tidak dapat dibaca). Alat ini membuat file sementara selama perluasan di jalur yang hanya terdiri dari karakter alfanumerik.

Jika Anda meletakkannya, `./.venv/Scripts/python -I partsgen/tools/pipeline.py check` Pastikan baris "Real-ESRGAN:..." baik-baik saja (untuk sistem selain Windows)`./.venv/bin/python`).

## Cara menggunakan

"`bash
./.venv/Scripts/python -I partsgen/tools/upscale.py <gambar atau folder>...   # Tulis <nama>_3x.png di lokasi yang sama
./.venv/Scripts/python -I partsgen/tools/pipeline.py upscale <nama karakter>    # Kumpulkan gambar di folder kerja Anda
"`

Kurang lebih 1 setengah menit untuk 10 gambar (perkiraan di PC yang saya buat. Gambar dengan transparansi disimpulkan dua kali).

## Lisensi (tidak termasuk. Dapatkan sendiri)

Repositori ini tidak berisi file atau model Real-ESRGAN yang dapat dieksekusi. Barang yang diperoleh tunduk pada lisensi masing-masing.

| Hal | Penulis | Lisensi |
|---|---|---|
| Real-ESRGAN (model terlatih `realesrgan-x4plus-anime`) | Xintao Wang dkk. | BSD 3-Klausul |
| Real-ESRGAN-ncnn-vulkan (file yang dapat dieksekusi) | Xintao Wang dkk. | MIT |
| ncnn (perpustakaan inferensi yang digunakan oleh file yang dapat dieksekusi) | Tencent | BSD 3-Klausul |

- Jenis lisensi akan diubah untuk setiap repositori pada 20-11-2026. `LICENSE` Saya mengonfirmasi hal ini dengan membaca (Real-ESRGAN: "BSD 3-Clause License / Copyright (c) 2021, Xintao Wang", Real-ESRGAN-ncnn-vulkan: "The MIT License (MIT) / Copyright (c) 2021 Xintao Wang". Yang terakhir mencakup realsr-ncnn-vulkan asli (Hak Cipta (c) 2019 Bagian utama ncnn adalah BSD 3-Clause, dan bagian pihak ketiga yang disertakan adalah zlib, BSD 2-Clause, dan BSD 3-Clause).
- Semua jenis dapat didistribusikan kembali dengan pemberitahuan hak cipta dan pernyataan lisensi. Saat mendistribusikan file atau model yang dapat dieksekusi secara bersamaan, sertakan tiga pernyataan lisensi.
- Lisensi ini tidak mencakup gambar yang diperbesar itu sendiri.

## Saat mengubah metode pembesaran

- Dibandingkan gambar yang diperbesar di Photoshop, garis di Real-ESRGAN lebih jelas (detail rambut dan mata lebih jelas). Warna outline menjadi sedikit merah dan tipis. Garis merah tipis mungkin muncul di ujung bulu mata.
- Kondisi warna (`char.json`) ditempatkan sesuai dengan gambar metode pembesaran yang digunakan. Jika Anda mengubah metode pembesaran, ulangi konfirmasi pada langkah 4 (lembar konfirmasi mata).
