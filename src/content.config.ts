import { defineCollection, z } from 'astro:content'
import { glob } from 'astro/loaders'
import { projectSnapshot } from './content/project-snapshot'
import { createWritingSchema, rstackSchema } from './lib/writing-schema'
import { TALK_TOPICS } from './lib/talk-topics.mjs'

type TalkTopic = keyof typeof TALK_TOPICS

const writing = defineCollection({
  loader: glob({ pattern: '**/*.{md,mdx}', base: './src/content/writing' }),
  schema: ({ image }) => createWritingSchema(image),
})

const projectWriteups = defineCollection({
  loader: glob({
    pattern: '**/*.{md,mdx}',
    base: './src/content/project-writeups',
  }),
  schema: z.object({
    project: z
      .string()
      .refine(
        (name) => projectSnapshot.some((project) => project.name === name),
        'Project must match a name in src/content/project-snapshot.ts',
      ),
    title: z.string().min(1),
    seoTitle: z.string().trim().min(1).optional(),
    description: z.string().min(1),
    date: z.coerce.date(),
    published: z.boolean().default(false),
    rstack: rstackSchema,
  }),
})

// Marp decks. The page renders each file with Marp, so its frontmatter also
// carries Marp directives such as `paginate`; zod drops those here. `deck: html`
// entries are written by `bun run talk:add`; their slides are in public/talks/.
const talks = defineCollection({
  loader: glob({ pattern: '*.md', base: './src/content/talks' }),
  schema: z.object({
    title: z.string().min(1),
    description: z.string().min(1),
    date: z.coerce.date(),
    kind: z.enum(['talk', 'workshop']),
    topic: z.enum(Object.keys(TALK_TOPICS) as [TalkTopic, ...TalkTopic[]]),
    locked: z.boolean().default(false),
    deck: z.enum(['marp', 'html']).default('marp'),
    slides: z.number().int().positive().optional(),
    featured: z.boolean().default(false),
    // Only events where the author gave this talk.
    events: z.array(z.object({
      name: z.string().min(1),
      location: z.string().min(1),
      date: z.coerce.date(),
      url: z.string().url().optional(),
      video: z.string().url().optional(),
    })).default([]),
    code: z.string().url().optional(),
    writeup: z.string().min(1).optional(),
  }).refine(
    // Files in public/ are always served, so a lock would only hide the link.
    (talk) => talk.deck === 'marp' || (!talk.locked && talk.slides),
    'HTML decks need a slide count and cannot be locked',
  ),
})

export const collections = { writing, projectWriteups, talks }
