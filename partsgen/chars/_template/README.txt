Titik awal untuk karakter baru. Salin folder ini ke chars/<キャラ名>/ dan gunakan (nama karakter alfanumerik. Bisa juga nama model).

Nama yang dibundel usagi / usagi_agy / akuma / kuro / shiro tidak digunakan untuk karakter baru. Contoh keren adalah kuro dan shiro.

Untuk membuat file baru, ikuti petunjuk di awal WORKFLOW.md untuk memastikan tidak ada yang tertinggal saat membuat file baru. Sebelum pembuatan, gunakan kreasi untuk menentukan jangkauan dan karakteristik, bandingkan dengan gambar asli, dan jika berupa keseluruhan tubuh, rencanakan kaki dan ekor pada langkah 2 dan rakit pada langkah 6a. Jika kebisingan meningkat, gunakan --source-only di workflow/01_base.md untuk menghindari pengeditan berulang kali pada draf yang lebih buruk. Catat hasil visual base, eye, dan final pada review PY, dan lulus PY siap sebelum stop point 2.
Item yang akan diganti dan tahap apa ditentukan oleh pipeline.py todo <キャラ名> (daftarnya ada di partsgen/tools/build/todo.json. Sebelumnya ditulis dalam _todo di char.json).

prompts/ (tidak ada dalam folder ini. Buat dan tulis chars/<キャラ名>/prompts/):
- Hal-hal yang perlu ditulis sendiri: prompt_00, 01, 03, 03b, 04, 11 (05, 12, 13 untuk beberapa karakter. 00f untuk semua karakter), hair_key.txt.
Dengan menggunakan nama yang sama seperti chars/usagi/prompts dan chars/akuma/prompts, tuliskan kata-kata untuk gaya rambut, pakaian, dan dekorasi karakter ini (Bab ``Nomor Gambar'' dan ``Rambut'' di WORKFLOW.md).
- Contoh prompt_00f (gambar asli → gambar referensi seluruh tubuh. Minimal modifikasi gambar asli. Kerutan dan bayangan kepala, pose, dan pakaian tetap seperti gambar asli) ada prompt_example_00f.txt di folder ini.
Jika gambar asli bukan 2:3, alat akan meneruskan contoh gambar asli yang ditempatkan di tengah 2:3 sebagai src.png tanpa mengecilkannya (berhenti dengan "full_pad": false di char.json).
- Contoh prompt_00 (satu gambar asli → gambar referensi depan) adalah prompt_example_00.txt (aslinya dari kurage02 Keshin2D) di folder ini.
Saat Anda menggambar 00f, tambahkan paragraf "full.png" di dalamnya (buat bagian di atas 00f besar dan bersih tanpa mengubah proporsinya).
prompt_00.txt usagi juga meneruskan sampel item kecil yang diperbesar (items.png) (job_inputs di char.json). Jika Anda ingin foto seluruh tubuh dengan aksesoris kecil, gunakan ini sebagai model.
- Untuk hair_key.txt, tulis nama penyimpanan sebagai {OUT}.png (alat akan menggantikan key_1 dan key_2).
- Item yang tidak perlu ditulis: Untuk item 21 hingga 36 (perbedaan bagian wajah/ekspresi) dan 61 hingga 68 (lembaran berbentuk kunci), instruksi umum dari partsgen/tools/codex digunakan secara otomatis.
Tempatkan prompt_<番号>.txt dengan nomor yang sama hanya ketika menambahkan keadaan khusus karakter (penutup mata, telinga berbulu, tanda wajah, dll.) (ini menjadi prioritas).
- Contoh benda berayun, dekorasi, pakaian seluruh tubuh dan kaki (40 ke atas) ada di chars/usagi/prompts/prompt_42-58 (dibaca dikombinasikan dengan extras.jobs di char.json).
Contoh telinga hewan (chemo ear) di kepala adalah prompt_example_kemomimi.txt di folder ini (``Kemo ear'' di bab ``Shaking Objects'' di WORKFLOW.md).
- Saat menggunakan pembuatan gambar eksternal atau bawaan (metode yang tidak menggunakan Codex CLI), pipeline.py prep / hairdraw.py prep secara otomatis menambahkan instruksi ``Prioritas PNG Transparan/penggantian latar belakang satu warna untuk alat yang tidak bisa transparan'' di akhir teks instruksi (bahkan jika warna selain hijau dipilih, misalnya untuk karakter hijau, instruksi untuk membaca #00FF00 di atas akan ditambahkan).

Formatnya Tidak Terbatas ("format": 2). Item yang tidak ditulis akan menjadi nilai awal partsgen/tools/build/format2_defaults.json (seluruh tubuh, gerakan halus, dan penyelesaian wajah ditentukan oleh usagi).
Tulis hanya bagian yang ingin Anda ubah (item yang tidak terpakai adalah null). Pemrosesan pasca lapisan adalah layer_ops, dan objek gemetar adalah "preset" (t09 hingga t12 di todo.json. "Cara menulis Tidak Terbatas" di WORKFLOW.md).

Isinya adalah metode saat ini (sama seperti kurage02 Keshin2D asli. Mata dan mulutnya berbentuk seperti kunci, dan batas atas orientasinya lebar):
- tune: batas atas orientasi 30, 16, 28, 25, lash, browBounce, faceFit,mouthFit, eyeFit, headTilt, faceDown adalah 1
  - params.browShow、browAmp、lashOver 0、lidShadow
- 61 hingga 68 pekerjaan ekstra (lembar berbentuk kunci. Kotak rentang adalah nilai kurage02, jadi pastikan untuk menggantinya di langkah 5c)
- rambut (metode layering.nilai akuma; kotak belakang dan ukuran diganti pada tahap 2, lapisan, tengah_x, dll diganti pada tahap 5b)
Nilainya disalin dari char.json asli kurage02 Keshin2D (tidak termasuk dalam repositori ini). Menggunakan template ini dan MASTER_PROMPT.md, saya menggunakan 5 model selama pengembangan (sejauh yang saya bisa konfirmasi, awal dari MASTER_PROMPT.md).

Pada langkah 5c, periksa garis dan gambar mata terbuka dan tertutup di kiri dan kanan. Saat bulu mata tertutup, bulu mata normal juga ikut hilang.

style_review valid. Tuliskan ciri-ciri garis, warna, dan bayangan pada bagian umum style_notes, lalu catat gaya ulasan dengan melihat tabel perbandingan. Lihat workflow/05_char_json.md untuk pengaturan.

Jika kulit atau garis ganda tercampur saat menentukan bagian putih mata, Anda dapat menentukan urutan titik di sekitar bukaan mata untuk setiap L dan R di eye_open_simple.opening. Setiap titik adalah bilangan bulat [x,y] dari kiri atas eyeL.box/eyeR.box. R diukur setelah pembalikan horizontal. Sisi yang tidak ditentukan akan ditentukan secara otomatis. Setelah wajah PY, bandingkan gambar dan area asli dengan eye/eyeL_mask.png dan eye/eyeR_mask.png.
