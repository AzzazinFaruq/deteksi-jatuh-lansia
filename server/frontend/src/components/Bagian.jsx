import { useState } from 'react'
import Ikon from './Ikon.jsx'
import { STATUS, buzzer, jam, menungguAlat, sejak, waktu } from '../format.js'

export const Badge = ({ warna, children }) => <span className={'badge ' + warna}>{children}</span>
export const StatusBadge = ({ s }) => <Badge warna={STATUS[s]?.[1]}>{STATUS[s]?.[0] || s}</Badge>
export const Kosong = ({ children }) => <p className="kosong">{children}</p>

export const Judul = ({ teks, sub, children }) => (
  <div className="judul"><div><h1>{teks}</h1><p>{sub}</p></div>{children}</div>
)

export function Baterai({ nilai }) {
  if (nilai == null) return <span className="muted">Belum tersedia</span>
  return <span className="baterai"><b>{nilai}%</b><progress className={nilai < 20 ? 'rendah' : ''} max="100" value={nilai} /></span>
}

const SUMBU = [['ax', 'X', '#2f6fed'], ['ay', 'Y', '#16a05d'], ['az', 'Z', '#8250df']]

export function GrafikSensor({ data }) {
  if (data.length < 2) return <Kosong>Belum ada data sensor. Nyalakan alat dengan firmware v3 terbaru.</Kosong>
  const W = 640, H = 240, L = 38, B = 24
  const t0 = Date.parse(data[0].waktu), t1 = Math.max(Date.parse(data.at(-1).waktu), t0 + 1)
  const maks = Math.max(2, Math.ceil(Math.max(...data.flatMap((d) => [d.ax, d.ay, d.az].map(Math.abs)))))
  const x = (d) => L + ((Date.parse(d.waktu) - t0) / (t1 - t0)) * (W - L - 8)
  const y = (v) => 8 + ((maks - v) / (2 * maks)) * (H - B - 8)
  // Jeda > 10 dtk (alat mati) digambar terputus, bukan disambung garis lurus
  const jalur = (k) => data.map((d, i) =>
    (i && Date.parse(d.waktu) - Date.parse(data[i - 1].waktu) < 10000 ? 'L' : 'M') + x(d).toFixed(1) + ' ' + y(d[k]).toFixed(1)).join('')
  return (
    <>
      <div className="legenda">{SUMBU.map(([k, n, c]) => <span key={k}><i style={{ background: c }} />{n}</span>)}</div>
      <svg className="grafik" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Grafik akselerometer X, Y, Z dalam g">
        {[-maks, -maks / 2, 0, maks / 2, maks].map((v) => (
          <g key={v}><line x1={L} x2={W - 8} y1={y(v)} y2={y(v)} /><text x={L - 6} y={y(v) + 4} textAnchor="end">{v}g</text></g>
        ))}
        {SUMBU.map(([k, , c]) => <path key={k} d={jalur(k)} stroke={c} />)}
        <text x={L} y={H - 4}>{jam(t0)}</text><text x={W - 8} y={H - 4} textAnchor="end">{jam(t1)}</text>
      </svg>
    </>
  )
}

export function Aktivitas({ data, nama }) {
  if (!data.length) return <Kosong>Belum ada kejadian jatuh.</Kosong>
  return <ul className="aktivitas">{data.map((k) => (
    <li key={k.id}>
      <span className={'bulat ' + (STATUS[k.status]?.[1])}><Ikon n={k.status === 'ditangani' ? 'cek' : 'awas'} /></span>
      <div><b>{STATUS[k.status]?.[0]}</b><small>{waktu(k.waktu)} • {nama(k.perangkat)}</small></div>
    </li>
  ))}</ul>
}

