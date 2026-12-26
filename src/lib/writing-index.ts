interface WritingIndexEntry {
  data: {
    published: boolean
    date: Date
  }
}

// Resolves a post's hand-picked follow-ups. Published posts may only point at
// published posts, so a broken or unpublished target fails the build.
export function resolveReadNext<T extends { id: string; data: { published: boolean; readNext?: { post: string; why: string }[] } }>(
  post: T,
  posts: readonly T[],
): Array<{ post: T; why: string }> {
  const seen = new Set([post.id])
  return (post.data.readNext ?? []).map(({ post: id, why }) => {
    const target = posts.find((entry) => entry.id === id)
    if (!target || (post.data.published && !target.data.published)) {
      throw new Error(`${post.id}: readNext post "${id}" is missing or unpublished`)
    }
    if (seen.has(id)) throw new Error(`${post.id}: readNext repeats "${id}" or links to itself`)
    seen.add(id)
    return { post: target, why }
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
