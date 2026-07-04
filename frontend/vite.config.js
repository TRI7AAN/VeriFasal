import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
  ],
  server: {
    proxy: {
      '/auth': 'http://127.0.0.1:8000',
      '/submit-claim': 'http://127.0.0.1:8000',
      '/get-plots': 'http://127.0.0.1:8000',
      '/get-claim': 'http://127.0.0.1:8000',
      '/get-claims': 'http://127.0.0.1:8000',
      '/my-claims': 'http://127.0.0.1:8000',
      '/claim-image': 'http://127.0.0.1:8000',
    },
  },
})