export function Peringatan({ k, d }) {
  const [sibuk, setSibuk] = useState(false)
  const [galat, setGalat] = useState('')
  const alat = d.perangkat.find((p) => p.kode === k.perangkat)
  const darurat = k.status === 'darurat'
  const tunggu = menungguAlat(k)
  const selesai = k.status === 'ditangani'
  const aman = async () => {
    if (!confirm('Pastikan kondisi pengguna sudah dicek. Tandai sudah ditangani dan matikan buzzer di alat?')) return
    setSibuk(true); setGalat('')
    try { await d.tangani(k.id) } catch (e) { setGalat(e.message) }
    setSibuk(false)
  }
  const tahap = [
    ['Deteksi jatuh', k.waktu],
    ['Darurat (30 dtk tanpa respons)', k.darurat_pada],
    ['Ditandai aman (perintah matikan dikirim)', k.ditangani_pada],
    ['Buzzer di alat mati', k.alarm_mati_pada],
  ]
  const [bz, bzWarna] = buzzer(k)
  // Cara buzzer berhenti, dari riwayat perintah matikan kejadian ini
  const riwayat = d.perintah.filter((p) => p.kejadian_id === k.id && p.jenis === 'matikan_alarm')
  const perintah = riwayat.find((p) => p.sumber === 'dashboard')
  const caraMati = perintah?.status === 'batal' || (!perintah && riwayat.length) ? 'Buzzer dimatikan lewat tombol di alat.'
    : perintah?.status === 'tanpa_hasil' ? 'Alat sudah kembali memantau, buzzer tidak berbunyi (alat tidak mengonfirmasi perintah, mungkin sempat di-reset).'
    : 'Alat mengonfirmasi perintah dari dashboard.'
  return (
    <article className="peringatan">
      {selesai
        ? <div className={'spanduk ' + (tunggu ? 'biru' : 'hijau')} role="status">
            <Ikon n={tunggu ? 'awas' : 'cek'} s={44} />
            <div><h2>{tunggu ? 'Mematikan buzzer di alat…' : 'Buzzer di alat sudah mati'}</h2>
              <p>{tunggu ? (alat && !alat.online ? 'Alat terputus. Perintah dikirim begitu alat tersambung lagi.' : 'Perintah terkirim. Menunggu alat mengonfirmasi (alat harus tersambung WiFi).') : caraMati}</p></div>
            <span>{d.nama(k.perangkat)}</span></div>
        : <div className={'spanduk ' + (darurat ? 'merah' : 'kuning')} role="alert">
        <Ikon n="awas" s={44} />
        <div><h2>{darurat ? 'DARURAT' : 'Peringatan'}: {d.nama(k.perangkat)} terdeteksi jatuh</h2>
          <p>{darurat ? 'Alarm tidak dibatalkan. Segera cek kondisinya.' : 'Pengguna masih bisa membatalkan lewat tombol di alat.'}</p>
          {alat && !alat.online && <p><b>Alat terputus</b> sejak {sejak(alat.terakhir_aktif)}. Status di alat tidak bisa dipastikan, cek langsung kondisi pengguna.</p>}</div>
        <span>{waktu(k.waktu)} ({sejak(k.waktu)})</span>
      </div>}
      <div className="dua">
        <section className="kartu"><h3>Status penanganan</h3>
          <ol className="tahap">{tahap.map(([n, t]) => <li key={n} className={t ? 'ya' : ''}><b>{n}</b><small>{t ? jam(t) : '-'}</small></li>)}</ol>
          <p>Buzzer alat: <Badge warna={bzWarna}>{bz}</Badge></p>
          <p className="muted">Benturan {k.puncak_g} g • Putaran {k.puncak_dps}°/s • Kemiringan {k.tilt}°</p>
        </section>
        <section className="kartu aksi"><h3>Aksi cepat</h3>
          {alat?.kontak_telepon
            ? <a className="tombol" href={'tel:' + alat.kontak_telepon.replace(/[ -]/g, '')}><Ikon n="telepon" /> Telepon {alat.kontak_nama || 'kontak darurat'}</a>
            : <a className="tombol kedua" href="#/pengaturan">Isi kontak darurat</a>}
          {!selesai && <button className="tombol kedua" disabled={sibuk} onClick={aman}><Ikon n="cek" /> Konfirmasi aman & matikan buzzer</button>}
          {galat && <p className="galat" role="alert">{galat}</p>}
        </section>
      </div>
    </article>
  )
}
