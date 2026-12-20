# Buat karakter baru (partsgen)

Dari satu gambar karakter, Anda dapat membuat model yang dapat dipindahkan menggunakan Keshin2D (`models/<nama karakter>/`) alat dan petunjuk pembuatannya.

Minta generator gambar (Codex CLI atau agen dengan pembuatan gambar bawaan seperti Antigravity) menggambar gambar yang rapi untuk setiap bagian. Gambar yang akan digambar antara lain gambar baku, gambar tanpa rambut, sejumput rambut, dan lembar pembeda mata dan mulut.
Gunting menggunakan alat yang disertakan, sejajarkan, buat menjadi bentuk kunci (mata dan mulut berubah bentuk), dan ekspor sebagai model.
Karena jumlah tugasnya banyak (40 hingga 50 gambar harus digambar, dan lusinan gambar konfirmasi), kami meminta agen pengkodean AI untuk menulis instruksi (`MASTER_PROMPT.md`) diperlukan untuk melanjutkan.

| Dokumen | Isi |
|---|---|
| Dokumen ini | Apa yang dibutuhkan, persiapan, alur, dan apa yang diputuskan orang |
| `MASTER_PROMPT.md`| Instruksi untuk diberikan kepada agen |
| `WORKFLOW.md`| Langkah-langkah utama (persiapan, bagan proses (tahapan 0 sampai 8), titik titik henti, daftar bab) |
| `workflow/`| Bab 8 tentang cara membuat, menilai, dan memeriksa setiap bagian (`01_base·04b_fullbody`·`02_hair_layers`·`03_eye_mouth_keys`·`04_physics_props`·`05_char_json`·`06_verify_regression`·`07_external_backend`). Di akhir setiap bab terdapat tabel gejala → penyebab → pengobatan |
| `KNOWHOW.md`| Standar mutu, metode konfirmasi, kegagalan dan cara memperbaikinya |
| `UPSCALER.md`| Mempersiapkan Real-ESRGAN untuk pembesaran |
| `chars/usagi/`| Menyiapkan karakter model (seluruh tubuh/lembut) (`char.json`)·Teks instruksi untuk pembuatan gambar (`prompts/`)·Gambar asli (`src.png`) |
| `chars/akuma/`·`chars/kuro/`| Pengaturan, instruksi, dan gambar asli dari dua figur yang disertakan (Akuma: seluruh tubuh dengan tambahan kaki, kombinasi otomatis; Kuro: ekspresi keren, ekor lebat) |
| `chars/shiro/`·`chars/usagi_agy/`| Model seluruh tubuh Shiro keren. kelinci v2 adalah `chars/usagi/src.png` Edisi terpisah untuk dibagikan |
| `chars/_template/`| Titik awal untuk karakter baru |

## Apa yang Anda butuhkan

| Hal | Kegunaan | Memperoleh |
|---|---|---|
| Python 3.10 atau lebih tinggi | Ekstrak/Ekspor |<https://www.python.org/downloads/>(Dikonfirmasi pada 3.10 dan 3.12) |
| Node.js 22 atau lebih tinggi | Pemotretan konfirmasi (menjalankan browser tanpa kepala) |<https://nodejs.org/> |
| Google Chrome atau Microsoft Edge | Ambil gambar untuk mengonfirmasi dan gerakkan layar untuk melihat | Jika Anda tidak dapat menemukannya, gunakan variabel lingkungan `AVATAR_CHROME` Tentukan file yang dapat dieksekusi |
| Codex CLI (yang dapat menghasilkan gambar) | Menggambar (metode Codex) | "Dua sistem pembuatan gambar (Codex CLI / pembuatan gambar bawaan)" di bawah |
| Real-ESRGAN(`realesrgan-ncnn-vulkan`) | Perbesar gambar 3 kali | Perintah "Siapkan" di bawah ini akan mengambilnya secara otomatis (kira-kira 50MB). Diperlukan GPU yang mendukung Vulkan. Secara terperinci `UPSCALER.md` |
| Agen pengkodean AI | Mengizinkan pekerjaan dilanjutkan | Hal-hal yang dapat membaca dan menulis file, menjalankan perintah, dan melihat gambar (Claude Code, Antigravity, dll.) |

