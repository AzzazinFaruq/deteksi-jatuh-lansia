"use strict";

// ================== STATE ==================
const kejadian = new Map();   // id -> data kejadian
const perangkat = new Map();  // kode -> data perangkat
let batasOfflineMs = 90_000;
let suaraAktif = false;

const el = {
  koneksi: document.querySelector("#koneksi"),
  suara: document.querySelector("#suara"),
  panelAlarm: document.querySelector("#panel-alarm"),
  daftarAlarm: document.querySelector("#daftar-alarm"),
  daftarPerangkat: document.querySelector("#daftar-perangkat"),
  tplPerangkat: document.querySelector("#tpl-perangkat"),
  filter: document.querySelector("#filter"),
  riwayat: document.querySelector("#riwayat"),
  riwayatKosong: document.querySelector("#riwayat-kosong"),
};

const LABEL_STATUS = {
  alarm: "Alarm (menunggu dibatalkan)",
  darurat: "DARURAT",
  dibatalkan: "Dibatalkan",
  ditangani: "Ditangani",
};

// ================== UTIL ==================
const fmtWaktu = new Intl.DateTimeFormat("id-ID", {
  day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", second: "2-digit",
});

function sejak(iso) {
  const detik = Math.max(0, Math.round((Date.now() - Date.parse(iso)) / 1000));
  if (detik < 60) return detik + " dtk lalu";
  if (detik < 3600) return Math.floor(detik / 60) + " mnt lalu";
  if (detik < 86400) return Math.floor(detik / 3600) + " jam lalu";
  return Math.floor(detik / 86400) + " hari lalu";
}

function namaPerangkat(kode) {
  const p = perangkat.get(kode);
  return p && p.nama ? `${p.nama} (${kode})` : kode;
}

function isOnline(p) {
  return Date.now() - Date.parse(p.terakhir_aktif) < batasOfflineMs;
}

function badge(teks, kelas) {
  const s = document.createElement("span");
  s.className = "badge " + kelas;
  s.textContent = teks;
  return s;
}

async function api(url, options = {}) {
  const res = await fetch(url, { cache: "no-store", ...options });
  const body = await res.json().catch(() => ({}));
  if (!res.ok || !body.ok) throw new Error(body.message || body.error || "HTTP " + res.status);
  return body;
}

// ================== RENDER ==================
function renderPerangkat() {
  el.daftarPerangkat.replaceChildren();
  if (perangkat.size === 0) {
    const p = document.createElement("p");
    p.className = "kosong";
    p.textContent = "Belum ada perangkat. Nyalakan alat agar mengirim heartbeat.";
    el.daftarPerangkat.append(p);
  }

  for (const p of [...perangkat.values()].sort((a, b) => a.kode.localeCompare(b.kode))) {
    const node = el.tplPerangkat.content.cloneNode(true);
    const online = isOnline(p);
    node.querySelector(".p-nama").textContent = p.nama || p.kode;
    const st = node.querySelector(".p-status");
    st.textContent = online ? "Online" : "Offline";
    st.classList.add(online ? "online" : "offline");
    node.querySelector(".p-kode").textContent = "Kode: " + p.kode;
    node.querySelector(".p-aktif").textContent = "Terakhir aktif: " + sejak(p.terakhir_aktif);
    node.querySelector(".p-rssi").textContent = "Sinyal WiFi: " + (p.rssi ? p.rssi + " dBm" : "-");
    node.querySelector(".p-ubah").addEventListener("click", () => ubahNama(p));
    el.daftarPerangkat.append(node);
  }

  // Isi pilihan filter tanpa menghilangkan pilihan sekarang
  const dipilih = el.filter.value;
  el.filter.replaceChildren(new Option("Semua", ""));
  for (const kode of [...perangkat.keys()].sort()) {
    el.filter.append(new Option(namaPerangkat(kode), kode));
  }
  el.filter.value = dipilih;
}

function renderKejadian() {
  const semua = [...kejadian.values()].sort((a, b) => Date.parse(b.waktu) - Date.parse(a.waktu) || b.id - a.id);

  // Panel peringatan: kejadian yang belum selesai
  const aktif = semua.filter((k) => k.status === "alarm" || k.status === "darurat");
  el.daftarAlarm.replaceChildren();
  for (const k of aktif) {
    const item = document.createElement("div");
    item.className = "alarm-item " + k.status;

    const info = document.createElement("div");
    const judul = document.createElement("div");
    judul.className = "alarm-judul";
    judul.textContent = (k.status === "darurat" ? "🚨 DARURAT: " : "⚠️ Jatuh terdeteksi: ") + namaPerangkat(k.perangkat);
    const detail = document.createElement("div");
    detail.className = "muted";
    detail.textContent = `${fmtWaktu.format(new Date(k.waktu))} · ${sejak(k.waktu)} · benturan ${k.puncak_g} g` +
      (k.status === "alarm" ? " · lansia masih bisa membatalkan dari alat" : " · tidak dibatalkan, segera cek!");
    info.append(judul, detail);

    const tombol = document.createElement("button");
    tombol.className = "utama";
    tombol.textContent = "Sudah ditangani";
    tombol.addEventListener("click", () => tangani(k.id, tombol));

    item.append(info, tombol);
    el.daftarAlarm.append(item);
  }
  el.panelAlarm.hidden = aktif.length === 0;
  aturSirene(aktif.some((k) => k.status === "darurat"), aktif.length > 0);
  document.title = aktif.length ? `(${aktif.length}) ⚠️ Deteksi Jatuh` : "Dashboard Deteksi Jatuh";

  // Tabel riwayat
  const filter = el.filter.value;
  const baris = semua.filter((k) => !filter || k.perangkat === filter);
  el.riwayat.replaceChildren();
  for (const k of baris) {
    const tr = document.createElement("tr");
    const sel = (isi, kelas) => {
      const td = document.createElement("td");
      if (kelas) td.className = kelas;
      if (isi instanceof Node) td.append(isi); else td.textContent = String(isi);
      tr.append(td);
      return td;
    };
    sel(fmtWaktu.format(new Date(k.waktu)));
    sel(namaPerangkat(k.perangkat));
    sel(badge(LABEL_STATUS[k.status] || k.status, k.status));
    sel(Number(k.puncak_g).toFixed(2), "angka");
    sel(Number(k.puncak_dps).toFixed(0), "angka");
    sel(Number(k.tilt).toFixed(0), "angka");
    const aksi = sel("");
    if (k.status === "alarm" || k.status === "darurat") {
      const b = document.createElement("button");
      b.textContent = "Tangani";
      b.addEventListener("click", () => tangani(k.id, b));
      aksi.append(b);
    }
    el.riwayat.append(tr);
  }
  el.riwayatKosong.hidden = baris.length > 0;
}

