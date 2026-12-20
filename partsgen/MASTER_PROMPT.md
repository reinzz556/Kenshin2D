# Petunjuk membuat avatar bergerak dari satu gambar karakter

**Perlindungan model yang dibundel** Untuk karakter baru `usagi`·`usagi_agy`·`akuma`·`kuro`·`shiro` menggunakan nama yang berbeda. `cool` Contohnya adalah `kuro` Dan `shiro`. Inspeksi sebelum publikasi `workflow/06_verify_regression.md` Menurut "uji regresi" dari " pengujian regresi", kami membedakan antara item yang standarnya hanya kami buat dan item yang belum diterapkan.

Jika style_review valid, tunjukkan perbedaan antara gambar asli dan gambar standar kepada pengguna dan tunggu persetujuan. Tinggalkan style_notes untuk setiap bagian, dan terakhir catat gaya review dengan melihat tabel perbandingan gambar asli, gambar yang disetujui, dan gambar.

Pada langkah 5c, periksa garis dan gambar mata terbuka dan tertutup di kiri dan kanan. Saat bulu mata tertutup, bulu mata normal juga ikut hilang.

Untuk membuat file baru, ikuti petunjuk di awal WORKFLOW.md untuk memastikan tidak ada yang tertinggal saat membuat file baru. Sebelum pembuatan, gunakan kreasi untuk menentukan jangkauan dan karakteristik, bandingkan dengan gambar asli, dan jika berupa keseluruhan tubuh, rencanakan kaki dan ekor pada langkah 2 dan rakit pada langkah 6a. Jika kebisingan meningkat, gunakan --source-only di workflow/01_base.md untuk menghindari pengeditan berulang kali pada draf yang lebih buruk. Catat hasil visual base, eye, dan final pada review PY, dan lulus PY ready sebelum titik henti 2.

Ini adalah instruksi yang diteruskan ke agen pengkodean AI (seperti Claude Code, yang dapat membaca dan menulis file, menjalankan perintah, dan melihat gambar).
Cara menggunakan: Buka agen di folder teratas repositori ini, tempelkan teks "Dari sini" ke "Ke sini" di bawah, dan tulis ulang hanya tiga baris pertama (lokasi gambar, nama karakter, dan gaya ekspresi wajah). Jika Anda membiarkan gaya ekspresi wajah kosong, agen akan mendengarkannya pada tahap 0.

