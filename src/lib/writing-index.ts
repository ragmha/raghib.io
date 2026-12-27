interface WritingIndexEntry {
  data: {
    published: boolean
    date: Date
  }
}

interface Pick {
  post: string
  why: string
}

interface Pickable {
  id: string
  data: { published: boolean }
}

// Resolves a hand-picked list of posts in order. A missing, unpublished,
// repeated or self-referencing pick fails the build. Drafts may point at drafts.
export function resolvePicks<T extends Pickable, P extends Pick>(
  from: Pickable,
  picks: readonly P[],
  posts: readonly T[],
): Array<Omit<P, 'post'> & { post: T }> {
  const seen = new Set([from.id])
  return picks.map((pick) => {
    const target = posts.find((entry) => entry.id === pick.post)
    if (!target || (from.data.published && !target.data.published)) {
      throw new Error(`${from.id}: picked post "${pick.post}" is missing or unpublished`)
    }
    if (seen.has(pick.post)) throw new Error(`${from.id}: repeats "${pick.post}" or links to itself`)
    seen.add(pick.post)
    return { ...pick, post: target }
  })
}

export function indexWritingPosts<T extends WritingIndexEntry>(
  entries: readonly T[],
  { includeDrafts = false }: { includeDrafts?: boolean } = {},
): T[] {
  return entries
    .filter(({ data }) => data.published || includeDrafts)
    .sort((a, b) => b.data.date.getTime() - a.data.date.getTime())
}
