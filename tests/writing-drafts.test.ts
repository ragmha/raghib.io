import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { indexWritingPosts, resolvePicks } from '../src/lib/writing-index'

const entry = (id: string, published: boolean, date: string) => ({
  id,
  data: { published, date: new Date(date) },
  body: `Content for ${id}`,
})

test('writing selection excludes drafts by default and sorts published posts newest first', () => {
  const older = entry('older', true, '2026-09-01')
  const newer = entry('newer', true, '2026-09-10')
  const draft = entry('draft', false, '2026-10-08')
  const entries = [older, draft, newer]

  assert.deepEqual(indexWritingPosts(entries), [newer, older])
  assert.deepEqual(entries, [older, draft, newer])
  assert.deepEqual(indexWritingPosts([draft]), [])
})

test('explicit local preview includes a draft without publishing or modifying it', () => {
  const draft = entry('draft', false, '2026-10-08')
  const post = entry('published', true, '2026-09-01')

  assert.deepEqual(indexWritingPosts([post, draft], { includeDrafts: true }), [draft, post])
  assert.equal(draft.data.published, false)
  assert.deepEqual(indexWritingPosts([post, draft], { includeDrafts: false }), [post])
})

test('only the article route opts into development drafts and marks them noindex', () => {
  const article = readFileSync(new URL('../src/pages/writing/[slug].astro', import.meta.url), 'utf8')
  assert.match(article, /getVisiblePosts\(\{ includeDrafts: import\.meta\.env\.DEV \}\)/)
  assert.match(article, /noindex=\{!post\.data\.published\}/)
  assert.match(article, /!post\.data\.published &&/)
  assert.match(article, /Draft preview — not published/)

  for (const file of ['index.astro', 'writing/index.astro', 'writing/feed.xml.ts']) {
    const source = readFileSync(new URL(`../src/pages/${file}`, import.meta.url), 'utf8')
    assert.match(source, /getPublishedPosts\(\)/)
    assert.doesNotMatch(source, /getVisiblePosts|includeDrafts/)
  }
})

test('read next keeps the chosen order and rejects links readers cannot follow', () => {
  const post = (id: string, published: boolean, ...next: string[]) => ({
    id,
    data: { published, readNext: next.map((post) => ({ post, why: 'Because.' })) },
  })
  const a = post('a', true)
  const b = post('b', true)
  const draft = post('draft', false)
  const resolve = (from: ReturnType<typeof post>) =>
    resolvePicks(from, from.data.readNext, [a, b, draft]).map(({ post }) => post.id)

  assert.deepEqual(resolve(post('from', true, 'b', 'a')), ['b', 'a'])
  assert.deepEqual(resolve(post('from', true)), [])
  assert.deepEqual(resolve(post('from', false, 'draft')), ['draft'])
  assert.throws(() => resolve(post('from', true, 'gone')), /missing or unpublished/)
  assert.throws(() => resolve(post('from', true, 'draft')), /missing or unpublished/)
  assert.throws(() => resolve(post('from', true, 'a', 'a')), /repeats/)
  assert.throws(() => resolve(post('a', true, 'a')), /links to itself/)
})
