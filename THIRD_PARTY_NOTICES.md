# Barang pihak ketiga yang dipakai / Third-Party Notices

Program di repositori ini selain yang disebut di bawah memakai MIT License ([LICENSE](LICENSE)). Hak cipta [Keshin2D](https://github.com/rotejin/Keshin2D) asli (karya rotejin. MIT License) tetap ada di LICENSE. Gambar usagi, usagi_agy, akuma, kuro, dan shiro bawaan (gambar di `models/usagi/` · `models/akuma/` · `models/kuro/` · `models/shiro/` · `models/usagi_agy/`, `partsgen/chars/usagi/src.png` · `partsgen/chars/akuma/src.png` · `partsgen/chars/kuro/src.png` · `partsgen/chars/shiro/src.png`, dan gambar di `docs/images/`) adalah karya Kakko dengan syarat sendiri, terpisah dari MIT (bagian "Lisensi" di README).

## Barang yang ada di repositori ini

### PuruPuru PNGTuber (PuruPuru PNGTuber / 瞳のぷるん)

- Asal: https://github.com/rotejin/PuruPuruPNGTuber (Copyright 2026 masa)
- Lisensi: Apache License 2.0 (teks lengkap di [LICENSES/Apache-2.0.txt](LICENSES/Apache-2.0.txt))
- Bagian yang dipakai:
  - "Pantulan mata" (kurva waktu memanjang-menyusut setelah kedipan, selisih mata kiri-kanan, kilau basah) di `js/sway.js`. Rumus dan konstanta `app.js` asli (ide `computeBounceXY` · `updateHighlightPulse` · `tearLensWarpPoint`) ditulis ulang untuk mesin ini.
  - Waktu dan proporsi kedipan otomatis di `js/input/auto.js` (`blinkEventSteps` asli).
  - Tidak memakai gambar.

### MediaPipe Tasks Vision (pelacakan wajah, tubuh, dan tangan webcam)

- Penyedia: Google (https://github.com/google-ai-edge/mediapipe)
- Lisensi: Apache License 2.0 (teks lengkap di [LICENSES/Apache-2.0.txt](LICENSES/Apache-2.0.txt). `"license": "Apache-2.0"` di `package.json` distribusinya)
- Yang dibundel (`vendor/mediapipe/`. Tidak diubah. Checksum di `vendor/mediapipe/SHASUMS256.txt`):
  - `tasks-vision/0.10.14/`: `vision_bundle.mjs` (dan `.map`) serta `wasm/` dari `@mediapipe/tasks-vision@0.10.14` di npm
  - `face_landmarker/float16/1/face_landmarker.task`: https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task
  - `pose_landmarker_lite/float16/1/pose_landmarker_lite.task`: https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task
  - `hand_landmarker/float16/1/hand_landmarker.task`: https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task
- Dimuat hanya saat "Kamera" ditekan di layar (model tubuh dan tangan hanya saat "Tubuh" dan "Tangan" dinyalakan di panel). Pelacakan dilakukan di dalam browser; video kamera tidak dikirim.

## Merek dagang / Trademarks

Di dokumen disebut nama produk lain (Live2D · Photoshop · OBS, dll.) untuk penjelasan. Masing-masing adalah merek dagang atau merek dagang terdaftar pemiliknya, dan proyek ini tidak berhubungan dengan pemilik mana pun.

## Barang yang dipakai alat pembuat karakter (tidak dibundel)

Unduh sendiri dan pakai sesuai lisensi dan ketentuan masing-masing.

| Barang | Kegunaan | Pengambilan · lisensi |
|---|---|---|
| Codex CLI (OpenAI) | Membuat gambar | Mengikuti ketentuan penggunaan OpenAI |
| Real-ESRGAN (`realesrgan-ncnn-vulkan` dan model `realesrgan-x4plus-anime`) | Memperbesar gambar | [partsgen/UPSCALER.md](partsgen/UPSCALER.md) (`pipeline.py install-upscaler` mengambilnya dari situs distribusinya ke PC pengguna. Tidak ada di repositori ini) |
| NumPy · OpenCV (`opencv-python`) · Pillow | Memproses gambar | Dipasang dengan `pip` (lisensi BSD · Apache 2.0 · MIT-CMU) |
| Node.js, Google Chrome / Microsoft Edge | Pengambilan gambar pemeriksaan | Dari masing-masing penyedia |
