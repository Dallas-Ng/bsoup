// The playground on the landing page: a page from somewhere, settings for bsoup, and what comes back. The
// work happens in live.js, in a worker.
import { timing } from './measure.js'
import { program } from './program.js'
import { count, ms, number, scraper } from './worker.js'

const $ = id => document.getElementById(id)
const source = $('m-page'), settings = $('settings'), form = settings.elements
const ask = scraper()
const took = ([from, to]) => to - from
const size = bytes => bytes < 1e3 ? `${bytes} bytes` : bytes < 1e6 ? `${Math.round(bytes / 1e3)}\u00a0KB` : `${(bytes / 1e6).toFixed(1)}\u00a0MB`
const make = (name, props = {}, ...inside) => {
  const tag = Object.assign(document.createElement(name), props)
  tag.append(...inside)
  return tag
}
const idle = () => new Promise(done => requestAnimationFrame(() => setTimeout(done)))

const HOME = 'https://bsoup.dallasng.me/'
const BIGGEST = 60e6
// What the box for one's own HTML starts with, and what that is best searched for.
const SAMPLE = `<h2>Today</h2>
<ul class="menu">
  <li data-price=4><a href=/leek>Leek &amp; potato</a> <em>new</em></li>
  <li data-price=6><a href=/pea>Pea</a></li>
  <li class=off>Onion</li>
</ul>`
const BEST = 'li > a'
// The selector that is there for that reason, until the visitor types one.
let lent

// What is open: its HTML, and where it came from.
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

/** What the visitor chose, as program.js takes it. An empty box finds nothing useful, so it stands for everything. */
const chosen = () => ({ css: form.css.value.trim() || '*', give: form.give.value })

// The kind of page that is open. The visitor's own is the one that can be edited.
let kind = 'web'
const named = ({ from }) => from.html != null ? 'Your HTML' : from.file ?? from.page.replace(/^https?:\/\/|\/$/g, '')

/** Shows the page that is open, or the box for the visitor's own. */
function arrange() {
  if (page) $('name').textContent = named(page)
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
  for (const b of source.querySelectorAll('button:not(#write)')) on ? b.setAttribute('aria-disabled', true) : b.removeAttribute('aria-disabled')
}
source.addEventListener('click', event => {
  if (!event.target.closest('[aria-disabled]')) return
  event.preventDefault()
  event.stopPropagation()
}, true)

