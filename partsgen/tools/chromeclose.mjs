// Lokasi profil dan cara keluar dari Chrome tanpa kepala yang dimulai untuk pengambilan gambar (digunakan oleh shoot.mjs, uicheck.mjs, perfcheck.mjs, dan ref/probe.mjs).
//
// const prof = profDir('shoot0') Folder untuk profil yang digunakan kembali (%LOCALAPPDATA%\keshin2d_work\_chrome_prof\shoot0.
// Jika ada variabel lingkungan KESHIN2D_WORK, _chrome_prof\shoot0 di dalamnya)
//   spawn(CHROME, [...CHROME_FLAGS, '--user-data-dir=' + prof, …])
// menunggu closeChrome(chrome, wsUrl) chrome: Proses anak yang muncul, wsUrl: “DevTools mendengarkan di ws://…” muncul saat startup
//
// **Jangan membuat dan menghapus profil. Gunakan kembali lokasi tetap. ** Dimulai dalam mode penyamaran (--penyamaran), jadi cache dari eksekusi sebelumnya dan
// Nilai yang disimpan (Penyimpanan lokal) tidak dibawa ke eksekusi berikutnya (sebelumnya, untuk "tidak mengingat mesin lama", folder baru dibuat di %TEMP% setiap saat dan dihapus di akhir).
// latar belakang:
// - Profil pemotretan (shoot_*, shotprof_*) diakumulasikan dalam %TEMP% tanpa dihapus (sekitar 25GB dalam 3 hari).
// - Penyebabnya adalah software keamanan pada PC yang saya buat. Jika data yang disimpan di browser (Data Login, Data Web, Riwayat, dll.) disimpan oleh aplikasi selain browser,
// Menolak untuk membaca atau menghapus. Setelah menjalankan Chrome selama satu atau dua menit, profil menjadi terlindungi, dan saya tidak dapat menghapusnya baik dari node atau shell dengan pesan "Access Denied".
// (Profil eksekusi pendek dapat dihapus, sehingga sulit untuk diperhatikan). Tidak ada proses yang membuka file. Izin (ACL) juga tetap seperti warisan biasa.
// - Ketika saya mengaturnya ke "ulangi sampai hilang" di tengah, percobaan ulang fs.rm (maxRetries) diaktifkan untuk setiap file, dan alat terus menggunakan CPU (selama lebih dari 10 menit).
// - Daripada menghindari perlindungan, kami membuatnya agar tidak perlu dihapus. **Jangan kembali membuat dan menghapus profil sementara. **
// Pertama, tutup sendiri Chrome (Browser.close). Jika masih ada proses anak yang tersisa, proses tersebut akan dihentikan secara paksa (jika masih ada, proses tersebut akan terus menggunakan CPU). Setiap penantian mempunyai batas waktu maksimal.
import { spawn } from 'node:child_process';
import { mkdirSync, existsSync } from 'node:fs';
import os, { tmpdir } from 'node:os';
import path from 'node:path';

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// File browser yang dapat dieksekusi (tipe Chrome) yang digunakan untuk pengambilan gambar. Itu dapat ditentukan dengan variabel lingkungan AVATAR_CHROME (juga dimungkinkan untuk Edge, Chromium, dll.).
// Jika tidak ditentukan, ia akan mencari lokasi umum dalam urutan Chrome → Edge → Chromium. batal jika tidak ditemukan
export function findChrome() {
  if (process.env.AVATAR_CHROME) return existsSync(process.env.AVATAR_CHROME) ? process.env.AVATAR_CHROME : null;
  const pf = [process.env.ProgramFiles, process.env['ProgramFiles(x86)'], process.env.LOCALAPPDATA].filter(Boolean);
  const cands = process.platform === 'win32'
    ? [...pf.map((b) => path.join(b, 'Google', 'Chrome', 'Application', 'chrome.exe')), ...pf.map((b) => path.join(b, 'Microsoft', 'Edge', 'Application', 'msedge.exe'))]
    : process.platform === 'darwin'
      ? ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge', '/Applications/Chromium.app/Contents/MacOS/Chromium']
      : ['/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/usr/bin/microsoft-edge', '/snap/bin/chromium'];
  return cands.find((p) => existsSync(p)) || null;
}
export const CHROME = findChrome();

