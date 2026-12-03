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
