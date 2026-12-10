import { Judul } from '../components/Bagian.jsx'

const TANYA = [
  ['Membatalkan alarm', 'Tekan singkat tombol di alat. Jika dalam 30 detik tidak dibatalkan, status berubah menjadi Darurat.'],
  ['Mematikan alarm dari dashboard', 'Tekan "Konfirmasi aman & matikan buzzer" pada kartu peringatan. Buzzer di alat berhenti dalam 1-2 detik, lalu alat mengirim konfirmasi. Kolom "Buzzer alat" di Riwayat menunjukkan kapan buzzer benar-benar mati. Jika tertulis "Tanpa konfirmasi alat", alat sedang tidak tersambung saat itu: matikan lewat tombol di alat.'],
  ['Peringatan "Alat perlu diperiksa"', 'Alat melaporkan masalah: sensor gerak tidak terbaca (cek kabel sensor lalu tekan reset), atau kalibrasi belum dilakukan. Selama sensor tidak terbaca, deteksi jatuh tidak bekerja.'],
  ['Kalibrasi sensor', 'Lepas alat, letakkan datar dengan chip menghadap atas, lalu buka Pengaturan → "Mulai kalibrasi sensor". Jangan disentuh sampai bunyi dua kali. Cukup sekali. Tanpa dashboard: tahan tombol alat 5 detik lalu letakkan datar dalam 10 detik.'],
  ['Kalibrasi postur', 'Pasang sabuk, pengguna berdiri dalam posisi normal, lalu buka Pengaturan → "Mulai kalibrasi postur" dan minta pengguna diam sampai bunyi dua kali. Deteksi jatuh baru aktif setelah ini. Tanpa dashboard: tekan singkat tombol alat.'],
  ['Kalibrasi "Alat tidak merespons"', 'Alat harus menyala, tersambung WiFi, dan tidak sedang alarm. Perintah kalibrasi hanya berlaku 30 detik supaya tidak berjalan saat alat sudah dipindah.'],
  ['Riwayat perintah ke alat', 'Halaman Riwayat → "Perintah ke alat" mencatat setiap perintah matikan buzzer dan kalibrasi, termasuk kalibrasi lewat tombol alat. Status: Menunggu alat (belum diambil), Diterima alat, Sedang berjalan, Berhasil, Gagal, Batal (diganti perintah baru atau buzzer dimatikan lewat tombol alat), Tidak diambil alat (alat tidak tersambung sampai batas waktu: 30 detik untuk kalibrasi, 24 jam untuk matikan buzzer), dan Tanpa konfirmasi alat (alat menerima perintah tetapi hasilnya tidak sampai ke server).'],
  ['Status sabuk Terputus', 'Server tidak menerima kabar dari alat selama 90 detik. Cek baterai dan WiFi. Selama terputus, kejadian jatuh tidak bisa muncul di dashboard, tetapi buzzer tetap bekerja selama alat menyala.'],
  ['Suara peringatan', 'Tekan ikon speaker setiap kali membuka dashboard. Suara dan notifikasi hanya bekerja selama halaman ini terbuka.'],
  ['Baterai "Belum tersedia"', 'Alat belum memasang resistor pembaca baterai, atau BATERAI_PIN belum diisi di config.h.'],
]
export default function Bantuan() {
  return <><Judul teks="Bantuan" sub="Cara memakai alat dan dashboard" />
    <section className="kartu">{TANYA.map(([t, j]) => <details key={t}><summary>{t}</summary><p>{j}</p></details>)}
      <p className="muted">Alat ini prototipe, bukan alat medis. Jangan dijadikan satu-satunya pengawasan.</p></section></>
}