**Alat dibuat dan diuji menggunakan Windows. ** Tidak dikonfirmasi pada OS lain.

### Dua sistem pembuatan gambar (Codex CLI / pembuatan gambar bawaan)

Tahap menggambar dapat dilakukan dengan salah satu dari dua cara berikut (alat yang sama digunakan untuk memperbesar, memotong, membentuk kunci, mengekspor model, dan memverifikasi).

1. **Metode Codex CLI (Claude Code + Codex, dll.)**
- Masukkan Kodeks OpenAI dan masuk (Anda memerlukan kontrak OpenAI untuk menggunakannya, dan biaya penggunaan akan tergantung pada jumlah gambar).
   - `pipeline.py draw`·`hairdraw.py key` / `draw` Tetapi `codex exec` Ajaklah mereka untuk membuat gambar.
- Pada saat pembuatan (November 2026), yang berfungsi adalah **yang disertakan dengan aplikasi Windows Codex. `codex.exe`**(`%LOCALAPPDATA%\OpenAI\Codex\bin\<ハッシュ>\codex.exe`. Alat ini akan mencari secara otomatis). Versi diinstal dengan npm dan `~/.local/bin` Pembuatan gambar tidak berfungsi pada versi ini (ini mungkin berbeda tergantung pada versi Codex). Saya belum memastikan apakah bisa digambar di MacOS/Linux.
- Saat menggunakan Codex dari lokasi lain, atur variabel lingkungan `CODEX_EXE` Tentukan file yang dapat dieksekusi.
   - `pipeline.py check` Apakah Codex dapat memulai (`codex --version`). **Kemampuan menggunakan pembuatan gambar bergantung pada tahap awal menggambar (tahap 1). `draw … 00`). **Jika tidak bisa menggambar dan berhenti, silahkan buka folder kerja. `_jobs/j00/out.txt` Lihat (Catatan Codex).
2. **Metode pembuatan gambar eksternal/bawaan (bila tidak menggunakan Codex CLI, seperti Antigravity)**
- Periksa persiapannya `pipeline.py check --backend external`(Juga berfungsi dengan baik tanpa Codex CLI).
- Saat meminta siswa menggambar, `draw` alih-alih **`prep`(Contoh gambar dan instruksi/`job.json`(Persiapkan) → Menggambar dengan agen bawaan/pembuatan gambar eksternal →`ingest`(Impor)** Lanjutkan sesuai urutan (termasuk rambut). `hairdraw.py <nama karakter> prep`→ Generasi →`ingest`).
- **Prioritas PNG Transparan**: arahan dan `ingest`**Mengutamakan PNG transparan asli (4ch RGBA)**. Jika Anda meneruskan PNG yang sudah memiliki transparansi, ia akan memanfaatkan transparansi tersebut dan hanya menyesuaikan noise di sekitar tepi transparan. Hanya untuk alat yang tidak dapat menghasilkan PNG transparan, seperti keluaran JPEG tetap, `prep` merupakan background warna solid (hijau) yang aman dari sebaran warna karakter. `#00FF00`·Magenta `#FF00FF`·Biru `#0000FF`), `ingest`(`partsgen/tools/imgutil.py`) melakukan penghapusan transparansi kunci kroma, penghapusan warna tepi (penghilangan), dan penyesuaian ukuran.
- **Rentang yang dikonfirmasi (per Desember 2026)**: Pembuatan gambar bawaan Antigravity (output JPEG → penghapusan transparansi kunci kroma)`usagi` Perbedaan bagian dasar dan ekspresi wajah dengan gambar aslinya (`21`〜`26`)·Telinga kelinci (`42`/`43`)·Lembar kunci mata dan mulut (`61`〜`64`)·Visual kunci rambut dan beberapa lapisan (`f_top`/`f_cheek_l`) hingga `prep` → `ingest` Kemudian, gunakan Codex CLI (`HAIR_ONLY=... `) melengkapinya dengan `HD locks` → `upscale` → `place` → `face` → `keyshape.py` → `model`(107 bagian/`calib FIX 0`) → Pengoperasian telah dikonfirmasi dengan menjalankan WebGL2 hingga rendering (kemajuan hybrid di mana pengguna beralih ke backend lain di tengah proses juga telah dikonfirmasi. Proses dengan alat eksternal yang secara langsung menghasilkan PNG transparan nyata belum dikonfirmasi pada perangkat sebenarnya, hanya pengujian unit).

