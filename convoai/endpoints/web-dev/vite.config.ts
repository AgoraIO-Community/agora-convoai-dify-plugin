import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  base: './',
  publicDir: false,
  build: {
    emptyOutDir: true,
    assetsDir: '',       // Keep assets in the root of the output folder
    outDir: '../web/release',       // Output folder
  }
})
