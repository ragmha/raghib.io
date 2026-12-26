import assert from 'node:assert/strict'
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { test } from 'node:test'

// Posts are independent writing: no employer, employer product, or disclaimer.
// Code blocks and URLs are skipped so companion-repo links still work.
const BANNED = /\b(microsoft|copilot|azure|github|linkedin|vs ?code|work ?iq|decision-1|hydrafusion|openai|bing)\b/i

// The author's per-post exceptions: these words are allowed only in the named file.
const ALLOWED = {
  'agent-memory-needs-a-night-shift.mdx': /\b(github|copilot)\b/gi,
  'copilot-cli-spotify-status-line.mdx': /\b(github|copilot)\b/gi,
  'talks/self-healing-operations.md': /\b(github|copilot|azure)\b/gi,
}

const prose = (text) => text
  .replace(/^```[\s\S]*?^```/gm, '')
  .replace(/\]\([^)]*\)/g, ']')
  .replace(/https?:\/\/\S+/g, '')
  // A readNext target is a post's URL slug, like the link paths above.
  .replace(/^  - post: (["']?)[a-z0-9-]+\1$/gm, '')

// HTML decks: slide text, speaker notes, and spoken labels, not file names.
const deckText = (html) => html
  .replace(/<!--[\s\S]*?-->/g, '')
  .replace(/<(script|style)\b[\s\S]*?<\/\1>/gi, '')
  .replace(/<[^>]*>/g, (tag) =>
    [...tag.matchAll(/\s(?:alt|aria-label|title|content)="([^"]*)"/g)].map(([, value]) => ` ${value} `).join('') || ' ')

const dir = new URL('../src/content/writing/', import.meta.url)
const talks = new URL('../src/content/talks/', import.meta.url)
const decks = new URL('../public/talks/', import.meta.url)
const sources = [
  ...readdirSync(dir).filter((name) => name.endsWith('.mdx')).map((name) => [name, new URL(name, dir)]),
  ...readdirSync(talks).filter((name) => name.endsWith('.md')).map((name) => [`talks/${name}`, new URL(name, talks)]),
  ...(existsSync(decks) ? readdirSync(decks) : []).map((slug) =>
    [`talks/${slug}.html`, new URL(`${slug}/present.html`, decks)]),
  ['flow-hero.mjs', new URL('../src/lib/flow-hero.mjs', import.meta.url)],
]

for (const [name, url] of sources) {
  test(`${name} names no employer or employer product`, () => {
    const source = readFileSync(url, 'utf8')
    let text = prose(name.endsWith('.html') ? deckText(source) : source)
    if (ALLOWED[name]) text = text.replace(ALLOWED[name], '')
    const hit = text.match(BANNED)
    assert.equal(hit?.[0], undefined, `remove "${hit?.[0]}"`)
    assert.doesNotMatch(text, /^\*\*(Disclaimer|Disclosure):\*\*/m, 'posts carry no employer disclaimer')
  })
}
