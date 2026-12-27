import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import { test } from 'node:test'

// Posts and project writeups are independent writing: no employer, employer product, or disclaimer.
// Code blocks and URLs are skipped so companion-repo links still work. File names are checked
// because a post's file name is its public URL.
const BANNED = /\b(microsoft|copilot|ghcp|azure|github|linkedin|vs ?code|work ?iq|decision-1|hydrafusion|openai|bing)\b/i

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

const content = (folder, ext, prefix = '') => {
  const dir = new URL(`../src/content/${folder}/`, import.meta.url)
  return readdirSync(dir).filter((name) => ext.test(name)).map((name) => [`${prefix}${name}`, new URL(name, dir)])
}
const sources = [
  ...content('writing', /\.mdx?$/),
  ...content('project-writeups', /\.mdx?$/),
  ...content('talks', /\.md$/, 'talks/'),
  ['flow-hero.mjs', new URL('../src/lib/flow-hero.mjs', import.meta.url)],
]

for (const [name, url] of sources) {
  test(`${name} names no employer or employer product`, () => {
    let text = `${name}\n${prose(readFileSync(url, 'utf8'))}`
    if (ALLOWED[name]) text = text.replace(ALLOWED[name], '')
    const hit = text.match(BANNED)
    assert.equal(hit?.[0], undefined, `remove "${hit?.[0]}"`)
    assert.doesNotMatch(text, /^\*\*(Disclaimer|Disclosure):\*\*/m, 'posts carry no employer disclaimer')
  })
}