// Stops the page on its way, for when the visitor has turned to something else.
let coming
/** Opens the page that `get` gives. */
async function open(get, from) {
  if (busy) return
  // What was typed just now is not what is wanted any more.
  clearTimeout(typing)
  source.hidePopover()
  hold(true)
  const mine = coming = new AbortController()
  let problem
  try {
    const html = await get()
    if (mine.signal.aborted) return
    page = { html, from }
    // What suits our own bit of HTML finds nothing in most pages. One that was typed stays.
    if (form.css.value === lent) form.css.value = 'h2'
    lent = undefined
    kind = from.page ? 'web' : 'file'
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
      $('own').value = SAMPLE
      page = { html: SAMPLE, from: { html: SAMPLE } }
      form.css.value = lent = BEST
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

async function download(where) {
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

const web = () => {
  const where = $('from').value.trim()
  return open(() => download(where), { page: where })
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

// Searching it, and showing what came back.

async function search() {
  arrange()
  write()
  if (!page || busy) return
  const mine = ++turn, s = chosen(), from = page
  // The rows of another page go once this one is slow. Those of another search only turn pale.
  if (from.sent) $('out').classList.add('old')
  else loading('Reading the page')
  let got = await ask({ playing: { html: from.sent ? undefined : from.html, s } })
  // Another page took its place in the worker, or the worker had to start again.
  if (got.lost && from.sent && mine === turn) got = await ask({ playing: { html: from.html, s } })
  from.sent = !got.lost
  const fresh = !from.bytes
  if (got.parsed) Object.assign(from, { parsed: got.parsed, bytes: got.bytes })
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
  times = undefined
  show()
  measure()
}

function list(got, s) {
  const rows = got.values.map(value => make('li', {}, s.give === 'text' ? make('span', { textContent: value.replace(/\s+/g, ' ').trim() || '(empty)', className: value.trim() ? '' : 'none' }) : make('pre', {}, ...markup(value))))
  $('results').replaceChildren(...rows)
  $('results').scrollTop = 0
  $('many').textContent = number(got.count)
  if (got.values.length < got.count) $('results').append(make('li', { className: 'more', textContent: `These are the first ${number(got.values.length)} of ${number(got.count)}.` }))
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
  if (!watching() || !page?.found || racing || times?.theirs?.done || times?.big && !pressed) return
  const mine = turn
  racing = true
  // Quick ones are drawn all at once. When it takes longer, each part comes in when it is there.
  let slow = false
  const update = () => { if (slow && mine === turn) draw() }
  const patience = setTimeout(() => {
    slow = true
    update()
  }, pressed ? 0 : 300)
  try {
    if (!times) {
      if (!drawn()) draw()
      const got = await ask({ racing: { s: chosen(), runs: RUNS } })
      if (mine === turn) {
        if (got.problem) {
          if (got.lost) page.sent = false
          page.found = undefined
          show()
          $('fine').textContent = got.problem
          return
        }
        times = { ours: got, big: page.html.length > 2e6 }
        update()
      }
    }
    if (mine === turn && (!times.big || pressed)) {
      times.theirs = {}
      await browser(mine, times.theirs, update)
    }
    if (mine === turn) draw()
  } finally {
    clearTimeout(patience)
    racing = false
  }
  // Something changed in the meantime.
  if (mine !== turn) return measure()
}

/** The same jobs with the browser's own parser, on this thread, since a worker has none. Puts what it finds in
 *  `theirs`, and calls `update` after each run. */
async function browser(mine, theirs, update) {
  const { css } = chosen(), html = page.html, big = html.length > 2e6
  const run = async (name, job, budget) => {
    const all = []
    theirs.now = { name, runs: 0 }
    update()
    // What says so has to be on the screen before the first run holds it up.
    await idle()
    for (const time of timing(job, RUNS, big ? 0 : budget)) {
      if (time != null) theirs.now.runs = all.push(time)
      update()
      await idle()
      if (mine !== turn) return
    }
    theirs[name] = all
  }
  const parse = () => new DOMParser().parseFromString(html, 'text/html')
  await run('read', parse, 800)
  if (mine !== turn) return
  const parsed = parse()
  try {
    theirs.count = parsed.querySelectorAll(css).length
    await run('find', () => parsed.querySelectorAll(css).length, 400)
  } catch {
    theirs.find = null // A selector that only Beautiful Soup has.
  }
  if (mine !== turn) return
  await run('print', () => parsed.documentElement.outerHTML.length, 400)
  theirs.done = mine === turn
}

// The chart is made once. After that only its figures change, so that its bars can move to the new ones.
const chart = [['read', 'Read the page'], ['find', 'Find'], ['print', 'Print it as HTML']].map(([job, title]) => {
  const name = make('h3', { textContent: title }), us = lane('bsoup', 'us'), them = lane('Your browser', '')
  $('times').append(make('section', { className: 'heat' }, name, us.row, them.row))
  return { job, name, us, them }
})
const drawn = () => $('times').classList.contains('drawn')

/** Gets the chart ready for the search that was just made. What it had stays, pale, until there is more. */
function show() {
  const found = Boolean(page?.found)
  $('out').classList.toggle('none', !found)
  if (!found) {
    $('times').classList.remove('drawn')
    for (const { us, them } of chart) for (const lane of [us, them]) fill(lane)
    $('fine').textContent = ''
  }
  $('times').classList.toggle('old', drawn())
  offer(false)
}

/** Offers to time the browser on a big page. */
function offer(on) {
  $('anyway').hidden = !on
  $('runs').hidden = on
}
$('anyway').onclick = () => {
  // The button goes, and would take the focus with it.
  $('t-times').focus({ preventScroll: true })
  measure(true)
}

/** Draws what is known by now. A bar still to come has a light going over its place, and says how far it is. */
function draw() {
  const { ours, theirs, big } = times ?? {}, now = theirs?.now
  $('times').classList.remove('old')
  $('times').classList.toggle('drawn', Boolean(ours))
  for (const { job, name, us, them } of chart) {
    if (job === 'find') name.textContent = `Find ${chosen().css}`
    const mine = ours?.[job], other = theirs?.[job]
    if (!mine) {
      wait(us, 'timing')
      wait(them, '')
      continue
    }
    // From nothing to the slowest run, so that bars and dots stand on one scale.
    const most = Math.max(...mine, ...(other ?? []))
    fill(us, mine, most, job === 'find' ? `${number(ours.count)} found` : rate(page.bytes / middle(mine)))
    if (other) {
      const ratio = middle(other) / middle(mine)
      fill(them, other, most, ratio >= 1.05 ? `${times10(ratio)} slower` : ratio <= 0.95 ? `${times10(1 / ratio)} faster` : 'the same')
    } else if (other === null) fill(them, [], 1, 'no such search')
    else if (big && !theirs) fill(them, [], 1, 'not timed')
    else wait(them, now?.name !== job ? 'waiting' : now.runs ? `run ${now.runs}` : 'timing')
  }
  const fine = $('fine')
  offer(Boolean(big && !theirs))
  if (!ours) fine.textContent = 'Timing bsoup.'
  else if (big && !theirs) fine.textContent = 'Your browser would stop for some seconds on a page this big, so it wasn’t timed.'
  else if (!theirs?.done) fine.textContent = `Timing your browser.${big ? ' This page is big, so it can take a while.' : ''}`
  else {
    const note = ['Each bar is the median, and each dot is a run. Your browser builds the tree that a web page needs, which is more work.']
    if (theirs.count != null && theirs.count !== ours.count) note.push(`It finds ${number(theirs.count)}, as it adds and moves tags where bsoup does what Python does.`)
    fine.textContent = note.join(' ')
  }
}
const times10 = n => `${n < 10 ? n.toFixed(1) : number(Math.round(n))}x`
// Bytes for each ms are thousands of bytes a second.
const rate = n => n >= 1e6 ? `${(n / 1e6).toFixed(1)}\u00a0GB/s` : n >= 1e3 ? `${number(Math.round(n / 1e3))}\u00a0MB/s` : `${(n / 1e3).toFixed(1)}\u00a0MB/s`
/** One line of the chart, with nothing in it yet. Its dots are all there, so that they can move too. */
function lane(who, kind) {
  const track = make('span', { className: 'track' }, ...Array.from({ length: RUNS }, () => make('i')))
  const time = make('b'), than = make('span', { className: 'than' })
  return { row: make('div', { className: `lane ${kind}` }, make('span', { textContent: who }), track, time, than), track, time, than }
}
function fill({ row, track, time, than }, all = [], most = 1, note = '') {
  row.classList.remove('wait')
  track.style.setProperty('--of', all.length ? middle(all) / most : 0)
  // In order, so that each has a short way to go.
  const sorted = [...all].sort((a, b) => a - b)
  for (const [i, dot] of [...track.children].entries()) {
    dot.classList.toggle('on', i < sorted.length)
    if (i < sorted.length) dot.style.left = `${sorted[i] / most * 100}%`
  }
  time.textContent = all.length ? fine(middle(all)) : ''
  than.textContent = note
}
function wait(lane, note) {
  fill(lane, [], 1, note)
  lane.row.classList.add('wait')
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

/** Opens the HTML in a link from the documentation. What it has is after the #, which browsers don't send. False if
 *  this address has none. */
function follow() {
  if (!location.hash.startsWith('#playground?')) return false
  const has = new URLSearchParams(location.hash.slice('#playground?'.length))
  if (!has.has('html')) return false
  $('playground').scrollIntoView()
  lent = undefined
  form.css.value = has.get('css') ?? '*'
  form.give.value = has.get('give') === 'html' ? 'html' : 'text'
  $('own').value = has.get('html')
  own()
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
$('write').onclick = () => {
  // What was written before is still there.
  $('own').value ||= SAMPLE
  if ($('own').value === SAMPLE) form.css.value = lent = BEST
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
    if (newState === 'open' && !sheets.matches) menu.querySelector('input[type=text], button')?.focus()
  })
  menu.addEventListener('keydown', event => {
    const { key, target } = event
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
$('open').onclick = () => $('file').click()
$('file').onchange = () => {
  const file = $('file').files[0]
  // The way a browser reads it, so that an old page isn't garbled.
  if (file) open(async () => {
    loading('Opening the file')
    return decode(new Uint8Array(await file.arrayBuffer()))
  }, { file: file.name })
  $('file').value = ''
}

settings.onsubmit = event => {
  event.preventDefault()
  search()
}
const typed = pause(search)
form.css.oninput = () => {
  lent = undefined
  typed()
}
$('give').onchange = search
$('p-program').addEventListener('change', write)
// However the tab was reached.
new MutationObserver(() => measure()).observe($('p-times'), { attributeFilter: ['hidden'] })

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
