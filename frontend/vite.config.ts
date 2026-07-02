import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// The app is fully client-side (see src/api.ts) and deploys as a static
// site to GitHub Pages at https://<user>.github.io/aichallenge/, so it
// needs to be built with that subpath as its base. Local dev still serves
// from '/'. Override with VITE_BASE_PATH if the repo is ever renamed/forked.
// https://vite.dev/config/
export default defineConfig(({ command }) => ({
  plugins: [react(), tailwindcss()],
  base: command === 'build' ? (process.env.VITE_BASE_PATH || '/aichallenge/') : '/',
}))
