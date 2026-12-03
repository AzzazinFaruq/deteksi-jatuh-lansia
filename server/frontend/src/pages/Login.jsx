import { useState } from 'react'
import { api } from '../api.js'
import { Logo } from '../components/Ikon.jsx'

export default function Login({ masuk }) {
  const [galat, setGalat] = useState('')
  const [sibuk, setSibuk] = useState(false)
  const [lihat, setLihat] = useState(false)
  const kirim = async (e) => {
    e.preventDefault()
    const f = new FormData(e.target)
    setSibuk(true); setGalat('')
    try {
      const r = await api('/login', 'POST', { username: f.get('username'), password: f.get('password'), ingat: f.has('ingat') })
      masuk(r.username)
    } catch (err) { setGalat(err.message); setSibuk(false) }
  }
  return (
    <main className="login">
      <section className="sampul"><Logo s={84} /><p>Fall Detection System</p><h2>Lebih aman,<br />di setiap langkah.</h2></section>
      <form onSubmit={kirim}>
        <h1>Selamat Datang!</h1><p className="muted">Masuk untuk memantau keluarga Anda</p>
        <label>Username<input name="username" autoComplete="username" required autoFocus /></label>
        <label>Password<input name="password" type={lihat ? 'text' : 'password'} autoComplete="current-password" required /></label>
        <label className="centang"><input type="checkbox" checked={lihat} onChange={(e) => setLihat(e.target.checked)} /> Tampilkan password</label>
        <label className="centang"><input type="checkbox" name="ingat" /> Ingat saya (30 hari)</label>
        {galat && <p className="galat" role="alert">{galat}</p>}
        <button className="tombol" disabled={sibuk}>{sibuk ? 'Memeriksa…' : 'Masuk'}</button>
      </form>
    </main>
  )
}
