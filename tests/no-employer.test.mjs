import assert from 'node:assert/strict'
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { sep } from 'node:path'
import { test } from 'node:test'
import { fromHtml } from 'hast-util-from-html'

// Posts are independent writing: no employer, employer product, or disclaimer.
// Code blocks and URLs are skipped so companion-repo links still work.
const BANNED =
  /\b(microsoft|copilot|azure|github|linkedin|vs ?code|work ?iq|decision-1|hydrafusion|openai|bing)\b/i

// The author's per-post exceptions: these words are allowed only in the named file.
const ALLOWED = {
  'agent-memory-needs-a-night-shift.mdx': /\b(github|copilot)\b/gi,
  'copilot-cli-spotify-status-line.mdx': /\b(github|copilot)\b/gi,
  'talks/self-healing-operations.md': /\b(github|copilot|azure)\b/gi,
  'security-controls-for-agentic-development.mdx': /\bgithub\b/gi,
}

// Talks the author has decided may compare products and vendors by name, listed
// by slug. Only the names in PRODUCTS pass.
const PRODUCT_TALKS = new Set([
  '99-percent-right-and-still-failing',
  'a-valid-call-a-wrong-refund',
  'agent-off-switch',
  'agents-without-a-review-queue',
  'approve-or-block',
  'block-an-ai-pull-request',
  'branch-the-database',
  'briefing-a-forced-migration',
  'build-vs-buy',
  'can-an-agent-sign-up',
  'can-your-agent-undo-that',
  'canary-pull-requests',
  'check-the-diagnosis',
  'check-the-number',
  'context-engineering',
  'control-plane-for-agents',
  'controls-in-the-platform',
  'data-meaning-interface',
  'delete-half-your-agent-setup',
  'do-you-need-an-agent',
  'dont-give-the-agent-your-keys',
  'evaluation-after-launch',
  'first-20-tests-for-an-agent',
  'how-an-agent-knows-its-done',
  'is-your-codebase-ready-for-agents',
  'juniors-in-ai-native-teams',
  'mcp-command-line-or-code',
  'minutes-saved-isnt-impact',
  'modernize-legacy-with-agents',
  'multi-agent-workflows',
  'one-answer-many-permissions',
  'optimize-or-buy-more',
  'policy-follows-ownership',
  'prompt-injection-defence',
  'prompt-memory-or-fine-tuning',
  'prove-tenant-isolation',
  'quiet-workarounds',
  'resume-an-agent-without-repeating-itself',
  'same-model-different-blast-radius',
  'search-for-agents',
  'should-an-agent-improve-itself',
  'software-factory-or-more-code',
  'specs-you-can-delegate',
  'supply-chain-for-agents',
  'swap-the-model-by-friday',
  'team-habits-to-skills',
  'ten-people-fifty-agents',
  'test-first-with-agents',
  'the-agent-harness',
  'the-cheap-model-that-cost-more',
  'the-demo-worked-the-data-didnt',
  'three-reviewable-pull-requests',
  'throwaway-or-built-to-last',
  'token-budgets-that-hold',
  'tools-on-a-leash',
  'understanding-is-the-slow-part',
  'what-should-an-agent-remember',
  'what-the-edge-cannot-stop',
  'when-should-an-agent-start',
  'when-the-answer-should-be-a-screen',
  'when-the-model-endpoint-fails',
  'when-to-run-your-own-inference',
  'when-to-say-no-to-the-platform',
  'where-should-an-agent-live',
  'where-should-an-agents-code-run',
  'where-the-prompt-goes',
  'who-checks-the-judge',
  'who-owns-it-after-the-migration',
  'who-runs-your-agent',
  'wrap-before-you-rewrite',
])
const PRODUCTS = /\b(github|(microsoft )?copilot|azure|vs ?code|work ?iq|openai|microsoft (365|foundry|fabric|teams|agent framework|entra|purview|defender|sentinel|learn|reactor))\b/gi

const withoutExceptions = (name, text) => {
  const slug = /^talks\/([^/.]+)/.exec(name.replaceAll('\\', '/'))?.[1]
  const allowed = [ALLOWED[name], PRODUCT_TALKS.has(slug) && PRODUCTS].filter(Boolean)
  return allowed.reduce((rest, names) => rest.replace(names, ''), text)
}

const prose = (text) => text
  .replace(/^[ \t]*(```|~~~)[\s\S]*?^[ \t]*\1/gm, '')
  .replace(/\]\([^)]*\)/g, ']')
  .replace(/https?:\/\/\S+/g, '')
  // A readNext target is a post's URL slug, like the link paths above.
  .replace(/^  - post: (["']?)[a-z0-9-]+\1$/gm, '')

// Markdown emphasis disappears on the page, so it must not hide a name.
const unmarked = (text) => text.replace(/[*_~]|(?<!`)`(?!`)/g, '')

// Elements that do not break a line, so a word can run across them.
const INLINE = new Set('a abbr b bdi bdo cite code del em font i ins kbd mark q s small span strong sub sup u var wbr'.split(' '))

