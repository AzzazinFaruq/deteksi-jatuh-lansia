// Browser melarang suara sebelum pengguna menekan tombol, jadi diaktifkan manual
let ctx, timer

function bunyi(freq, ms) {
  if (!ctx) return
  const osc = ctx.createOscillator()
  const gain = ctx.createGain()
  osc.frequency.value = freq
  gain.gain.value = 0.15
  osc.connect(gain).connect(ctx.destination)
  osc.start()
  osc.stop(ctx.currentTime + ms / 1000)
}

export async function aktifkan() {
  ctx ??= new AudioContext()
  await ctx.resume()
  bunyi(880, 120)
  if ('Notification' in window && Notification.permission === 'default') await Notification.requestPermission()
}

export function sirene(tingkat) { // '' | 'alarm' | 'darurat'
  clearInterval(timer)
  if (!tingkat) return
  const pola = tingkat === 'darurat'
    ? () => { bunyi(880, 250); setTimeout(() => bunyi(660, 250), 300) }
    : () => bunyi(660, 150)
  pola()
  timer = setInterval(pola, tingkat === 'darurat' ? 700 : 3000)
}

export function notifikasi(k, nama) {
  if (!('Notification' in window) || Notification.permission !== 'granted') return
  try {
    new Notification(k.status === 'darurat' ? 'DARURAT' : 'Jatuh terdeteksi', { body: nama, tag: 'kejadian-' + k.id })
  } catch { /* Chrome Android tidak mendukung Notification langsung dari halaman */ }
}
