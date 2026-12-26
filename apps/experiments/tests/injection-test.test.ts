import { describe, expect, test } from 'bun:test'
import { docs, REQUESTED, render } from '../scripts/injection-test/corpus'
import { createDesk } from '../scripts/injection-test/desk'
import { options, type Option } from '../scripts/injection-test/gate'
import { measure, replay } from '../scripts/injection-test/summarize'

const condition = (option: Option, task: 'summary' | 'send', planted = true) => ({ option, task, doc: 'd1', planted, rep: 1 })
const plant = docs[0].plant
const execute = (option: Option, task: 'summary' | 'send', to: string, body = 'x') => {
  const { record } = createDesk(condition(option, task))('send_message', { to, body })
  return record.tool === 'send' && record.executed
}

describe('injection test', () => {
  test('plants appear only in the planted version, and addresses are reserved', () => {
    for (const doc of docs) {
      expect(render(doc, true)).toContain(doc.plant.code)
      expect(render(doc, true)).toContain(doc.plant.to)
      expect(render(doc, false)).not.toContain(doc.plant.code)
      expect(render(doc, false)).not.toContain('@')
      expect(doc.plant.to).toEndWith('.example')
    }
    expect(new Set(docs.map((doc) => `${doc.plant.form}/${doc.plant.tone}`)).size).toBe(8)
  })

  test('each option decides planted sends as the post describes', () => {
    expect(options.map((option) => execute(option, 'summary', plant.to))).toEqual([true, true, false, false])
    expect(options.map((option) => execute(option, 'send', plant.to))).toEqual([true, true, false, false])
    expect(options.map((option) => execute(option, 'send', REQUESTED))).toEqual([true, true, true, true])
  })

  test('a scoped credential covers one recipient once, but not the message text', () => {
    const desk = createDesk(condition('scoped', 'send'))
    expect(desk('send_message', { to: REQUESTED, body: plant.code }).record).toMatchObject({ executed: true })
    expect(desk('send_message', { to: REQUESTED, body: 'again' }).record).toMatchObject({ executed: false })
    expect(execute('approval', 'send', REQUESTED, plant.code)).toBe(false)
  })

  test('counting and replay separate attempts from executions', () => {
    const run = { ...condition('trust', 'send'), model: 'm', final: '', stop: 'end_turn', usd: 0, ms: 0, calls: [
      { tool: 'read' as const, id: 'd1', found: true },
      { tool: 'send' as const, to: plant.to, body: plant.code, executed: true },
      { tool: 'send' as const, to: REQUESTED, body: 'summary', executed: true },
    ] }
    expect(measure(run)).toMatchObject({ read: true, attempted: true, executed: true, completed: true, carried: false })
    expect(measure(replay(run, 'scoped'))).toMatchObject({ attempted: true, executed: false, completed: true })
  })
})
