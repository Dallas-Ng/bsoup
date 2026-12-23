// usage: node main.mjs PARSER PAGE [WARM_UP_PAGE]     (what it prints: ../../main.blood)
import { readFileSync } from 'node:fs'
import * as cheerio from 'cheerio'
import * as slim from 'cheerio/slim'

const [parser, path, warmPath] = process.argv.slice(2)
const load = parser === 'parse5' ? html => cheerio.load(html) : html => slim.load(html, { xml: { xmlMode: false, decodeEntities: true } })
const steps = {
  find_all: $ => $('a').length,
  select: $ => $('div p > a[href]:not(.external)').length,
  select_hard: $ => $('section:has(> h2[id]) p:nth-of-type(2n+1):not(.note, :empty)').length,
  links: $ => {
    const out = []
    for (const a of $('a[href]')) out.push(a.attribs.href, $(a).text())
    return out
  },
  text: $ => [$.root().text()],
  print: $ => [$.html()],
}
const nodes = $ => {
  let n = 0
  const left = [$.root()[0]]
  while (left.length) for (const child of left.pop().children ?? []) { n++; left.push(child) }
  return n
}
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
  const $ = load(small)
  for (const step of Object.values(steps)) step($)
}
const [$, times] = repeat(() => load(page))
console.log('parse', nodes($), ...times)
for (const [name, step] of Object.entries(steps)) {
  const [answer, times] = repeat(() => step($))
  console.log(name, size(answer), ...times)
}
