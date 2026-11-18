import { build } from 'esbuild'
import { cp, mkdir, rm } from 'node:fs/promises'

await rm('dist', { recursive: true, force: true })
await mkdir('dist/assets', { recursive: true })

await build({
  entryPoints: ['src/main.jsx'],
  bundle: true,
  minify: true,
  sourcemap: true,
  outdir: 'dist/assets',
  entryNames: 'app',
  assetNames: '[name]',
  jsx: 'automatic',
  logLevel: 'info',
})

await cp('index.html', 'dist/index.html')

