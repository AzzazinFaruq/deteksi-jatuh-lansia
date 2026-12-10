import { useState } from 'react'
import { Badge, Baterai, Judul, Kosong } from '../components/Bagian.jsx'
import { asalPerintah, jam, sejak, waktu } from '../format.js'

const KAL = {
  sensor: {
    judul: 'Kalibrasi sensor',
    cara: 'Lepas alat dari sabuk, letakkan DATAR di meja dengan chip menghadap atas, jangan disentuh. Cukup sekali (atau setelah ganti sensor).',
    jalan: 'Berjalan: jangan sentuh alat sampai bunyi dua kali (±6 dtk).',
    gagal: 'Gagal: alat bergerak, tidak datar, atau chip tidak menghadap atas. Perbaiki posisi lalu ulangi.',
  },
  postur: {
    judul: 'Kalibrasi postur',
    cara: 'Pasang sabuk pada pengguna, minta berdiri dalam posisi normal sehari-hari lalu diam. Deteksi jatuh baru aktif setelah ini.',
    jalan: 'Berjalan: pengguna berdiri diam sampai alat bunyi dua kali (±5 dtk).',
    gagal: 'Gagal: terlalu banyak gerakan. Minta pengguna berdiri diam lalu ulangi.',
  },
}

// Status kalibrasi terakhir: [teks, kelas] atau null
function statusKal(k) {
  if (!k) return null
  const umur = Date.now() - Date.parse(k.waktu)
  const info = KAL[k.jenis]
  if (k.status === 'dikirim') return umur < 15e3 ? ['Perintah terkirim, menunggu alat (maks 3 dtk)…', 'muted'] : ['Alat tidak merespons. Pastikan alat menyala, tersambung WiFi, dan tidak sedang alarm.', 'galat']
  if (k.status === 'mulai') return umur < 30e3 ? [info.jalan, 'muted'] : ['Alat tidak mengirim hasil. Cek status di bawah setelah beberapa detik.', 'galat']
  if (k.status === 'berhasil') return [info.judul + ' berhasil (' + jam(k.waktu) + ').', 'sukses']
  return [info.gagal, 'galat']
}

function Kalibrasi({ alat, d }) {
  const [galat, setGalat] = useState('')
  const k = d.kal
  const berjalan = k && ((k.status === 'dikirim' && Date.now() - Date.parse(k.waktu) < 15e3) ||
    (k.status === 'mulai' && Date.now() - Date.parse(k.waktu) < 30e3))
  const mulai = async (jenis) => {
    if (!confirm(KAL[jenis].cara + '\n\nSudah siap? Kalibrasi mulai dalam beberapa detik.')) return
    setGalat('')
    try { await d.kalibrasi(alat.kode, jenis) } catch (e) { setGalat(e.message) }
  }
  const st = statusKal(k)
  const perlu = (m) => alat.masalah?.split(',').includes(m)
  // Kalibrasi berhasil terakhir dari riwayat perintah (dashboard maupun tombol alat)
  const terakhir = (j) => d.perintah.find((p) => p.perangkat === alat.kode && p.jenis === 'kal_' + j && p.status === 'berhasil')
  return (
    <section className="kartu"><h3>Kalibrasi alat</h3>
      {Object.entries(KAL).map(([j, info]) => (
        <div key={j}>
          <p><b>{info.judul}</b> {perlu('kal_' + j) && <Badge warna="kuning">Belum dilakukan</Badge>}<br /><small className="muted">{info.cara}</small><br />
            <small>{terakhir(j) ? <>Terakhir berhasil: {waktu(terakhir(j).selesai_pada)} ({sejak(terakhir(j).selesai_pada)}), lewat {asalPerintah(terakhir(j)).toLowerCase()}</> : 'Belum ada catatan kalibrasi berhasil.'}</small></p>
          <button className="tombol kedua" disabled={!alat.online || berjalan} onClick={() => mulai(j)}>Mulai {info.judul.toLowerCase()}</button>
        </div>))}
      {!alat.online && <p className="muted">Alat terputus: kalibrasi hanya bisa saat alat tersambung.</p>}
      {st && <p className={st[1]} role="status">{st[0]}</p>}
      {galat && <p className="galat" role="alert">{galat}</p>}
      <p><a href="#/riwayat">Lihat riwayat perintah</a></p>
    </section>
  )
}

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
        <Kalibrasi key={'k' + alat.kode} alat={alat} d={d} />
      </div> : <Kosong>Belum ada perangkat.</Kosong>}
    </>
  )
}