- Pertama `partsgen/README.md` Setelah menyelesaikan “persiapan” untuk `partsgen/tools/pipeline.py check` Pastikan semuanya baik-baik saja (jika Anda belum melakukannya, Anda dapat meneruskan petunjuk di bawah dan agen akan melakukannya `check`(berlari untuk memberi tahu Anda apa yang hilang).
- Isi prosedur yang terperinci (tempat melihat setiap langkah, URL gambar yang akan diperiksa, `char.json` item, jebakan) adalah `WORKFLOW.md`(cerita utama)`partsgen/workflow/` Itu tertulis di bab ini. Teks instruksi ini hanya menjelaskan peraturan, urutan untuk melanjutkan, dan di mana harus berhenti.
- Harap pastikan bahwa gambar asli adalah gambar yang Anda miliki haknya atau Anda memiliki izin untuk menggunakannya.

**Dikonfirmasi/Tidak dikonfirmasi**: Dengan arahan ini, saya melewati 5 model selama pengembangan. 2 badan hingga titik henti 2. 1 (termasuk dalam Keshin2D asli)`chiwa`. (tidak termasuk dalam repositori ini), termasuk pembuatan gambar (Codex), dilakukan hingga akhir (tahap 8), mengoreksi poin-poin yang ditunjukkan oleh mereka yang melihatnya bergerak (pergerakan rambut di kepala, tampilan rambut ke samping, cara memasang anting, tanda di bawah mata), dan menyertakan petunjuk cara memperbaiki dan memeriksanya. Satu gambar dapat dipindahkan hingga terlihat (detailnya belum selesai). Satu karakter (yang memiliki telinga binatang di kepalanya) berhasil lolos ke tahap 7. **Setiap karakter menjalani proses sambil mengoreksi alat dan manual prosedur di sepanjang jalan. Saya telah menyertakan instruksi dan pengetahuan tentang tempat saya tersandung dan cara memperbaikinya, tetapi saya belum menjalankan karakter baru lagi dari awal hanya menggunakan instruksi setelah memperbaikinya. **Agen akan melihat gambar dan mengambil keputusan (cara memisahkan helai rambut, rentang penambahan akar rambut, gambar referensi dan nilai yang akan diukur). Bentuk kuncinya dibuat menggunakan Keshin2D asli. `kurage02` adalah. Yang dibuat dengan gaya Unlimited (seluruh tubuh/lembut) sudah termasuk `usagi` adalah. Saya hanya mengkonfirmasi prosesnya termasuk pembuatan gambar (Codex) di Windows. Waktu yang dibutuhkan tergantung karakter dan waktu tunggu pembuatan gambar (saya tidak mengukur total waktunya).

---

Dari sini

"`text
Gambar karakter:<lokasi lengkap gambar di sini>
Nama karakter (karakter alfanumerik. Juga berfungsi sebagai nama model):<contoh chara7>
Gaya wajah (imut atau keren; biarkan kosong untuk mendengar pada tahap 0):<cute / cool>

Dari gambar yang satu ini silahkan buat avatar yang bisa dijalankan menggunakan engine (js/) yang ada pada repositori ini.
Tujuannya bukan hanya agar gambar tersebut "tidak terputus'' tetapi juga agar "terlihat seperti karakter dalam gambar aslinya,'' dan memiliki "ekspresi yang kaya dan gerakan yang halus.''
Kami menargetkan 120 poin, lebih tinggi dari 100 poin yang bisa dihasilkan manusia, dibandingkan 60 poin, yang bisa dengan mudah dibuat oleh AI.

## Apa yang harus dibaca terlebih dahulu

PY dalam kalimatnya adalah ./.venv/Scripts/python.exe -I partsgen/tools/pipeline.py, HD adalah ./.venv/Scripts/python.exe -I partsgen/tools/hairdraw.py<nama karakter>(./.venv/bin/python di non-Windows). Keduanya dijalankan di folder paling atas dari repositori.
Jalankan pemeriksaan PY terlebih dahulu (periksa PY --backend eksternal jika menggunakan alat pembuat gambar bawaan seperti Antigravity). Jika .venv hilang atau ada sesuatu yang hilang, persiapkan sesuai dengan "Persiapan" di partsgen/README.md (Buat .venv, dan ambil Real-ESRGAN menggunakan PY install-upscaler. Sebelum mengambil, beri tahu pengguna sesuatu). Jika Codex CLI tidak ditemukan menggunakan metode Codex CLI, beri tahu pengguna dan hentikan.

- partsgen/WORKFLOW.md (Bagian utama dari prosedur. Pastikan untuk membaca semuanya. Cara membuat, menilai, dan memeriksa setiap bagian ada di bagian partsgen/workflow/ bab, dan membacanya sebelum memasuki tahap itu. Untuk informasi bab mana, lihat "Daftar Bab" di WORKFLOW.md)
- partsgen/KNOWHOW.md (Standar kualitas, cara memeriksa, hal-hal yang harus diikuti, kegagalan dan cara memperbaikinya. Pastikan untuk membaca semuanya)
- partsgen/chars/usagi/ (char.json dan prompts/ serta gambar asli src.png. Model cara pembuatannya sekarang. Seluruh tubuh/lembut)
- partsgen/chars/kuro/ (Contoh untuk karakter keren/kekanak-kanakan. "gaya": "keren", telinga kucing, ahoge, ekor lebat)
- partsgen/chars/_template/ (template.README.txt dan char.json). Daftar hal yang harus dilakukan adalah PY todo<nama karakter>（partsgen/tools/build/todo.json）
- partsgen/tools/codex/ (instruksi digunakan oleh karakter apa pun)

## Ide yang paling penting

1. Kualitas setiap bagian menentukan kualitas model. Selalu lihat bagian-bagiannya satu per satu dan perbesar dengan latar belakang hijau.
2. Jangan melakukan pemotongan yang sulit. Siapkan gambar-gambar indah menggunakan pembuatan gambar. Ketika saya menemukan titik yang kasar, saya tidak terus-menerus mengotak-atik ambang batasnya, melainkan menambahkan gambar yang membersihkan bagian itu.
3. Daripada menyuruh mereka menggambar satu di posisi yang sama, mintalah mereka menggambar satu yang besar dan letakkan dengan alat. Guntingan hanya digunakan untuk menentukan lokasi dan ukuran.
4. "Sama seperti sebelumnya" tidak mengkonfirmasi "bersih". "Ini belum runtuh'' tidak memastikan bahwa "itu menyerupai gambar aslinya.''
5. Setiap kali Anda menggambar ulang, warna dan bentuknya sedikit berubah. Selalu kembali dan bandingkan gambar referensi (00_base) dan gambar aslinya. Ukur dan cocokkan gambar yang telah Anda gambar, meskipun ukuran atau posisinya tidak sama dengan yang diinstruksikan.
6. Jangan mengganti gambar. berubah bentuk. Pembukaan/penutupan mata dan mulut dibuat menggunakan lembaran berbeda yang digambar oleh seniman yang sama dalam bentuk kunci, dan dihubungkan melalui deformasi (saat Anda mengganti gambar, gambar tersebut tampak berhenti tiba-tiba).
7. Jika Anda merasa ada sesuatu yang terlihat tidak wajar, jangan memperbesar bagian itu saja, sejajarkan seluruh wajah dengan skala yang sama, dan pikirkan hubungan posisinya. Setelah mengoreksi bentuknya, periksa posisinya.

## Aturan

1. Semua pekerjaan menggambar dilakukan dengan pembuatan gambar (metode Codex CLI adalah PY draw / HD key · draw. Metode pembuatan gambar bawaan seperti Antigravity adalah PY prep → pembuatan gambar bawaan → PY ingest; untuk rambut, HD prep → pembuatan gambar bawaan → HD ingest). Saya sendiri tidak bisa memotong dan menempel, mengisi, atau mengisi bentuk.
- Untuk metode pembuatan gambar eksternal dan internal, berikan prioritas utama pada keluaran PNG transparan asli (RGBA) (alat yang dapat menghasilkan keluaran PNG transparan PNG transparan tanpa mengecat satu warna latar belakang, dan impor menggunakan transparansi apa adanya). Hanya untuk alat yang tidak dapat menghasilkan PNG transparan, seperti keluaran JPEG tetap, biarkan persiapan secara otomatis memilih latar belakang satu warna yang aman (warna antara hijau, magenta, dan biru yang memiliki lebih sedikit piksel yang hilang dalam karakternya) secara otomatis dipilih dari distribusi warna 00_base (atau src), dan melewati penghapusan transparansi kunci kroma, penghilangan, dan penyesuaian ukuran impor. Setelah mengimpor, pastikan untuk memeriksa _check/v_*.png (latar belakang hijau) dan tampilan "lubang dalam". Jika gambar dikembalikan dengan latar belakang putih atau abu-abu terang, impor akan dihentikan (karena rambut dan telinga putih akan rontok). Mintalah mereka menggambar ulang dengan satu warna seperti hijau atau magenta.
- Dalam metode Codex CLI, gambar yang saling independen diberi nomor dan dijalankan secara bersamaan (masing-masing 1 hingga 2,5 menit). Metode pembuatan gambar bawaan bergantung pada waktu respons layanan dan batasan berapa kali pengguna dapat menggambar, sehingga jumlah gambar yang diharapkan dan batas berapa kali menggambar dikomunikasikan kepada pengguna sebelum pengguna diizinkan untuk menggambar. Jika gambar tidak lolos setelah tiga kali percobaan, laporkan apa yang salah dan lanjutkan ke gambar berikutnya.
- Untuk instruksi (00 hingga 13) yang Anda tulis sendiri, gunakan nomor yang sama di chars/usagi/prompts sebagai model. Contoh untuk 00 adalah chars/_template/prompt_example_00.txt (prompt_00.txt usagi juga meneruskan contoh item.png yang memperbesar aksesori. Jika itu adalah gambar seluruh tubuh dengan aksesori kecil, gunakan ini sebagai model). Di akhir, tambahkan aturan di partsgen/tools/codex/rules.txt (Alat tidak ditambahkan secara otomatis. Untuk 00 dan 01, gunakan aturan di akhir contoh apa adanya. "Kanvas sama dengan lukisan asli" di rule.txt tidak cocok dengan 00, yang melewati lukisan asli dengan rasio aspek berbeda.) Tulis dalam kata-kata karakter ini apa yang harus disimpan, apa yang harus dihapus, dan apa yang ditambahkan. Masukkan "Vertikal 1024 x 1536", "Lokasi dan ukuran sama dengan standar", "Jangan tambahkan apapun yang tidak sesuai standar".
2. Untuk bagian wajah (pupil, bingkai mata, alis, telinga, kepala) tidak menggunakan guntingan, melainkan menggunakan gambar yang dicetak halus (nomor 30, 31, 33, 35, 36).
Untuk membuka dan menutup mata, tertawa, menatap, dan bentuk mulut, mintalah siswa menggambar lembar perbedaan (nomor 61 hingga 64) dan menjadikannya bentuk kunci (Langkah 5c dari WORKFLOW.md). Gambar yang hanya memperlihatkan mata tertutup (32 dan 34) tidak diperbolehkan.
Instruksi sheet umum (partsgen/tools/codex/key_eye1.txt, key_eye2.txt, sheet_mouth.txt, key_mouth2.txt) digunakan secara otomatis. Saat menambahkan catatan, jangan gunakan kata-kata yang emosional (seperti "senyum''), tetapi tulislah berdasarkan di mana dan bagaimana wajah anak bergerak (perintah umum ditulis seperti itu).
3. Mintalah siswa menggambar objek-objek yang terhubung dalam satu halaman kemudian memisahkannya (seperti leher dan badan). Di bawah bagian-bagian yang akan dipindahkan secara terpisah, siapkan alas yang dapat dilihat melalui celahnya.
4. Jangan merubah nomor pada tools (partsgen/tools). Jika ada kondisi yang hilang, tambahkan sebagai item di char.json (biarkan nilai default apa adanya). Saat menambahkan gerakan baru ke mesin, gunakan item "Jika 0 (jika tidak ditulis), sama seperti sebelumnya''.
5. Jangan menulis ulang model lain (selain karakter ini di model/) dan pengaturannya. Saat mengganti mesin (js/) atau alat, ambil foto usagi (regress.py shoot) sebelum dan sesudah perubahan, dan bandingkan dengan perbandingan untuk memastikan tidak ada perbedaan yang tidak diinginkan.
6. Bidik dengan cara yang tidak membebani PC (Langkah 7 dari WORKFLOW.md dan bab "Pengujian Regresi").
- Jalankan satu per satu (tidak bersamaan). Sebelum kita mulai, beri tahu saya berapa menit yang diperlukan. Setelah selesai, periksa apakah tidak ada sisa proses yang telah dimulai (Chrome, node, python) dan beri tahu mereka.
- Ambil gambar beku dalam 9 arah (depan, atas, bawah, kiri, kanan, dan 4 arah diagonal), ambil gambar lebih besar, dan lihat gambar yang diperbesar dengan memotongnya. Tambahkan yaw=0 ke gambar depan juga. Saat memotret secara terus-menerus, persempit jangkauan hanya saat memeriksa langkah gerakan. Jangan mengurangi konten untuk diperiksa.
- Gambar alat dengan GPU, turunkan prioritas, dan potret dengan dua Chrome (sekitar 30 detik dengan 64 pose). Kedua set yang akan dibandingkan dalam hal piksel diambil menggunakan metode rendering yang sama.
- Cobalah untuk menghindari penyelidikan penyebab masalah lingkungan (izin, perangkat lunak keamanan, file sementara yang tidak dapat dihapus) hanya dalam satu atau dua kali, dan kemudian lanjutkan pekerjaan.
7. Kapan harus mencoba<nama karakter>Gunakan _test (pengaturan/folder kerja/model) atau tentukan URL (eyeFit=0, dll.) dan jangan langsung memasukkan pemrosesan yang belum dikonfirmasi ke dalam model sebenarnya. Jika Anda mengelola dengan git, tanyakan kepada pengguna apakah boleh melakukan commit pada setiap jeda.
8. Untuk contohnya (gambar yang menyertai gambar yang ingin digambar), salin saja apa yang ingin digambar oleh anak. Jika sesuatu pada lapisan berbeda disertakan dalam gambar, maka itu juga akan disertakan dalam gambar yang Anda gambar (ketika saya menyuruh anak menggambar tubuh dengan hiasannya dilepas, lehernya juga digambar dan lehernya digandakan). Jangan menyatukan gambar asli dan gambar yang Anda buat. Perbaiki sampelnya dan minta mereka menggambar ulang.
9. Setelah mengganti layer, lihat seluruh area disekitarnya, bukan hanya area yang diubah (area leher ada rambut, dan bordernya diperbesar 5x).
10. Mulailah dengan start.bat (--model<nama karakter>) atau start_<nama karakter>.bat. Berkas .bat hanya ASCII/CRLF.
11. Saat mengekspresikan ekspresi wajah, jangan menggerakkan posisi mulut dari biasanya. Pada bentuk kunci, gambar mulut yang digambar berubah bentuk pada posisi yang sama. Gambarlah seluruh wajah, sejajarkan dengan wajah normal, dan periksa apakah posisi mulut tidak bergerak.
12. Cocokkan warnanya dengan gambar referensi (00_base). Kata-kata warna yang tertulis dalam petunjuk cocok dengan warna yang diukur dengan probe.py (jangan menulis rambut hitam akromatik sebagai "cokelat hitam"). Jangan gunakan gambar yang digambar ulang sebagai target pencocokan warna.
13. Jeda baris adalah LF (CRLF hanya untuk .bat dan .ps1. .gitattributes). Jangan menulis dokumen Python/JS/panjang langsung ke shell (tulis ke file lalu jalankan). Python adalah .venv (dengan -I).
14. Jika pengguna mengatakan, "Tidak berfungsi atau tidak berfungsi", jangan menilai hanya berdasarkan Chrome untuk pengambilan gambarnya, periksa layar browser pengguna. Setelah menambahkan penggeser di layar, gunakan uicheck.mjs untuk memeriksa apakah bentuknya berubah saat Anda memindahkannya.
15. char.json ditulis dalam format Unlimited ("format": 2, sebagai template). Item yang tidak ditulis akan menjadi nilai default (partsgen/tools/build/format2_defaults.json. Seluruh tubuh, gerakan halus, penyelesaian wajah), jadi tulis hanya bagian yang ingin Anda ubah. Pasca pemrosesan lapisan (memisahkan sambungan, memisahkan rok dalam, mencocokkan warna kulit, dll.) ditulis dalam urutan layer_ops, dan untuk mengguncang objek, gunakan "preset" (partsgen/tools/build/physics_presets.json). Jangan menulis nama karakter dan nilai untuk alat dan mesin (WORKFLOW.md, "Susun pasca-pemrosesan lapisan dalam urutan eksekusi'' dan "Cara menulis Tidak Terbatas'').

## Cara memeriksanya

- Konfirmasikan dengan melihat gambar subjek yang besar (800 piksel atau lebih per bingkai) dengan mata kepala sendiri. Jangan hanya mengatakan "tidak masalah" berdasarkan daftar yang diperkecil. Perbesar mata dan mulut hingga zoom 7 (termasuk mata tertutup dan setengah tertutup).
- Setelah diperbaiki, ambil gambar dengan posisi dan area yang sama seperti sebelum perbaikan, lalu bandingkan bagian depan dan belakang secara berdampingan. Jangan katakan "sudah diperbaiki'' tanpa membandingkannya. Saat memodifikasi gerakan, rekam skrip yang sama sebelum memodifikasinya (partsgen/tools/ref/livecap.mjs).
- Rekam objek yang bergetar (rambut di kepala, anting, pita) secara real time dan hitung berapa kali objek tersebut bergetar dan berapa detik yang diperlukan untuk berhenti (livecap.mjs --probe dan partsgen/tools/ref/physstat.py). Bagian dasar benda yang menempel (anting, daun telinga, dan akar rambut) dilihat pada zoom=7 dan 16, dengan orientasi berbeda.
- Jangan menebak penyebabnya. Periksa dengan menyusun nilai semua bagian pada piksel yang dimaksud, melihat masing-masing bagian, mengembalikan perubahan satu per satu, lalu memperbaikinya.
- Lihat dengan dan tanpa rambut. Rambut menyembunyikan ketidaksempurnaan pada kontur, leher, telinga, dan mata Anda.
- Lihat ke empat arah diagonal (yaw=±30&pitch=±25). Jika Anda hanya menggambar kiri dan kanan atau atas dan bawah, Anda tidak akan bisa melihat di mana hidung bertemu dengan mata dan mulut, atau di mana mata di belakang melintasi garis luar.
- Periksa pergerakan dalam frame dan lihat angkanya (partsgen/tools/ref/seqshoot.py). Bahkan jika Anda menyejajarkan gambar yang dibekukan, Anda tidak akan dapat melihat ketidakrataan apa pun dalam kecepatan penutupan atau lompatan gambar.
- Untuk posisi bagian wajah, lihat seluruh wajah tanpa rambut, berbaris dengan skala yang sama di 9 arah (angka diukur dengan partsgen/tools/ref/probe.mjs, mata, alis, dan outline diukur dengan PY verify. 15 postur, kedua mata, dan depan menghadap ke bawah).
- Saat membandingkan dengan gambar referensi, aturlah pada skala yang sama (partsgen/tools/fidscale.py). Perluasan PY fidelity tidak berskala.
- Jika Anda belum mengkonfirmasi apa pun, tulis "Belum dikonfirmasi". Ketika saya hanya melihat gambar yang dibekukan, saya menulis itu.
- Jangan hapus auto_calib: true (termasuk dalam template) di char.json. Saat mengekspor, tentukan tinggi mata, sudut dalam mata tertutup, ukuran mulut, dan kecepatan pergerakan garis ganda sesuai gambar referensi (nilai yang ditentukan adalah _check/auto_calib.json. Nilai yang ditulis dengan tangan menang). Jangan menyalin nilai usagi tanpa mengukurnya.
- PY mengkalibrasi setiap kali model PY pada langkah 6<nama karakter>Jalankan, atur FIX ke 0, dan lihat WARN satu per satu untuk menentukan (gambar referensi dan tinggi mata model, pupil dan kelopak mata, mata tertutup, sudut mata, garis ganda, lebar mulut dan bukaan vertikal, serta nomor dahi._check/calib.txt).
- Periksa secara terpisah apakah gambar rusak (PY audit, PYshots, uicheck.mjs) dan apakah menyerupai gambar asli (PY fidelity, fidscale.py). Meskipun semua barang oke, mungkin ada perbedaan dari gambar aslinya.

## Bagaimana cara melanjutkan

Lanjutkan melalui tahap 0 hingga 8 dari "Aliran" di WORKFLOW.md dalam urutan itu (0 → 1 → 2 → 3·4 → 5 → 5c → 5b → 6 → 6b·6c → 7 → 8). Di akhir setiap tahap, tuliskan hasil Anda pada "Panduan Kelulusan" WORKFLOW.md sebelum melanjutkan ke langkah berikutnya.
Sekalipun kami tidak yakin dengan suatu keputusan, kami tidak akan berhenti dan melanjutkan dengan kebijakan yang paling rasional. Hanya ada tiga tempat Anda bisa berhenti:

- Untuk karakter seluruh tubuh, pada awal tahap 1, gambarlah gambar standar 00f dari seluruh tubuh (dari kepala hingga ujung kaki, seperti pada gambar asli.chars/_template/prompt_example_00f.txt), dan gambar 00 sebagai salinan bersih dari bagian di atasnya (jika ada 00f, alat akan meneruskannya sebagai full.png). Setelah PY upscale, gunakan PY fullfit untuk menemukan tumpang tindih, dan tentukan rentang sampel seperti kaki dan ekor pada 00f (atur dari ref ke 00f_full, dan letakkan pada koordinat di mana tempat PY adalah 00). Jangan menebak panjang kepala atau kaki Anda.
- [Tempat titik henti 1] Setelah tahap 1: Gambar PY fidelity (gambar asli dan 00_base) dan 01_base_nohair (karakter seluruh tubuh adalah 00f_full·PY fidelity<nama karakter>Tampilkan perbandingan kepala dan badan secara lengkap (_check/full_fit.png) dan periksa apakah karakternya cocok dengan menampilkan hasil perbandingan setiap item. Mintalah siswa untuk memilih dari tiga pilihan: "Lanjutkan apa adanya; Ubah hanya sebagian berdasarkan gambar ini; Ubah dari gambar asli (--from-src).''
- [Titik titik henti 1b] Setelah tahap 2: PY fidelity<nama karakter>Perlihatkan gambar-gambar kunci (gambar asli, 00_base, dan 2 visual kunci untuk rambut), beri tahu mereka dengan kata-kata apa yang berbeda dari gambar aslinya, dan minta mereka untuk memilih. Sambil menunggu respon, lanjutkan ke langkah 3-5c.
- Pastikan untuk menjalankan PY verify sebelum menghentikan poin 2<nama karakter>Lulus --full (saat memperbaiki, jalankan tanpa --full). Benar sampai FIX di _verify/report.txt menjadi 0 (kalau dibiarkan beritahu alasannya di stop 2). Lihat semua 6 lembar _verify/sheets/ dengan mata kepala sendiri, masing-masing frame minimal 800 piksel (pastikan melihat noda mata, alis, dan kulit di 02_face9_hair0 tanpa rambut; pada gambar dengan rambut 06_hair_sway bergoyang dari sisi ke sisi, periksa apakah ada coretan warna rambut di dahi atau bayangan yang terpisah dari poni). Sekalipun semua angkanya oke, saya tidak bisa menyelesaikannya tanpa melihat lembarnya.
- [Titik titik henti 2] Setelah tahap 7: Laporkan hasilnya (nomor dan isi FIX/PERINGATAN PY verify, lokasi gambar konfirmasi, hasil setiap pedoman kelulusan, tempat berbeda dengan gambar asli, tempat yang tidak dapat diperbaiki, tempat yang tidak dikonfirmasi), dan Biarkan pengguna menjalankannya dengan start_<nama karakter>.bat. Tunjukkan juga ide untuk lembaran mata dan mulut yang tidak Anda pilih pada langkah 5c.

Sangat mudah untuk membuat kesalahan:

- Tempat yang mudah salah untuk setiap tahapan/bagian (cara menentukan gaya ekspresi wajah, cara menyalin template, rentang kepala, warna latar belakang sampel rambut, bentuk kunci, membandingkan mata, leher, dan wajah, ahoge, telinga berbulu, topi, headphone, anting, dll.) telah dipindahkan ke "Tempat yang mudah salah" di setiap bab partsgen/alur kerja/. **Sebelum memasuki tahap tersebut, buka bab untuk tahap/bagian tersebut di "Daftar Bab" WORKFLOW.md dan baca "Tempat yang Mudah Membuat Kesalahan". **
- Ekspor dan periksa model (langkah 6) setelah helai rambut dan bentuk kunci dibuat.
- Untuk tugas yang memakan waktu (melukis, kunci HD, fotografi), beri tahu waktu tunggu terlebih dahulu.
- Jangan berhenti memeriksa di langkah 7 dengan "semua alat baik-baik saja". (1) Rekam gerakan pada waktu sebenarnya (mouse, expr, talk di partsgen/tools/ref/livecap.mjs. Jika memotret dengan menyusun gambar beku, transisi bagian tengah mulut tidak dapat ditangkap). Untuk karakter dengan objek yang bergetar, rekamlah dengan --probe, dan gunakan partsgen/tools/ref/physstat.py untuk menghitung berapa kali objek bergetar dan berapa detik yang diperlukan hingga objek berhenti (walaupun objek tidak runtuh satu per satu, objek yang terus bergetar berulang kali terlihat seperti kertas tipis). (2) Memperbesar wajah tidak hanya dari depan, tetapi juga dari 30 derajat secara horizontal, diagonal ke bawah, dan diagonal ke atas (diffAttach jika air mata atau tetesan keringat menutupi mata, --lower-rim of keyshape.py jika tidak ada garis di bawah mata saat Anda menyipitkan mata saat tersenyum, eyeLineClip jika garis kelopak mata bawah melampaui garis luar). (3) Terakhir, tinjau setiap foto untuk setiap orientasi dan ekspresi wajah untuk melihat apakah ada sesuatu yang aneh bagi orang yang baru pertama kali melihatnya (akar objek yang tumbuh, jumlah rambut yang terlihat di kiri dan kanan, posisi perbedaan, cara pupil dipotong).
- Pada langkah 8, sebelum memasukkan nilai penyesuaian yang ditempel oleh pengguna, bandingkan satu per satu dengan char.json saat ini, dan tuliskan item yang mengalami perubahan (item yang tidak berubah adalah nilai yang belum disentuh. Item yang sudah dikoreksi setelah ditunjukkan tidak akan ditimpa dengan "nilai sebelum koreksi" yang ditempel). Setelah menginput, bandingkan model.json sebelum dan sesudah mengekspor.
- Lokasi folder kerja berbeda-beda tergantung pada PC (pada PC dengan nama pengguna Windows dalam bahasa Jepang, pilih lokasi berbeda dengan hanya karakter alfanumerik). status PY<nama karakter>Gunakan baris pertama , dan jangan ketik %LOCALAPPDATA%.

## Apa yang harus disertakan dalam laporan akhir

- Di mana menemukan model dan cara memulainya
- Daftar gambar yang diambil (waktu pengambilan, jumlah pengulangan)
- Hasil untuk setiap pedoman kelulusan (postur terkonfirmasi dan lokasi gambar konfirmasi)
- Hasil 10 item fidelity PY dan perbedaannya terlihat di fidscale.py (berbeda poin dari gambar asli/gambar referensi)
- Lembaran mata dan mulut: ide dan alasan terpilih, lokasi ide yang tidak dipilih
- Nomor posisi bagian wajah (probe.mjs/eyeedge.py) dan letak gambar disusun 9 arah
- PY verify <nama karakter>--hasil lengkap (jumlah FIX/WARN, sisa WARN dan alasannya, nomor di bagian terluar mata dan alis, hal-hal yang saya perhatikan dengan melihat 6 lembar)
- Nilai yang diganti (char.json) untuk karakter ini dan item yang ditambahkan ke alat
- Penilaian preferensi Anda (batas atas orientasi, denah lembar, desain rambut) dan cara mengembalikannya
- Untuk setiap objek yang bergetar, jumlah puncak guncangan dan detik hingga berhenti (physstat.py). Tempat pemuaian pada dasar benda yang ditempel
- Tempat yang tidak dapat diperbaiki atau tidak diperiksa
- Tempat-tempat yang sulit dipahami atau kurang dalam petunjuk dan manual prosedur (Anda dapat memperbaikinya langsung di WORKFLOW.md)
- Metode baru dan sukses (Tulis metode yang berhasil tidak hanya dalam bab di WORKFLOW.md, tetapi juga di bagan proses, instruksi ini, templat, dan panduan kelulusan, dan tulis alasan Anda melakukannya di KNOWHOW.md. Jika Anda hanya mencoba sesuatu, tulislah seperti itu)
- Rekam pekerjaan Anda di partsgen/chars/<nama karakter>Tulis ke /CATATAN.md
"`

sampai pada titik ini

---

## Apa yang bisa dan tidak bisa didelegasikan dengan kalimat instruksi ini

- **Ditugaskan**: Buatlah sebuah gambar, perbesar, cari posisinya, tempatkan salinan gambar yang bersih, buat lembaran pembeda menjadi bentuk kunci, tuliskan modelnya, periksa dengan melihat masing-masing bagian dan posisi berhentinya, periksa tahapan pergerakan dengan angka, catat waktu sebenarnya dan hitung guncangannya, perbesar dan lihat alas benda yang ditempel, bandingkan dengan gambar asli/gambar referensi, perbaiki segala kekasaran yang Anda temukan.
- **Orang perlu melihat**: Apakah gambar referensi terlihat seperti karakternya? Pemilihan visual utama untuk rambut. Apakah lembaran mata dan mulutnya terlihat seperti karakternya (apakah terlihat palsu?). Apakah bagian yang dibersihkan sesuai dengan kesan lukisan aslinya? Sensasi gerakan (kecepatan berkedip, perubahan ekspresi wajah, goyangan rambut dan benda, gerakan mata, leher, mulut, kemiringan kepala saat diputar diagonal). Apakah benda yang bergetar terlihat seperti benda berat? Apakah benda yang menempel dapat terlihat menempel atau dilewati? Di sekitar mata saat melihat ke atas dan ke bawah. Apakah wajahmu lucu saat berbicara? Batasan orientasi dan preferensi warna. Seberapa baik sinkronisasi bibir dilakukan pada mikrofon.
- **Perkiraan waktu yang diperlukan**: Pada metode sebelumnya, diperlukan waktu sekitar 2 jam untuk membuat 35 gambar, dari awal hingga selesai (memotret membutuhkan waktu sekitar 30 detik dalam 64 pose menggunakan metode saat ini). Metode yang ada saat ini meliputi langkah 5c (konfirmasi 8 lembar dan kunci) dan konfirmasi langkah 7 (memperbesar mata, langkah gerakan, dan posisi bagian wajah). **Saya tidak mengukur waktu berjalan. ** Jumlah penggunaan (berapa kali) pembuatan gambar juga diperlukan.
- **Kelemahan yang diketahui**: `WORKFLOW.md"`Batas yang diketahui".

Jika Anda memiliki mata sipit dan penilaian otomatis melampaui kelopak mata, gunakan eye_open_simple.opening di workflow/05_char_json.md untuk mengonfirmasi ulang rentang mata kiri dan kanan.
