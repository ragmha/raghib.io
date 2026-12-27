import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { runInNewContext } from 'node:vm'

const source = readFileSync(
  new URL('../src/scripts/copy-code.js', import.meta.url),
  'utf8',
)

function page(clipboard) {
  const elements = []
  const errors = []
  const timers = []
  const pre = {
    replaceWith: (block) => {
      pre.block = block
    },
  }
  const code = {
    textContent: 'const x = "<value>";\n  x\n',
    parentElement: pre,
  }
  runInNewContext(source, {
    document: {
      querySelectorAll: (selector) => {
        assert.equal(selector, '.prose pre > code')
        return [code]
      },
      createElement: (tag) => {
        const element = {
          tag,
          disabled: false,
          attributes: {},
          children: [],
          setAttribute(key, value) {
            this.attributes[key] = value
          },
          append(...children) {
            this.children.push(...children)
          },
          addEventListener(event, callback) {
            assert.equal(event, 'click')
            this.click = callback
          },
        }
        elements.push(element)
        return element
      },
    },
    navigator: { clipboard },
    console: { error: (...args) => errors.push(args) },
    setTimeout: (callback) => timers.push(callback),
    clearTimeout: () => {},
  })
  return { button: elements[2], status: elements[3], code, pre, errors, timers }
}

test('copy preserves exact code text, announces success, and remains retryable', async () => {
  let copied
  let writes = 0
  const p = page({
    writeText: async (text) => {
      copied = text
      writes++
    },
  })
  assert.equal(p.button.type, 'button')
  assert.equal(p.button.title, 'Copy code')
  assert.equal(p.button.attributes['aria-label'], 'Copy code example 1')
  assert.equal(p.status.attributes.role, 'status')
  assert.equal(p.pre.block.children[0], p.pre)
  assert.equal(p.pre.block.children[1].children[1], p.button)
  await p.button.click()
  assert.equal(copied, p.code.textContent)
  assert.equal(p.status.textContent, 'Copied!')
  assert.equal(p.button.disabled, false)
  assert.equal(p.errors.length, 0)
  p.timers[0]()
  assert.equal(p.status.textContent, '')
  await p.button.click()
  assert.equal(writes, 2)
})

test('denied and unavailable clipboard show manual-copy guidance without losing code', async () => {
  for (const clipboard of [
    undefined,
    {
      writeText: async () => {
        throw new Error('Denied')
      },
    },
  ]) {
    const p = page(clipboard)
    await p.button.click()
    assert.match(p.status.textContent, /Copy failed.*copy manually/)
    assert.match(p.pre.block.className, /copy-failed/)
    assert.equal(p.button.disabled, false)
    assert.equal(p.errors.length, 1)
    assert.equal(p.code.textContent, 'const x = "<value>";\n  x\n')
    await p.button.click()
    assert.equal(p.errors.length, 2)
  }
})

test('copy stays enabled while pending and permits retry after either outcome', async () => {
  for (const denied of [false, true]) {
    let settle
    let writes = 0
    const p = page({
      writeText: () => {
        writes++
        return new Promise((resolve, reject) => {
          settle = () => (denied ? reject(new Error('Denied')) : resolve())
        })
      },
    })
    const first = p.button.click()
    assert.equal(p.button.disabled, false)
    await p.button.click()
    assert.equal(writes, 1)
    settle()
    await first
    assert.equal(p.button.disabled, false)
    assert.equal(
      p.status.textContent,
      denied ? 'Copy failed. Select the code and copy manually.' : 'Copied!',
    )
    const retry = p.button.click()
    assert.equal(writes, 2)
    assert.equal(p.status.textContent, '')
    settle()
    await retry
  }
})