// ---- Cara memotret tanpa membuat PC Anda berat (sehingga Anda dapat menggunakan PC secara normal saat memotret tanpa mengurangi kualitas gambar yang Anda ambil)
// 1. Render pada GPU (default). Sebelumnya, saat menggunakan gambar perangkat lunak (SwiftShader), satu thread Chrome menggunakan banyak thread CPU (jika Anda menyusun empat thread, semua CPU akan terisi).
// Gunakan variabel lingkungan AVATAR_SHOOT_SW=1 untuk kembali ke gambar perangkat lunak sebelumnya (pada PC tanpa GPU, atau saat membandingkan piksel dengan gambar yang diambil sebelumnya menggunakan gambar perangkat lunak).
// **Piksel di tepi GPU dan gambar yang digambar perangkat lunak sedikit berbeda. Kedua himpunan yang akan dibandingkan berdasarkan piksel diambil dengan menggunakan metode yang sama. **
// 2. Turunkan prioritas alat (node) dan Chrome ke "di bawah normal" (prioritas rendah). Operasi yang dilakukan oleh orang yang menggunakan PC selalu diproses terlebih dahulu.
// Di Windows, prioritas ini diwarisi oleh proses anak (Chrome dan anak-anaknya) yang dimulai kemudian. AVATAR_SHOOT_NICE=0, jangan turunkan.
// 3. Di akhir pengambilan gambar, hitung tingkat penggunaan CPU seluruh PC selama waktu tersebut (cpuMeter). Perhatikan bobot dalam angka.
export const SOFT = process.env.AVATAR_SHOOT_SW === '1';
export const RENDER_FLAGS = SOFT ? ['--disable-gpu', '--enable-unsafe-swiftshader'] : ['--enable-gpu', '--ignore-gpu-blocklist'];
export function lowPriority() {
  if (process.env.AVATAR_SHOOT_NICE === '0') return false;
  try { os.setPriority(os.constants.priority.PRIORITY_BELOW_NORMAL); return true; } catch (e) { return false; }
}
// Dari prioritas yang diwariskan, Chrome hanya menetapkan ulang dua prioritas saja (pemrosesan tab tabel = normal, pemrosesan GPU = di atas normal). Proses anak lainnya masih rendah.
// Tidak mungkin menurunkan kedua nilai ini nanti menggunakan alat (node) di PC ini (os.setPriority ditolak dengan ERR_SYSTEM_ERROR. Saya belum menyelidiki penyebabnya. Saya tidak akan menyelidiki lebih lanjut).
// Oleh karena itu, batasi jumlah aplikasi Chrome yang berjalan secara bersamaan menjadi dua, dan batasi jumlah proses yang berjalan pada prioritas "normal" menjadi dua (default untuk --jobs di shoot.mjs).
export function cpuMeter() {
  const snap = () => { let idle = 0, tot = 0; for (const c of os.cpus()) { for (const k in c.times) tot += c.times[k]; idle += c.times.idle; } return [idle, tot]; };
  const a = snap();
  return () => { const b = snap(); const dt = b[1] - a[1]; return dt > 0 ? Math.round(100 * (1 - (b[0] - a[0]) / dt)) : 0; };
}

// Spesifikasi ditambahkan saat startup. Mode rahasia + Tidak ada komunikasi rahasia, pembaruan, atau sinkronisasi (Jangan menulis hal-hal yang tidak perlu ke profil. Jangan gunakan CPU)
export const CHROME_FLAGS = ['--incognito', '--no-first-run', '--no-default-browser-check', '--disable-component-update', '--disable-background-networking', '--disable-sync', '--disable-extensions'];

// Folder untuk profil yang digunakan kembali. Jangan menggunakan nama yang sama di dua Chrome secara bersamaan (jangan menjalankan pemotretan secara bersamaan)
export function profDir(name) {
  const d = path.join(process.env.KESHIN2D_WORK || path.join(process.env.LOCALAPPDATA || tmpdir(), 'keshin2d_work'), '_chrome_prof', name);
  mkdirSync(d, { recursive: true });
  return d;
}

export async function closeChrome(chrome, wsUrl) {
  const gone = new Promise((r) => { if (chrome.exitCode !== null || chrome.signalCode !== null) r(); else chrome.once('exit', r); });
  // 
  try {
    await Promise.race([new Promise((resolve) => {
      const w = new WebSocket(wsUrl);
      w.onopen = () => { try { w.send(JSON.stringify({ id: 1, method: 'Browser.close' })); } catch (e) { resolve(); } };
      w.onmessage = () => resolve(); w.onerror = () => resolve(); w.onclose = () => resolve();
    }), sleep(3000)]);
  } catch (e) { /*Jika tidak terhubung, tutup paksa*/ }
  await Promise.race([gone, sleep(5000)]);
  // 2. Hilangkan semua proses anak jika masih ada
  if (process.platform === 'win32') {
    await Promise.race([new Promise((r) => { const k = spawn('taskkill', ['/F', '/T', '/PID', String(chrome.pid)], { stdio: 'ignore' }); k.once('exit', r); k.once('error', r); }), sleep(8000)]);
  } else if (chrome.exitCode === null && chrome.signalCode === null) {
    try { chrome.kill('SIGKILL'); } catch (e) { /*Ini sudah berakhir*/ }
  }
  await Promise.race([gone, sleep(3000)]);
}
