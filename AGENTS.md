# raghib.io

Raghib Hasan's independent writing site about software, AI, systems,
governance, and technology adoption. It is a place to share interests,
learning, and knowledge—not a marketing channel, CV, company showcase, or
content mill. Essays link to experiments, projects, and source code where useful.

## Audience and positioning

- Readers are curious technical and non-technical people across industries,
  including people at AI labs. A post must make sense without knowing the
  author's employer or job.
- The author writes as an independent practitioner, not as a spokesperson for
  an employer or product. Lead with the subject and a point of view when the
  material supports one; name a product when it is central to the idea or
  reader's task, not to promote it.
- Never invent customers, outcomes, metrics, testimonials, logos, or
  benchmarks, or attribute opinions, experiences, or conclusions to the author
  that they did not express.
- Let the idea and intended reader determine a piece's structure, length, and
  use of first person, examples, diagrams, or other visuals. Search discovery
  and SEO support the writing; they do not choose its subject or impose a
  recurring formula.

## Stack and constraints

- Astro, TypeScript, plain CSS, and Bun. Pages are statically generated, with
  no application runtime or client-side framework.
- Keep pages fast, accessible (WCAG 2.2 AA: keyboard navigation, visible focus,
  reduced motion, readable contrast and line length), and comfortable for
  long-form reading.
- `DESIGN.md` is the visual design reference.
- A Bun workspace: the blog is the root package and the browser experiments
  are `apps/experiments`, served at `/experiments/` from the same build.

## Writing

- Posts live in `src/content/writing/*.mdx`. Project skills live in
  `.agents/skills/` in the [Agent Skills](https://agentskills.io) format.
  Copilot loads them from there; Claude Code reads only `.claude/skills/`.
  - `raghib-editorial-voice` drafts and revises posts.
  - `post-layout` covers the hero machine, diagrams, and companion
    repositories.
  - `publication-preflight` checks a draft or post before review or release.
  - `site-change` covers layouts, metadata, styles, scripts, and CI for the
    site itself.
- Use an isometric hero machine or Mermaid/Excalidraw diagram when it makes the
  idea easier to understand; do not add one just to satisfy a formula. A
  tutorial whose code spans more than one file, or more than 150 lines, puts
  the runnable project in a companion repository.
- Posts and project writeups never name the author's employer or its products
  (Microsoft, GitHub, Copilot, Azure, LinkedIn, VS Code, OpenAI and similar),
  and carry no disclaimer. `tests/no-employer.test.mjs` fails CI on any such
  name outside code blocks and URLs, including in file names.
  Its `ALLOWED` map lists the author's per-post
  exceptions; add one only when the author decides a post must name the tool.
- Posts use American English. The search title (`seoTitle`, or `title`
  without one) must be 44 characters or fewer; the publication checks enforce
  it.
- Published posts carry static narration in two local Kokoro voices under
  `public/audio/`; `public/audio/narration.json` records which text each file
  speaks, and a test fails when audio is missing or stale. On a pull request,
  `.github/workflows/narration.yml` generates and commits it, then dispatches
  the `narration-review` agent, which can dispatch `article-merge`. Locally: `bun run narration:generate`.
  It pushes with the `NARRATION_DEPLOY_KEY` secret; without it, GitHub holds the pull request's checks for approval.
  Edit `narration-review.md`, then run `gh aw compile`; never edit its lock file.
- A revised published post keeps its `date` and sets `updated` to the revision
  date (shown as "Last updated"). Keep revision history in GitHub rather than
  adding an in-post changelog.

## Talks

- Talks and workshops are [Marp](https://marp.app) decks in
  `src/content/talks/*.md`, styled by `src/styles/talk-theme.css`. Slides use
  `##` headings; the page owns the H1. `bun run build` also exports each
  public deck to PDF and image-only PPTX.
- Talks follow the same rule as posts: no employer, product, client, or
  customer names (`tests/no-employer.test.mjs` scans them too).
- `locked: true` keeps the full deck on request. The cover slide and a
  one-slide PDF preview remain public; a separate "Can I view this
  presentation?" link opens a public `view-request` issue to count demand.
  This is a soft gate, not access control: never lock anything confidential.
  Remove `locked` to publish.
- Presenter notes (HTML comments) on a public deck appear on its page beside
  each slide. Write them for readers. A locked deck's page never shows them.

## Checks

Keep the CI job name `SEO readiness` unchanged: branch protection requires it.
Install with `bun install --frozen-lockfile`. If a user-level registry makes
Bun rewrite `bun.lock`, use `bun install --no-save` instead: a lockfile that
names a private registry fails CI. The build renders Mermaid in Chromium, so
run `bunx playwright install chromium` once. Before handing off, run what CI
runs:

```sh
npx --yes cspell@8.19.4 lint --no-progress
bun test --bail --timeout 20000
bun run --filter experiments test
bun run build
bun run check:seo
bun run check:vitals
bun run check:a11y
node apps/experiments/scripts/check-content-links.mjs
bun run --filter experiments test:browser
```
