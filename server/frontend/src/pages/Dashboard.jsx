import Ikon from '../components/Ikon.jsx'
import { Aktivitas, Baterai, GrafikSensor, Judul, Kosong } from '../components/Bagian.jsx'
import { isAktif, sejak } from '../format.js'

const MASALAH = {
  mpu: 'Sensor gerak (MPU6050) tidak terbaca. Deteksi jatuh MATI. Cek kabel sensor lalu tekan reset di alat.',
  kal_sensor: 'Kalibrasi sensor belum dilakukan: buka Pengaturan → Kalibrasi sensor (alat diletakkan datar di meja).',
  kal_postur: 'Kalibrasi postur belum dilakukan, deteksi jatuh belum aktif: buka Pengaturan → Kalibrasi postur (pengguna memakai alat dan berdiri normal).',
}

const Kartu = ({ warna, ikon, judul, children }) => (
  <div className={'ringkas ' + warna}><span className="bulat"><Ikon n={ikon} s={24} /></span><div><small>{judul}</small><div className="isi">{children}</div></div></div>
)

export default function Dashboard({ d }) {
  const { alat } = d
  if (!alat) return <><Judul teks="Dashboard" /><Kosong>Belum ada perangkat. Nyalakan alat agar mengirim heartbeat.</Kosong></>
  const milik = d.kejadian.filter((k) => k.perangkat === alat.kode)
  const aktif = milik.filter(isAktif)
  return (
    <>
      <Judul teks="Dashboard" sub="Ringkasan kondisi pengguna dan perangkat" />
      {alat.online && alat.masalah && (
        <div className="spanduk kuning" role="alert"><Ikon n="awas" s={32} />
          <div><h2>Alat perlu diperiksa</h2>{alat.masalah.split(',').map((m) => <p key={m}>{MASALAH[m] || m}</p>)}</div></div>)}
      <div className="empat">
        <Kartu warna={alat.online ? 'hijau' : 'abu'} ikon="sabuk" judul="Status sabuk">{alat.online ? 'Terhubung' : 'Terputus'}<small>{sejak(alat.terakhir_aktif)}</small></Kartu>
        <Kartu warna="biru" ikon="baterai" judul="Baterai"><Baterai nilai={alat.baterai} /></Kartu>
        <Kartu warna={aktif.length ? 'merah' : alat.online ? 'ungu' : 'abu'} ikon="orang" judul="Status pengguna">
          {aktif.length ? 'Perlu dicek' : alat.online ? 'Aman' : 'Tidak diketahui'}</Kartu>
        <Kartu warna={aktif.length ? 'merah' : 'hijau'} ikon="awas" judul="Deteksi jatuh">{aktif.length ? aktif.length + ' aktif' : 'Tidak ada'}</Kartu>
      </div>
      <div className="dua">
        <section className="kartu"><h3>Pemantauan gerakan (akselerometer)</h3><GrafikSensor data={d.telemetri} /></section>
        <section className="kartu"><h3>Kejadian terakhir <a href="#/riwayat">Lihat semua</a></h3><Aktivitas data={milik.slice(0, 5)} nama={d.nama} /></section>
      </div>
    </>
  )
}
