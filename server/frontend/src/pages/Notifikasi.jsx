import { Aktivitas, Judul, Kosong, Peringatan } from '../components/Bagian.jsx'
import { tampilPeringatan } from '../format.js'

export default function Notifikasi({ d }) {
  const aktif = d.kejadian.filter(tampilPeringatan)
  return (
    <>
      <Judul teks="Notifikasi" sub="Peringatan dari semua perangkat" />
      {aktif.length ? aktif.map((k) => <Peringatan key={k.id} k={k} d={d} />) : <section className="kartu"><Kosong>Tidak ada peringatan aktif.</Kosong></section>}
      <section className="kartu"><h3>Sebelumnya</h3><Aktivitas data={d.kejadian.filter((k) => !tampilPeringatan(k)).slice(0, 10)} nama={d.nama} /></section>
    </>
  )
}
