// HTML decks are self-contained reveal.js folders: index.html plus its assets,
// linked by relative paths. They are served from public/talks/<slug>/, where
// index.html becomes present.html because /talks/<slug>/ is the talk's page.
import { cp, mkdtemp, readFile, rm, stat, writeFile } from 'node:fs/promises'
import { createServer } from 'node:http'
import { basename, extname, join, resolve, sep } from 'node:path'
import { chromium } from 'playwright'
import { parse, stringify } from 'yaml'

const SLUG = /^[a-z0-9]+(?:-[a-z0-9]+)*$/
const TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css',
  '.js': 'text/javascript',
  '.mjs': 'text/javascript',
  '.json': 'application/json',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.woff2': 'font/woff2',
}

const exists = (path) => stat(path).then(() => true, () => false)

export function talkFrontmatter(markdown) {
  return parse(/^---\r?\n([\s\S]*?)\r?\n---/.exec(markdown)?.[1] ?? '') ?? {}
}

// Module scripts and fonts need HTTP, so file:// is not enough.
async function serve(root) {
  const base = resolve(root)
  const server = createServer(async (request, response) => {
    try {
      const path = resolve(base, `.${decodeURIComponent(new URL(request.url, 'http://localhost').pathname)}`)
      if (!path.startsWith(base + sep)) throw new Error('Outside the served folder')
      const body = await readFile(path)
      response.writeHead(200, { 'Content-Type': TYPES[extname(path)] ?? 'application/octet-stream' }).end(body)
    } catch {
      response.writeHead(404).end()
    }
  })
  await new Promise((done) => server.listen(0, '127.0.0.1', done))
  return { url: `http://127.0.0.1:${server.address().port}`, close: () => server.close() }
}

export async function withDeck(directory, { query = '', viewport }, use) {
  const server = await serve(directory)
  const browser = await chromium.launch()
  try {
    // Reduced motion settles entrance animations before anything is captured.
    const page = await browser.newPage({ viewport, reducedMotion: 'reduce' })
    const errors = []
    page.on('pageerror', (error) => errors.push(error.message))
    page.on('response', (response) => {
      if (response.status() >= 400 && response.url().startsWith(server.url) && !response.url().endsWith('/favicon.ico')) {
        errors.push(`Missing file: ${new URL(response.url()).pathname}`)
      }
    })
    await page.goto(`${server.url}/present.html${query}`)
    await page.waitForFunction(() => window.Reveal?.isReady(), undefined, { timeout: 15000 })
      .catch(() => { throw new Error(`The deck did not start. ${errors.join('; ')}`) })
    await page.evaluate(() => document.fonts.ready.then(() => undefined))
    const result = await use(page)
    if (errors.length) throw new Error(`The deck has errors. ${errors.join('; ')}`)
    return result
  } finally {
    await browser.close()
    server.close()
  }
}

export async function exportDeckPdf(directory, output) {
  await withDeck(directory, { query: '?print-pdf', viewport: { width: 1280, height: 720 } }, async (page) => {
    await page.locator('.pdf-page').first().waitFor()
    await page.pdf({ path: output, preferCSSPageSize: true, printBackground: true })
  })
}

// The talk page is the canonical, indexable one, as with Marp presentations.
export function publicDeckHtml(html, canonical) {
  const cleaned = html
    .replace(/[ \t]*<meta\s[^>]*(?:name="robots"|property="og:(?:url|image)[^"]*"|name="twitter:(?:card|image)[^"]*")[^>]*>\n?/gi, '')
    .replace(/[ \t]*<link\s[^>]*rel="canonical"[^>]*>\n?/gi, '')
  return cleaned.replace(/<\/head>/i, () => `  <meta name="robots" content="noindex">
  <link rel="canonical" href="${canonical}">
  <meta property="og:url" content="${canonical}">
  <meta property="og:image" content="${canonical}social.png">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="${canonical}social.png">
</head>`)
}

/**
 * @param {string} source
 * @param {{ root?: string, site?: string, slug?: string, date?: string, kind?: string }} [options]
 */
export async function addTalk(source, {
  root = '.',
  site = 'https://raghib.io',
  slug = basename(resolve(source)),
  date,
  kind,
} = {}) {
  if (!SLUG.test(slug)) throw new Error(`"${slug}" is not a valid address. Use lowercase letters, digits, and hyphens.`)
  if (!await exists(join(source, 'index.html'))) throw new Error(`${source} has no index.html`)

  const target = join(root, 'public/talks', slug)
  const entry = join(root, 'src/content/talks', `${slug}.md`)
  const previous = await exists(entry) ? talkFrontmatter(await readFile(entry, 'utf8')) : {}
  if (await exists(entry) && previous.deck !== 'html') throw new Error(`${slug} is already a Marp talk`)

  const html = await readFile(join(source, 'index.html'), 'utf8')
  // Build beside the target, so a broken deck never replaces a working one.
  const staging = await mkdtemp(join(root, '.talk-'))
  try {
    await cp(source, staging, { recursive: true, filter: (path) => basename(path) !== '.DS_Store' })
    await rm(join(staging, 'index.html'))
    await writeFile(join(staging, 'present.html'), publicDeckHtml(html, `${site}/talks/${slug}/`))

    const deck = await withDeck(staging, { viewport: { width: 1200, height: 630 } }, async (page) => {
      const details = await page.evaluate(() => ({
        title: document.title.trim(),
        description: document.querySelector('meta[name="description"]')?.content.trim(),
        slides: window.Reveal.getTotalSlides(),
      }))
      await page.addStyleTag({ content: '.reveal .controls, .reveal .progress, .reveal .slide-number { display: none !important; }' })
      await page.screenshot({ path: join(staging, 'social.png') })
      return details
    })
    if (!deck.title || !deck.description) throw new Error('The deck needs a <title> and a description meta tag')

    await rm(target, { recursive: true, force: true })
    await cp(staging, target, { recursive: true })
    await writeFile(entry, `---\n${stringify({
      title: deck.title,
      description: deck.description,
      date: date ?? previous.date ?? new Date().toISOString().slice(0, 10),
      kind: kind ?? previous.kind ?? 'talk',
      deck: 'html',
      slides: deck.slides,
    }, { lineWidth: 0 })}---\n`)
    return { slug, ...deck }
  } finally {
    await rm(staging, { recursive: true, force: true })
  }
}
