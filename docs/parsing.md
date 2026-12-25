# Parsing

Turn text or bytes into a `Soup`: what the parser does with broken markup, how to read XML, how it finds the
encoding of a download, and how to keep only part of a big page.

## Parse text

```blood
let s = bsoup.Soup.parse("<p class=big>Caf&eacute; &amp; bar</p>")?
assert s.text(s.root()) == "Caf\u{e9} & bar"
assert s.to_html(s.root()) == "<p class=\"big\">Caf\u{e9} &amp; bar</p>"
```

`Soup.parse` accepts nearly anything. It refuses a malformed `<![...]>` section, as Python does, and
markup over 1 GB. Both fail with `ParseError`, which has the byte offset in `at`.

`Soup.new()` gives an empty document to [build](editing.md#make-nodes) in.

## Broken markup

The rules are those of Python's `html.parser`, not those of a browser.

| The markup | What happens |
| --- | --- |
| A tag left open | It is closed at the end, or when a tag around it ends |
| An end tag that matches nothing | It is dropped |
| `<li>a<li>b` or `<p>a<p>b` | The second goes inside the first |
| A page without `<html>` or `<body>` | None is added |
| `<DIV ID=Top>` | Tag and attribute names become lower case. Values don't change |
| `<br>`, `<img>` and other void tags | They hold nothing, and print as `<br/>` |
| A character reference, such as `&copy` | It is decoded, with or without its semicolon |
| An unfinished tag at the very end | It is kept as text |

```blood
let b = bsoup.Soup.parse("<DIV ID=Top><p>one</span><br><p>two</div>after &copy 2")?
assert b.to_html(b.root()) == "<div id=\"Top\"><p>one<br/><p>two</p></p></div>after \u{a9} 2"
```

So a selector such as `body > p` finds nothing on a page that never wrote `<body>`.

### Repeated attributes

When a tag repeats an attribute, the last value counts. `duplicate_attr: .Ignore` keeps the first.

```blood
let twice = bsoup.Soup.parse("<a href=/one href=/two>x</a>")?
assert twice.query_attr("a", "href")? == ["/two"]

let first = bsoup.Soup.parse_with("<a href=/one href=/two>x</a>", bsoup.ParseOptions { duplicate_attr: .Ignore })?
assert first.query_attr("a", "href")? == ["/one"]
```

### Where a tag was

`position` gives the line, counted from 1, and the column, counted from 0, of a tag's start in the
markup. It gives `None` for text, for tags you made yourself, and in XML.

```blood
let lines = bsoup.Soup.parse("<ul>\n  <li>x</li>\n</ul>")?
if lines.query_one("li")? is .Some(li) {
    assert lines.position(li) == .Some(bsoup.Position { line: 2, column: 2 })
}
```

## Parse XML

`Soup.parse_xml` reads RSS and Atom feeds, sitemaps and other XML, as `BeautifulSoup(markup, "xml")` does.
`Soup.parse` would read them by the rules of HTML, and give wrong answers without an error: it takes the
address in `<link>https://...</link>` out of its tag, for one.

```blood
let feed = bsoup.Soup.parse_xml("""
<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/">
<channel>
<item>
  <title><![CDATA[Tea & jam]]></title>
  <link>https://example.com/tea</link>
  <pubDate>Mon, 5 Jan 2026 09:00:00 GMT</pubDate>
  <dc:creator>Ann</dc:creator>
</item>
</channel>
</rss>
""")?
for item in feed.find_all_tags(feed.root(), "item") {
    let .Some(link) = feed.find_tag(item, "link") else { continue }
    let .Some(date) = feed.find_tag(item, "pubDate") else { continue }
    assert feed.text(link) == "https://example.com/tea"
    assert feed.text(date) == "Mon, 5 Jan 2026 09:00:00 GMT"
}
assert feed.query_text("item > title")? == ["Tea & jam"]
```

`ParseOptions { format: .Xml }` does the same in `parse_with`. A feed that you download is bytes:

```blood
let sitemap = bsoup.Soup.from_bytes(b"<urlset><url><loc>https://example.com/</loc></url></urlset>", bsoup.ByteOptions.xml())?
assert sitemap.query_text("loc")? == ["https://example.com/"]
```

| In XML | What happens |
| --- | --- |
| `<pubDate>` | Names keep their case, and `pubdate` finds nothing |
| `<link>`, `<script>`, `<pre>` | No tag has rules of its own |
| `<p></p>` and `<p/>` | Both print as `<p/>` |
| `class="a b"` | One value, not a list |
| `<p>`, `<table>` | Only those of XHTML count for `block_text` and `table_rows` |
| `<![CDATA[a & b]]>` | Becomes ordinary text |
| `<?xml version="1.0"?>` | Is dropped, and [printing](printing.md#xml) writes a new one |

### Prefixes and namespaces

`name` gives a tag's name without its prefix. A search finds a tag by either.

```blood
let .Some(by) = feed.find_tag(feed.root(), "dc:creator") else { return }
assert feed.name(by) == "creator"
assert feed.prefix(by) == "dc"
assert feed.namespace(by) == "http://purl.org/dc/elements/1.1/"
assert feed.find_tag(feed.root(), "creator") == .Some(by)
```

An attribute's prefix is a part of its name: `s.attr(n, "xlink:href")`. As in Beautiful Soup, a prefix that
the document never declares is dropped, and if two prefixes stand for one namespace, the one declared
last is given to all its tags.

### XML that isn't well-formed

XML has to be well-formed, so anything else fails with `ParseError`. A tag that isn't closed, a bare `&`
and an entity of HTML such as `&nbsp;` are the usual reasons.

```blood
let bad = "<item><title>Tea & jam</title></item>"
let stopped = try {
    let _ = bsoup.Soup.parse_xml(bad)?
    0
} catch {
    bsoup.ParseError { at } => at
}
assert bad[0..stopped] == "<item><title>Tea "
assert bsoup.ParseError { at: stopped }.position(bad) == bsoup.Position { line: 1, column: 17 }
```

`ParseOptions { format: .RepairedXml }` reads on after a mistake, as Beautiful Soup does with lxml:

```blood
let mended = bsoup.Soup.parse_with(bad, bsoup.ParseOptions { format: .RepairedXml })?
assert mended.query_text("title")? == ["Tea  jam"]
```

A repair can lose text without telling you, so parse strictly first and repair only what fails.

| The mistake | What the repair does |
| --- | --- |
| A bare `&`, or an entity that XML doesn't have | Leaves it out |
| A tag that is never closed | Closes it at the end |
| An end tag with the wrong name | Closes the innermost open tag |
| `<a b=1>` | Leaves out the attribute, and makes the rest of the tag text |
| A `<` that starts no tag, as in `a < b` | Drops everything from there on |
| Anything but comments and instructions after the outermost tag, or text before it | Drops everything from there on |

Blank lines before `<?xml ...?>` are an error too, but so common in feeds that bsoup allows them. As in
Beautiful Soup, the declaration then becomes a node, and prints after the new one.

Entities that a document declares in its DOCTYPE are never replaced, since a small file could grow without
end that way. Using one is an error too, which a repair leaves out. bsoup never loads another file, so of a
DOCTYPE only an `<!ATTLIST` inside it matters: it can declare namespaces, and say that a value is a list of words
with one space between them.

An empty text gives an empty document, to [build](editing.md#make-nodes) XML in.

## Keep only part of a page

Pass a `Filter` in `ParseOptions.only`. The `Soup` keeps each tag that matches, with everything inside
it, and drops the rest. This is faster on a big page.

```blood
let only = bsoup.ParseOptions { only: .Some(bsoup.Filter.tag("p")) }
let paragraphs = bsoup.Soup.parse_with("<h1>Hi</h1><div><p>One <b>1</b></p></div><p>Two</p>", move only)?
assert paragraphs.to_html(paragraphs.root()) == "<p>One <b>1</b></p><p>Two</p>"
```

While parsing, `class` has to match as it is written. A filter for class `a` keeps `class=a` and drops
`class="a b"`, although a search of a whole page would find both.

## Parse bytes

A download is bytes. `from_bytes` works out the encoding: it tries a byte order mark, then the
document's own claim, then UTF-8, then Windows-1252. Don't turn a download into a `str` yourself.

```blood
let r = bsoup.Soup.from_bytes(b"<meta charset=koi8-r><p>\xf0\xd2\xc9\xd7\xc5\xd4", bsoup.ByteOptions {})?
assert r.original_encoding() == .Some("koi8-r")
assert r.declared_encoding() == .Some("koi8-r")
assert r.text(r.root()) == "\u{41f}\u{440}\u{438}\u{432}\u{435}\u{442}"

let w = bsoup.Soup.from_bytes(b"<p>caf\xe9", bsoup.ByteOptions {})?
assert w.original_encoding() == .Some("windows-1252")
assert w.text(w.root()) == "caf\u{e9}"
```

| In `ByteOptions` | What it does |
| --- | --- |
| `from_encoding` | Tries this encoding first, for example the one the server named |
| `exclude` | Doesn't try these |
| `smart_quotes_to` | Turns the curly quotes of Windows-1252 and the like into plain ones: `.Some(.Ascii)` |
| `parse` | The `ParseOptions` |

| Ask the `Soup` | To learn |
| --- | --- |
| `original_encoding()` | What the bytes were decoded with. `None` if you parsed a `str` |
| `declared_encoding()` | What the markup claimed. Always `None` for XML, as in Beautiful Soup |
| `contains_replacement_characters()` | Whether something could not be decoded and became U+FFFD |

### Encodings

| Family | Encodings |
| --- | --- |
| Unicode | UTF-8, UTF-16, UTF-32 |
| One byte for each character | Those that extend ASCII, such as Windows-1252 and KOI8-R |
| Japanese | Shift JIS, EUC-JP, ISO-2022-JP |
| Chinese | GB2312, GBK, GB 18030, HZ, Big5 |
| Korean | EUC-KR, CP949, Johab, ISO-2022-KR |

```blood
let j = bsoup.Soup.from_bytes(b"<meta charset=shift_jis><p>\x93\xfa\x96{", bsoup.ByteOptions {})?
assert j.text(j.root()) == "\u{65e5}\u{672c}"
```

UTF-7 and the encodings of IBM mainframes, such as `cp037`, fail with `UnsupportedEncoding`. Either decode
such a page yourself and call `Soup.parse`, or exclude the name to move on to the next guess.

```blood
let data = b"<meta charset=utf-7><p>plain"
let kind = try {
    let _ = bsoup.Soup.from_bytes(data, bsoup.ByteOptions {})?
    "read"
} catch {
    bsoup.UnsupportedEncoding { name } => name
    bsoup.ParseError { at } => "offset $at"
}
assert kind == "utf-7"

let anyway = bsoup.Soup.from_bytes(data, bsoup.ByteOptions { exclude: ["utf-7"] })?
assert anyway.text(anyway.root()) == "plain"
```

The second read is only right because this page is plain ASCII.

### Decode without parsing

`decode_markup` gives the text and says how it was decoded, as Beautiful Soup's `UnicodeDammit` does.
`detwingle` repairs UTF-8 that has Windows-1252 characters pasted into it, usually curly quotes. Call it
before you parse.

`decode_markup_with` takes `ByteOptions`. There, `smart_quotes_to` can also be `.Xml` or `.Html`, which write
each curly quote as an entity. Parsing would turn those back into the quotes.

```blood
let decoded = bsoup.decode_markup(b"<p>caf\xe9", .None, [])?
assert decoded.encoding == "windows-1252"
assert !decoded.replaced

let quoted = bsoup.ByteOptions { smart_quotes_to: .Some(.Html) }
assert bsoup.decode_markup_with(b"\x93hi\x94", move quoted)?.text == "&ldquo;hi&rdquo;"

let mixed = b"caf\xc3\xa9 \x93hi\x94"
let clean = bsoup.Soup.from_bytes(bsoup.detwingle(mixed), bsoup.ByteOptions {})?
assert clean.text(clean.root()) == "caf\u{e9} \u{201c}hi\u{201d}"
```
