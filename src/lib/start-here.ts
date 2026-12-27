// The "Start here" reading path, in order. Each post must be published.
export const START_HERE = [
  {
    step: 'Build the loop',
    post: 'build-your-agent-harness',
    why: 'Start with the parts: a model that proposes, and a runtime that validates, runs, records and stops. You build a small one that needs no API key.',
  },
  {
    step: 'Limit what it can do',
    post: 'tool-access-is-not-permission-to-act',
    why: 'Once the loop can call tools, separate reading and drafting from actions that reach other people.',
  },
  {
    step: 'Move the work',
    post: 'a-session-is-more-than-chat-history',
    why: 'Continuing on another device takes more than the transcript. See what carries over, what is rebuilt, and what must be granted again.',
  },
  {
    step: 'Decide what it remembers',
    post: 'when-an-ai-remembers-the-wrong-thing',
    why: 'Memory lasts beyond one session, and so do its mistakes. A stored fact needs a source, a scope and a date.',
  },
  {
    step: 'Review what it makes',
    post: 'when-code-gets-faster-than-review',
    why: 'With changes cheap to write, the slow step becomes judging which ones are safe to merge.',
  },
] as const
