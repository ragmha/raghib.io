// Adds or updates an HTML deck: bun run talk:add <folder> --topic agents [--slug x] [--date YYYY-MM-DD] [--kind workshop]
import { parseArgs } from 'node:util'
import { addTalk } from '../src/lib/html-talk.mjs'

const { values, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    slug: { type: 'string' },
    date: { type: 'string' },
    kind: { type: 'string' },
    topic: { type: 'string' },
  },
})
if (positionals.length !== 1) {
  console.error('Usage: bun run talk:add <deck folder> --topic <topic> [--slug my-talk] [--date YYYY-MM-DD] [--kind talk|workshop]')
  process.exit(1)
}
const talk = await addTalk(positionals[0], values)
if (!talk.topic) console.warn('The site will not build until the entry has a topic. Add --topic.')
console.log(`Added "${talk.title}" (${talk.slides} slides) at /talks/${talk.slug}/`)
