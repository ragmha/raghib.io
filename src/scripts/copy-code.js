document.querySelectorAll('.prose pre > code').forEach((code, index) => {
  const pre = code.parentElement
  // The controls sit outside the scrolling <pre>, so they stay put when it scrolls.
  const block = document.createElement('div')
  block.className = 'code-block'
  pre.replaceWith(block)
  const controls = document.createElement('span')
  controls.className = 'code-controls'
  const button = document.createElement('button')
  button.type = 'button'
  button.title = 'Copy code'
  button.setAttribute('aria-label', `Copy code example ${index + 1}`)
  button.innerHTML =
    '<svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true"><path d="M5.5 5.5h8v8h-8zM10.5 5.5v-3h-8v8h3"/></svg>'
  const status = document.createElement('span')
  status.setAttribute('role', 'status')
  status.setAttribute('aria-live', 'polite')
  controls.append(status, button)
  block.append(pre, controls)

  let pending = false
  let timer
  button.addEventListener('click', async () => {
    if (pending) return
    pending = true
    clearTimeout(timer)
    status.textContent = ''
    block.className = 'code-block'
    try {
      await navigator.clipboard.writeText(code.textContent ?? '')
      status.textContent = 'Copied!'
      timer = setTimeout(() => {
        status.textContent = ''
      }, 2000)
    } catch (error) {
      block.className = 'code-block copy-failed'
      status.textContent = 'Copy failed. Select the code and copy manually.'
      console.error('Could not copy code to the clipboard.', error)
    } finally {
      pending = false
    }
  })
})
