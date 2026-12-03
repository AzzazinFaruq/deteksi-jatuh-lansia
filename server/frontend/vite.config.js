import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// `npm run dev` meneruskan /api ke `go run .` di :8000
export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api': 'http://localhost:8000' } },
  build: { assetsInlineLimit: 0 },
})
