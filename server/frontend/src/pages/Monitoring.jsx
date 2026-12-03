import { Badge, GrafikSensor, Judul, Kosong } from '../components/Bagian.jsx'
import { angka } from '../format.js'

export default function Monitoring({ d }) {
  const { alat, sensor: s } = d
  if (!alat) return <><Judul teks="Monitoring" /><Kosong>Belum ada perangkat.</Kosong></>
  const tilt = s?.tilt
  const miring = tilt > 60 // sama dengan FALL_TILT_DEG di firmware
  const baris = [['Akselerometer X', s && angka(s.ax) + ' g'], ['Akselerometer Y', s && angka(s.ay) + ' g'],
    ['Akselerometer Z', s && angka(s.az) + ' g'], ['Giroskop (gabungan)', s && angka(s.gyro, 1) + ' °/s'],
    ['Sinyal WiFi', alat.rssi ? alat.rssi + ' dBm' : null]]
  return (
    <>
      <Judul teks="Monitoring Real-Time" sub="Pantau data sensor secara langsung">
        <Badge warna={alat.online ? 'hijau' : 'abu'}>{alat.online ? 'Terhubung' : 'Terputus'}</Badge></Judul>
      <div className="dua rata">
        <section className="kartu postur"><h3>Posisi badan</h3>
          <svg viewBox="0 0 200 170" width="200" aria-hidden="true">
            <line x1="20" x2="180" y1="155" y2="155" stroke="#cbd5e6" strokeWidth="3" />
            <g transform={`rotate(${tilt ?? 0} 100 150)`} fill={tilt == null ? '#cbd5e6' : miring ? '#d92d3a' : '#16a05d'}>
              <circle cx="100" cy="35" r="15" /><rect x="82" y="54" width="36" height="96" rx="14" /><rect x="80" y="92" width="40" height="9" fill="#1b2a4e" />
            </g>
          </svg>
          <b className="besar">{tilt == null ? '-' : angka(tilt, 0) + '°'}</b>
          <p>{!s ? 'Tidak ada data sensor terbaru' : tilt == null ? 'Alat belum kalibrasi postur' : miring ? 'Miring / rebah' : 'Dalam batas posisi normal'}</p>
        </section>
        <section className="kartu"><h3>Data sensor</h3>
          <dl>{baris.map(([n, v]) => <div key={n}><dt>{n}</dt><dd>{v || '-'}</dd></div>)}</dl></section>
      </div>
      <section className="kartu"><h3>Grafik akselerometer</h3><GrafikSensor data={d.telemetri} /></section>
    </>
  )
}
