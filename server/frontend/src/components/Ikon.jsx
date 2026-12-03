const P = {
  rumah: 'M3 11l9-8 9 8v10h-6v-6H9v6H3z',
  denyut: 'M2 12h4l3-8 5 16 3-8h5',
  riwayat: 'M12 3a9 9 0 1 0 .01 0M12 7v5l3 2',
  lonceng: 'M6 16V10a6 6 0 0 1 12 0v6l2 2H4zM10 21h4',
  atur: 'M4 7h9M17 7h3M4 17h3M11 17h9M13 5v4h4V5zM7 15v4h4v-4z',
  bantuan: 'M12 3a9 9 0 1 0 .01 0M9.500 9.500a2.500 2.500 0 1 1 3.500 2.300c-.7.4-1 .8-1 1.700M12 17v.01',
  keluar: 'M14 4H5v16h9M10 12h11M17 8l4 4-4 4',
  baterai: 'M8 5h8v16H8zM10 2h4v3M10.500 17h3M10.500 13h3',
  orang: 'M12 4a4 4 0 1 0 .01 0M4 21a8 7 0 0 1 16 0',
  awas: 'M12 3l10 18H2zM12 10v5M12 18v.01',
  cek: 'M12 3a9 9 0 1 0 .01 0M8 12l3 3 5-6',
  sabuk: 'M2 9h20v6H2zM8 7h8v10H8z',
  telepon: 'M5 3h4l2 5-3 2a12 12 0 0 0 6 6l2-3 5 2v4a2 2 0 0 1-2 2A17 17 0 0 1 3 5a2 2 0 0 1 2-2z',
  suara: 'M4 9v6h4l5 4V5L8 9zM16 9a4 4 0 0 1 0 6M19 6a8 8 0 0 1 0 12',
  bisu: 'M4 9v6h4l5 4V5L8 9zM17 9l5 6M22 9l-5 6',
}
export default function Ikon({ n, s = 20 }) {
  return (
    <svg width={s} height={s} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={P[n]} /></svg>
  )
}
export const Logo = ({ s = 52 }) => (
  <div className="logo">
    <svg width={s} height={s} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
      <path d="M12 1.500l8.500 3v6.500c0 5.500-3.500 9.500-8.500 11.500-5-2-8.500-6-8.500-11.500V4.500z" />
      <circle cx="12" cy="9" r="2.500" fill="currentColor" /><path d="M7 17a5 4 0 0 1 10 0z" fill="currentColor" />
    </svg>
    <b>SafeBelt</b>
  </div>
)
