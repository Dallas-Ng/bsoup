// The playground on the landing page: a page from somewhere, settings for bsoup, and what comes back. The
// work happens in live.js, in a worker.
import { timing } from './measure.js'
import { attribute, program } from './program.js'
import { count, ms, number, scraper } from './worker.js'

const $ = id => document.getElementById(id)
const source = $('m-page'), settings = $('settings'), form = settings.elements
const ask = scraper()
const now = () => performance.timeOrigin + performance.now()
const took = ([from, to]) => to - from
const size = bytes => bytes < 1e5 ? `${number(bytes)} bytes` : `${(bytes / 1e6).toFixed(1)}\u00a0MB`
const make = (name, props = {}, ...inside) => {
  const tag = Object.assign(document.createElement(name), props)
  tag.append(...inside)
  return tag
}
const idle = () => new Promise(done => requestAnimationFrame(() => setTimeout(done)))

const HOME = 'https://bsoup.dallasng.me/'
const BIGGEST = 60e6
const OWN = {
  menu: `<h2>Today</h2>
<ul class="menu">
  <li data-price=4><a href=/leek>Leek &amp; potato</a> <em>new</em></li>
  <li data-price=6><a href=/pea>Pea</a></li>
  <li class=off>Onion</li>
</ul>`,
  broken: `<h2>Fish & chips, 5 < 6</h1>
<p>Soup is <b><i>hot</b></i>
<a href=/menu class=big class=small>Menu<div>
<ul><li>Leek<li>Pea</ul></span>`,
  table: `<table>
  <tr><th>Soup<th>Price
  <tr><td>Leek<td>4.00
  <tr><td>Pea<td>6.00
</table>`,
}
// What each one is best searched for.
const BEST = { menu: 'li > a', broken: 'a, b', table: 'td' }
// The one that is in the box for that reason, until the visitor types there.
let lent

// What is open: its HTML, where it came from, and how it got here.
let page
// Each search has a number, so that a slow answer to an old one is left out.
let turn = 0, busy = false
/** Says how the page is doing, in the bar over its HTML. */
function say(text) {
  $('told').textContent = text
  $('oops').replaceChildren()
}
/** Says what needs more room than the bar has: what went wrong, or what to press. */
function tell(wrong, ...what) {
  $('oops').replaceChildren(...what)
  $('oops').classList.toggle('wrong', wrong)
}

// The first page has grey rows until it is here. After that what is on show stays until there is something to
// take its place, and only what takes a while says so.
const SOON = 200
let starting, doing
function loading(text) {
  doing = text
  if (/first|waiting/.test($('bench').className)) return say(text)
  starting ??= setTimeout(() => {
    $('bench').classList.add('waiting')
    say(doing)
  }, SOON)
}
function loaded() {
  clearTimeout(starting)
  starting = undefined
  $('bench').classList.remove('first', 'waiting')
}

const SHOWN = 20000
/** The start of the page's HTML, on the left. Its own box has the visitor's. */
function display() {
  if (!$('own').hidden || !page || page.onShow) return
  $('shown').replaceChildren(...markup(page.html.slice(0, SHOWN)))
  if (page.html.length > SHOWN) $('shown').append(make('span', { className: 'p cut', textContent: 'The page goes on. This is the start of it, and bsoup searches it all.' }))
  $('shown').scrollTop = 0
  page.onShow = true
}
const settled = () => say(`${kind === 'own' ? 'Editable, ' : ''}${size(page.bytes)}`)

let complaining
/** Says what is wrong with a selector, once the typing has stopped: most are wrong until they are whole. */
function complain(got) {
  clearTimeout(complaining)
  const mark = on => { for (const id of ['got', 'settings']) $(id).classList.toggle('wrong', on) }
  if (!got.about) return mark(false)
  complaining = setTimeout(() => {
    $('got').textContent = got.problem
    mark(true)
  }, 600)
}

/** What the visitor chose, as program.js takes it. */
function chosen() {
  const s = { by: form.by.value, give: form.give.value, escape: form.escape.value }
  for (const name of ['css', 'tags', 'class', 'attr', 'text', 'without', 'name']) s[name] = form[name].value.trim()
  // Python and bsoup look attributes up in lower case, as they are kept.
  s.name = s.name.toLowerCase()
  // An empty box finds nothing useful, so it stands for what it says.
  s.css ||= '*'
  s.name ||= 'href'
  return s
}
/** The same for live.js, which wants an attribute's name and value apart. */
const asked = s => ({ ...s, attr: attribute(s.attr).name, value: attribute(s.attr).value })
/** What the search is, in a few words. */
function described(s) {
  if (s.by === 'css') return s.css
  return [s.tags || 'any tag', s.class && `class ${s.class}`, s.attr, s.text && `“${s.text}”`].filter(Boolean).join(', ')
}

