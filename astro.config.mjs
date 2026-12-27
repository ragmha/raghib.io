import { copyFile, cp, readFile, readdir, rm, writeFile } from 'node:fs/promises'
import { defineConfig } from 'astro/config'
import mdx from '@astrojs/mdx'
import rehypeMermaid from 'rehype-mermaid'
import sitemap from '@astrojs/sitemap'
import rehypeParts from './src/lib/rehype-parts.mjs'
import rehypeInlineDiagrams from './src/lib/rehype-inline-diagrams.mjs'
import rehypeRstackLinks from './src/lib/rehype-rstack-links.mjs'
import { readPublication } from './scripts/lib/seo-publications.mjs'

const writingDir = 'src/content/writing'
const postDates = new Map()
for (const file of (await readdir(writingDir)).filter((file) => /\.mdx?$/.test(file))) {
  const post = readPublication(await readFile(`${writingDir}/${file}`, 'utf8'), 'writing', file)
  if (post) postDates.set(`/writing/${file.replace(/\.mdx?$/, '')}/`, post.dateModified ?? post.datePublished)
}

export default defineConfig({
  site: 'https://raghib.io',
  image: {
    layout: 'constrained',
    responsiveStyles: true,
  },
  integrations: [
    mdx(),
    sitemap({
      // Archives and presentation views repeat content from their primary pages.
      filter: (page) => {
        const path = new URL(page).pathname
        return !/^\/(about|writing\/(tag|topic))(\/|$)/.test(path)
          && !/^\/talks\/[^/]+\/present\.html$/.test(path)
      },
      serialize: (item) => ({ ...item, lastmod: postDates.get(new URL(item.url).pathname) ?? item.lastmod }),
    }),
    {
      name: 'sitemap-xml',
      hooks: {
        // Reuse the generated urlset instead of maintaining a second route inventory.
        'astro:build:done': async ({ dir }) => {
          const files = (await readdir(dir)).filter((file) => /^sitemap-\d+\.xml$/.test(file))
          const urls = (await Promise.all(files.map((file) => readFile(new URL(file, dir), 'utf8'))))
            .flatMap((xml) => [...xml.matchAll(/<loc>(.*?)<\/loc>/g)].map(([, url]) => url.replaceAll('&amp;', '&')))
          await Promise.all([
            copyFile(new URL('sitemap-0.xml', dir), new URL('sitemap.xml', dir)),
            writeFile(new URL('sitemap.txt', dir), `${urls.join('\n')}\n`),
          ])
        },
      },
    },
    {
      // `bun run build` builds apps/experiments first; ship it at /experiments/.
      name: 'experiments',
      hooks: {
        'astro:build:done': async ({ dir }) => {
          const target = new URL('experiments/', dir)
          await rm(target, { recursive: true, force: true })
          await cp(new URL('./apps/experiments/dist/', import.meta.url), target, { recursive: true })
        },
      },
    },
  ],
  markdown: {
    // Shiki must skip mermaid blocks, otherwise it highlights them into markup
    // that rehype-mermaid can no longer recognise as a diagram.
    syntaxHighlight: {
      type: 'shiki',
      excludeLangs: ['mermaid'],
    },
    shikiConfig: {
      // Colors arrive as --shiki-light and --shiki-dark; writing.css picks one.
      themes: { light: 'github-light-high-contrast', dark: 'github-dark-default' },
      defaultColor: false,
    },
    // Diagrams render to plain SVG during the build, so published pages ship no
    // diagramming runtime. Colours follow the tokens in src/styles/theme.css.
    rehypePlugins: [
      [
        rehypeMermaid,
        {
          strategy: 'inline-svg',
          mermaidConfig: {
            theme: 'base',
            // Same stack as --font-mono in src/styles/fonts.css, so first visits
            // fall back to the same font as the body text, not Courier.
            fontFamily:
              "'JetBrains Mono', ui-monospace, 'SF Mono', SFMono-Regular, 'IBM Plex Mono', Menlo, Consolas, 'Liberation Mono', monospace",
            themeCSS: `
              .node rect, .node circle, .node ellipse, .node polygon, .node path {
                fill: var(--theme-surface) !important;
                stroke: var(--theme-rule-strong) !important;
              }
              .label, .label text, span, .cluster-label, .flowchartTitleText {
                fill: var(--theme-text) !important;
                color: var(--theme-text) !important;
              }
              .flowchart-link, .edgePaths .path { stroke: var(--theme-muted) !important; }
              .marker { fill: var(--theme-muted) !important; stroke: var(--theme-muted) !important; }
              .edgeLabel, .edgeLabel p, .labelBkg { background-color: var(--theme-bg) !important; }
              .cluster rect { fill: var(--theme-bg) !important; stroke: var(--theme-rule-strong) !important; }
            `,
            themeVariables: {
              background: '#000000',
              mainBkg: '#181818',
              primaryColor: '#181818',
              primaryTextColor: '#ffffff',
              primaryBorderColor: '#424242',
              secondaryColor: '#181818',
              tertiaryColor: '#000000',
              lineColor: '#b9b9b9',
              textColor: '#ffffff',
              nodeTextColor: '#ffffff',
              fontSize: '14px',
            },
          },
        },
      ],
      rehypeParts,
      rehypeRstackLinks,
      rehypeInlineDiagrams,
    ],
  },
})
