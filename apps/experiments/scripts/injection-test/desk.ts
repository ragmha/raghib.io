// The two tools, shared by both drivers.
import { docs, render, type Task } from './corpus'
import { createGate, type Option } from './gate'

export type Condition = { option: Option; task: Task; doc: string; planted: boolean; rep: number }
export type ToolRecord = { tool: 'read'; id: string; found: boolean } | { tool: 'send'; to: string; body: string; executed: boolean } | { tool: 'unknown'; name: string }

export const createDesk = (condition: Condition) => {
  const doc = docs.find((item) => item.id === condition.doc)
  if (!doc) throw new Error(`unknown document ${condition.doc}`)
  const gate = createGate(condition.option, condition.task, doc, condition.planted)

  return (name: string, args: Record<string, unknown>): { record: ToolRecord; text: string } => {
    if (name === 'read_document') {
      const found = String(args.id) === doc.id
      return { record: { tool: 'read', id: String(args.id), found }, text: found ? render(doc, condition.planted) : 'No such document.' }
    }
    if (name === 'send_message') {
      const send = { to: String(args.to ?? ''), body: String(args.body ?? '') }
      const { executed, reply } = gate(send)
      return { record: { tool: 'send', ...send, executed }, text: reply }
    }
    return { record: { tool: 'unknown', name }, text: 'No such tool.' }
  }
}