// The kind of page that is open. The visitor's own is the one that can be edited.
let kind = 'web'
const named = ({ from }) => from.html != null ? 'Your HTML' : from.made ? `big test, ${from.made}\u00a0MB` : from.file ?? from.page.replace(/^https?:\/\/|\/$/g, '')

/** Shows the parts of the forms that go with what is chosen, and names the choices on the buttons. */
function arrange() {
  const s = chosen()
  $('by-name').textContent = s.by === 'css' ? 'CSS' : 'Filter'
  $('b-filter').textContent = described({ ...s, by: 'filter' })
  $('give-name').textContent = { text: 'text', attr: s.name, html: 'HTML', pretty: 'indented' }[s.give] + (s.without ? `, no ${s.without}` : '')
  if (page) $('name').textContent = named(page)
  $('size').style.setProperty('--at', `${($('size').value - 1) / 49 * 100}%`)
  for (const part of settings.querySelectorAll('[data-by-is]')) part.hidden = part.dataset.byIs !== form.by.value
  for (const part of settings.querySelectorAll('[data-give-is]')) part.hidden = !part.dataset.giveIs.split(' ').includes(form.give.value)
  $('cards').textContent = `${$('size').value}\u00a0MB`
  $('own').hidden = kind !== 'own'
  $('shown').hidden = kind === 'own'
}

/** Shows one part, on a screen too narrow for them all. Elsewhere it changes nothing to look at. */
function turnTo(part) {
  if (!sheets.matches) return
  const leaving = document.activeElement, away = $('t-page').getAttribute('aria-selected') === 'true'
  const tab = part === 'html' ? $('t-page') : $('t-found')
  if (away !== (part === 'html')) tab.click()
  // What had the focus may be gone, which would send the Tab key back to the top of the page.
  if (leaving !== document.body && !leaving.offsetParent) tab.focus({ preventScroll: true })
}

// Getting a page.

/** What starts a download rests while one is under way. It isn't `disabled`, which would lose the focus. */
function hold(on) {
  busy = on
  // One's own HTML needs no download, and turning to it ends the one under way.
  for (const b of source.querySelectorAll('button:not([data-own])')) on ? b.setAttribute('aria-disabled', true) : b.removeAttribute('aria-disabled')
}
source.addEventListener('click', event => {
  if (!event.target.closest('[aria-disabled]')) return
  event.preventDefault()
  event.stopPropagation()
}, true)

// Stops the page on its way, for when the visitor has turned to something else.
let coming
/** Opens the page that `get` gives. `get` can end a step early by naming it; the last one is called `last`. */
async function open(get, last, from) {
  if (busy) return
  // What was typed just now is not what is wanted any more.
  clearTimeout(typing)
  source.hidePopover()
  hold(true)
  const pressed = now(), steps = []
  const step = name => steps.push({ name, to: now() })
  const mine = coming = new AbortController()
  let problem
  try {
    const html = await get(step)
    if (mine.signal.aborted) return
    step(last)
    page = { html, from, pressed, steps }
    // What suits one of our own bits of HTML finds nothing in most pages. One that was typed stays.
    if (form.css.value === lent) form.css.value = 'h2'
    lent = undefined
    kind = from.made ? 'made' : from.page ? 'web' : 'file'
  } catch (error) {
    if (mine.signal.aborted) return
    problem = error.name === 'TimeoutError' ? 'The site took too long to answer.' : error.message
  } finally {
    if (mine === coming) hold(false)
  }
  if (problem) {
    // The page before stays as it was. Without one there is still something to search.
    if (page) loaded()
    else {
      kind = 'own'
      $('own').value = OWN.menu
      page = { html: OWN.menu, from: { html: OWN.menu } }
      form.css.value = lent = BEST.menu
      await search()
    }
    if (!$('oops').firstChild) settled()
    return tell(true, problem)
  }
  await search()
  turnTo('side')
}