### Folder berfungsi

- Tempatkan gambar yang digambar, gambar yang diperbesar, dan gambar konfirmasi di "folder kerja" di luar repositori. Standarnya adalah `%LOCALAPPDATA%\keshin2d_work\<nama karakter>`(Kecuali Windows)`~/keshin2d_work/<nama karakter>`). Satu karakter dapat berukuran mulai dari beberapa ratus MB hingga beberapa GB.
- Komponen pembacaan gambar (OpenCV) dan Real-ESRGAN tidak dapat membaca jalur yang menyertakan karakter Jepang, jadi jadikan folder kerja sebagai jalur yang hanya berisi karakter alfanumerik. **Pada PC dengan nama pengguna Windows Jepang, alat mungkin ditempatkan di lokasi terpisah dengan hanya karakter alfanumerik (`C:\Users\Public\keshin2d_work` dll.) akan dipilih secara otomatis. ** Dimana digunakan? `pipeline.py check` Saya akan berada di sana.
- Saat menentukan sendiri lokasinya, gunakan variabel lingkungan `KESHIN2D_WORK` Tentukan folder dengan jalur yang hanya terdiri dari karakter alfanumerik.
- Repositori itu sendiri dapat ditempatkan di jalur yang menyertakan karakter atau spasi Jepang.

## Persiapan

Di folder teratas repositori, lakukan tiga hal berikut (letakkan Python, Node.js, Chrome, Edge, dan Codex CLI terlebih dahulu).

1. Lingkungan Python sementara (`.venv`) dan letakkan perpustakaan di dalamnya.
2. Dapatkan Real-ESRGAN (kurang lebih 50MB dari sumber distribusi GitHub. Akan ditempatkan di folder kerja. Jika ditempatkan secara manual `UPSCALER.md`)
3. Pastikan Anda memiliki segalanya (ini akan memberi tahu Anda apa yang hilang dan bagaimana cara memasukkannya)

Windows (Prompt Perintah/PowerShell):

"`bat
py -3 -m venv .venv
.venv\Scripts\python -m pip install -r tools\requirements.txt
.venv\Scripts\python -I partsgen\tools\pipeline.py install-upscaler
.venv\Scripts\python -I partsgen\tools\pipeline.py check
"`

macOS/Linux (dan Git Bash di Windows):

"`bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r tools/requirements.txt          # ./.venv/Scripts/python di Git Bash
./.venv/bin/python -I partsgen/tools/pipeline.py install-upscaler
./.venv/bin/python -I partsgen/tools/pipeline.py check
"`

Panduan prosedur (`WORKFLOW.md`) perintahnya adalah `./.venv/Scripts/python.exe …` Itu ditulis dalam gaya bash (Git Bash di Windows) (variabel ditulis berbeda di PowerShell).

`check` Setelah semuanya beres, buka agen di folder paling atas repositori, `MASTER_PROMPT.md` Tempel "Dari sini" ke "Ke sini", tulis ulang hanya dua baris **lokasi gambar dan nama karakter** dan teruskan. Setelah itu, agen akan melanjutkan sambil memeriksa titik titik henti (lihat tabel di bawah).

## Aliran dan keputusan orang

| Tahap | Konten | Apa yang dilakukan orang |
|---|---|---|
| 0～1 | Amati gambar aslinya dan mintalah siswa menggambar gambar standar (tampak depan, dari pinggang ke atas) dan gambar tanpa rambut | **[Titik titik henti 1]** Periksa apakah gambar standar terlihat seperti karakter |
| 2 | Gambar rambut/tubuh dan 2 visual utama untuk rambut | **[Tempat titik henti 1b]** Pilih ide rambut |
| 3 sampai 6 | Pembesaran, pemosisian wajah, pembersihan bagian wajah, bentuk kunci mata dan mulut, helaian rambut, ekspor model, benda berayun | (lanjutkan sambil menunggu) |
| 7 | Periksa dengan menggerakkan (9 arah, ekspresi wajah, pembesaran mata dan mulut, tahapan gerakan, pencatatan waktu sebenarnya, goyangan benda yang diguncang, pangkal benda yang menempel) | **[Tempat berhenti 2]** Bergerak dan lihat sendiri. Ceritakan apa yang Anda khawatirkan |
| 8 | Penyelesaian | Jika Anda meneruskan nilai yang diperoleh dari "Untuk pembuat karakter" → "Ekspor nilai penyesuaian saat ini" di layar, itu akan menjadi nilai awal model |