// ================== AKSI ==================
async function tangani(id, tombol) {
  tombol.disabled = true;
  try {
    const { data } = await api(`api/kejadian/${id}/tangani`, { method: "PATCH" });
    kejadian.set(data.id, data);
    renderKejadian();
  } catch (e) {
    alert("Gagal menandai: " + e.message);
    tombol.disabled = false;
  }
}

async function ubahNama(p) {
  const nama = prompt(`Nama lansia untuk ${p.kode}:`, p.nama || "");
  if (nama === null) return;
  try {
    const { data } = await api(`api/perangkat/${encodeURIComponent(p.kode)}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ nama: nama.trim() }),
    });
    perangkat.set(data.kode, data);
    renderPerangkat();
    renderKejadian();
  } catch (e) {
    alert("Gagal menyimpan: " + e.message);
  }
}

async function muatSemua() {
  try {
    const [p, k] = await Promise.all([api("api/perangkat"), api("api/kejadian?limit=200")]);
    batasOfflineMs = (p.batas_offline_detik || 90) * 1000;
    perangkat.clear();
    for (const x of p.data) perangkat.set(x.kode, x);
    kejadian.clear();
    for (const x of k.data) kejadian.set(x.id, x);
    renderPerangkat();
    renderKejadian();
  } catch (e) {
    console.error("Gagal memuat data:", e);
  }
}

// ================== SUARA & NOTIFIKASI ==================
// Browser hanya mengizinkan suara setelah pengguna mengklik sesuatu,
// jadi suara harus diaktifkan manual lewat tombol.
let audioCtx = null;
let sireneTimer = null;

function bunyi(freq, durasiMs) {
  if (!audioCtx) return;
  const osc = audioCtx.createOscillator();
  const gain = audioCtx.createGain();
  osc.frequency.value = freq;
  gain.gain.value = 0.15;
  osc.connect(gain).connect(audioCtx.destination);
  osc.start();
  osc.stop(audioCtx.currentTime + durasiMs / 1000);
}

function aturSirene(darurat, adaAlarm) {
  clearInterval(sireneTimer);
  sireneTimer = null;
  if (!suaraAktif || !adaAlarm) return;
  const pola = darurat
    ? () => { bunyi(880, 250); setTimeout(() => bunyi(660, 250), 300); }
    : () => bunyi(660, 150);
  pola();
  sireneTimer = setInterval(pola, darurat ? 700 : 3000);
}

function notifikasi(k) {
  if (!("Notification" in window) || Notification.permission !== "granted") return;
  const judul = k.status === "darurat" ? "🚨 DARURAT" : "⚠️ Jatuh terdeteksi";
  new Notification(judul, { body: namaPerangkat(k.perangkat), tag: "kejadian-" + k.id });
}

el.suara.addEventListener("click", async () => {
  suaraAktif = !suaraAktif;
  if (suaraAktif) {
    audioCtx ??= new AudioContext();
    await audioCtx.resume();
    bunyi(880, 120);
    if ("Notification" in window && Notification.permission === "default") {
      await Notification.requestPermission();
    }
  }
  el.suara.textContent = suaraAktif ? "🔊 Suara aktif" : "🔇 Aktifkan suara & notifikasi";
  renderKejadian();
});

// ================== REAL-TIME (SSE) ==================
function sambungStream() {
  const es = new EventSource("api/stream");

  es.addEventListener("open", () => {
    el.koneksi.textContent = "Terhubung (real-time)";
    el.koneksi.className = "koneksi ok";
    muatSemua();  // sinkron ulang, siapa tahu ada event yang terlewat saat putus
  });

  es.addEventListener("error", () => {
    el.koneksi.textContent = "Terputus, mencoba lagi…";
    el.koneksi.className = "koneksi putus";
    // EventSource otomatis menyambung ulang
  });

  es.addEventListener("kejadian", (e) => {
    const k = JSON.parse(e.data);
    const lama = kejadian.get(k.id);
    kejadian.set(k.id, k);
    if (!lama || lama.status !== k.status) {
      if (k.status === "alarm" || k.status === "darurat") notifikasi(k);
    }
    renderKejadian();
  });

  es.addEventListener("perangkat", (e) => {
    const p = JSON.parse(e.data);
    perangkat.set(p.kode, p);
    renderPerangkat();
  });
}

el.filter.addEventListener("change", renderKejadian);

// Perbarui teks "x dtk lalu" & status online/offline secara berkala
setInterval(() => { renderPerangkat(); renderKejadian(); }, 10_000);

muatSemua();
sambungStream();