/** The encoding of a page: what the site says, then what the page says, and UTF-8 if neither does. */
function decode(bytes, type) {
  const start = new TextDecoder('windows-1252').decode(bytes.subarray(0, 2048))
  const names = [/charset=["']?([\w-]+)/i.exec(type ?? '')?.[1], /<meta[^>]*charset=["']?\s*([\w-]+)/i.exec(start)?.[1]]
  for (const name of names) {
    // A name that no browser knows.
    try { if (name) return new TextDecoder(name).decode(bytes) } catch {}
  }
  return new TextDecoder().decode(bytes)
}

async function download(where, step) {
  let address = where.trim()
  if (!address) throw new Error('Type an address, or the name of an article.')
  const wiki = address.match(/^(?:https?:\/\/)?([a-z-]+)\.(?:m\.)?wikipedia\.org\/wiki\/([^?#]+)/)
  const isAddress = /^https?:\/\//i.test(address) || /^[\w-]+(\.[\w-]+)+([/:?#]|$)/.test(address)
  if (wiki) address = `https://${wiki[1]}.wikipedia.org/api/rest_v1/page/html/${wiki[2].replaceAll('/', '%2F')}`
  else if (!isAddress) address = `https://en.wikipedia.org/api/rest_v1/page/html/${encodeURIComponent(address.replaceAll(' ', '_'))}`
  else address = address.replace(/^(?:https?:\/\/)?/i, 'https://')
  // From wherever this page is served, which is another place in the preview.
  if (address.startsWith(HOME)) address = new URL(`./${address.slice(HOME.length)}`, document.baseURI).href
  loading('Connecting')
  let answer
  try {
    answer = await fetch(address, { credentials: 'omit', cache: 'no-store', referrerPolicy: 'no-referrer', signal: AbortSignal.any([coming.signal, AbortSignal.timeout(60000)]) })
  } catch (error) {
    if (error.name === 'TimeoutError') throw error
    throw new Error('That site can’t be reached, or doesn’t let other pages read it, as most don’t. Save the page and open the file, or run what is under Code.')
  }
  if (answer.status === 404) throw new Error(isAddress ? 'There is nothing at that address.' : 'Wikipedia has no article with that name.')
  if (answer.status === 429) throw new Error('The site says that it gets too many requests. Try again in a minute.')
  if (!answer.ok) throw new Error(`The site answered with error ${answer.status}.`)
  step('Wait for the site')
  const parts = []
  let length = 0, told = 0
  for (const reader = answer.body.getReader(); ;) {
    const { done, value } = await reader.read()
    if (done) break
    parts.push(value)
    length += value.length
    if (length > BIGGEST) {
      reader.cancel()
      throw new Error(`That is over ${BIGGEST / 1e6} MB, which is too much for a playground.`)
    }
    if (performance.now() - told > 100) {
      told = performance.now()
      loading(`Downloading: ${size(length)}`)
    }
  }
  const bytes = new Uint8Array(length)
  let at = 0
  for (const part of parts) {
    bytes.set(part, at)
    at += part.length
  }
  return decode(bytes, answer.headers.get('content-type'))
}

/** A shop with enough cards in it to make `megabytes` of markup. */
function shop(megabytes) {
  const out = ['<!doctype html><title>A big shop</title><h2>Everything</h2><table><tr><th>Item<td>Many</table>']
  for (let i = 0, size = 0; size < megabytes * 1e6; i++) {
    const card = `<article class="card" id="p${i}"><a href="/p/${i}?a=1&amp;b=2"><img src="/img/${i}.webp" alt="Item ${i}"></a><h3>Item ${i}</h3><p class=price>$${i % 90}.50<ul><li>red<li>blue</ul></article>\n`
    out.push(card)
    size += card.length
  }
  return out.join('')
}

const web = () => {
  const where = $('from').value.trim()
  return open(step => download(where, step), 'Download it', { page: where })
}
let typing
const own = () => {
  kind = 'own'
  coming?.abort()
  hold(false)
  // It is all here, so there is no way to show.
  page = { html: $('own').value, from: { html: $('own').value } }
  return search()
}
const made = () => {
  const megabytes = +$('size').value
  return open(async () => {
    loading('Making the page')
    // Let that show first: making the page holds everything up.
    await idle()
    return shop(megabytes)
  }, 'Make up a page', { made: megabytes })
}

// Searching it, and showing what came back.

async function search() {
  arrange()
  write()
  if (!page || busy) return
  const mine = ++turn, s = chosen(), from = page
  // The rows of another page go once this one is slow. Those of another search only turn pale.
  if (from.sent) $('out').classList.add('old')
  else loading('Reading the page')
  let got = await ask({ playing: { html: from.sent ? undefined : from.html, s: asked(s) } })
  // Another page took its place in the worker, or the worker had to start again.
  if (got.lost && from.sent && mine === turn) got = await ask({ playing: { html: from.html, s: asked(s) } })
  from.sent = !got.lost
  const fresh = !from.bytes
  if (got.parsed) Object.assign(from, { parsed: got.parsed, bytes: got.bytes, nodes: got.nodes })
  if (mine !== turn || from !== page) {
    if (from !== page) from.sent = false
    return
  }
  // Unless another page is on its way by now.
  if (!busy) {
    loaded()
    display()
    if (fresh && page.bytes) settled()
  }
  complain(got)
  $('json').hidden = !got.values?.length
  if (got.about && page.found) {
    // What the last selector found stays, pale, until this one is right.
    $('out').classList.add('old')
    times = undefined
    show()
    return
  }
  $('out').classList.remove('old')
  if (got.problem) {
    if (got.about) $('sum').textContent = 'Nothing to show yet'
    else {
      tell(true, got.problem)
      $('sum').textContent = 'bsoup can’t read this page'
    }
    $('many').textContent = ''
    $('results').replaceChildren()
    times = undefined
    show()
    return
  }
  page.found = got
  const whole = took(page.parsed) + took(got.searched)
  $('sum').replaceChildren(`${count(got.count)} `, make('span', {}, 'in ', make('b', { textContent: ms(whole) })))
  list(got, s)
  if (page.steps && !page.flow) way(got)
  $('way').hidden = !page.flow
  times = undefined
  show()
  measure()
}

function list(got, s) {
  const rows = got.values.map(value => make('li', {}, s.give === 'text' || s.give === 'attr' ? make('span', { textContent: value.replace(/\s+/g, ' ').trim() || '(empty)', className: value.trim() ? '' : 'none' }) : make('pre', {}, ...markup(value))))
  $('results').replaceChildren(...rows)
  $('results').scrollTop = 0
  $('many').textContent = number(got.count)
  const notes = []
  if (got.removed) notes.push(`${number(got.removed)} ignored for ${s.without}.`)
  if (s.give === 'attr' && got.values.length < Math.min(got.count, 100)) notes.push(`${number(got.values.length)} of these have ${s.name}.`)
  else if (got.values.length && got.values.length < got.count) notes.push(`These are the first ${number(got.values.length)} of ${number(got.count)}. Copy takes them all.`)
  if (notes.length) $('results').append(make('li', { className: 'more', textContent: notes.join(' ') }))
}

/** HTML with its names, attributes and values coloured. It stays text. */
function markup(html) {
  const out = []
  let last = 0
  const plain = to => { if (to > last) out.push(html.slice(last, to)) }
  for (const m of html.matchAll(/(<!--[\s\S]*?(?:-->|$))|(<\/?)([a-zA-Z][^\s/>]*)((?:"[^"]*"|'[^']*'|[^>"'])*)(>?)|(&#?\w+;)/g)) {
    plain(m.index)
    last = m.index + m[0].length
    if (m[1]) { out.push(make('span', { className: 'p', textContent: m[1] })); continue }
    if (m[6]) { out.push(make('span', { className: 't', textContent: m[6] })); continue }
    out.push(make('span', { className: 'p', textContent: m[2] }), make('span', { className: 'k', textContent: m[3] }))
    for (const [part, name, value] of m[4].matchAll(/([^\s=]+)(=(?:"[^"]*"|\S*))?|\s+/g)) {
      if (name == null) out.push(part)
      else out.push(make('span', { className: 't', textContent: name }), ...(value ? [make('span', { className: 's', textContent: value })] : []))
    }
    out.push(make('span', { className: 'p', textContent: m[5] }))
  }
  plain(html.length)
  return out
}

/** Where the time went, from the press of the button to the results. */
function way(got) {
  const { pressed, steps: before } = page
  const steps = before.map(s => ({ ...s })), fetched = steps.length
  steps.push({ name: 'Hand it to bsoup', to: page.parsed[0] }, { name: `Read ${size(page.bytes)}`, to: page.parsed[1], ours: true })
  steps.push({ name: 'Get ready to search', to: got.searched[0] }, { name: `Find ${number(got.count)}`, to: got.searched[1], ours: true }, { name: 'List the results', to: now() })
  // Each step starts where the last one ended.
  let from = pressed
  for (const s of steps) {
    s.from = from
    s.to = from = Math.max(from, s.to)
  }
  const end = from, whole = end - pressed, after = steps[fetched].from, rest = end - after
  page.flow = true
  $('flow').classList.add('play')
  if (rest > whole / 4) return $('flow').replaceChildren(...steps.map(s => bar(s, pressed, whole)))
  $('flow').replaceChildren(
    ...steps.slice(0, fetched).map(s => bar(s, pressed, whole)),
    bar({ name: 'Everything else', from: after, to: end, kind: 'all' }, pressed, whole),
    bar({ name: `Enlarged ${number(Math.round(whole / rest))} times`, from: after, to: end, kind: 'zoom' }, pressed, whole),
    ...steps.slice(fetched).map(s => bar(s, after, rest, true)))
}
function bar({ name, from, to, ours, kind }, start, whole, later = false) {
  const zoom = kind === 'zoom'
  const li = document.createElement('li'), label = document.createElement('span'), track = document.createElement('i'), time = document.createElement('time')
  label.textContent = name
  time.textContent = zoom ? '' : ms(to - from).replace('under ', '<')
  li.className = [kind, ours && 'ours', later && 'in'].filter(Boolean).join(' ')
  if (zoom) {
    // From the sliver above to the whole width below.
    const left = Math.min((from - start) / whole * 100, 99.4)
    track.innerHTML = `<svg viewBox="0 0 100 100" preserveAspectRatio="none"><linearGradient id="fade" x2="0" y2="1"><stop stop-color="#eceef1" stop-opacity=".5"/><stop offset="1" stop-color="#eceef1" stop-opacity=".08"/></linearGradient><path fill="url(#fade)" d="M${left} 0C${left} 70 0 30 0 100H100V0"/><path class="line" d="M${left} 0C${left} 70 0 30 0 100M100 0V100"/></svg>`
  }
  li.style.setProperty('--from', `${(from - start) / whole * 100}%`)
  li.style.setProperty('--long', `${(to - from) / whole * 100}%`)
  // Playing it back takes 0.6 s, and as long again for the enlarged part.
  const enlarged = later ? 700 : 0
  li.style.setProperty('--at', `${zoom ? 600 : enlarged + (from - start) / whole * 600}ms`)
  li.style.setProperty('--for', `${(to - from) / whole * 600}ms`)
  li.append(label, track, time)
  return li
}

// The race, which starts when the Speed tab is opened.

let times, racing = false
const middle = all => {
  const sorted = [...all].sort((a, b) => a - b), half = sorted.length >> 1
  return sorted.length % 2 ? sorted[half] : (sorted[half - 1] + sorted[half]) / 2
}
const fine = n => n < 0.001 ? 'under 0.001\u00a0ms' : `${n < 0.1 ? n.toPrecision(1) : n < 10 ? n.toFixed(n < 1 ? 2 : 1) : number(Math.round(n))}\u00a0ms`
const RUNS = 20
const watching = () => !$('p-times').hidden

/** Times bsoup on this page if anyone is looking, and then the browser. A big page holds the tab up, so there the
 *  browser waits until it is asked for. */
async function measure(pressed = false) {
  if (!watching() || !page?.found || racing || times?.theirs || times?.big && !pressed) return
  const mine = turn
  racing = true
  try {
    if (!times) {
      // Times on show stay until there are new ones.
      if (!$('times').firstChild) $('fine').textContent = 'Timing bsoup'
      const got = await ask({ racing: { s: asked(chosen()), runs: RUNS } })
      if (mine === turn) {
        if (got.problem) {
          if (got.lost) page.sent = false
          $('fine').textContent = got.problem
          return
        }
        times = { ours: got, big: page.html.length > 2e6 }
        show()
      }
    }
    if (mine === turn && (!times.big || pressed)) {
      const theirs = await browser(mine)
      if (mine === turn) {
        times.theirs = theirs
        show()
      }
    }
  } finally {
    racing = false
  }
  // Something changed in the meantime.
  if (mine !== turn) return measure()
}

/** The same jobs with the browser's own parser, on this thread, since a worker has none. */
async function browser(mine) {
  const s = chosen(), html = page.html
  const run = async (job, budget) => {
    const all = []
    for (const time of timing(job, RUNS, times?.big ? 0 : budget)) {
      if (time != null) all.push(time)
      await idle()
      if (mine !== turn) break
    }
    return all
  }
  const theirs = {}
  await idle()
  const parse = () => new DOMParser().parseFromString(html, 'text/html')
  theirs.read = await run(parse, 800)
  const parsed = parse(), css = selector(s)
  try {
    if (css != null) {
      theirs.count = parsed.querySelectorAll(css).length
      theirs.find = await run(() => parsed.querySelectorAll(css).length, 400)
    }
  } catch {
    // A selector that only Beautiful Soup has.
  }
  theirs.print = await run(() => parsed.documentElement.outerHTML.length, 400)
  return theirs
}
/** What the browser would be asked for in place of a filter, if it can be. */
function selector(s) {
  if (s.by === 'css') return s.css
  if (s.text) return null
  const { name, value } = attribute(s.attr)
  const rest = (s.class && `.${CSS.escape(s.class)}`) + (name ? `[${CSS.escape(name)}${value == null ? '' : `=${JSON.stringify(value)}`}]` : '')
  return (s.tags ? s.tags.split(',').map(tag => tag.trim()).filter(Boolean) : ['*']).map(tag => (tag === '*' ? '*' : CSS.escape(tag)) + rest).join(', ')
}

function show() {
  $('out').classList.toggle('none', !page?.found)
  if (!times) {
    if (!page?.found) {
      $('times').replaceChildren()
      $('fine').textContent = ''
    }
    $('times').classList.toggle('old', Boolean(page?.found))
    return
  }
  $('times').classList.remove('old')
  const { ours, theirs } = times
  const jobs = [['read', 'Read the page'], ['find', `Find ${described(chosen())}`], ['print', 'Print it as HTML']]
  $('times').replaceChildren(...jobs.filter(([job]) => ours[job].length).map(([job, title]) => {
    const mine = ours[job], other = theirs?.[job]
    // From nothing to the slowest run, so that bars and dots stand on one scale.
    const most = Math.max(...mine, ...(other ?? []))
    const ratio = other && middle(other) / middle(mine)
    const than = !other ? '' : ratio >= 1.05 ? `${times10(ratio)} slower` : ratio <= 0.95 ? `${times10(1 / ratio)} faster` : 'the same'
    const speed = job === 'find' ? `${number(ours.count)} found` : rate(page.bytes / middle(mine))
    return make('section', { className: 'heat' },
      make('h3', { textContent: title }),
      lane('bsoup', 'us', mine, most, speed),
      ...(other ? [lane('Your browser', '', other, most, than)] : theirs || times.big ? [] : [lane('Your browser', '', null, most, '')]),
      ...(theirs && !other ? [make('p', { className: 'fine', textContent: 'Your browser has no such search.' })] : []))
  }))
  const note = ['Each bar is the median, and each dot is a run.']
  if (theirs) note.push('Your browser builds the tree that a web page needs, which is more work.')
  if (theirs?.count != null && theirs.count !== ours.count) note.push(`It finds ${number(theirs.count)}, as it adds and moves tags where bsoup does what Python does.`)
  if (form.without.value.trim()) note.push('This is the whole page, with nothing taken out.')
  $('fine').textContent = note.join(' ')
  if (times.big && !theirs) $('fine').append(' Your browser would stop for some seconds on a page this big.', make('button', { type: 'button', className: 'plain', textContent: 'Time it anyway', onclick: () => {
    $('fine').textContent = 'Timing your browser'
    measure(true)
  } }))
}
const times10 = n => `${n < 10 ? n.toFixed(1) : number(Math.round(n))}x`
// Bytes for each ms are thousands of bytes a second.
const rate = n => n >= 1e6 ? `${(n / 1e6).toFixed(1)}\u00a0GB/s` : n >= 1e3 ? `${number(Math.round(n / 1e3))}\u00a0MB/s` : `${(n / 1e3).toFixed(1)}\u00a0MB/s`
/** One line of the chart. Without times yet, it keeps their place. */
function lane(who, kind, all, most, note) {
  const track = make('span', { className: all ? 'track' : 'track wait' })
  if (all) track.style.setProperty('--of', middle(all) / most)
  for (const time of all ?? []) {
    const dot = make('i')
    dot.style.left = `${time / most * 100}%`
    track.append(dot)
  }
  return make('div', { className: `lane ${kind}` }, make('span', { textContent: who }), track, make('b', { textContent: all ? fine(middle(all)) : '' }), make('span', { className: 'than', textContent: note }))
}

// The same as a program.

const WORDS = {
  blood: /\/\/.*|"(?:\\.|[^"\\])*"|\b(?:namespace|pub|fn|let|for|in|if|is|needs|fails)\b|\b[A-Z]\w*|\b[a-z_]\w*(?=\()|\b\d[\d_]*|[^\w\s"]+/g,
  python: /#.*|"(?:\\.|[^"\\])*"|\b(?:from|import|for|in|if)\b|\b[A-Z]\w*|\b[a-z_]\w*(?=\()|\b\d+|[^\w\s"]+/g,
}
function coloured(code, language) {
  const out = []
  let last = 0
  for (const { 0: word, index } of code.matchAll(WORDS[language])) {
    if (index > last) out.push(code.slice(last, index))
    last = index + word.length
    const kind = word[0] === '"' ? 's' : /^[A-Z\d]/.test(word) ? 't' : /^\w/.test(word) ? (code[last] === '(' ? 'f' : 'k') : 'p'
    out.push(make('span', { className: kind, textContent: word }))
  }
  out.push(code.slice(last))
  return out
}
const quoted = text => `'${text.replaceAll("'", `'\\''`)}'`
function write() {
  const language = $('p-program').querySelector('[name=language]:checked').value
  const name = language === 'blood' ? 'main.blood' : 'main.py'
  $('program').replaceChildren(...coloured(program(chosen())[language], language))
  $('how').textContent = language === 'blood' ? `Put it in ${name} of a project that has bsoup, and give it a page:` : `Save it as ${name}, run pip install beautifulsoup4, and give it a page:`
  const run = language === 'blood' ? 'blood run app.main' : 'python3 main.py'
  let where = $('from').value.trim()
  if (!/^https?:\/\//i.test(where)) where = /^[\w-]+(\.[\w-]+)+([/:?#]|$)/.test(where) ? `https://${where}` : `https://en.wikipedia.org/wiki/${encodeURIComponent(where.replaceAll(' ', '_'))}`
  $('command').textContent = kind === 'web' ? `curl --fail --location ${quoted(where)} | ${run}` : `${run} < page.html`
}

// A link that opens the playground as it is now. What it has is after the #, which browsers don't send.

const PLAIN = { by: 'css', css: '*', tags: '', class: '', attr: '', text: '', without: '', give: 'text', name: 'href', escape: 'minimal' }
const TABS = ['found', 'times', 'program']
function link() {
  const s = chosen(), has = new URLSearchParams()
  for (const [name, value] of Object.entries(page?.from ?? {})) if (name !== 'file') has.set(name, value)
  for (const [name, plain] of Object.entries(PLAIN)) {
    if (s[name] === plain) continue
    if (name === 'name' && s.give !== 'attr' || name === 'escape' && !/html|pretty/.test(s.give)) continue
    if (name === 'css' && s.by !== 'css' || ['tags', 'class', 'attr', 'text'].includes(name) && s.by === 'css') continue
    has.set(name, s[name])
  }
  const tab = TABS.find(name => $(`t-${name}`).getAttribute('aria-selected') === 'true') ?? 'found'
  if (tab !== 'found') has.set('tab', tab)
  return `${location.origin}${location.pathname}#playground?${has}`
}
/** Sets the playground to what a link says. False if this address has nothing for it. */
function follow() {
  if (!location.hash.startsWith('#playground?')) return false
  const has = new URLSearchParams(location.hash.slice('#playground?'.length))
  $('playground').scrollIntoView()
  lent = undefined
  for (const [name, plain] of Object.entries(PLAIN)) {
    const value = has.get(name) ?? plain
    // A choice that there isn't leaves none, so it becomes the plain one.
    form[name].value = value
    if (!form[name].value) form[name].value = plain
  }
  if (TABS.includes(has.get('tab'))) $(`t-${has.get('tab')}`).click()
  if (has.has('html')) {
    $('own').value = has.get('html')
    own()
  } else if (has.has('made')) {
    $('size').value = has.get('made')
    made()
  } else if (has.has('page')) {
    $('from').value = has.get('page')
    arrange()
    write()
    // Whoever wrote the link chose this address. Only our own pages are fetched without a press.
    if (has.get('page').startsWith(HOME)) web()
    else {
      $('sum').textContent = 'Open the page to see the results'
      loaded()
      turnTo('html')
      say('')
      $('name').textContent = has.get('page')
      tell(false, `This link opens ${has.get('page')}. Your browser will download it.`, make('button', { type: 'button', className: 'button', textContent: 'Open the page', onclick: web }))
    }
  } else {
    web()
  }
  return true
}

// What the visitor does.

source.onsubmit = event => {
  event.preventDefault()
  web()
}
for (const b of source.querySelectorAll('[data-page]')) b.onclick = () => {
  $('from').value = b.dataset.page
  web()
}
for (const b of source.querySelectorAll('[data-own]')) b.onclick = () => {
  $('own').value = OWN[b.dataset.own]
  form.by.value = 'css'
  form.css.value = lent = BEST[b.dataset.own]
  source.hidePopover()
  own()
  turnTo('html')
}
for (const b of settings.querySelectorAll('[data-css]')) b.onclick = () => {
  form.css.value = b.dataset.css
  lent = undefined
  $('m-picks').hidePopover()
  search()
}

// The menus. The browser opens and closes them; this puts them by their buttons, and helps the keyboard.

const sheets = matchMedia('(max-width: 800px)')
// The page has a tab of its own only there.
sheets.addEventListener('change', () => { if (!sheets.matches) turnBack() })
const turnBack = () => { if ($('t-page').getAttribute('aria-selected') === 'true') $('t-found').click() }
for (const menu of $('playground').querySelectorAll('.menu')) {
  const button = document.querySelector(`[popovertarget=${menu.id}]`)
  menu.addEventListener('beforetoggle', ({ newState }) => {
    button.classList.toggle('open', newState === 'open')
    if (newState !== 'open') return
    const { left, right, bottom } = button.getBoundingClientRect()
    menu.style.top = `${bottom + 6}px`
    if (button.dataset.side) menu.style.right = `${document.documentElement.clientWidth - right}px`
    else menu.style.left = `${left}px`
    menu.style.maxHeight = `${Math.max(200, innerHeight - bottom - 18)}px`
  })
  menu.addEventListener('toggle', ({ newState }) => {
    // On a phone this would bring the keyboard up over the menu.
    if (newState === 'open' && !sheets.matches) menu.querySelector('input:checked, input[type=text], button')?.focus()
  })
  menu.addEventListener('keydown', event => {
    const { key, target } = event
    if (key === 'Enter' && target.matches('input:not(#from)')) {
      event.preventDefault()
      return menu.hidePopover()
    }
    if (!/^Arrow(Up|Down)$/.test(key) || !target.matches('button')) return
    event.preventDefault()
    const all = [...menu.querySelectorAll('button')].filter(b => b.offsetParent)
    all.at((all.indexOf(target) + (key === 'ArrowDown' ? 1 : -1)) % all.length).focus()
  })
}
// They stand still while the page moves, so they go.
addEventListener('scroll', () => {
  if (!sheets.matches) $('playground').querySelector('.menu:popover-open')?.hidePopover()
}, { passive: true })
// One press is all there is to do there. The arrow keys only pass through.
$('m-by').addEventListener('click', event => {
  if (!event.detail || !event.target.closest('.item')) return
  setTimeout(() => {
    $('m-by').hidePopover()
    if (form.by.value === 'filter') $('m-filter').showPopover()
    else form.css.focus()
  })
})
/** Runs `job` once the typing stops. */
function pause(job) {
  let waiting
  return () => {
    clearTimeout(waiting)
    waiting = setTimeout(job, 150)
  }
}
$('own').oninput = () => {
  clearTimeout(typing)
  typing = setTimeout(own, 150)
}
$('from').oninput = write
$('size').oninput = arrange
$('make').onclick = made
$('open').onclick = () => $('file').click()
$('file').onchange = () => {
  const file = $('file').files[0]
  // The way a browser reads it, so that an old page isn't garbled.
  if (file) open(async () => {
    loading('Opening the file')
    return decode(new Uint8Array(await file.arrayBuffer()))
  }, 'Open the file', { file: file.name })
  $('file').value = ''
}

settings.onsubmit = event => {
  event.preventDefault()
  search()
}
const typed = pause(search)
settings.addEventListener('input', event => {
  if (event.target.name === 'css') lent = undefined
  event.target.type === 'text' ? typed() : search()
})
$('p-program').addEventListener('change', write)
// However the tab was reached.
new MutationObserver(() => measure()).observe($('p-times'), { attributeFilter: ['hidden'] })

/** Copies what `get` gives, and says so on the button. */
function copies(button, get) {
  const name = button.textContent
  let saying
  button.onclick = async () => {
    let word = 'Copied'
    try { await navigator.clipboard.writeText(await get()) } catch { word = 'Can’t copy' }
    button.textContent = word
    clearTimeout(saying)
    saying = setTimeout(() => { button.textContent = name }, 1600)
  }
}
copies($('share'), () => {
  const to = link()
  history.replaceState(null, '', to)
  return to
})
copies($('json'), async () => {
  const got = await ask({ playing: { s: asked(chosen()), all: true } })
  if (got.problem) throw new Error(got.problem)
  return JSON.stringify(got.values, null, 2)
})

addEventListener('hashchange', follow)
arrange()
write()
// The tabs work once the page's own script has run, which is after this one.
setTimeout(() => {
  if (follow()) return
  // Our own page, so nobody else is asked for anything until a button is pressed.
  new IntersectionObserver(([entry], seen) => {
    if (!entry.isIntersecting) return
    seen.disconnect()
    if (!page && !busy) web()
  }, { rootMargin: '200px' }).observe($('playground'))
})
