// Serves the production build on a free loopback port for checks that need a browser.
import assert from 'node:assert/strict'
import { createServer } from 'node:http'
import { readFile, stat } from 'node:fs/promises'
import { extname, resolve, sep } from 'node:path'

export const root = resolve('dist')
export function outputPath(pathname) {
  const path = resolve(root, `.${decodeURIComponent(pathname)}`)
  assert.ok(path === root || path.startsWith(root + sep), `Path escapes the public build: ${pathname}`)
  return path
}

const mimeTypes = new Map(Object.entries({
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.wasm': 'application/wasm',
  '.json': 'application/json; charset=utf-8',
  '.xml': 'application/xml; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.webp': 'image/webp',
  '.avif': 'image/avif',
  '.woff2': 'font/woff2',
}))

const server = createServer(async (request, response) => {
  try {
    let path = outputPath(new URL(request.url, 'http://localhost').pathname)
    if ((await stat(path)).isDirectory()) path = resolve(path, 'index.html')
    response.writeHead(200, { 'content-type': mimeTypes.get(extname(path)) ?? 'application/octet-stream' })
    response.end(await readFile(path))
  } catch {
    response.writeHead(404, { 'content-type': 'text/plain' })
    response.end('Not found')
  }
})

export async function serveBuild() {
  await new Promise((done) => server.listen(0, '127.0.0.1', done))
  return {
    origin: `http://127.0.0.1:${server.address().port}`,
    close: () => new Promise((done) => server.close(done)),
  }
}