Di Perhentian 2, `start_<nama karakter>.bat`(atau `start.bat --model <nama karakter>`) dan lihat:
"Serahkan padaku" (single play), tombol ekspresi wajah, demo lip sync, " sesuaikan selera" (preferensi gerakan dan dekorasi ayunan, orientasi batas atas = 9 tombol arah, ukuran mulut vokal, sinkronisasi bibir mikrofon).
Perhatikan bulu kepala dan anting-anting yang bergoyang saat anjing menggelengkan kepala atau mengangguk, pangkal penutup kepala, dan area sekitar mata saat anjing menoleh ke atas dan ke bawah.
Di sinilah Anda dapat menemukan rincian apa pun yang tidak dapat Anda lihat dalam gambar yang dibekukan, apa pun karakternya. Yang harus Anda lakukan hanyalah memberi tahu kami apa yang Anda khawatirkan dengan kata-kata seperti "Itu datar seperti kertas" atau " Saya merasa seperti saya tidak dapat mendengar apa yang Anda dengarkan," dan agen akan menyelidiki penyebabnya dan memperbaikinya.

## Dibuat

- Model: `models/<nama karakter>/`(`model.json` Dan `parts/*.png`). Simpan folder ini ke Keshin2D lainnya `models/` Ini akan berhasil jika Anda memakainya.
- Berkas .bat (`models/<nama karakter>/`·`partsgen/chars/<nama karakter>/`·`start_<nama karakter>.bat`)gigi, `.gitignore` Saya telah memastikan bahwa itu tidak masuk ke git (sehingga tidak masuk secara tidak sengaja meskipun saya melakukan fork dan menerbitkan repositori ini). Saat Anda memasukkannya ke dalam `git add -f`.
- boot: `start_<nama karakter>.bat`(jendela). OS apa pun `python tools/serve.py --model <nama karakter>`.
- Pengaturan dan instruksi: `partsgen/chars/<nama karakter>/`. Folder kerja (default `%LOCALAPPDATA%\keshin2d_work\<nama karakter>`. "Folder Kerja" di atas) akan digunakan untuk membangun kembali, jadi mohon jangan menghapusnya.
- Termasuk `usagi`·`usagi_agy`·`akuma`·`kuro`·`shiro` adalah modelnya (`models/<nama>/`) dan pengaturan, instruksi, dan gambar asli (`chars/<nama>/`) disertakan. Gambar asli oleh usagi_agy adalah `chars/usagi/src.png` akan dibagikan. Karena gambar yang digambar (isi folder kerja) tidak disertakan, tidak mungkin untuk membuatnya kembali dari repositori ini saja (ini akan digunakan sebagai model cara menulis pengaturan dan instruksi).
- Di "Pilih bidang model" di bagian atas layar, `python tools/serve.py`(`start.bat`·`start.sh`), model yang Anda buat akan otomatis muncul. Saat menerbitkan dengan cara yang tidak menggunakan server (seperti Halaman GitHub), `models/index.json` Tambahkan satu baris untuk nama dan nama tampilan Anda.

## Tentang hak gambar

- Harap pastikan bahwa gambar asli adalah gambar yang Anda miliki haknya atau Anda memiliki izin untuk menggunakannya.
- Penanganan gambar yang diambil oleh pembuatan gambar tunduk pada ketentuan penggunaan layanan yang digunakan.
- Anda dapat menggunakan pengaturan dan instruksi untuk 5 item yang disertakan sebagai model. Kelima gambar (gambar model/gambar asli) terpisah dari ketentuan program MIT (README "Lisensi").
