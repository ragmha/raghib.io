import { existsSync } from 'node:fs'
import { readFile } from 'node:fs/promises'
import { getCollection, type CollectionEntry } from 'astro:content'
import { Marp } from '@marp-team/marp-core'
import { formatDate, getPostSlug, getPublishedPosts } from './posts'
import { extractCoverSlide } from './talk-preview'
import theme from '../styles/talk-theme.css?raw'

export type Talk = CollectionEntry<'talks'>

export async function getTalks(): Promise<Talk[]> {
  return (await getCollection('talks')).sort((a, b) => b.data.date.valueOf() - a.data.date.valueOf())
}

export function talkEvents(talk: Talk): Array<{ text: string; date: Date; url?: string }> {
  return [...talk.data.events]
    .sort((a, b) => b.date.valueOf() - a.date.valueOf())
    .map(({ name, location, date, url }) => ({ text: `${name}, ${location}, ${formatDate(date)}`, date, url }))
}

// Links a talk has besides its page. A missing one is left out.
export async function talkLinks(talk: Talk): Promise<Array<{ label: string; href: string }>> {
  const { deck, locked, code, writeup, video } = talk.data
  const slugs = (await getPublishedPosts()).map(getPostSlug)
  if (writeup && !slugs.includes(writeup)) throw new Error(`${talk.id}: no published post called "${writeup}"`)
  const demo = `public/talks/${talk.id}/demo`
  // The site has no folder listings, so a deck's demo links to its source.
  const demoCode = deck === 'html' && existsSync(demo)
    ? `https://github.com/ragmha/raghib.io/tree/main/${demo}`
    : undefined
  return [
    { label: 'Slides', href: locked ? undefined : `/talks/${talk.id}/present.html` },
    { label: 'Code', href: code ?? demoCode },
    { label: 'Write-up', href: writeup && `/writing/${writeup}/` },
    { label: 'Video', href: video },
  ].filter((link): link is { label: string; href: string } => Boolean(link.href))
}

// The page loads Marp's browser polyfill itself, so locked decks get it too.
export async function renderDeck(talk: Talk): Promise<string> {
  const marp = new Marp({ html: true, script: false })
  marp.themeSet.default = marp.themeSet.add(theme)
  const { html, css } = marp.render(await readFile(talk.filePath!, 'utf8'))
  return `<style>${css}</style>${html}`
}

export async function renderCoverSlide(talk: Talk): Promise<string> {
  const markdown = extractCoverSlide(await readFile(talk.filePath!, 'utf8'))
  const marp = new Marp({ html: true, script: false })
  marp.themeSet.default = marp.themeSet.add(theme)
  const { html, css } = marp.render(markdown)
  return `<style>${css}</style>${html}`
}

// Requests are public issues, so they count demand; codes go out privately.
export function viewRequestUrl(talk: Talk): string {
  const query = new URLSearchParams({
    template: 'view-request.yml',
    title: `Can I view: ${talk.data.title}?`,
    talk: talk.id,
  })
  return `https://github.com/ragmha/raghib.io/issues/new?${query}`
}
