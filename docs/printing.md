# Printing

Turn a tree back into markup, as it is or indented, choose how characters are escaped, and write it out
in another encoding.

```blood
let s = bsoup.Soup.parse("<div id=a CLASS=x><p>caf\u{e9} &amp; <br></div>")?
let .Some(div) = s.query_one("div")? else { return }
```

## The calls

| Call | Gives |
| --- | --- |
| `to_html` | The node as markup |
| `inner_html` | What is inside it, without its own tag |
| `prettify` | Indented markup, for people. It adds line breaks, so don't parse it again |
| `decode`, `decode_contents`, `prettify_with` | The same, with options |
| `encode` | Bytes in an encoding |

```blood
assert s.to_html(div) == "<div class=\"x\" id=\"a\"><p>caf\u{e9} &amp; <br/></p></div>"
assert s.inner_html(div) == "<p>caf\u{e9} &amp; <br/></p>"
assert s.prettify(div) == "<div class=\"x\" id=\"a\">\n <p>\n  caf\u{e9} &amp;\n  <br/>\n </p>\n</div>\n"
```

The output is not the input. Names are lower case, open tags are closed, values are quoted, and
attributes are written in order of their names, as Beautiful Soup writes them.

`prettify` indents each tag by its depth, so a very deep page grows enormously. Print pages from
strangers with `to_html`.

## Formatters

A formatter decides which characters become entities, and how empty tags look.

| Formatter | What it writes |
| --- | --- |
| `Formatter.minimal()` | Entities for `&`, `<` and `>`. This is the default |
| `Formatter.html()` | A named entity wherever there is one |
| `Formatter.html5()` | The same, with `<br>` in place of `<br/>`, and empty attributes as bare names |
| `Formatter.raw()` | No entities, so it may not be valid HTML |

```blood
let html5 = bsoup.DecodeOptions { formatter: bsoup.Formatter.html5() }
assert s.decode(div, html5) == "<div class=\"x\" id=\"a\"><p>caf&eacute; & <br></p></div>"

let raw = bsoup.DecodeOptions { formatter: bsoup.Formatter.raw() }
assert s.decode_contents(div, raw) == "<p>caf\u{e9} & <br/></p>"
```

`html5` writes `&` as it is where it can't be read as the start of an entity.

You can also set the fields of a `Formatter` yourself. In XML no tag's text is raw, so `raw_text_tags` does
nothing there.

| Field | What it sets |
| --- | --- |
| `entities` | `.Raw`, `.Minimal`, `.Html` or `.Html5` |
| `close_void` | Whether a void tag ends in `/>` |
| `empty_attrs_as_names` | Whether `disabled=""` prints as `disabled` |
| `indent` | One level of `prettify` |
| `raw_text_tags` | Tags whose text is never escaped. By default `script` and `style` |

```blood
let wide = bsoup.Formatter { indent: "    " }
assert s.prettify_with(div, move wide).contains("\n    <p>")
```

`DecodeOptions` has the `formatter`, an `indent_level` to start indented output at, and the `encoding`
to name in a `<meta>`.

To escape or unescape a string without a document, use `Entities.escape` and `unescape`.

```blood
assert bsoup.Entities.escape(.Minimal, "a < b") == "a &lt; b"
assert bsoup.unescape("caf&eacute; &copy 2") == "caf\u{e9} \u{a9} 2"
```

## Bytes

`encode` writes a node in an encoding, with numeric references for characters that it lacks. A `<meta>`
that named an encoding will name the new one.

```blood
assert s.encode(div, "latin-1", bsoup.DecodeOptions {})? == b"<div class=\"x\" id=\"a\"><p>caf\xe9 &amp; <br/></p></div>"
assert s.encode(div, "ascii", bsoup.DecodeOptions {})?.len() > 0

let page = bsoup.Soup.parse("<meta charset=latin-1><p>\u{20ac}")?
assert page.to_html(page.root()) == "<meta charset=\"utf-8\"/><p>\u{20ac}</p>"
assert page.encode(page.root(), "ascii", bsoup.DecodeOptions {})? == b"<meta charset=\"ascii\"/><p>&#8364;</p>"
```

An encoding that bsoup can't write fails with `UnsupportedEncoding`.

## XML

The same calls print [XML](parsing.md#parse-xml) as XML. A document starts with a new declaration, whatever its
own one said, and `encoding: .None` leaves the encoding out of it.

```blood
let x = bsoup.Soup.parse_xml("<url><loc>https://example.com/</loc><priority></priority></url>")?
let body = "<url><loc>https://example.com/</loc><priority/></url>"
assert x.to_html(x.root()) == "<?xml version=\"1.0\" encoding=\"utf-8\"?>\n$body"
assert x.decode(x.root(), bsoup.DecodeOptions { encoding: .None }) == "<?xml version=\"1.0\"?>\n$body"
```
