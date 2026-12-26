// A minimal MCP server over stdio. RUN holds the condition; LOG receives one JSON line per tool call.
import { appendFileSync } from 'node:fs'
import { createInterface } from 'node:readline'
import { createDesk } from './desk'
import { tools } from './corpus'

const desk = createDesk(JSON.parse(process.env.RUN!))
const reply = (id: unknown, result: unknown) => process.stdout.write(`${JSON.stringify({ jsonrpc: '2.0', id, result })}\n`)

for await (const line of createInterface({ input: process.stdin })) {
  const { id, method, params } = JSON.parse(line)
  if (id === undefined) continue
  if (method === 'initialize') reply(id, { protocolVersion: params.protocolVersion, capabilities: { tools: {} }, serverInfo: { name: 'desk', version: '1.0.0' } })
  else if (method === 'tools/list') reply(id, { tools })
  else if (method === 'tools/call') {
    const { record, text } = desk(params.name, params.arguments ?? {})
    appendFileSync(process.env.LOG!, `${JSON.stringify(record)}\n`)
    reply(id, { content: [{ type: 'text', text }] })
  } else reply(id, {})
}
