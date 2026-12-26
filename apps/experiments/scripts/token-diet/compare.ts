// Compares the published runs with batch 2, and with both batches combined.
// Usage: bun scripts/token-diet/compare.ts (after summarizing batch 2 for either round).
import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

type Run = { variant: string; success: boolean; nanoAiu: number; totals: Record<string, number>; calls: unknown[] }
type Dataset = { runs: Run[] } & Record<string, unknown>

const names: Record<string, string> = {
  a: 'Baseline', b: 'Principles', c: 'caveman', d: 'rtk', e: 'All three', f: 'Token Optimizer',
}

export const median = (values: number[]) => {
  const sorted = [...values].sort((a, b) => a - b)
  const middle = sorted.length >> 1
  return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2
}

/** Everything except the runs must match, or the batches measured different things. */
export function assertComparable(first: Dataset, second: Dataset) {
  for (const key of new Set([...Object.keys(first), ...Object.keys(second)])) {
    if (key !== 'runs' && !Bun.deepEquals(first[key], second[key])) {
      throw new Error(`batches differ in ${key}: ${JSON.stringify(first[key])} and ${JSON.stringify(second[key])}`)
    }
  }
}

export function summarize(runs: readonly Run[]) {
  const tokens = (run: Run) => Object.values(run.totals).reduce((sum, value) => sum + value, 0)
  const setups = [...new Set(runs.map((run) => run.variant))].sort().map((variant) => {
    const set = runs.filter((run) => run.variant === variant)
    const sizes = set.map(tokens)
    return {
      variant,
      runs: set.length,
      passed: set.filter((run) => run.success).length,
      tokens: median(sizes),
      low: Math.min(...sizes),
      high: Math.max(...sizes),
      charge: median(set.map((run) => run.nanoAiu / 1e9)),
      calls: median(set.map((run) => run.calls.length)),
    }
  })
  const baseline = setups.find(({ variant }) => variant === 'a')
  if (!baseline) throw new Error('missing baseline runs')
  return setups.map((setup) => ({
    ...setup,
    tokenChange: setup.tokens / baseline.tokens - 1,
    chargeChange: setup.charge / baseline.charge - 1,
  }))
}

if (import.meta.main) {
  const data = join(fileURLToPath(new URL('.', import.meta.url)), '../../src/data')
  const change = (value: number) => `${value < 0 ? '' : '+'}${(value * 100).toFixed(1)}%`
  let compared = 0
  for (const [round, file] of [[1, 'token-diet'], [2, 'token-diet-2']] as const) {
    const batch = join(data, `${file}-batch2.json`)
    if (!existsSync(batch)) continue
    compared++
    const first: Dataset = JSON.parse(readFileSync(join(data, `${file}.json`), 'utf8'))
    const second: Dataset = JSON.parse(readFileSync(batch, 'utf8'))
    assertComparable(first, second)
    for (const [label, runs] of [
      ['published', first.runs], ['batch 2', second.runs], ['combined', [...first.runs, ...second.runs]],
    ] as const) {
      console.log(`\nRound ${round}, ${label}`)
      console.table(Object.fromEntries(summarize(runs).map((setup) => [names[setup.variant], {
        passed: `${setup.passed}/${setup.runs}`,
        tokens: Math.round(setup.tokens),
        'vs baseline': change(setup.tokenChange),
        range: `${setup.low}-${setup.high}`,
        charge: setup.charge.toFixed(2),
        'charge vs baseline': change(setup.chargeChange),
        calls: setup.calls,
      }])))
    }
  }
  if (!compared) throw new Error('no batch 2 data; run summarize.ts with BATCH=2 first')
}
