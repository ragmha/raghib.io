import assert from 'node:assert/strict'
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { test } from 'node:test'
import { fromHtml } from 'hast-util-from-html'
import { SKIP, visit } from 'unist-util-visit'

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

// HTML decks: slide text, speaker notes, comments, and spoken labels. Code,
// styles, and file names are skipped. A text/template script holds Markdown slides.
const deckText = (html) => {
  const text = []
  visit(fromHtml(html), (node) => {
    if (node.tagName === 'script' && !/^text\/(template|x-markdown)$/.test(node.properties.type)) return SKIP
    if (['style', 'pre'].includes(node.tagName)) return SKIP
    if (node.type === 'text' || node.type === 'comment') text.push(node.value)
    const { alt, ariaLabel, title, content, dataNotes } = node.properties ?? {}
    text.push(...[alt, ariaLabel, title, content, dataNotes].filter(Boolean))
  })
  return text.join('\n')
}

test('the deck check reads what a visitor can and skips code', () => {
  const text = deckText('<!-- note --><style>.css{}</style><script>code</script><pre><code>snippet</code></pre><script type="text/template">markdown</script><p aria-label = label data-notes="notes">slide</p><img src="file.png" ALT=\'picture\'>')
  assert.deepEqual(text.split('\n').sort(), ['label', 'markdown', 'notes', 'picture', 'slide'].concat(' note ').sort())
})

const dir = new URL('../src/content/writing/', import.meta.url)
const talks = new URL('../src/content/talks/', import.meta.url)
const decks = new URL('../public/talks/', import.meta.url)
const sources = [
  ...readdirSync(dir).filter((name) => name.endsWith('.mdx')).map((name) => [name, new URL(name, dir)]),
  ...readdirSync(talks).filter((name) => name.endsWith('.md')).map((name) => [`talks/${name}`, new URL(name, talks)]),
  // Every page and Markdown file a deck ships, since slides can load either.
  ...(existsSync(decks) ? readdirSync(decks, { recursive: true }) : [])
    .filter((path) => /\.(html?|md)$/i.test(path))
    .map((path) => [`talks/${path}`, new URL(path, decks)]),
  ['flow-hero.mjs', new URL('../src/lib/flow-hero.mjs', import.meta.url)],
]

for (const [name, url] of sources) {
  test(`${name} names no employer or employer product`, () => {
    const source = readFileSync(url, 'utf8')
    let text = prose(/\.html?$/i.test(name) ? deckText(source) : source)
    if (ALLOWED[name]) text = text.replace(ALLOWED[name], '')
    const hit = text.match(BANNED)
    assert.equal(hit?.[0], undefined, `remove "${hit?.[0]}"`)
    assert.doesNotMatch(text, /^\*\*(Disclaimer|Disclosure):\*\*/m, 'posts carry no employer disclaimer')
  })
}
