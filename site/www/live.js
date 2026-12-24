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

// The playground. It keeps the page as bytes, since taking something out changes the tree for good.
let page, taken
const send = (text, use) => {
  const bytes = encode(text)
  return lend(bytes, at => use(at, bytes.length))
}
const wrong = why => ({ problem: read(300) || why })
const look = s => s.by === 'css'
  ? send(s.css, (at, length) => wasm.live_find(handle, at, length))
  : send([s.tags, s.class, s.attr, s.value == null ? '' : '=', s.value ?? '', s.text].join('\0'), (at, length) => wasm.live_filter(handle, at, length))

/** What a program with these settings would take from each match, as far as `limit`. */
function take(s, limit, longest) {
  const how = s.give === 'text' ? 'text' : `${s.give}\0${s.give === 'attr' ? s.name : s.escape}`
  const [count, ...values] = read(send(how, (at, length) => wasm.live_take(handle, at, length, limit, longest)) >>> 0).split('\0')
  return +count ? values : []
}

function play({ html, s, all }) {
  let got = {}
  if (html != null) {
    page = undefined
    got = parse(html)
    page = encode(html)
    got.nodes = wasm.live_nodes(handle) >>> 0
    taken = ''
  }
  if (!page) return { problem: 'There is no page yet.', lost: true }
  if (s.without !== taken) {
    // From the start again: what was taken out before may be wanted now.
    if (taken) parse(decoder.decode(page))
    taken = ''
    if (s.without) {
      const removed = send(s.without, (at, length) => wasm.live_remove(handle, at, length))
      if (removed < 0) return { ...got, ...wrong('That selector isn’t valid.'), about: 'without' }
      got.removed = removed
      taken = s.without
    }
  }
  const from = now()
  const count = look(s)
  got.searched = [from, now()]
  if (count < 0) return { ...got, ...wrong('That selector isn’t valid.'), about: 'find' }
  return { ...got, count, values: all ? take(s, 0xffffffff, 0xffffffff) : take(s, 100, 2000) }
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
