// Scans every built page with axe-core against WCAG 2.2 A and AA, in both themes.
// Axe finds only the failures a machine can judge. Keyboard order, reduced motion,
// and whether alt text is any good still need the browser tests and a person.
import assert from 'node:assert/strict'
import { existsSync } from 'node:fs'
import { readFile, readdir } from 'node:fs/promises'
import { resolve } from 'node:path'
import { AxeBuilder } from '@axe-core/playwright'
import { chromium } from 'playwright'
import { outputFileRoute } from './lib/output-route.mjs'
import { root, serveBuild } from './lib/serve-build.mjs'

const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']
const THEMES = ['light', 'dark']
const WORKERS = 4

const scans = []
for (const file of (await readdir(root, { recursive: true })).filter((file) => file.endsWith('.html')).sort()) {
  if (/<meta[^>]+http-equiv="refresh"/i.test(await readFile(resolve(root, file), 'utf8'))) continue
  for (const theme of THEMES) scans.push({ route: outputFileRoute(file).split('/').map(encodeURIComponent).join('/'), theme, copied: existsSync(resolve('public', file)) })
}
assert.ok(scans.length > 0, 'The build must contain pages to scan')

const { origin, close } = await serveBuild()
const browser = await chromium.launch()
const total = scans.length
const failures = []

async function scan({ route, theme, copied }) {
  // Reduced motion settles entrance fades, which would otherwise be measured half transparent.
  const context = await browser.newContext({ reducedMotion: 'reduce' })
  try {
    await context.addInitScript((value) => localStorage.setItem('theme', value), theme)
    // Keep the check offline and repeatable.
    await context.route((url) => url.origin !== origin, (request) => request.abort())
    const page = await context.newPage()
    const response = await page.goto(new URL(route, origin).href, { waitUntil: 'load' })
    assert.equal(response.status(), 200, `${route} did not load`)
    // HTML decks in public/ bring their own theme switch instead of the site's.
    if (copied) await page.evaluate((value) => { document.documentElement.dataset.theme = value }, theme)
    else assert.equal(await page.locator('html').getAttribute('data-theme'), theme, `${route} ignored the ${theme} theme`)
    await page.evaluate(() => document.fonts.ready)
    const { violations } = await new AxeBuilder({ page }).withTags(TAGS).analyze()
    for (const { id, impact, help, helpUrl, nodes } of violations) {
      failures.push([
        `${route} (${theme}) ${id} [${impact}]: ${help}`,
        `  ${helpUrl}`,
        ...nodes.map(({ target, any }) => `  ${target.flat().join(' ')}${any[0] ? `: ${any[0].message}` : ''}`),
      ].join('\n'))
    }
  } finally {
    await context.close()
  }
}

try {
  await Promise.all(Array.from({ length: WORKERS }, async () => {
    for (let next = scans.shift(); next; next = scans.shift()) await scan(next)
  }))
} finally {
  await browser.close()
  await close()
}

assert.equal(failures.length, 0, `Accessibility violations:\n\n${failures.sort().join('\n\n')}`)
console.log(`Accessibility checks passed for ${total / THEMES.length} pages in ${THEMES.join(' and ')} themes (axe-core, WCAG 2.2 AA)`)
