// Runs bsoup in a worker, so that a page of any size leaves the tab free. What is parsed and
// searched never leaves the visitor's computer.
import { timing } from './measure.js'

const encode = text => new TextEncoder().encode(text)
const decoder = new TextDecoder()
// The page's clock, so that times taken here and there can go on one line.
const now = () => performance.timeOrigin + performance.now()
let wasm, handle = 0n

async function start() {
  const { instance } = await WebAssembly.instantiateStreaming(fetch('./live.wasm'), {})
  wasm = instance.exports
  wasm.__wasm_call_ctors?.()
  handle = 0n
  // The browser compiles the module properly once it has been used a little.
  const warm = '<div class=a><p>Warm <a href="/x">up</a> &amp; go<li>one<li>two</div>'.repeat(3000)
  for (let i = 0; i < 4; i++) run(warm, 'p > a')
}

/** Calls `use` with the bytes copied into the module's memory. */
function lend(bytes, use) {
  const at = wasm.blood_alloc(bytes.length || 1, 16) >>> 0
  if (!at) throw new Error('out of memory')
  try {
    new Uint8Array(wasm.memory.buffer, at, bytes.length).set(bytes)
    return use(at)
  } finally {
    wasm.blood_free(at, bytes.length || 1)
  }
}

function read(length) {
  return lend(new Uint8Array(length), at => {
    const n = wasm.live_read(handle, at, length)
    return decoder.decode(new Uint8Array(wasm.memory.buffer, at, n).slice())
  })
}

function parse(html) {
  if (handle) wasm.live_close(handle)
  handle = 0n
  const bytes = encode(html)
  return lend(bytes, at => {
    const from = now()
    handle = wasm.live_parse(at, bytes.length)
    const parsed = [from, now()]
    if (!handle) throw new Error('This page has a malformed <![...]> section, which Python’s parser refuses too.')
    return { parsed, bytes: bytes.length }
  })
}

function find(css) {
  const bytes = encode(css)
  return lend(bytes, at => {
    const from = now()
    const count = wasm.live_find(handle, at, bytes.length)
    const searched = [from, now()]
    if (count < 0) return { problem: read(200) || 'That selector isn’t valid.' }
    const text = count ? read(wasm.live_show(handle, 60) >>> 0) : ''
    const rows = text.split('\n').filter(Boolean).map(line => line.split('\t'))
    return { count, searched, rows }
  })
}

const run = (html, css) => ({ ...parse(html), ...find(css) })

// The playground. It keeps the page as bytes, to read again and again in the race.
let page
const look = s => {
  const bytes = encode(s.css)
  return lend(bytes, at => wasm.live_find(handle, at, bytes.length))
}

/** What a program with these settings would take from each match: the first 100, each cut to 2,000 bytes. */
function take(s) {
  const [count, ...values] = read(wasm.live_take(handle, s.give === 'html', 100, 2000) >>> 0).split('\0')
  return +count ? values : []
}

function play({ html, s }) {
  let got = {}
  if (html != null) {
    page = undefined
    got = parse(html)
    page = encode(html)
  }
  if (!page) return { problem: 'There is no page yet.', lost: true }
  const from = now()
  const count = look(s)
  got.searched = [from, now()]
  if (count < 0) return { ...got, problem: read(300) || 'That selector isn’t valid.', about: 'find' }
  return { ...got, count, values: take(s) }
}

const measure = (job, runs, budget) => [...timing(job, runs, budget)].filter(took => took != null)

/** Reads, searches and prints the whole page again and again. */
function race({ s, runs }) {
  if (!page) return { problem: 'There is no page yet.', lost: true }
  return lend(page, at => {
    // The page on show stays as it is.
    const shown = handle
    try {
      const read = measure(() => wasm.live_close(wasm.live_parse(at, page.length)), runs, 1500)
      handle = wasm.live_parse(at, page.length)
      const count = look(s)
      const find = count < 0 ? [] : measure(() => look(s), runs, 700)
      const print = measure(() => wasm.live_print(handle), runs, 700)
      return { read, find, print, count }
    } finally {
      if (handle !== shown) wasm.live_close(handle)
      handle = shown
    }
  })
}

const ready = start()
onmessage = async ({ data: { id, html, css, places, playing, racing } }) => {
  try {
    await ready
    if (playing) return postMessage({ id, ...play(playing) })
    if (racing) return postMessage({ id, ...race(racing) })
    // Only asked to get ready.
    if (css == null) return postMessage({ id })
    const got = html == null ? find(css) : run(html, css)
    if (places && got.count > 0) got.places = read(wasm.live_places(handle) >>> 0).split(' ').map(Number)
    postMessage({ id, ...got })
  } catch (error) {
    postMessage({ id, problem: error.message, broken: error instanceof WebAssembly.RuntimeError })
  }
}
