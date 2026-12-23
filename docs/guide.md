# Guide

Every sample here continues from the ones above it. To list the whole API with its docs, run
`blood map bsoup --docs` in a project that uses it.

## Parsing

```blood
let s = bsoup.Soup.parse("<div><p class='big red' id=1>One <b>bold</b></p><p id=2>Two</p></div><!-- end -->")?
let root = s.root()
```

`Soup.parse` accepts anything and closes what was left open. The one thing that it refuses, as Python
does, is a malformed `<![...]>` section, with `ParseError`.

A tag ends at its own end tag, or when a tag around it ends. Unlike a browser, this parser doesn't know
that a new `<li>` or `<p>` ends the last one, so `<li>a<li>b` puts the second inside the first.

To keep only part of a page, which is faster on a big one, pass a filter:

```blood
let only = bsoup.ParseOptions { only: .Some(bsoup.Filter.tag("p")) }
let paragraphs = bsoup.Soup.parse_with("<h1>Hi</h1><p>One</p>", move only)?
assert paragraphs.to_html(paragraphs.root()) == "<p>One</p>"
```

## Moving around

| Call | Gives |
| --- | --- |
| `parent`, `first_child`, `last_child`, `next_sibling`, `previous_sibling` | One node or `None` |
| `children`, `descendants`, `parents` | A `Vec` of nodes |
| `next_element`, `previous_element` | The node before or after in the document |

Text and comments are nodes too. `s.kind(n)` says what a node is, and `s.is_tag(n)` is the common test.

## Reading a tag

```blood
let p = s.select(root, "p")?[0]
assert s.attr(p, "id") == .Some("1")
assert s.attr(p, "class") == .Some("big red")
assert s.attr_list(p, "class") == ["big", "red"]
assert s.text(p) == "One bold"
assert s.text_with(p, bsoup.TextOptions { separator: "|", strip: true }) == "One|bold"
```

`text` leaves out comments, and scripts unless you ask a `<script>` for its own. `string` is the one
string inside a tag, or `None` if there are several.

## Searching with filters

```blood
assert s.find_all(root, bsoup.Filter.tag("p").with_class("red")).len() == 1
assert s.find_all(root, bsoup.Filter.name_rule(bsoup.Rule.regex("^(b|p)$")?)).len() == 3
assert s.find_all(root, bsoup.Filter.any().having_attr("id")).len() == 2
assert s.find_where(root, .Descendants, { d, n => d.kind(n) is .Comment }).len() == 1
```

`find` and `find_all` look inside a node. The others look elsewhere: `find_parent`,
`find_next_sibling`, `find_previous_sibling`, `find_next` and `find_previous`, each with a plural.

## CSS selectors

```blood
let found = s.select(root, "p:has(> b), p:nth-of-type(2)")?
assert found.len() == 2
let first = s.select_one(root, "div p")?
assert first == .Some(p)
```

The whole document has shorter names. `query_text` and `query_attr` read what they find.

```blood
assert s.query("p:has(> b)")?.len() == 1
assert s.query_attr("p[id]", "id")?.len() == s.query("p[id]")?.len()
```

To use one selector many times, compile it. `matches`, `closest` and `filter` are there too.

```blood
let bold = bsoup.Selector.compile("p > b")?
assert bold.select(s, root).len() == 1
```

Everything that Soup Sieve supports for HTML works, including `:is()`, `:not()`, `:has()`,
`:nth-child(2n of S)`, `:-soup-contains()`, `:lang()`, `:dir()` and the form states. A bad selector
fails with `SelectorError`, which has the reason and the offset. Put text you don't control through
`bsoup.Selector.escape` before you build a selector from it.

## Editing

```blood
let note = s.new_tag("i", [("class", "note")])
s.set_string(note, "new & improved")?
s.append(p, note)?
s.set_attr(p, "id", "first")
if s.find_tag(p, "b") is .Some(b) { s.unwrap(b)? }
assert s.to_html(p) == "<p class=\"big red\" id=\"first\">One bold<i class=\"note\">new &amp; improved</i></p>"
```

There are also `insert`, `insert_before`, `insert_after`, `replace_with`, `wrap`, `clear`, `smooth`
and `copy_tree`. `extract` takes a node out so that you can put it elsewhere, and `decompose` destroys
it. An edit that can't work, such as putting a tag inside itself, fails with `EditError` and changes
nothing.

## Printing

`to_html` writes a node as markup and `prettify` indents it. `decode` takes options:

```blood
let e = bsoup.Soup.parse("<p>caf\u{e9}<br>")?
assert e.to_html(e.root()) == "<p>caf\u{e9}<br/></p>"
assert e.decode(e.root(), bsoup.DecodeOptions { formatter: bsoup.Formatter.html5() }) == "<p>caf&eacute;<br></p>"
```

## Bytes and encodings

A download is bytes. `from_bytes` works out the encoding from a byte order mark, then the document's
own claim, then UTF-8, then Windows-1252.

```blood
let r = bsoup.Soup.from_bytes(b"<meta charset=koi8-r><p>\xf0\xd2\xc9\xd7\xc5\xd4", bsoup.ByteOptions {})?
assert r.original_encoding() == .Some("koi8-r")
assert r.text(r.root()) == "\u{41f}\u{440}\u{438}\u{432}\u{435}\u{442}"
```

If you know the encoding, set `from_encoding` in `ByteOptions`. `encode` writes a node in another
encoding, with numeric references for characters that it lacks.
