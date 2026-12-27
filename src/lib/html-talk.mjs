// HTML decks are self-contained reveal.js folders: index.html plus its assets,
// linked by relative paths. They are served from public/talks/<slug>/, where
// index.html becomes present.html because /talks/<slug>/ is the talk's page.
import { cp, mkdtemp, readFile, readdir, rm, stat, writeFile } from 'node:fs/promises'
import { createServer } from 'node:http'
import { basename, extname, join, posix, resolve, sep } from 'node:path'
import { fromHtml } from 'hast-util-from-html'
import { chromium } from 'playwright'
import { EXIT, visit } from 'unist-util-visit'
import { parse, stringify } from 'yaml'
import { TALK_TOPICS } from './talk-topics.mjs'

const SLUG = /^[a-z0-9]+(?:-[a-z0-9]+)*$/
const TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.htm': 'text/html; charset=utf-8',
  '.css': 'text/css',
  '.js': 'text/javascript',
  '.mjs': 'text/javascript',
  '.json': 'application/json',
  '.wasm': 'application/wasm',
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

// Module scripts and fonts need HTTP, so file:// is not enough. The deck is
// served at its public path, so links that would break once published fail here.
async function serve(root, publicPath) {
  const base = resolve(root)
  const server = createServer(async (request, response) => {
    try {
      const pathname = decodeURIComponent(new URL(request.url, 'http://localhost').pathname)
      if (!pathname.startsWith(publicPath)) throw new Error('Outside the deck')
      const path = resolve(base, pathname.slice(publicPath.length), pathname.endsWith('/') ? 'index.html' : '')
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

// Pass a browser to open many decks without starting one for each.
export async function withDeck(directory, slug, { query = '', viewport, browser: shared }, use) {
  const server = await serve(directory, `/talks/${slug}/`)
  let browser
  let context
  try {
    browser = shared ?? await chromium.launch()
    // Reduced motion settles entrance animations before anything is captured.
    context = await browser.newContext({ viewport, reducedMotion: 'reduce' })
    const page = await context.newPage()
    const errors = []
    page.on('pageerror', (error) => errors.push(error.message))
    page.on('response', (response) => {
      if (response.status() >= 400 && response.url().startsWith(server.url) && !response.url().endsWith('/favicon.ico')) {
        errors.push(`Missing file: ${new URL(response.url()).pathname}`)
      }
    })
    await page.goto(`${server.url}/talks/${slug}/present.html${query}`)
    await page.waitForFunction(() => window.Reveal?.isReady(), undefined, { timeout: 15000 })
      .catch(() => { throw new Error(`The deck did not start. ${errors.join('; ')}`) })
    await page.evaluate(() => document.fonts.ready.then(() => undefined))
    const result = await use(page)
    if (errors.length) throw new Error(`The deck has errors. ${errors.join('; ')}`)
    return result
  } finally {
    await context?.close()
    if (!shared) await browser?.close()
    server.close()
  }
}

export async function exportDeckPdf(directory, slug, output, browser, site = 'https://raghib.io') {
  await withDeck(directory, slug, { query: '?print-pdf', viewport: { width: 1280, height: 720 }, browser }, async (page) => {
    await page.locator('.pdf-page').first().waitFor()
    // A PDF keeps absolute links, and this server is gone when somebody reads it.
    await page.evaluate((origin) => {
      const here = location.href.split('#')[0]
      for (const link of document.querySelectorAll('a[href]')) {
        const url = new URL(link.href, location.href)
        if (url.origin !== location.origin || url.href.split('#')[0] === here) continue
        link.href = origin + url.pathname + url.search + url.hash
      }
    }, site)
    await page.pdf({ path: output, preferCSSPageSize: true, printBackground: true })
  })
}

const REPLACED = /^(robots|og:(url|image).*|twitter:(card|image).*)$/i

function replaceHead(html, tags, isReplaced) {
  const removed = []
  // Parsed positions, because a script may contain the text "</head>".
  let insertAt = 0
  visit(fromHtml(html, { verbose: true }), (node) => {
    if (node.type === 'doctype') insertAt = node.position?.end.offset ?? insertAt
    if (node.type !== 'element') return
    const { opening, closing } = node.data?.position ?? {}
    if (node.tagName === 'html') insertAt = opening?.end.offset ?? insertAt
    if (node.tagName === 'head') insertAt = closing?.start.offset ?? opening?.end.offset ?? insertAt
    if (isReplaced(node) && node.position) removed.push([node.position.start.offset, node.position.end.offset])
  })
  const keep = (from, to) => {
    let kept = ''
    for (const [start, end] of removed) {
      if (end <= from || start >= to) continue
      kept += html.slice(from, start)
      from = end
    }
    return kept + html.slice(from, to)
  }
  return `${keep(0, insertAt)}${tags.map((tag) => `  ${tag}\n`).join('')}${keep(insertAt, html.length)}`
}

// The talk page is the canonical, indexable one, as with Marp presentations.
export function publicDeckHtml(html, canonical) {
  return replaceHead(html, [
    '<meta name="robots" content="noindex">',
    `<link rel="canonical" href="${canonical}">`,
    `<meta property="og:url" content="${canonical}">`,
    `<meta property="og:image" content="${canonical}social.png">`,
    '<meta name="twitter:card" content="summary_large_image">',
    `<meta name="twitter:image" content="${canonical}social.png">`,
  ], ({ tagName, properties }) =>
    (tagName === 'link' && properties.rel?.includes('canonical'))
    || (tagName === 'meta' && REPLACED.test(properties.name ?? properties.property ?? '')))
}

// Demo or notes pages inside a deck folder are not pages of the site.
const unlistedHtml = (html) => replaceHead(html, ['<meta name="robots" content="noindex">'],
  ({ tagName, properties }) => tagName === 'meta' && /^robots$/i.test(properties.name ?? ''))

// The deck's index.html is published as present.html, so links to it must follow.
function relinkDeck(html, file) {
  const page = new URL(file.split(sep).map(encodeURIComponent).join('/'), 'http://deck/')
  const tree = fromHtml(html, { verbose: true })
  let base = page
  visit(tree, 'element', ({ tagName, properties }) => {
    if (tagName !== 'base' || typeof properties.href !== 'string') return
    if (URL.canParse(properties.href, page.href)) base = new URL(properties.href, page)
    return EXIT
  })
  const edits = []
  visit(tree, 'element', ({ tagName, properties, data }) => {
    if (tagName === 'base') return
    for (const name of ['href', 'src']) {
      const link = properties[name]
      const at = data?.position?.properties?.[name]
      if (typeof link !== 'string' || (base === page && link.startsWith('#')) || !at || !URL.canParse(link, base.href)) continue
      const target = new URL(link, base)
      if (target.origin !== page.origin || link.startsWith('/') || !['/', '/index.html'].includes(target.pathname)) continue
      const path = posix.relative(base.pathname.replace(/[^/]*$/, ''), '/present.html')
      edits.push([at.start.offset, at.end.offset, `${name}="${path}${target.search.replaceAll('&', '&amp;')}${target.hash.replaceAll('&', '&amp;')}"`])
    }
  })
  return edits.reverse().reduce((result, [start, end, text]) => result.slice(0, start) + text + result.slice(end), html)
}

/**
 * @param {string} source
 * @param {{ root?: string, site?: string, slug?: string, date?: string, kind?: string, topic?: string }} [options]
 */
export async function addTalk(source, {
  root = '.',
  site = 'https://raghib.io',
  slug = basename(resolve(source)),
  date,
  kind,
  topic,
} = {}) {
  if (!SLUG.test(slug)) throw new Error(`"${slug}" is not a valid address. Use lowercase letters, digits, and hyphens.`)
  if (!await exists(join(source, 'index.html'))) throw new Error(`${source} has no index.html`)

  const target = join(root, 'public/talks', slug)
  const entry = join(root, 'src/content/talks', `${slug}.md`)
  const previous = await exists(entry) ? talkFrontmatter(await readFile(entry, 'utf8')) : {}
  if (await exists(entry) && previous.deck !== 'html') throw new Error(`${slug} is already a Marp talk`)

  const published = String(date ?? previous.date ?? new Date().toISOString().slice(0, 10))
  const format = kind ?? previous.kind ?? 'talk'
  const section = topic ?? previous.topic
  const day = new Date(published)
  if (!/^\d{4}-\d{2}-\d{2}$/.test(published) || Number.isNaN(day.valueOf()) || !day.toISOString().startsWith(published)) {
    throw new Error(`"${published}" is not a date. Use YYYY-MM-DD.`)
  }
  if (!['talk', 'workshop'].includes(format)) throw new Error(`"${format}" is not a kind. Use talk or workshop.`)

  if (!Object.hasOwn(TALK_TOPICS, section ?? '')) {
    throw new Error(`${section === undefined ? 'A new deck needs a topic' : `"${section}" is not a topic`}. Use one of: ${Object.keys(TALK_TOPICS).join(', ')}.`)
  }

  const html = await readFile(join(source, 'index.html'), 'utf8')
  // Build beside the target, so a broken deck never replaces a working one.
  const staging = await mkdtemp(join(root, '.talk-'))
  try {
    await cp(source, staging, {
      recursive: true,
      // Links would still point into the source folder.
      dereference: true,
      // Hidden files such as .git or .env are not part of a deck, and all of it becomes public.
      filter: (path) => path === source || !basename(path).startsWith('.'),
    })
    await rm(join(staging, 'index.html'))
    for (const file of (await readdir(staging, { recursive: true })).filter((name) => /\.html?$/i.test(name))) {
      await writeFile(join(staging, file), unlistedHtml(relinkDeck(await readFile(join(staging, file), 'utf8'), file)))
    }
    await writeFile(join(staging, 'present.html'), publicDeckHtml(relinkDeck(html, 'index.html'), `${site}/talks/${slug}/`))

    const deck = await withDeck(staging, slug, { viewport: { width: 1200, height: 630 } }, async (page) => {
      const details = await page.evaluate(() => ({
        title: document.title.trim(),
        description: document.querySelector('meta[name="description"]')?.content.trim(),
        slides: window.Reveal.getTotalSlides(),
      }))
      // reveal.js loads media as its slide comes near, so visit them all,
      // including the uncounted ones that getTotalSlides leaves out.
      const every = '.reveal .slides section:not(.stack)'
      for (let slide = 0; slide < await page.locator(every).count(); slide++) {
        await page.evaluate(([selector, index]) => {
          const { h, v } = window.Reveal.getIndices(document.querySelectorAll(selector)[index])
          window.Reveal.slide(h, v)
        }, [every, slide])
        await page.waitForTimeout(50)
      }
      await page.evaluate(() => window.Reveal.slide(0, 0))
      await page.waitForTimeout(500)
      await page.addStyleTag({ content: '.reveal .controls, .reveal .progress, .reveal .slide-number, .reveal button { display: none !important; }' })
      await page.screenshot({ path: join(staging, 'social.png') })
      return details
    })
    if (!deck.title || !deck.description) throw new Error('The deck needs a <title> and a description meta tag')
    if (!deck.slides) throw new Error('The deck has no slides')

    await rm(target, { recursive: true, force: true })
    await cp(staging, target, { recursive: true })
    await writeFile(entry, `---\n${stringify({
      // Keeps what was added by hand, such as events and links.
      ...previous,
      title: deck.title,
      description: deck.description,
      date: published,
      kind: format,
      topic: section,
      deck: 'html',
      slides: deck.slides,
    }, { lineWidth: 0 })}---\n`)
    return { slug, topic: section, ...deck }
  } finally {
    await rm(staging, { recursive: true, force: true })
  }
}
