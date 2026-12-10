const opsi = { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }
export const waktu = (t) => new Date(t).toLocaleString('id-ID', opsi)
export const jam = (t) => new Date(t).toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
export const angka = (n, d = 2) => Number(n).toFixed(d)

export function sejak(t) {
  const s = Math.max(0, Math.round((Date.now() - Date.parse(t)) / 1000))
  if (s < 60) return s + ' dtk lalu'
  if (s < 3600) return Math.floor(s / 60) + ' mnt lalu'
  if (s < 86400) return Math.floor(s / 3600) + ' jam lalu'
  return Math.floor(s / 86400) + ' hari lalu'
}

export const STATUS = {
  alarm: ['Menunggu dibatalkan', 'kuning'],
  darurat: ['Darurat', 'merah'],
  dibatalkan: ['Dibatalkan pengguna', 'abu'],
  ditangani: ['Sudah ditangani', 'hijau'],
}
export const isAktif = (k) => k.status === 'alarm' || k.status === 'darurat'

// Sudah ditandai aman di dashboard, tetapi alat belum konfirmasi buzzer mati
const BATAS_TUNGGU = 5 * 60e3
export const menungguAlat = (k) => k.status === 'ditangani' && !k.alarm_mati_pada && k.ditangani_pada &&
  Date.now() - Date.parse(k.ditangani_pada) < BATAS_TUNGGU
// Kartu peringatan tetap tampil sampai alat konfirmasi, plus 15 dtk supaya hasilnya terlihat
export const tampilPeringatan = (k) => isAktif(k) || menungguAlat(k) ||
  (k.status === 'ditangani' && k.alarm_mati_pada && Date.now() - Date.parse(k.alarm_mati_pada) < 15e3)

// Keadaan buzzer di alat untuk satu kejadian: [teks, warna]
export function buzzer(k) {
  if (k.alarm_mati_pada) return ['Mati ' + jam(k.alarm_mati_pada), 'hijau']
  if (isAktif(k)) return ['Berbunyi', 'merah']
  if (menungguAlat(k)) return ['Menunggu konfirmasi alat', 'kuning']
  if (k.status === 'dibatalkan') return ['Mati', 'hijau']      // data lama sebelum ada konfirmasi
  return ['Tanpa konfirmasi alat', 'abu']
}

// Riwayat perintah ke alat
export const PERINTAH = { matikan_alarm: 'Matikan buzzer', kal_sensor: 'Kalibrasi sensor', kal_postur: 'Kalibrasi postur' }
export const STATUS_PERINTAH = {
  dikirim: ['Menunggu alat', 'kuning'],
  diambil: ['Diterima alat', 'biru'],
  berjalan: ['Sedang berjalan', 'biru'],
  berhasil: ['Berhasil', 'hijau'],
  gagal: ['Gagal', 'merah'],
  batal: ['Batal', 'abu'],
  kedaluwarsa: ['Tidak diambil alat', 'abu'],
  tanpa_hasil: ['Tanpa konfirmasi alat', 'kuning'],
}
export const asalPerintah = (p) => p.sumber === 'alat' ? 'Tombol alat' : 'Dashboard' + (p.oleh ? ' (' + p.oleh + ')' : '')

// Selang waktu a -> b: "4 dtk", "2 mnt 5 dtk", "3 jam 10 mnt"
export function lama(a, b) {
  const s = Math.max(0, Math.round((Date.parse(b) - Date.parse(a)) / 1000))
  if (s < 60) return s + ' dtk'
  if (s < 3600) return Math.floor(s / 60) + ' mnt ' + (s % 60) + ' dtk'
  return Math.floor(s / 3600) + ' jam ' + Math.floor((s % 3600) / 60) + ' mnt'
}
