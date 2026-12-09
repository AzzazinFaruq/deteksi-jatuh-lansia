import { useEffect, useState } from 'react'
import { api } from './api.js'
import { useData } from './useData.js'
import { isAktif, tampilPeringatan } from './format.js'
import * as suara from './suara.js'
import Ikon, { Logo } from './components/Ikon.jsx'
import { Peringatan } from './components/Bagian.jsx'
import Login from './pages/Login.jsx'
import Dashboard from './pages/Dashboard.jsx'
import Monitoring from './pages/Monitoring.jsx'
import Riwayat from './pages/Riwayat.jsx'
import Notifikasi from './pages/Notifikasi.jsx'
import Pengaturan from './pages/Pengaturan.jsx'
import Bantuan from './pages/Bantuan.jsx'

const MENU = {
  dashboard: ['Dashboard', 'rumah', Dashboard], monitoring: ['Monitoring', 'denyut', Monitoring],
  riwayat: ['Riwayat', 'riwayat', Riwayat], notifikasi: ['Notifikasi', 'lonceng', Notifikasi],
  pengaturan: ['Pengaturan', 'atur', Pengaturan], bantuan: ['Bantuan', 'bantuan', Bantuan],
}
const bacaHash = () => { const h = location.hash.slice(2); return Object.hasOwn(MENU, h) ? h : 'dashboard' }

function Aplikasi({ user, keluar }) {
  const d = useData()
  const [hal, setHal] = useState(bacaHash)
  const [bersuara, setBersuara] = useState(false)
  useEffect(() => {
    const f = () => { setHal(bacaHash()); scrollTo(0, 0) }
    addEventListener('hashchange', f)
    return () => removeEventListener('hashchange', f)
  }, [])

  const aktif = d.kejadian.filter(isAktif)
  const tingkat = aktif.some((k) => k.status === 'darurat') ? 'darurat' : aktif.length ? 'alarm' : ''
  useEffect(() => { suara.sirene(bersuara ? tingkat : ''); return () => suara.sirene('') }, [bersuara, tingkat])
  useEffect(() => { document.title = (aktif.length ? `(${aktif.length}) JATUH! ` : '') + 'SafeBelt' }, [aktif.length])

  const tombolSuara = async () => {
    if (!bersuara) await suara.aktifkan()
    setBersuara(!bersuara)
  }
  const Halaman = MENU[hal][2]
  return (
    <div className="rangka">
      <aside><Logo />
        <nav>{Object.entries(MENU).map(([k, [n, i]]) => (
          <a key={k} href={'#/' + k} className={k === hal ? 'kini' : ''} aria-current={k === hal ? 'page' : undefined}><Ikon n={i} /><span>{n}</span></a>))}</nav>
        <button className="keluar" onClick={keluar}><Ikon n="keluar" /><span>Keluar</span></button>
      </aside>
      <main>
        <div className="atas">
          <select aria-label="Perangkat" value={d.alat?.kode || ''} onChange={(e) => d.pilih(e.target.value)}>
            {!d.alat && <option value="">Belum ada perangkat</option>}
            {d.perangkat.map((p) => <option key={p.kode} value={p.kode}>{p.nama || p.kode}</option>)}</select>
          <span className={'badge ' + (d.terhubung ? 'hijau' : 'merah')}>{d.terhubung ? 'Real-time' : 'Menyambung…'}</span>
          <button className="ikon" onClick={tombolSuara} aria-pressed={bersuara} title={bersuara ? 'Matikan suara' : 'Aktifkan suara & notifikasi'} aria-label="Suara dan notifikasi"><Ikon n={bersuara ? 'suara' : 'bisu'} /></button>
          <a className="ikon" href="#/notifikasi" aria-label={aktif.length + ' peringatan aktif'}><Ikon n="lonceng" />{aktif.length > 0 && <i>{aktif.length}</i>}</a>
          <button className="ikon hp" onClick={keluar} aria-label="Keluar"><Ikon n="keluar" /></button>
        </div>
        {d.galat && <p className="galat" role="alert">Gagal memuat data: {d.galat}</p>}
        {hal !== 'notifikasi' && d.kejadian.filter(tampilPeringatan).map((k) => <Peringatan key={k.id} k={k} d={d} />)}
        {d.siap ? <Halaman d={d} user={user} /> : <p className="kosong">Memuat…</p>}
      </main>
    </div>
  )
}

export default function App() {
  const [user, setUser] = useState(undefined) // undefined = belum dicek, null = belum login
  const [galat, setGalat] = useState('')
  useEffect(() => {
    const habis = () => setUser(null)
    addEventListener('sesi-habis', habis)
    api('/sesi').then((r) => setUser(r.username)).catch((e) => { if (e.status !== 401) setGalat(e.message) })
    return () => removeEventListener('sesi-habis', habis)
  }, [])
  const keluar = async () => {
    try { await api('/logout', 'POST'); setUser(null) } catch (e) { alert('Gagal keluar: ' + e.message) }
  }
  if (user === undefined) return <p className="kosong">{galat ? <>Server tidak bisa dihubungi. <button onClick={() => location.reload()}>Coba lagi</button></> : 'Memuat…'}</p>
  return user === null ? <Login masuk={setUser} /> : <Aplikasi user={user} keluar={keluar} />
}
