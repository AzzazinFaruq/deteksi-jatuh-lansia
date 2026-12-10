import { useState } from 'react'
import { Badge, Judul, Kosong, StatusBadge } from '../components/Bagian.jsx'
import { PERINTAH, STATUS_PERINTAH, asalPerintah, buzzer, lama, waktu } from '../format.js'

const awalHari = (mundur) => { const t = new Date(); t.setHours(0, 0, 0, 0); t.setDate(t.getDate() - mundur); return t }

export default function Riwayat({ d }) {
  const [hari, setHari] = useState(7)
  const [jenis, setJenis] = useState('')
  const data = d.kejadian.filter((k) => k.perangkat === d.alat?.kode && new Date(k.waktu) >= awalHari(hari - 1))
  const batang = Array.from({ length: hari }, (_, i) => {
    const t = awalHari(hari - 1 - i)
    return { t, n: data.filter((k) => new Date(k.waktu).toDateString() === t.toDateString()).length }
  })
  const maks = Math.max(1, ...batang.map((b) => b.n))
  const jumlah = (s) => data.filter((k) => k.status === s).length
  // Perintah ke alat pada rentang yang sama ('' = semua, 'kal' = dua jenis kalibrasi)
  const perintah = d.perintah.filter((p) => p.perangkat === d.alat?.kode && new Date(p.dibuat_pada) >= awalHari(hari - 1) &&
    (!jenis || (jenis === 'kal' ? p.jenis.startsWith('kal_') : p.jenis === jenis)))
  const catatan = (p) => {
    if (p.keterangan) return p.keterangan
    const k = p.kejadian_id && d.kejadian.find((x) => x.id === p.kejadian_id)
    return k ? 'Untuk kejadian jatuh ' + waktu(k.waktu) : '-'
  }
  return (
    <>
      <Judul teks="Riwayat Deteksi Jatuh" sub="Kejadian dan perintah ke alat dari perangkat yang dipilih (maks. 500 terbaru)">
        <select aria-label="Rentang waktu" value={hari} onChange={(e) => setHari(+e.target.value)}>
          <option value="1">Hari ini</option><option value="7">7 hari terakhir</option><option value="30">30 hari terakhir</option>
        </select></Judul>
      <div className="empat">
        {[['Total kejadian', data.length], ['Darurat belum ditangani', jumlah('darurat')], ['Sudah ditangani', jumlah('ditangani')], ['Dibatalkan pengguna', jumlah('dibatalkan')]]
          .map(([n, v]) => <div key={n} className="kartu"><small>{n}</small><b className="besar">{v}</b></div>)}
      </div>
      <section className="kartu"><h3>Kejadian per hari</h3>
        <div className="batang">{batang.map(({ t, n }, i) => (
          <div key={+t} title={`${t.toLocaleDateString('id-ID')}: ${n}`}><span>{n || ''}</span><i style={{ height: (n / maks) * 110 + 2 }} />
            <small>{hari <= 7 ? t.toLocaleDateString('id-ID', { weekday: 'short' }) : i % 5 === 0 ? t.getDate() : ' '}</small></div>
        ))}</div></section>
      <section className="kartu tabel">
        {data.length ? <table><thead><tr><th>Waktu</th><th>Status</th><th>Buzzer alat</th><th>Benturan</th><th>Putaran</th><th>Kemiringan</th></tr></thead>
          <tbody>{data.map((k) => <tr key={k.id}><td>{waktu(k.waktu)}</td><td><StatusBadge s={k.status} /></td><td><Badge warna={buzzer(k)[1]}>{buzzer(k)[0]}</Badge></td><td>{k.puncak_g} g</td><td>{k.puncak_dps}°/s</td><td>{k.tilt}°</td></tr>)}</tbody></table>
          : <Kosong>Tidak ada kejadian pada rentang ini.</Kosong>}
      </section>
      <section className="kartu tabel"><h3>Perintah ke alat
        <select aria-label="Jenis perintah" value={jenis} onChange={(e) => setJenis(e.target.value)}>
          <option value="">Semua perintah</option><option value="matikan_alarm">Matikan buzzer</option><option value="kal">Kalibrasi</option>
        </select></h3>
        {perintah.length ? <table><thead><tr><th>Waktu</th><th>Perintah</th><th>Asal</th><th>Status</th><th>Selesai dalam</th><th>Keterangan</th></tr></thead>
          <tbody>{perintah.map((p) => <tr key={p.id}><td>{waktu(p.dibuat_pada)}</td><td>{PERINTAH[p.jenis] || p.jenis}</td><td>{asalPerintah(p)}</td>
            <td><Badge warna={STATUS_PERINTAH[p.status]?.[1]}>{STATUS_PERINTAH[p.status]?.[0] || p.status}</Badge></td>
            <td>{p.selesai_pada && (p.status === 'berhasil' || p.status === 'gagal') ? lama(p.dibuat_pada, p.selesai_pada) : '-'}</td><td>{catatan(p)}</td></tr>)}</tbody></table>
          : <Kosong>Tidak ada perintah pada rentang ini.</Kosong>}
      </section>
    </>
  )
}
