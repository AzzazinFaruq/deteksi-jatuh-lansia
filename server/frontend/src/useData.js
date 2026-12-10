import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api.js'
import { notifikasi } from './suara.js'

const MAKS = 300

// Semua data dashboard + sambungan real-time (SSE)
export function useData() {
  const [perangkat, setPerangkat] = useState([])
  const [kejadian, setKejadian] = useState([])
  const [telemetri, setTelemetri] = useState([])
  const [perintah, setPerintah] = useState([]) // riwayat perintah ke alat, terbaru dulu
  const [terhubung, setTerhubung] = useState(false)
  const [galat, setGalat] = useState('')
  const [siap, setSiap] = useState(false)
  const [pilihan, setPilihan] = useState(localStorage.getItem('perangkat') || '')
  const [batas, setBatas] = useState(90)
  const [kal, setKal] = useState({}) // status kalibrasi terakhir per perangkat (dari SSE)
  const [, detak] = useState(0)

  const kode = perangkat.some((p) => p.kode === pilihan) ? pilihan : perangkat[0]?.kode || ''
  const ref = useRef({})
  ref.current = { kode, perangkat, kejadian }

  const gantiPerangkat = (p) => setPerangkat((l) =>
    [...l.filter((x) => x.kode !== p.kode), p].sort((a, b) => a.kode.localeCompare(b.kode)))
  const gantiKejadian = (k) => setKejadian((l) =>
    [...l.filter((x) => x.id !== k.id), k].sort((a, b) => b.id - a.id))
  const gantiPerintah = (p) => setPerintah((l) =>
    [...l.filter((x) => x.id !== p.id), p].sort((a, b) => b.id - a.id))

  const muat = useCallback(async () => {
    try {
      const [p, k, r] = await Promise.all([api('/perangkat'), api('/kejadian?limit=500'), api('/riwayat-perintah?limit=500')])
      setPerangkat(p.data || [])
      setBatas(p.batas_offline_detik)
      setKejadian(k.data || [])
      setPerintah(r.data || [])
      setGalat('')
      setSiap(true)
    } catch (e) { setGalat(e.message) }
  }, [])

  const muatTelemetri = useCallback(async (k) => {
    if (!k) return
    try {
      const r = await api('/telemetri?perangkat=' + encodeURIComponent(k))
      if (ref.current.kode === k) setTelemetri(r.data)
    } catch { /* grafik terisi lagi dari data berikutnya */ }
  }, [])

  useEffect(() => { setTelemetri([]); muatTelemetri(kode) }, [kode, muatTelemetri])

  useEffect(() => {
    let es, ulang
    const sambung = () => {
      es = new EventSource('/api/stream')
      es.onopen = () => { setTerhubung(true); muat(); muatTelemetri(ref.current.kode) }
      es.onerror = () => {
        setTerhubung(false)
        // CLOSED = ditolak server (mis. 401/502), browser tidak mencoba lagi sendiri
        if (es.readyState === EventSource.CLOSED) {
          muat() // memunculkan halaman login kalau sesi habis
          clearTimeout(ulang)
          ulang = setTimeout(sambung, 5000)
        }
      }
      es.addEventListener('perangkat', (e) => gantiPerangkat(JSON.parse(e.data)))
      es.addEventListener('kejadian', (e) => {
        const k = JSON.parse(e.data)
        const lama = ref.current.kejadian.find((x) => x.id === k.id)
        if (lama?.status !== k.status && (k.status === 'alarm' || k.status === 'darurat')) {
          notifikasi(k, ref.current.perangkat.find((p) => p.kode === k.perangkat)?.nama || k.perangkat)
        }
        gantiKejadian(k)
      })
      es.addEventListener('perintah', (e) => gantiPerintah(JSON.parse(e.data)))
      es.addEventListener('kalibrasi', (e) => {
        const k = JSON.parse(e.data)
        setKal((l) => ({ ...l, [k.perangkat]: k }))
      })
      es.addEventListener('telemetri', (e) => {
        const t = JSON.parse(e.data)
        if (t.perangkat === ref.current.kode) setTelemetri((l) => [...l, t].slice(-MAKS))
      })
    }
    sambung()
    const jamTimer = setInterval(() => detak((n) => n + 1), 5000) // "x dtk lalu" & online/offline
    return () => { es.close(); clearTimeout(ulang); clearInterval(jamTimer) }
  }, [muat, muatTelemetri])

  const daftar = perangkat.map((p) => ({ ...p, online: Date.now() - Date.parse(p.terakhir_aktif) < batas * 1000 }))
  const akhir = telemetri.at(-1)
  return {
    perangkat: daftar, alat: daftar.find((p) => p.kode === kode), kejadian, telemetri, perintah, terhubung, galat, siap,
    sensor: akhir && Date.now() - Date.parse(akhir.waktu) < 15000 ? akhir : null, // data basi tidak ditampilkan sebagai "sekarang"
    nama: (k) => daftar.find((p) => p.kode === k)?.nama || k,
    pilih: (k) => { localStorage.setItem('perangkat', k); setPilihan(k) },
    muat,
    tangani: async (id) => gantiKejadian((await api(`/kejadian/${id}/tangani`, 'PATCH')).data),
    kal: kal[kode],
    kalibrasi: (k, jenis) => api('/perangkat/' + encodeURIComponent(k) + '/kalibrasi', 'POST', { jenis }),
    simpan: async (k, isi) => gantiPerangkat((await api('/perangkat/' + encodeURIComponent(k), 'PATCH', isi)).data),
  }
}
