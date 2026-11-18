import { context } from 'esbuild'
import { cp, mkdir } from 'node:fs/promises'

await mkdir('dist/assets', { recursive: true })
await cp('index.html', 'dist/index.html')

const buildContext = await context({
  entryPoints: ['src/main.jsx'],
  bundle: true,
  sourcemap: true,
  outdir: 'dist/assets',
  entryNames: 'app',
  assetNames: '[name]',
  jsx: 'automatic',
  logLevel: 'info',
})

await buildContext.watch()
const server = await buildContext.serve({ servedir: 'dist', host: '127.0.0.1', port: 5173 })
console.log(`StorePilot dashboard running at http://${server.host}:${server.port}`)

