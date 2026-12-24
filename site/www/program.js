// Writes what the playground's settings do as a program: in Blood with bsoup, and in Python with
// Beautiful Soup. tools/check_docs.py runs both on a page, and compares what they print.

/** The tag names in what someone typed: `h1, h2`. */
export const names = text => text.split(',').map(name => name.trim()).filter(Boolean)

/** The name and the value in `href`, `rel=next` or `rel="next"`. Without `=` there is no value. */
export function attribute(text) {
  const at = text.indexOf('=')
  if (at < 0) return { name: text.trim().toLowerCase() }
  return { name: text.slice(0, at).trim().toLowerCase(), value: text.slice(at + 1).trim().replace(/^(["'])(.*)\1$/, '$2') }
}

const hex = c => c.codePointAt(0).toString(16)
const blood = text => `"${text.replace(/["\\]/g, '\\$&').replace(/[$\x00-\x1f\x7f]/g, c => `\\u{${hex(c)}}`)}"`
const python = text => `"${text.replace(/["\\]/g, '\\$&').replace(/[\x00-\x1f\x7f]/g, c => `\\x${hex(c).padStart(2, '0')}`)}"`

// What Beautiful Soup keeps as a list, on any tag or on some.
const LISTS = ['class', 'accesskey', 'dropzone', 'rel', 'rev', 'accept-charset', 'headers', 'archive', 'for', 'sandbox', 'sizes']

/**
 * `s` has what the visitor chose:
 *   by       'css' or 'filter'
 *   css      a selector
 *   tags, class, attr, text   for a filter, each empty when it doesn't matter
 *   without  a selector for what to take out first, or empty
 *   give     'text', 'attr', 'html' or 'pretty'
 *   name     the attribute to give
 *   escape   'minimal', 'html', 'html5' or 'raw'
 */
export function program(s) {
  return { blood: inBlood(s), python: inPython(s) }
}

function inBlood(s) {
  const fails = ['std.sys.IoError', 'bsoup.ParseError', 'bsoup.UnsupportedEncoding']
  if (s.by === 'css' || s.without) fails.splice(2, 0, 'bsoup.SelectorError')
  const body = [
    'let page = std.sys.Stdio.read_all_bytes(100_000_000)?',
    'let s = bsoup.Soup.from_bytes(page, bsoup.ByteOptions {})?',
  ]
  if (s.without) body.push(`for n in s.query(${blood(s.without)})? { s.decompose(n) }`)
  body.push('')
  let found = `s.query(${blood(s.css)})?`
  if (s.by === 'filter') {
    const tags = names(s.tags), attr = attribute(s.attr)
    let filter = !tags.length ? 'bsoup.Filter.any()'
      : tags.length === 1 ? `bsoup.Filter.tag(${blood(tags[0])})`
      : `bsoup.Filter.tags([${tags.map(blood).join(', ')}])`
    if (s.class) filter += `.with_class(${blood(s.class)})`
    if (attr.name) filter += attr.value == null ? `.having_attr(${blood(attr.name)})` : `.with_attr(${blood(attr.name)}, ${blood(attr.value)})`
    if (s.text) filter += `.with_string(${blood(s.text)})`
    body.push(`let wanted = ${filter}`)
    found = 's.find_all(s.root(), wanted)'
  }
  const print = what => `std.sys.Stdio.write_out("\${${what}}\\n")?`
  body.push(`for n in ${found} {`)
  if (s.give === 'attr') {
    body.push(`    if s.attr(n, ${blood(s.name)}) is .Some(value) { ${print('value')} }`)
  } else if (s.give === 'text') {
    body.push(`    ${print('s.clean_text(n)')}`)
  } else {
    const plain = s.escape === 'minimal', pretty = s.give === 'pretty'
    const markup = pretty ? (plain ? 's.prettify(n)' : 's.prettify_with(n, bsoup.Formatter.FORM())') : plain ? 's.to_html(n)' : 's.decode(n, how)'
    if (markup.endsWith('how)')) body.splice(-1, 0, `let how = bsoup.DecodeOptions { formatter: bsoup.Formatter.${s.escape}() }`)
    body.push(`    ${print(markup.replace('FORM', s.escape))}`)
  }
  body.push('}')
  return `namespace app

pub fn main() needs { std.sys.Stdio } fails {
    ${fails.join(', ')},
} {
${body.map(line => line && `    ${line}`).join('\n')}
}
`
}

function inPython(s) {
  const out = ['import sys', 'from bs4 import BeautifulSoup', '', 'soup = BeautifulSoup(sys.stdin.buffer.read(), "html.parser")']
  if (s.without) out.push(`for tag in soup.select(${python(s.without)}):`, '    tag.decompose()')
  out.push('')
  let found = `soup.select(${python(s.css)})`
  if (s.by === 'filter') {
    const tags = names(s.tags), attr = attribute(s.attr)
    const wanted = [!tags.length ? 'True' : tags.length === 1 ? python(tags[0]) : `[${tags.map(python).join(', ')}]`]
    if (s.class) wanted.push(`class_=${python(s.class)}`)
    if (attr.name) wanted.push(`attrs={${python(attr.name)}: ${attr.value == null ? 'True' : python(attr.value)}}`)
    if (s.text) wanted.push(`string=${python(s.text)}`)
    found = `soup.find_all(${wanted.join(', ')})`
  }
  out.push(`for tag in ${found}:`)
  if (s.give === 'attr') {
    const name = python(s.name)
    out.push(`    if tag.has_attr(${name}):`, `        print(${LISTS.includes(s.name) ? `" ".join(tag.get_attribute_list(${name}))` : `tag[${name}]`})`)
  } else if (s.give === 'text') {
    out.push('    print(tag.get_text(" ", strip=True))')
  } else {
    const how = s.escape === 'minimal' ? '' : `formatter=${s.escape === 'raw' ? 'None' : python(s.escape)}`
    out.push(`    print(tag.${s.give === 'pretty' ? 'prettify' : 'decode'}(${how}))`)
  }
  return out.join('\n') + '\n'
}
