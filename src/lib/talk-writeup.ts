import { Marp } from '@marp-team/marp-core'

export interface TalkWriteup {
  css: string
  slides: { slide: string; notes: string[] }[]
}

// Pairs each slide with its presenter notes, one HTML string per note paragraph.
// Notes are Markdown paragraphs separated by blank lines; inline links and emphasis work.
// The page loads Marp's browser polyfill itself, so the slides carry no script.
export function renderTalkWriteup(markdown: string, theme: string): TalkWriteup {
  const marp = new Marp({ html: true, script: false })
  marp.themeSet.default = marp.themeSet.add(theme)
  const { html, css, comments } = marp.render(markdown, { htmlAsArray: true })
  const inline = new Marp({ html: false, script: false }).markdown
  return {
    css,
    slides: html.map((slide, index) => ({
      // Array output drops the container that the theme's selectors are scoped to.
      slide: `<div class="marpit">${slide}</div>`,
      notes: comments[index]
        .flatMap((comment) => comment.split(/\n\s*\n/))
        .map((paragraph) => paragraph.trim())
        .filter(Boolean)
        .map((paragraph) => inline.renderInline(paragraph)),
    })),
  }
}