// HTML decks: slide text, speaker notes, comments, and spoken labels. Code,
// styles, and file names are skipped. A text/template script holds Markdown slides.
// Text is returned as it reads on the line and also piece by piece, because
// styles can put inline elements on lines of their own.
const deckText = (html) => {
  const lines = ['']
  const pieces = []
  const read = (node, raw) => {
    if (node.type === 'comment') return pieces.push(node.value)
    if (node.type === 'text') {
      const value = raw ? node.value : node.value.replace(/\s+/g, ' ')
      lines[lines.length - 1] += value
      pieces.push(value)
      // Entities and inline HTML in Markdown show as text too.
      if (raw) {
        lines.push('')
        read(fromHtml(prose(value), { fragment: true }), false)
        lines.push('')
      }
      return
    }
    if (node.tagName === 'script' && !/^text\/(template|x-markdown)$/.test(node.properties.type)) return
    if (['style', 'pre'].includes(node.tagName)) return lines.push('')
    const { alt, ariaLabel, title, content, dataNotes } = node.properties ?? {}
    pieces.push(...[alt, ariaLabel, title, content, dataNotes].filter(Boolean))
    const breaks = node.type === 'element' && !INLINE.has(node.tagName)
    if (breaks) lines.push('')
    // Markdown slides keep their line breaks, which mark code blocks.
    const markdown = raw || ['script', 'textarea'].includes(node.tagName)
    for (const child of [...(node.children ?? []), ...(node.content?.children ?? [])]) read(child, markdown)
    if (breaks) lines.push('')
  }
  read(fromHtml(html), false)
  return [...lines, ...pieces].filter((text) => text.trim()).join('\n')
}

test('the deck check reads what a visitor can and skips code', () => {
  const text = deckText('<!-- note --><style>.css{}</style><script>code</script><pre><code>snippet</code></pre><script type="text/template">markdown</script><p aria-label = label data-notes="notes">slide</p><img src="file.png" ALT=\'picture\'>')
  assert.deepEqual([...new Set(text.split('\n'))].sort(), ['label', 'markdown', 'notes', 'picture', 'slide'].concat(' note ').sort())
})

test('indented code blocks in Markdown slides are skipped', () => {
  const slide = '<script type="text/template">\n  ## Slide\n  ```\n  azure login\n  ```\n  After</script>'
  assert.doesNotMatch(prose(deckText(slide)), BANNED)
  assert.doesNotMatch(prose(deckText(slide.replaceAll('```', '~~~'))), BANNED)
  assert.match(prose(deckText(slide.replace('After', 'Azure'))), BANNED)
})

test('Markdown emphasis does not hide a name', () => {
  for (const markdown of ['VS **Code**', 'Git_Hub_', 'VS `Code`', 'VS&nbsp;Code', 'Git<em>Hub</em>']) {
    assert.match(unmarked(prose(deckText(`<script type="text/template">${markdown}</script>`))), BANNED, markdown)
  }
})

test('the deck check reads words that run across inline elements', () => {
  for (const html of ['<p>VS <em>Code</em></p>', '<p>VS&nbsp;Code</p>', '<p>Git<strong>Hub</strong></p>', '<p>Git<!-- x -->Hub</p>', '<b>Azure</b><b>cloud</b>']) {
    assert.match(deckText(html), BANNED, html)
  }
  assert.doesNotMatch(deckText('<p>Git</p><p>Hub</p>'), BANNED)
})

test('a product exception covers product names only', () => {
  assert.doesNotMatch('Microsoft Foundry, GitHub Copilot, Azure and OpenAI'.replace(PRODUCTS, ''), BANNED)
  assert.match('LinkedIn'.replace(PRODUCTS, ''), BANNED)
  assert.match(withoutExceptions('talks/not-listed/present.html', 'GitHub Copilot'), BANNED)
})

const dir = new URL('../src/content/writing/', import.meta.url)
const talks = new URL('../src/content/talks/', import.meta.url)
const decks = new URL('../public/talks/', import.meta.url)
const sources = [
  ...readdirSync(dir)
    .filter((name) => name.endsWith('.mdx'))
    .map((name) => [name, new URL(name, dir)]),
  ...readdirSync(talks)
    .filter((name) => name.endsWith('.md'))
    .map((name) => [`talks/${name}`, new URL(name, talks)]),
  // Every page and Markdown file a deck ships, since slides can load either.
  ...(existsSync(decks) ? readdirSync(decks, { recursive: true }) : [])
    .filter((path) => /\.(html?|md)$/i.test(path))
    .map((path) => [`talks/${path}`, new URL(path.split(sep).map(encodeURIComponent).join('/'), decks)]),
  ['flow-hero.mjs', new URL('../src/lib/flow-hero.mjs', import.meta.url)],
]

for (const [name, url] of sources) {
  test(`${name} names no employer or employer product`, () => {
    const source = readFileSync(url, 'utf8')
    const text = prose(/\.html?$/i.test(name) ? deckText(source) : source)
    const hit = withoutExceptions(name, unmarked(text)).match(BANNED)
    assert.equal(hit?.[0], undefined, `remove "${hit?.[0]}"`)
    assert.doesNotMatch(
      text,
      /^\*\*(Disclaimer|Disclosure):\*\*/m,
      'posts carry no employer disclaimer',
    )
    assert.doesNotMatch(source, /\[confirm\b/i, 'settle every [confirm] note before publishing')
    if (name.startsWith('talks/')) assert.doesNotMatch(text, /\bviews are my own\b|\bmy employer\b/i, 'remove the disclaimer')
  })
}
