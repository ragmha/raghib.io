import assert from 'node:assert/strict'
import { mkdir, mkdtemp, readFile, readdir, rm, stat, symlink, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { after, before, test } from 'node:test'
import { addTalk, exportDeckPdf, publicDeckHtml, talkFrontmatter } from '../src/lib/html-talk.mjs'

let root: string
let source: string
const entry = () => join(root, 'src/content/talks/sample-talk.md')
const published = () => join(root, 'public/talks/sample-talk')

// Stands in for reveal.js, which each real deck carries in its own folder.
const reveal = 'window.Reveal = { isReady: () => true, getTotalSlides: () => 3, getIndices: (slide) => ({ h: [...document.querySelectorAll("section")].indexOf(slide), v: 0 }), slide: (h) => { if (h === 3) new Image().src = document.body.dataset.later } }'

const deck = (script = 'deck/reveal.js', later = 'data:,') => `<!doctype html>
<html lang="en">
<head>
  <title>Sample: a talk</title>
  <meta name="description" content="What a sample shows.">
  <meta property="og:title" content="Sample: a talk">
  <meta property="og:url" content="https://elsewhere.example/">
  <link rel='canonical' href='https://elsewhere.example/'>
  <meta name='robots' content='index'>
</head>
<body data-later="${later}"><iframe src="demo/"></iframe><div class="reveal"><div class="slides"><section>Cover</section><section></section><section></section><section data-visibility="uncounted"></section></div></div><script src="${script}"></script></body>
</html>`

before(async () => {
  root = await mkdtemp(join(tmpdir(), 'raghib-html-talk-'))
  source = join(root, 'sample-talk')
  await mkdir(join(source, 'deck'), { recursive: true })
  await mkdir(join(root, 'src/content/talks'), { recursive: true })
  await mkdir(join(root, 'public/talks'), { recursive: true })
  await writeFile(join(source, 'index.html'), deck())
  await writeFile(join(source, 'deck/reveal.js'), reveal)
  await writeFile(join(source, 'demo.html'), '<title>Demo</title>')
  await mkdir(join(source, 'demo'))
  await writeFile(join(source, 'demo/index.html'), '<title>Embedded demo</title><a href="../index.html#/2">Slide 2</a><a href="../?theme=dark&amp;x=1">Dark</a><a href="./">Demo</a><a href="/index.html">Site</a>')
})

after(() => rm(root, { recursive: true, force: true }))

test('adding a deck creates its page entry, presentation, and social card', async () => {
  await addTalk(source, { root, date: '2027-01-05', kind: 'workshop', topic: 'agents' })

  assert.deepEqual(talkFrontmatter(await readFile(entry(), 'utf8')), {
    title: 'Sample: a talk',
    description: 'What a sample shows.',
    date: '2027-01-05',
    kind: 'workshop',
    topic: 'agents',
    deck: 'html',
    slides: 3,
  })
  const html = await readFile(join(published(), 'present.html'), 'utf8')
  assert.match(html, /<meta name="robots" content="noindex">/)
  assert.deepEqual(html.match(/rel="canonical" href="[^"]*"/g), ['rel="canonical" href="https://raghib.io/talks/sample-talk/"'])
  assert.doesNotMatch(html, /elsewhere|content='index'/)
  assert.match(await readFile(join(published(), 'demo.html'), 'utf8'), /content="noindex"/)
  const demo = await readFile(join(published(), 'demo/index.html'), 'utf8')
  assert.deepEqual([...demo.matchAll(/href="([^"]*)"/g)].map(([, href]) => href), ['../present.html#/2', '../present.html?theme=dark&amp;x=1', './', '/index.html'])
  // The talk's own page answers at /talks/<slug>/, so the deck must not.
  await assert.rejects(stat(join(published(), 'index.html')))
  const png = await readFile(join(published(), 'social.png'))
  assert.deepEqual([png.readUInt32BE(16), png.readUInt32BE(20)], [1200, 630])
})

test('updating a deck keeps its date, kind, and fields added by hand', async () => {
  const added = "featured: true\nevents:\n  - name: Sample Conf\n    location: Helsinki\n    date: '2027-02-03'\n"
  await writeFile(entry(), (await readFile(entry(), 'utf8')).replace(/---\n$/, `${added}---\n`))
  await addTalk(source, { root })
  const { date, kind, featured, events } = talkFrontmatter(await readFile(entry(), 'utf8'))
  assert.deepEqual([date, kind, featured], ['2027-01-05', 'workshop', true])
  assert.deepEqual(events, [{ name: 'Sample Conf', location: 'Helsinki', date: '2027-02-03' }])
})

test('a broken deck leaves the published one in place', async () => {
  const before = await readFile(join(published(), 'present.html'), 'utf8')
  await writeFile(join(source, 'extra.js'), reveal)
  await writeFile(join(source, 'index.html'), `${deck('deck/missing.js')}<script src="extra.js"></script>`)
  await assert.rejects(addTalk(source, { root }), /Missing file: \/talks\/sample-talk\/deck\/missing\.js/)
  // A root-relative link would work only if the deck were the whole site.
  await writeFile(join(source, 'index.html'), `${deck('/deck/reveal.js')}<script src="extra.js"></script>`)
  await assert.rejects(addTalk(source, { root }), /Missing file: \/deck\/reveal\.js/)
  await writeFile(join(source, 'index.html'), deck(undefined, 'later.png'))
  await assert.rejects(addTalk(source, { root }), /Missing file: .*later\.png/)
  await writeFile(join(source, 'index.html'), deck())
  await assert.rejects(addTalk(source, { root, kind: 'typo' }), /not a kind/)
  await assert.rejects(addTalk(source, { root, topic: 'typo' }), /not a topic/)
  await assert.rejects(addTalk(source, { root, slug: 'no-topic' }), /needs a topic/)
  await assert.rejects(stat(join(root, 'public/talks/no-topic')))
  await assert.rejects(addTalk(source, { root, date: '2027-02-31' }), /not a date/)
  assert.equal(await readFile(join(published(), 'present.html'), 'utf8'), before)
  assert.ok(!(await readdir(root)).some((name) => name.startsWith('.talk-')))
})

test('a deck cannot replace a Marp talk or use an unsafe address', async () => {
  await writeFile(join(root, 'src/content/talks/marp-talk.md'), '---\ntitle: Marp\n---\n')
  await assert.rejects(addTalk(source, { root, slug: 'marp-talk' }), /already a Marp talk/)
  await assert.rejects(addTalk(source, { root, slug: '../outside' }), /not a valid address/)
})

test('page details go into the head, not into a script that mentions it', () => {
  const script = '<script>const layout = "</head>"</script>'
  const closed = publicDeckHtml(`<!doctype html><html><head>${script}</head><body></body></html>`, 'https://raghib.io/talks/x/')
  assert.ok(closed.includes(script))
  assert.match(closed, /noindex[\s\S]*<\/head><body>/)
  assert.match(publicDeckHtml('<!doctype html><title>x</title>', 'https://raghib.io/talks/x/'), /^<!doctype html>\s*<meta name="robots"/)
})

test('linked assets are published as real files and hidden files are left out', async () => {
  const linked = join(root, 'linked-talk')
  await mkdir(linked)
  await writeFile(join(linked, 'index.html'), deck())
  await symlink(join(source, 'deck'), join(linked, 'deck'))
  await symlink(join(source, 'demo'), join(linked, 'demo'))
  await mkdir(join(linked, '.git'))
  await writeFile(join(linked, '.git/config'), '')
  await writeFile(join(linked, '.env'), '')
  await addTalk(linked, { root, topic: 'agents' })
  const files = await readdir(join(root, 'public/talks/linked-talk'), { recursive: true, withFileTypes: true })
  assert.ok(files.some((file) => file.name === 'reveal.js'))
  assert.ok(!files.some((file) => file.isSymbolicLink()))
  assert.ok(!files.some((file) => file.name.startsWith('.')))
})

test('links in a page with its own base are read from that base', async () => {
  const based = join(root, 'based-talk')
  await mkdir(join(based, 'notes'), { recursive: true })
  await mkdir(join(based, 'deck'))
  await writeFile(join(based, 'index.html'), deck().replace('<iframe src="demo/"></iframe>', ''))
  await writeFile(join(based, 'deck/reveal.js'), reveal)
  await writeFile(join(based, 'notes.html'), '<base href="notes/"><a href="index.html">Notes</a><a href="../index.html#/1">Deck</a>')
  await writeFile(join(based, 'notes/index.html'), 'Notes')
  await writeFile(join(based, 'notes/more.html'), '<base href="../"><a href="#/2">Slide</a>')
  await addTalk(based, { root, topic: 'agents' })
  assert.match(
    await readFile(join(root, 'public/talks/based-talk/notes.html'), 'utf8'),
    /<base href="notes\/"><a href="index\.html">Notes<\/a><a href="\.\.\/present\.html#\/1">/,
  )
  assert.match(await readFile(join(root, 'public/talks/based-talk/notes/more.html'), 'utf8'), /<a href="present\.html#\/2">/)
})

test('links to demo files in a PDF point at the published site', async () => {
  const folder = join(root, 'pdf-talk')
  await mkdir(folder)
  await writeFile(join(folder, 'present.html'), '<script>window.Reveal = { isReady: () => true }</script><div class="pdf-page"><a href="demo/run.sh">Demo</a> <a href="#/2">Slide</a> <a href="https://example.com/x">Source</a></div>')
  await exportDeckPdf(folder, 'pdf-talk', join(root, 'talk.pdf'))
  const links = [...(await readFile(join(root, 'talk.pdf'), 'latin1')).matchAll(/\/URI \(([^)]*)\)/g)].map(([, url]) => url)
  assert.ok(links.includes('https://raghib.io/talks/pdf-talk/demo/run.sh'), links.join())
  assert.ok(links.includes('https://example.com/x'))
  assert.ok(!links.some((url) => url.includes('raghib.io') && url.includes('#')))
})
