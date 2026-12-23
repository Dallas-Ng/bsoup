# bs4 in Blood

A port of Python's [Beautiful Soup 4](https://www.crummy.com/software/BeautifulSoup/) to
[Blood](https://github.com/anomalyco/blood), with no FFI and no capabilities. It parses broken HTML
the way Beautiful Soup does with Python's `html.parser`, then searches, edits and prints the tree.
CSS selectors follow Soup Sieve.

| Directory | What it is |
| --- | --- |
| `bs4/` | The library |
| `bsoup/` | A command that prints the parts of a page that match a selector |
| `conformance/`, `tools/` | The comparison with Python, and the generator for the data tables |

## Use

```blood
let s = bs4.Soup.parse("<p class='a b'>One<b>two</p>")?
let root = s.root()

for p in s.find_all_tags(root, "p") { std.sys.Stdio.println(s.text(p)) }
let bold = s.select(root, "p.a > b")?
let first = s.find(root, bs4.Filter.tag("p").with_class("b"))
s.to_html(root)     // <p class="a b">One<b>two</b></p>
s.prettify(root)
```

A `Soup` owns every node, and a `Node` is a small handle that you pass back to it. So `tag.parent`
in Python is `s.parent(tag)` here.

| Beautiful Soup | Here |
| --- | --- |
| `BeautifulSoup(text, "html.parser")` | `Soup.parse(text)?` |
| `BeautifulSoup(data, "html.parser")` for bytes | `Soup.from_bytes(data, ByteOptions {})?` |
| `BeautifulSoup(text, parse_only=...)` | `Soup.parse_with(text, ParseOptions { only: .Some(filter) })?` |
| `tag.name`, `tag["href"]`, `tag["class"]` | `s.name(n)`, `s.attr(n, "href")`, `s.attr_list(n, "class")` |
| `tag.string`, `tag.get_text()`, `tag.stripped_strings` | `s.string(n)`, `s.text(n)`, `s.stripped_strings(n)` |
| `tag.contents`, `.parent`, `.next_sibling`, `.next_element` | `s.children(n)`, `s.parent(n)`, `s.next_sibling(n)`, `s.next_element(n)` |
| `tag.find(...)`, `find_all`, `find_parent`, `find_next_siblings` | the same names, with a `Filter` |
| `re.compile(...)`, `True`, `None` in a search | `Rule.regex(...)?`, `Rule.Present`, `Rule.Absent` |
| a function in a search | `s.find_where(n, .Descendants) { s, n => ... }` |
| `tag.select(css)`, `select_one`, `soupsieve.compile` | `s.select(n, css)?`, `s.select_one(n, css)?`, `Selector.compile(css)?` |
| `append`, `insert`, `insert_before`, `replace_with`, `wrap`, `unwrap`, `extract`, `decompose`, `clear`, `smooth` | the same names |
| `copy.copy(tag)` | `s.copy_tree(n)`, or `s.adopt(other, n)` from another document |
| `str(tag)`, `prettify()`, `decode(formatter="html")`, `encode("latin-1")` | `s.to_html(n)`, `s.prettify(n)`, `s.decode(n, options)`, `s.encode(n, "latin-1", options)?` |
| `UnicodeDammit` | `decode_markup`, `detwingle` |

The command:

```sh
bsoup 'a[href]' page.html               # each match as HTML
bsoup -a href 'nav a' < page.html       # one attribute
bsoup -t h1 page.html                   # text
```

## Build and test

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check
blood lint
blood test
blood build --release bsoup.main -o bsoup-bin
```

To compare with Python on random documents, selectors, searches, edits and encodings:

```sh
python3 -m venv .venv && .venv/bin/pip install beautifulsoup4==4.15.0 soupsieve==4.1.6
blood build --release conformance.main -o conformance-bin
.venv/bin/python tools/conformance.py ./conformance-bin --cases 100000
```

## Differences from Python

- There is one parser, the `html.parser` one. There is no lxml, html5lib or XML mode.
- It follows `html.parser` as of Python 3.12.5. Newer releases of Python read unclosed scripts and
  comments differently.
- Regular expressions use the syntax of Blood's `regex` package.
- Bytes in a multi-byte East Asian charset, such as Shift JIS or GB2312, fail with
  `UnsupportedEncoding`. UTF-8, UTF-16, UTF-32 and the single-byte charsets that extend ASCII work.
- An edit that would put a node inside itself, or use a decomposed node, fails and changes nothing.
- `replace_with` and `insert_after` keep several nodes in order in a few cases where Beautiful Soup
  misplaces them, and `detwingle` repairs `á`, which Beautiful Soup turns into an invalid byte.
- The document's `next_element` is its first child. In Python it is `None`.
- In a selector, `\*` is a tag named `*`, as CSS says. Soup Sieve reads it as any tag.
- A selector may go 500 combinators and pseudo-classes deep, and custom selectors are left out.
- `UnicodeDammit`'s `smart_quotes_to` is left out.

## Licence

[MIT](LICENSE). The projects this is ported from keep their own notices, in
[THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).
