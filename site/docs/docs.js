// What the documentation pages do beyond reading: search, menu, copy buttons and the contents list.
// Loaded in the head, so that what needs a script is shown from the start.
document.documentElement.classList.add('js')

addEventListener('DOMContentLoaded', () => {
  const $ = (selector, root = document) => root.querySelector(selector)
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)]
  const element = (tag, text) => {
    const made = document.createElement(tag)
    if (text !== undefined) made.textContent = text
    return made
  }
  const mac = /Mac|iPhone|iPad/.test(navigator.platform)
  $('.open-search kbd').textContent = mac ? '⌘K' : 'Ctrl K'

  // Copying. The button's tooltip says what happened, and so does the live region.
  const said = $('.said')
  const say = (button, word) => {
    button.label ??= button.getAttribute('aria-label')
    button.setAttribute('aria-label', word)
    button.classList.add('told')
    button.classList.toggle('done', word === 'Copied')
    said.textContent = word
    clearTimeout(button.back)
    button.back = setTimeout(() => {
      button.setAttribute('aria-label', button.label)
      button.classList.remove('told', 'done')
      said.textContent = ''
      // The pointer is still on the button, but its name has nothing more to say until it comes back.
      if (button.matches(':hover, :focus-visible')) {
        button.classList.add('quiet')
        for (const left of ['pointerleave', 'blur']) button.addEventListener(left, () => button.classList.remove('quiet'), { once: true })
      }
    }, word === 'Copied' ? 1000 : 2000)
  }
  const copies = (selector, copy) => {
    for (const button of $$(selector)) {
      button.onclick = async () => {
        try {
          say(button, await copy(button) ?? 'Copied')
        } catch {
          say(button, 'Not copied')
        }
      }
    }
  }
  copies('.copy', async button => {
    const code = $('[role=tabpanel]:not(.off) pre, .code-head + pre', button.closest('.code'))
    try {
      await navigator.clipboard.writeText(code.textContent)
    } catch {
      getSelection().selectAllChildren(code)
      return 'Selected'
    }
  })

  // The page as it reads: with its headings, links and tables where they can be pasted, or as plain text.
  copies('.copy-page', async () => {
    const page = $('article').cloneNode(true)
    for (const extra of $$('.group, .page-tools, .toc-inline, .code-head, .anchor, .pager', page)) extra.remove()
    for (const off of $$('.off', page)) off.classList.remove('off')
    for (const way of $$('.way', page)) way.replaceWith(element('p', way.textContent))
    for (const code of $$('pre code', page)) code.textContent = code.textContent
    for (const a of $$('a', page)) a.setAttribute('href', a.href)
    for (const term of $$('dfn', page)) term.replaceWith(term.textContent)
    for (const img of $$('img', page)) img.setAttribute('src', img.src)
    // Only what is on the page has lines, so it goes where nobody sees it for a moment.
    const aside = element('div')
    aside.className = 'said'
    aside.append(page)
    document.body.append(aside)
    const text = page.innerText
    aside.remove()
    if (!window.ClipboardItem) return navigator.clipboard.writeText(text)
    await navigator.clipboard.write([new ClipboardItem({
      'text/html': new Blob([page.innerHTML], { type: 'text/html' }),
      'text/plain': new Blob([text], { type: 'text/plain' }),
    })])
  })
  copies('.copy-markdown', async button => {
    const text = fetch(button.dataset.markdown).then(r => (r.ok ? r.text() : Promise.reject(r.status)))
    // Safari only lets the press that asked for it write, so hand it the text to come.
    if (!window.ClipboardItem) return navigator.clipboard.writeText(await text)
    const blob = text.then(t => new Blob([t], { type: 'text/plain' }))
    await navigator.clipboard.write([new ClipboardItem({ 'text/plain': blob })])
  })
  // A phone has a sheet for sharing. Elsewhere the link is copied.
  for (const button of $$('.share')) {
    button.onclick = async () => {
      const url = location.origin + location.pathname
      try {
        if (navigator.share && matchMedia('(pointer: coarse)').matches) return await navigator.share({ title: document.title, url })
        await navigator.clipboard.writeText(url)
        say(button, 'Copied')
      } catch (error) {
        // Closing the sheet is no failure.
        if (error.name !== 'AbortError') say(button, 'Not copied')
      }
    }
  }

  // What a term means, shown when it is pointed at, tapped or tabbed to. Without a script it is a title.
  const meaning = element('p')
  meaning.id = 'Meaning'
  meaning.hidden = true
  $('main').append(meaning)
  let term
  let leaving
  const hush = () => {
    meaning.hidden = true
  }
  // Above the word, or below it where there is no room, and never past the edge of the screen.
  const place = () => {
    const word = term.getClientRects()[0]
    // Its size at rest: it is still growing when this first runs.
    const { offsetWidth: width, offsetHeight: height } = meaning
    const edge = document.documentElement.clientWidth - width - 12
    const over = word.top - height - 8
    const above = over > $('.bar').offsetHeight + 4
    const middle = word.left + word.width / 2
    const left = Math.max(12, Math.min(edge, middle - width / 2))
    meaning.style.left = `${left}px`
    meaning.style.top = `${above ? over : word.bottom + 8}px`
    meaning.style.transformOrigin = `${middle - left}px ${above ? height + 8 : -8}px`
  }
  const explain = event => {
    clearTimeout(leaving)
    term = event.currentTarget
    meaning.textContent = term.getAttribute('aria-description')
    meaning.hidden = false
    place()
  }
  // Leaves time to move onto the explanation, to select it say.
  const leave = event => {
    if (event.pointerType !== 'mouse') return
    clearTimeout(leaving)
    leaving = setTimeout(hush, 150)
  }
  for (const word of $$('dfn')) {
    word.setAttribute('aria-description', word.title)
    word.removeAttribute('title')
    word.tabIndex = 0
    word.onpointerenter = word.onfocus = word.onclick = explain
    word.onpointerleave = leave
    word.onblur = hush
  }
  meaning.onpointerenter = () => clearTimeout(leaving)
  meaning.onpointerleave = leave
  addEventListener('scroll', () => meaning.hidden || place(), { passive: true, capture: true })
  addEventListener('keydown', event => event.key === 'Escape' && hush())

  // Once one tooltip has shown, the next shows at once, until the pointer has been off them all for a moment.
  const warm = document.documentElement.classList
  let entered, cooling
  for (const named of $$('.page-tools > *, .code-tools button, .open-contents, dfn')) {
    named.addEventListener('pointerenter', event => {
      if (event.pointerType !== 'mouse') return
      clearTimeout(cooling)
      entered = event.timeStamp
    })
    named.addEventListener('pointerleave', event => {
      if (event.pointerType !== 'mouse') return
      if (event.timeStamp - entered > 150) warm.add('warm')
      clearTimeout(cooling)
      cooling = setTimeout(() => warm.remove('warm'), 400)
    })
  }

  // A pressed fold keeps the focus, and any key, even one for a screenshot, would then draw its ring. Only a key
  // that could be meant for the page brings the ring back.
  for (const heading of $$('article summary')) {
    heading.addEventListener('pointerdown', () => heading.classList.add('pressed'))
    heading.addEventListener('blur', () => heading.classList.remove('pressed'))
    heading.addEventListener('keydown', event => {
      if (!event.metaKey && !event.ctrlKey && !/^(Shift|Alt|Control|Meta)$/.test(event.key)) heading.classList.remove('pressed')
    })
  }

  // Only what has something to scroll is a tab stop.
  const scrollers = $$('article pre, article .table')
  const fit = () => {
    for (const box of scrollers) {
      if (box.scrollWidth > box.clientWidth) {
        box.tabIndex = 0
        box.setAttribute('role', 'region')
        box.setAttribute('aria-label', box.matches('pre') ? 'Code' : 'Table')
      } else {
        box.tabIndex = -1
        box.removeAttribute('role')
        box.removeAttribute('aria-label')
      }
    }
  }
  fit()
  new ResizeObserver(fit).observe($('main'))
  document.fonts.ready.then(fit)
  for (const details of $$('article details')) details.addEventListener('toggle', fit)
  for (const button of $$('.wrap')) {
    button.onclick = () => {
      button.setAttribute('aria-pressed', button.closest('.code').classList.toggle('wrapped'))
      fit()
    }
  }

  // Code with several ways to do one thing.
  for (const box of $$('.tabbed')) {
    const tabs = $$('[role=tab]', box)
    const show = chosen => {
      for (const tab of tabs) {
        const on = tab === chosen
        tab.setAttribute('aria-selected', on)
        tab.tabIndex = on ? 0 : -1
        document.getElementById(tab.getAttribute('aria-controls')).classList.toggle('off', !on)
      }
    }
    tabs.forEach((tab, i) => {
      tab.onclick = () => show(tab)
      tab.onkeydown = event => {
        const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key]
        if (!step) return
        event.preventDefault()
        const next = tabs[(i + step + tabs.length) % tabs.length]
        show(next)
        next.focus()
      }
    })
  }

  // Dialogs: the menu on a narrow screen, what is on this page, and search. On a wide screen, what is on
  // this page drops down from its button and leaves the rest of the page in use. On a wider one still, the
  // styles keep it in view as a sidebar.
  const menu = $('#Menu')
  const contents = $('#Contents')
  const search = $('#Search')
  const side = $('.side')
  $('nav', menu).append(...[...side.children].map(child => child.cloneNode(true)))
  for (const dialog of [menu, contents, search]) {
    dialog.addEventListener('click', event => {
      if (event.target === dialog || event.target.closest('.close, a')) dialog.close()
    })
  }
  const wide = matchMedia('(min-width: 961px)')
  const reveal = dialog => $('[aria-current]', dialog)?.scrollIntoView({ block: 'nearest', behavior: 'instant' })
  $('.open-menu').onclick = () => {
    menu.showModal()
    reveal(menu)
  }
  wide.addEventListener('change', () => {
    menu.close()
    contents.close()
  })
  const toggle = $('.open-contents')
  toggle.onclick = () => {
    if (contents.open) return contents.close()
    wide.matches ? contents.show() : contents.showModal()
    toggle.setAttribute('aria-expanded', 'true')
    reveal(contents)
  }
  contents.addEventListener('close', () => toggle.setAttribute('aria-expanded', 'false'))
  // A drawer does this by itself.
  const outside = target => target && contents.open && !contents.contains(target) && !toggle.contains(target)
  addEventListener('pointerdown', event => outside(event.target) && contents.close())
  contents.addEventListener('focusout', event => outside(event.relatedTarget) && contents.close())
  addEventListener('keydown', event => {
    if (event.key === 'Escape' && contents.open && !search.open) contents.close()
  })

  // The section that is being read: the last heading above a line a quarter of the way down.
  const links = new Map($$('a', contents).map(a => [decodeURIComponent(a.hash.slice(1)), a]))
  const headings = [...links.keys()].map(id => document.getElementById(id))
  const above = new Set()
  const mark = () => {
    const current = headings.filter(h => above.has(h)).pop() ?? headings[0]
    for (const [id, a] of links) {
      if (id === current.id) a.setAttribute('aria-current', 'true')
      else a.removeAttribute('aria-current')
    }
    // A long list follows the reading. Only the list scrolls: scrollIntoView could stop the page's own scrolling.
    const box = contents.getBoundingClientRect()
    const row = links.get(current.id).getBoundingClientRect()
    if (row.top < box.top + 40) contents.scrollTop += row.top - box.top - 40
    else if (row.bottom > box.bottom - 40) contents.scrollTop += row.bottom - box.bottom + 40
  }
  if (headings.length) {
    const seen = new IntersectionObserver(entries => {
      for (const entry of entries) above[entry.isIntersecting ? 'add' : 'delete'](entry.target)
      mark()
    }, { rootMargin: '1000000px 0px -75% 0px' })
    for (const h of headings) seen.observe(h)
  }

  // Search. The index is fetched the first time.
  const input = $('input', search)
  const list = $('#Results')
  const status = $('.status', search)
  const base = new URL(document.body.dataset.docs, location.href)
  const WORD = /[\p{L}\p{N}_]+/gu
  let index, loading, selected = -1

  const words = text => {
    const found = text.toLowerCase().match(WORD) ?? []
    // `find_all` is also found by `all`.
    return found.concat(found.filter(w => w.includes('_')).flatMap(w => w.split('_')))
  }
  const load = () => loading ??= fetch(new URL('search.json', base))
    .then(r => (r.ok ? r.json() : Promise.reject(r.status)))
    .then(entries => {
      index = entries.map(e => ({ ...e, in: [words(e.title), words(e.heading), words(e.text)] }))
      show()
    })
    .catch(() => {
      loading = undefined
      status.textContent = 'The search index could not be loaded.'
    })

  // A title beats a heading, and a heading beats the text. Every word has to be somewhere.
  const score = (entry, wanted) => {
    let total = 0
    for (const word of wanted) {
      const [title, heading, text] = entry.in.map(found => found.some(w => w.startsWith(word)))
      if (!title && !heading && !text) return 0
      // A page's title counts for the page itself, not again for each of its sections.
      total += heading ? 40 : title ? (entry.heading ? 8 : 100) : 1
      if (entry.in[1].includes(word)) total += 5
      if (title && text) total += 1
    }
    return total
  }

  // `text` with the matched words marked, as nodes.
  const marked = (into, text, wanted) => {
    let end = 0
    for (const match of text.matchAll(WORD)) {
      let start = match.index
      for (const part of match[0].split(/(_)/)) {
        const lower = part.toLowerCase()
        const whole = match[0].toLowerCase()
        const hit = wanted.find(w => (start === match.index && whole.startsWith(w)) || (part !== '_' && lower.startsWith(w)))
        if (hit) {
          const length = start === match.index && whole.startsWith(hit) ? hit.length : Math.min(hit.length, part.length)
          if (start >= end) {
            into.append(text.slice(end, start), element('mark', text.slice(start, start + length)))
            end = start + length
          }
        }
        start += part.length
      }
    }
    into.append(text.slice(end))
    return into
  }

  const snippet = (text, wanted) => {
    const lower = text.toLowerCase()
    const at = Math.min(...wanted.map(w => lower.indexOf(w)).filter(i => i >= 0), Infinity)
    if (at === Infinity || at < 60) return text
    return '...' + text.slice(text.indexOf(' ', at - 50) + 1)
  }

  const choose = to => {
    const options = [...list.children]
    selected = options.length ? (to + options.length) % options.length : -1
    options.forEach((option, i) => option.setAttribute('aria-selected', i === selected))
    if (selected < 0) return input.removeAttribute('aria-activedescendant')
    input.setAttribute('aria-activedescendant', options[selected].id)
    options[selected].scrollIntoView({ block: 'nearest' })
  }

  function show() {
    if (!index) return
    const wanted = input.value.toLowerCase().match(WORD) ?? []
    const found = wanted.length
      ? index.map(e => [score(e, wanted), e]).filter(([n]) => n).sort((a, b) => b[0] - a[0]).slice(0, 20)
      : []
    list.replaceChildren(...found.map(([, entry], i) => {
      const option = element('li')
      option.id = `Result-${i}`
      option.setAttribute('role', 'option')
      const a = element('a')
      a.href = new URL(entry.url, base)
      a.tabIndex = -1
      const where = entry.heading ? `${entry.group} / ${entry.title}` : entry.group
      a.append(element('small', where), marked(element('b'), entry.heading || entry.title, wanted),
        marked(element('span'), snippet(entry.text, wanted), wanted))
      option.append(a)
      return option
    }))
    list.scrollTop = 0
    input.setAttribute('aria-expanded', found.length > 0)
    status.textContent = !wanted.length ? 'Type a word, such as select or encoding.'
      : found.length ? `${found.length}${found.length === 20 ? ' best' : ''} result${found.length === 1 ? '' : 's'}`
      : `Nothing found for “${input.value.trim()}”.`
    choose(0)
  }

  const open = () => {
    if (menu.open) menu.close()
    if (!search.open) search.showModal()
    input.select()
    status.textContent ||= 'Loading...'
    load()
    show()
  }
  for (const button of $$('.open-search, [data-search]')) button.onclick = open
  input.addEventListener('input', show)
  input.addEventListener('keydown', event => {
    const step = { ArrowDown: 1, ArrowUp: -1 }[event.key]
    if (step) {
      event.preventDefault()
      choose(selected + step)
    } else if (event.key === 'Enter' && selected >= 0) {
      event.preventDefault()
      const a = $('a', list.children[selected])
      if (event.metaKey || event.ctrlKey) window.open(a.href, '_blank', 'noopener')
      else a.click()
    } else if (event.key === 'Escape') {
      // A text field would otherwise take the first press to empty itself.
      event.preventDefault()
      search.close()
    }
  })
  list.addEventListener('pointermove', event => {
    const option = event.target.closest('[role=option]')
    if (option) choose([...list.children].indexOf(option))
  })
  addEventListener('keydown', event => {
    if (event.key.toLowerCase() === 'k' && (mac ? event.metaKey : event.ctrlKey)) {
      event.preventDefault()
      search.open ? search.close() : open()
    } else if (event.key === '/' && !event.metaKey && !event.ctrlKey && !event.altKey
      && !event.target.closest('input, textarea, select, [contenteditable]')) {
      event.preventDefault()
      open()
    }
  })
})
