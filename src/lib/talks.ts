import { existsSync } from 'node:fs'
import { readFile } from 'node:fs/promises'
import { getCollection, type CollectionEntry } from 'astro:content'
import { Marp } from '@marp-team/marp-core'
import { getPostSlug, getPublishedPosts } from './posts'
import { extractCoverSlide } from './talk-preview'
import { TALK_TOPICS } from './talk-topics.mjs'
import { renderTalkWriteup, type TalkWriteup } from './talk-writeup'
import theme from '../styles/talk-theme.css?raw'

export type Talk = CollectionEntry<'talks'>

export async function getTalks(): Promise<Talk[]> {
  return (await getCollection('talks')).sort((a, b) => b.data.date.valueOf() - a.data.date.valueOf())
}

// Featured talks lead each topic, newest first within each group.
export function byFeatured(talks: Talk[]): Talk[] {
  return [...talks].sort((a, b) => Number(b.data.featured) - Number(a.data.featured))
}

export function byTopic(talks: Talk[]): Array<{ topic: string; name: string; talks: Talk[] }> {
  return Object.entries(TALK_TOPICS).flatMap(([topic, name]) => {
    const group = byFeatured(talks.filter((talk) => talk.data.topic === topic))
    return group.length ? [{ topic, name, talks: group }] : []
  })
}

export function talkEvents(talk: Talk): Talk['data']['events'] {
  return [...talk.data.events].sort((a, b) => b.date.valueOf() - a.date.valueOf())
}

export async function countSlides(talk: Talk): Promise<number> {
  return talk.data.slides ?? (await renderWriteup(talk)).slides.length
}

export type TalkLinkLabel = 'Watch' | 'Slides' | 'PDF' | 'Code' | 'Write-up'

// Links a talk has besides its page. A missing one is left out.
export async function talkLinks(talk: Talk): Promise<Array<{ label: TalkLinkLabel; href: string }>> {
  const { deck, locked, code, writeup } = talk.data
  const slugs = (await getPublishedPosts()).map(getPostSlug)
  if (writeup && !slugs.includes(writeup)) throw new Error(`${talk.id}: no published post called "${writeup}"`)
  const demo = `public/talks/${talk.id}/demo`
  // The site has no folder listings, so a deck's demo links to its source.
  const demoCode = deck === 'html' && existsSync(demo)
    ? `https://github.com/ragmha/raghib.io/tree/main/${demo}`
    : undefined
  const links: Array<{ label: TalkLinkLabel; href?: string }> = [
    { label: 'Slides', href: locked ? undefined : `/talks/${talk.id}/present.html` },
    { label: 'PDF', href: locked ? undefined : `/talks/${talk.id}/${talk.id}.pdf` },
    { label: 'Code', href: code ?? demoCode },
    { label: 'Write-up', href: writeup && `/writing/${writeup}/` },
  ]
  return links.flatMap(({ label, href }) => href ? [{ label, href }] : [])
}

export async function renderWriteup(talk: Talk): Promise<TalkWriteup> {
  return renderTalkWriteup(await readFile(talk.filePath!, 'utf8'), theme)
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
