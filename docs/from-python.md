# Coming from Python

The names match where they can. The main change is that a `Soup` owns every node, so a call on a tag
becomes a call on the `Soup` with that tag: `tag.parent` is `s.parent(tag)`.

| Beautiful Soup | bsoup |
| --- | --- |
| `BeautifulSoup(text, "html.parser")` | `Soup.parse(text)?` |
| `BeautifulSoup(data, "html.parser")` for bytes | `Soup.from_bytes(data, ByteOptions {})?` |
| `BeautifulSoup(text, "html.parser", parse_only=...)` | `Soup.parse_with(text, ParseOptions { only: .Some(filter) })?` |
| `tag.name`, `tag["href"]`, `tag["class"]` | `s.name(n)`, `s.attr(n, "href")`, `s.attr_list(n, "class")` |
| `tag["id"] = "x"`, `del tag["id"]` | `s.set_attr(n, "id", "x")`, `s.remove_attr(n, "id")` |
| `tag.string`, `tag.get_text()`, `tag.stripped_strings` | `s.string(n)`, `s.text(n)`, `s.stripped_strings(n)` |
| `tag.get_text(separator, strip=True)` | `s.text_with(n, TextOptions { separator, strip: true })` |
| `tag.contents`, `.parent`, `.next_sibling`, `.next_element` | `s.children(n)`, `s.parent(n)`, `s.next_sibling(n)`, `s.next_element(n)` |
| `tag.find(...)`, `find_all`, `find_parent`, `find_next_siblings` | The same names, with a `Filter` |
| `find_all("a", class_="x", href=True)` | `Filter.tag("a").with_class("x").having_attr("href")` |
| `re.compile(...)`, `True`, `None` in a search | `Rule.regex(...)?`, `Rule.Present`, `Rule.Absent` |
| A function in a search | `s.find_where(n, .Descendants, { s, n => ... })` |
| `tag.select(css)`, `select_one`, `soupsieve.compile` | `s.select(n, css)?`, `s.select_one(n, css)?`, `Selector.compile(css)?` |
| `soup.select(css)`, `soup.select_one(css)` on the whole document | `s.query(css)?`, `s.query_one(css)?` |
| `[t.get_text(" ", strip=True) for t in soup.select(css)]` | `s.query_text(css)?`, or `s.clean_text(n)` for one node |
| `[t["href"] for t in soup.select("a[href]")]` | `s.query_attr("a", "href")?` |
| `append`, `insert`, `insert_before`, `replace_with`, `wrap`, `unwrap`, `extract`, `decompose`, `clear`, `smooth` | The same names |
| `copy.copy(tag)` | `s.copy_tree(n)`, or `s.adopt(other, n)` from another document |
| `tag.decode_contents()` | `s.inner_html(n)` |
| `str(tag)`, `prettify()`, `decode(formatter="html")`, `encode("latin-1")` | `s.to_html(n)`, `s.prettify(n)`, `s.decode(n, options)`, `s.encode(n, "latin-1", options)?` |
| `UnicodeDammit`, `UnicodeDammit.detwingle` | `decode_markup`, `detwingle` |

## Differences

The reference is Beautiful Soup 4.15.0 with Soup Sieve 4.1.6 on Python 3.12.5. [Testing](testing.md)
says how the two are compared.

- There is one parser, the `html.parser` one. There is no lxml, html5lib or XML mode.
- Markup over 1 GB fails with `ParseError`.
- A document keeps the text that edits replace until the document itself goes, so one that is edited
  for a very long time grows.
- Newer releases of Python read unclosed scripts and comments differently from 3.12.5.
- Regular expressions use the syntax of Blood's `regex` package.
- Bytes in a multi-byte East Asian charset, such as Shift JIS or GB2312, fail with
  `UnsupportedEncoding`. UTF-8, UTF-16, UTF-32 and the single-byte charsets that extend ASCII work.
- An edit that would put a node inside itself, or use a decomposed node, fails and changes nothing.
- `replace_with` and `insert_after` keep several nodes in order in a few cases where Beautiful Soup
  misplaces them, and `detwingle` repairs `á`, which Beautiful Soup turns into an invalid byte.
- `smooth` keeps the first of the strings it joins. In Python all of them are replaced.
- The document's `next_element` is its first child. In Python it is `None`.
- In a selector, `\*` is a tag named `*`, as CSS says. Soup Sieve reads it as any tag.
- A selector may go 500 combinators and pseudo-classes deep, and there are no custom selectors.
- `UnicodeDammit`'s `smart_quotes_to` is left out.
