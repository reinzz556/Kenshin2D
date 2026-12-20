# Ikut mengembangkan / Contributing

> English follows the Indonesian.

Laporan masalah dan usulan perbaikan sangat diterima. Karena proyek ini dibuat oleh perorangan, balasan dan penggabungan dilakukan sejauh mampu.

## Issue

- Tulis masalah, konsultasi membuat karakter, atau permintaan lewat [templat Issue](https://github.com/sa2kiryo/Keshin2D-Unlimited/issues/new/choose) (hal yang perlu ditulis ada di [SUPPORT.md](SUPPORT.md)).
- Jangan menulis kerentanan di Issue publik; laporkan dengan cara di [SECURITY.md](SECURITY.md).

## Pull Request

Untuk perubahan besar, bahas dulu di Issue. Perbaikan kecil (salah ketik, perbaikan dokumen, perbaikan bug yang jelas) boleh langsung dikirim.

Yang perlu dicek sebelum mengirim:

- `python tools/check_repo.py` lolos semua pemeriksaan (kelengkapan file, JSON, tautan, dll. Cukup pustaka standar).
- Kalau viewer atau mesin (`index.html`, `js/`) diubah, `node partsgen/tools/uicheck.mjs usagi <folder keluaran>` semuanya ok (perlu Node.js 22 atau lebih baru dan Chrome atau Edge. Kamera memakai kamera palsu uji Chrome, jadi bisa dicek di PC tanpa kamera).
- Kalau gerakan mesin diubah, gambar Kelinci bawaan sebelum dan sesudah perubahan lalu bandingkan, untuk memastikan tampilannya tidak berubah selain di bagian yang dimaksud (`shoot` dan `compare` di `partsgen/tools/regress.py`. Rincian di "Regresi" pada `partsgen/WORKFLOW.md`). **Nama dan nilai khusus karakter tidak ditulis di mesin atau alat, tetapi di pengaturan model (`char.json`).**
- Jangan mengubah isi `vendor/` (file pihak ketiga yang dibundel. Checksum tidak cocok lagi).
- Kalau dokumen diubah, selaraskan `README.md` dan `README.en.md`. Kalau kesulitan bahasa Inggris, mengirim dengan bahasa Indonesia saja juga boleh.

Aturan rinci dan jebakannya ada di [AGENTS.md](../AGENTS.md). Perubahan alat pembuat karakter (`partsgen/tools/`) dicek oleh pembuatnya dengan mengekspor ulang model bawaan (perlu gambar asli dan gambar hasil pembuatan).

## Tentang model dan gambar

- **Pull Request yang menambah karakter (model) baru tidak diterima.** Nikmati karakter sendiri di komputer sendiri atau di repositori sendiri.
- **Pull Request yang mengubah gambar model bawaan (Kelinci) juga tidak diterima.**
- Tangkapan layar untuk menjelaskan masalah boleh dilampirkan. Jangan sertakan karakter orang lain atau gambar yang belum jelas boleh dibagikan.

## Lisensi

Kode, skrip, dan dokumen yang Anda kirim dipublikasikan dengan [MIT License](../LICENSE) yang sama dengan repositori ini.

---

## English

Bug reports and suggestions are welcome. This is a personal project, so replies and merges are best-effort.

### Issues

- Use the [issue templates](https://github.com/sa2kiryo/Keshin2D-Unlimited/issues/new/choose) for bugs, character-creation questions and feature requests ([SUPPORT.md](SUPPORT.md) lists what to include).
- Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md), not in public issues.

### Pull requests

Please open an issue first for larger changes. Small fixes (typos, documentation, obvious bugs) can be sent directly.

Before sending:

- `python tools/check_repo.py` passes every check (file layout, JSON, links; standard library only).
- If you changed the viewer or the engine (`index.html`, `js/`), `node partsgen/tools/uicheck.mjs usagi <output folder>` reports all ok (needs Node.js 22+ and Chrome or Edge; the camera checks use Chrome's fake test camera, so no camera is needed).
- If you changed how the engine moves things, shoot the bundled usagi before and after and compare them (`shoot` and `compare` in `partsgen/tools/regress.py`). **Character-specific names and values go in the model settings (`char.json`), not in the engine or the tools.**
- Nothing under `vendor/` is changed (bundled third-party files with checksums).
- Documentation changes keep `README.md` and `README.en.md` in step. If you cannot write Indonesian or Japanese, English only is fine.

Detailed rules and pitfalls are in [AGENTS.md](../AGENTS.md) (Japanese). Changes to the character tools in `partsgen/tools/` are verified by the author, who re-exports the bundled models (that needs the source images, which are not in the repository).

### Models and images

- **Pull requests that add new characters (models) are not accepted.** Enjoy your own characters locally or in your own repository.
- **Pull requests that change the artwork of the bundled model (usagi) are not accepted either.**
- Screenshots that explain a bug are fine. Do not include other people's characters or images you may not share.

### License

Code, scripts and documents you contribute are published under the same [MIT License](../LICENSE) as this repository.
