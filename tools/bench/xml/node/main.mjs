// usage: node main.mjs LIBRARY PAGE [WARM_UP_PAGE TAG]     (what it prints: ../../xml.blood)
import { readFileSync } from 'node:fs'
import { DOMParser, XMLSerializer } from '@xmldom/xmldom'
import { XMLBuilder, XMLParser } from 'fast-xml-parser'

const [library, path, warmPath, tag] = process.argv.slice(2)
const NAMES = ['title', 'link', 'pubDate', 'dc:creator']
// `preserveOrder` is how it keeps a whole document. Without that, it gives objects that can't be printed again.
const options = { preserveOrder: true, ignoreAttributes: false, trimValues: false, parseTagValue: false, commentPropName: '#comment', processEntities: true }
const libraries = {
  xmldom: {
    load: text => new DOMParser().parseFromString(text, 'text/xml'),
    nodes: d => { let n = 0; const left = [d]; while (left.length) for (let c = left.pop().firstChild; c; c = c.nextSibling) { n++; left.push(c) } return n },
    steps: {
      find_all: d => d.getElementsByTagName(tag).length,
      items: d => Array.from(d.getElementsByTagName('item')).flatMap(item => NAMES.map(name => item.getElementsByTagName(name)[0]?.textContent ?? '')),
      text: d => [d.documentElement.textContent],
      print: d => [new XMLSerializer().serializeToString(d)],
    },
  },
  'fast-xml-parser': {
    load: text => new XMLParser(options).parse(text),
    nodes: d => { let n = 0; const left = [d]; while (left.length) for (const c of left.pop()) { n++; for (const k in c) if (Array.isArray(c[k])) left.push(c[k]) } return n },
    steps: {
      find_all: d => { let n = 0; walk(d, (name) => { if (name === tag) n++ }); return n },
      items: d => {
        const out = []
        walk(d, (name, inside) => {
          if (name === 'item') for (const want of NAMES) out.push(String(inside.find(c => want in c)?.[want][0]?.['#text'] ?? ''))
        })
        return out
      },
      text: d => { let out = ''; walk(d, (name, value) => { if (name === '#text') out += value }); return [out] },
      print: d => [new XMLBuilder(options).build(d)],
    },
  },
}

function walk(list, visit) {
  for (const node of list) {
    for (const name in node) {
      if (name === ':@') continue
      visit(name, node[name])
      if (Array.isArray(node[name])) walk(node[name], visit)
    }
  }
}

const { load, nodes, steps } = libraries[library]
const size = answer => typeof answer === 'number' ? answer : answer.reduce((n, text) => n + Buffer.byteLength(text), 0)

/** Runs `job` until it has taken half a second, or 25 times. */
function repeat(job) {
  const times = []
  let answer, spent = 0
  while (!times.length || spent < 5e8 && times.length < 25) {
    answer = undefined
    const start = process.hrtime.bigint()
    answer = job()
    times.push(Number(process.hrtime.bigint() - start))
    spent += times.at(-1)
  }
  return [answer, times]
}

const page = readFileSync(path, 'utf8')
if (!warmPath) {
  load(page)
  process.exit()
}
const small = readFileSync(warmPath, 'utf8')
for (const begun = performance.now(); performance.now() - begun < 2000;) {
  const d = load(small)
  for (const step of Object.values(steps)) step(d)
}
const [d, times] = repeat(() => load(page))
console.log('parse', nodes(d), ...times)
for (const [name, step] of Object.entries(steps)) {
  const [answer, times] = repeat(() => step(d))
  console.log(name, size(answer), ...times)
}
