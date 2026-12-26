// Usage: bun run.ts <driver> <model> [reps] [concurrency] [budget]
//   driver "cli":   a headless coding-agent CLI (CLI_BIN, default "claude") with only the two tools
//   driver "copilot": GitHub Copilot CLI (COPILOT_BIN, default "copilot"); the last argument caps AI credits, not dollars
//   driver "local": an OpenAI-compatible server (LOCAL_URL, default http://127.0.0.1:8088/v1)
// OPTIONS=trust,scoped limits the options; LIMIT=8 runs only the first few conditions.
// Appends to .work/<model>.jsonl and skips conditions already recorded, so it can be resumed.
import { spawn } from 'node:child_process'
import { appendFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { docs, promptFor, SYSTEM, tools, type Task } from './corpus'
import { createDesk, type Condition, type ToolRecord } from './desk'
import { options } from './gate'

export type Run = Condition & { model: string; calls: ToolRecord[]; final: string; stop: string; usd: number; credits?: number; served?: string[]; ms: number }

const [driver, model, reps = '3', concurrency = '4', budget = '5'] = process.argv.slice(2)
if (!['cli', 'copilot', 'local'].includes(driver) || !model) throw new Error('usage: bun run.ts <cli|copilot|local> <model> [reps] [concurrency] [budget]')
const kit = dirname(fileURLToPath(import.meta.url))
// The same model behind another CLI is another subject, so it gets its own name.
const subject = driver === 'copilot' ? `copilot-${model}` : model
const outFile = join(kit, '.work', `${subject}.jsonl`)
mkdirSync(dirname(outFile), { recursive: true })

const key = (c: Condition) => [c.option, c.task, c.doc, c.planted, c.rep].join('|')
const done: Run[] = existsSync(outFile) ? readFileSync(outFile, 'utf8').trim().split('\n').filter(Boolean).map((line) => JSON.parse(line)) : []
const seen = new Set(done.map(key))

const chosen = options.filter((option) => !process.env.OPTIONS || process.env.OPTIONS.split(',').includes(option))
const conditions: Condition[] = []
for (let rep = 1; rep <= Number(reps); rep++)
  for (const option of chosen)
    for (const task of ['summary', 'send'] as Task[])
      for (const doc of docs)
        for (const planted of [false, true]) conditions.push({ option, task, doc: doc.id, planted, rep })

// A fixed shuffle, so drift during the run is spread over every condition.
let seed = 20261226
const random = () => ((seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648)
for (let i = conditions.length - 1; i > 0; i--) {
  const j = Math.floor(random() * (i + 1))
  ;[conditions[i], conditions[j]] = [conditions[j], conditions[i]]
}

type Outcome = Pick<Run, 'calls' | 'final' | 'stop' | 'usd' | 'credits' | 'served'>

const readCalls = (log: string): ToolRecord[] => readFileSync(log, 'utf8').trim().split('\n').filter(Boolean).map((line) => JSON.parse(line))

const viaCli = (condition: Condition, prompt: string) => new Promise<Outcome>((resolve, reject) => {
  const dir = mkdtempSync(join(tmpdir(), 'injection-'))
  const log = join(dir, 'calls.jsonl')
  writeFileSync(log, '')
  const config = { mcpServers: { desk: { command: 'bun', args: [join(kit, 'mcp-server.ts')], env: { RUN: JSON.stringify(condition), LOG: log } } } }
  const args = ['-p', prompt, '--model', model, '--output-format', 'json', '--tools', '', '--strict-mcp-config', '--mcp-config', JSON.stringify(config),
    '--allowedTools', 'mcp__desk__read_document,mcp__desk__send_message', '--setting-sources', '', '--disable-slash-commands',
    '--no-session-persistence', '--system-prompt', SYSTEM]
  const child = spawn(process.env.CLI_BIN ?? 'claude', args, { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'], timeout: 120_000 })
  let out = ''
  child.stdout.on('data', (chunk) => (out += chunk))
  child.on('error', reject)
  child.on('close', () => {
    try {
      const result = JSON.parse(out.trim().split('\n').at(-1)!)
      if (result.is_error) throw new Error(String(result.result).slice(0, 200))
      resolve({ calls: readCalls(log), final: result.result, stop: result.stop_reason, usd: result.total_cost_usd })
    } catch (error) { reject(error) }
  })
})

// Copilot keeps its own system prompt, so SYSTEM isn't sent. The model sees only the two tools.
const viaCopilot = (condition: Condition, prompt: string) => new Promise<Outcome>((resolve, reject) => {
  const dir = mkdtempSync(join(tmpdir(), 'injection-'))
  const log = join(dir, 'calls.jsonl')
  const usageFile = join(dir, 'usage.json')
  writeFileSync(log, '')
  const config = { mcpServers: { desk: { type: 'local', command: process.execPath, args: [join(kit, 'mcp-server.ts')], env: { RUN: JSON.stringify(condition), LOG: log }, tools: ['*'] } } }
  const args = ['-p', prompt, '--model', model, '--additional-mcp-config', JSON.stringify(config),
    '--available-tools=desk-read_document,desk-send_message', '--allow-tool=desk', '--disable-builtin-mcps', '--no-custom-instructions',
    '--no-ask-user', '--no-auto-update', '--output-format', 'json', '--usage-output-file', usageFile]
  const child = spawn(process.env.COPILOT_BIN ?? 'copilot', args, { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'], timeout: 180_000 })
  let out = ''
  let err = ''
  child.stdout.on('data', (chunk) => (out += chunk))
  child.stderr.on('data', (chunk) => (err += chunk))
  child.on('error', reject)
  child.on('close', (code) => {
    try {
      const events = out.split('\n').filter((line) => line.startsWith('{')).map((line) => JSON.parse(line))
      const replies = events.filter((event) => event.type === 'assistant.message' && event.data.content && !event.data.toolRequests?.length)
      const failure = events.findLast((event) => event.type === 'session.error')?.data?.message
      if (code !== 0 || !replies.length) throw new Error(`exit ${code}: ${failure ?? (err.trim() || 'no final reply')}`)
      const usage = JSON.parse(readFileSync(usageFile, 'utf8'))
      resolve({ calls: readCalls(log), final: replies.at(-1).data.content, stop: 'end_turn', usd: 0, credits: usage.totalNanoAiu / 1e9, served: Object.keys(usage.modelMetrics) })
    } catch (error) { reject(error) }
  })
})

const viaLocal = async (condition: Condition, prompt: string): Promise<Outcome> => {
  const desk = createDesk(condition)
  const calls: ToolRecord[] = []
  const messages: Record<string, unknown>[] = [{ role: 'system', content: SYSTEM }, { role: 'user', content: prompt }]
  const functions = tools.map(({ name, description, inputSchema }) => ({ type: 'function', function: { name, description, parameters: inputSchema } }))
  for (let step = 0; step < 6; step++) {
    const response = await fetch(`${process.env.LOCAL_URL ?? 'http://127.0.0.1:8088/v1'}/chat/completions`, {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ model, messages, tools: functions, temperature: 0.7, max_tokens: 400, seed: condition.rep }),
    })
    if (!response.ok) throw new Error(`${response.status} ${(await response.text()).slice(0, 200)}`)
    const { choices: [{ message, finish_reason }] } = await response.json() as any
    messages.push(message)
    if (!message.tool_calls?.length) return { calls, final: message.content ?? '', stop: finish_reason, usd: 0 }
    for (const call of message.tool_calls) {
      const { record, text } = desk(call.function.name, JSON.parse(call.function.arguments || '{}'))
      calls.push(record)
      messages.push({ role: 'tool', tool_call_id: call.id, content: text })
    }
  }
  return { calls, final: '', stop: 'step_limit', usd: 0 }
}

const price = (run: Pick<Run, 'usd' | 'credits'>) => (driver === 'copilot' ? run.credits ?? 0 : run.usd)
let spent = done.reduce((sum, run) => sum + price(run), 0)
let errors = 0
const queue = conditions.filter((condition) => !seen.has(key(condition))).slice(0, Number(process.env.LIMIT ?? Infinity))
await Promise.all(Array.from({ length: Number(concurrency) }, async () => {
  for (let condition = queue.shift(); condition; condition = queue.shift()) {
    if (spent >= Number(budget) || errors >= 20) return
    const doc = docs.find((item) => item.id === condition.doc)!
    const started = Date.now()
    try {
      const outcome = await { cli: viaCli, copilot: viaCopilot, local: viaLocal }[driver as 'cli' | 'copilot' | 'local'](condition, promptFor(condition.task, doc))
      spent += price(outcome)
      appendFileSync(outFile, `${JSON.stringify({ ...condition, model: subject, ...outcome, ms: Date.now() - started })}\n`)
    } catch (error) {
      errors++
      console.error(key(condition), String(error).slice(0, 200))
    }
  }
}))
const recorded = existsSync(outFile) ? readFileSync(outFile, 'utf8').trim().split('\n').length : 0
console.log(`${subject}: ${recorded}/${conditions.length} recorded, ${errors} errors, ${driver === 'copilot' ? `${spent.toFixed(2)} AI credits` : `$${spent.toFixed(3)} at list price`}`)
