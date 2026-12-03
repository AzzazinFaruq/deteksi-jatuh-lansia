import { useState } from 'react'
import { Badge, Baterai, Judul, Kosong } from '../components/Bagian.jsx'
import { waktu } from '../format.js'

function Form({ alat, simpan }) {
  const [pesan, setPesan] = useState(null)
  const kirim = async (e) => {
    e.preventDefault()
    const isi = Object.fromEntries([...new FormData(e.target)].map(([k, v]) => [k, v.trim()]))
    try { await simpan(alat.kode, isi); setPesan(['sukses', 'Tersimpan.']) } catch (err) { setPesan(['galat', err.message]) }
  }
  return (
    <form className="kartu" onSubmit={kirim}><h3>Pengguna &amp; kontak darurat</h3>
      <label>Nama pengguna sabuk<input name="nama" maxLength="100" defaultValue={alat.nama} /></label>
      <label>Nama kontak darurat<input name="kontak_nama" maxLength="100" defaultValue={alat.kontak_nama} /></label>
      <label>Nomor telepon<input name="kontak_telepon" type="tel" maxLength="20" placeholder="0812 3456 7890" defaultValue={alat.kontak_telepon} /></label>
      {pesan && <p className={pesan[0]} role="status">{pesan[1]}</p>}
      <button className="tombol">Simpan</button>
    </form>
  )
}

export default function Pengaturan({ d, user }) {
  const { alat } = d
  return (
    <>
      <Judul teks="Pengaturan" sub="Kelola perangkat dan kontak darurat" />
      {alat ? <div className="dua rata">
        <Form key={alat.kode} alat={alat} simpan={d.simpan} />
        <section className="kartu"><h3>Perangkat <Badge warna={alat.online ? 'hijau' : 'abu'}>{alat.online ? 'Terhubung' : 'Terputus'}</Badge></h3>
          <dl><div><dt>ID perangkat</dt><dd>{alat.kode}</dd></div><div><dt>Baterai</dt><dd><Baterai nilai={alat.baterai} /></dd></div>
            <div><dt>Sinyal WiFi</dt><dd>{alat.rssi ? alat.rssi + ' dBm' : '-'}</dd></div><div><dt>Terakhir aktif</dt><dd>{waktu(alat.terakhir_aktif)}</dd></div>
            <div><dt>Akun dashboard</dt><dd>{user}</dd></div></dl>
          <button className="tombol kedua" onClick={d.muat}>Muat ulang data</button></section>
      </div> : <Kosong>Belum ada perangkat.</Kosong>}
    </>
  )
}
