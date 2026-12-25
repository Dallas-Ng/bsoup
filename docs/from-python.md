# Coming from Python

What each Beautiful Soup call is here, and what differs. The names match where they can. The main change
is that a `Soup` owns every node, so a call on a tag becomes a call on the `Soup` with that tag:
`tag.parent` is `s.parent(tag)`.

## A scraper and its port

A short scraper in Python, which prints the name, link and price of each item:

```python
from bs4 import BeautifulSoup

soup = BeautifulSoup(page, "html.parser")
for item in soup.select("li.item"):
    name = item.find("a")
    price = item.find(class_="price")
    if name is None or price is None:
        continue
    print(name.get_text(strip=True), name.get("href", ""), price.get_text(strip=True))
```

The same in Blood, collecting the lines so that they can be checked:

```blood
let page = """
<ul>
  <li class=item><a href=/tea>Tea</a> <span class=price>£2</span></li>
  <li class=item><a href=/jam>Jam</a> <span class=price>£4</span></li>
  <li class=item>Sold out</li>
</ul>
"""
let s = bsoup.Soup.parse(page)?
let lines: Vec<str> = []
for item in s.query("li.item")? {
    let .Some(name) = s.find_tag(item, "a") else { continue }
    let .Some(price) = s.find(item, bsoup.Filter.any().with_class("price")) else { continue }
    lines.push("${s.clean_text(name)} ${s.attr(name, "href") ?? ""} ${s.clean_text(price)}")
}
assert lines == ["Tea /tea £2", "Jam /jam £4"]
```

The habits to change:

- **Call the `Soup`, not the tag.** `item.find("a")` is `s.find_tag(item, "a")`.
- **Unwrap before you use.** `find` gives an `Option`. There is no `None` to pass along by accident, so
  `let .Some(name) = ... else { continue }` takes the place of the `if`.
- **Pass a `Filter` for anything but a name.** There are no keyword arguments.
- **Declare what can fail.** `?` passes an error on, and the function lists it in `fails`.
  [Errors](errors.md) has each one.
- **Copy what you keep past an edit.** `name`, `attr`, `data` and `string` give views into the
  document: `(s.attr(n, "id") ?? "").to_owned()`.
- **Don't index what may be empty.** `[0]` on an empty `Vec` stops the program. Use `query_one`.

## Parsing

In these tables `n` is a node, and names such as `Filter` and `Soup` have `bsoup.` in front of them in a
program.

| Beautiful Soup | bsoup |
| --- | --- |
| `BeautifulSoup(text, "html.parser")` | `Soup.parse(text)?` |
| `BeautifulSoup(data, "html.parser")` for bytes | `Soup.from_bytes(data, ByteOptions {})?` |
| `BeautifulSoup(text, "xml")` | `Soup.parse_xml(text)?` |
| The same, for XML that isn't well-formed | `Soup.parse_with(text, ParseOptions { format: .RepairedXml })?` |
| `BeautifulSoup(data, "xml")` for bytes | `Soup.from_bytes(data, ByteOptions.xml())?` |
| `BeautifulSoup(text, "html.parser", parse_only=...)` | `Soup.parse_with(text, ParseOptions { only: .Some(filter) })?` |
| `soup.original_encoding` | `s.original_encoding()` |
| `soup.is_xml` | `s.is_xml()` |
| `UnicodeDammit(data)` | `decode_markup(data, .None, [])?` |
| `UnicodeDammit(data, smart_quotes_to="html")` | `decode_markup_with(data, ByteOptions { smart_quotes_to: .Some(.Html) })?` |
| `UnicodeDammit.detwingle(data)` | `detwingle(data)` |

## Reading

| Beautiful Soup | bsoup |
| --- | --- |
| `tag.name` | `s.name(n)` |
| `tag.prefix`, `tag.namespace` | `s.prefix(n)`, `s.namespace(n)`, which are empty when there is none |
| `tag.get("href")` | `s.attr(n, "href")` |
| `tag["class"]` | `s.attr_list(n, "class")` |
| `tag.attrs` | `s.attrs(n)` |
| `tag.has_attr("href")` | `s.has_attr(n, "href")` |
| `tag.string` | `s.string(n)` |
| `tag.get_text()`, `tag.text` | `s.text(n)` |
| `tag.get_text(" ", strip=True)` | `s.clean_text(n)` |
| No equivalent: a line for each block | `s.block_text(n)` |
| `pandas.read_html`, for the cells of one table | `s.table_rows(n)` |
| `tag.get_text(separator, strip=True)` | `s.text_with(n, TextOptions { separator, strip: true })` |
| `tag.stripped_strings` | `s.stripped_strings(n)` |
| `tag.sourceline`, `tag.sourcepos` | `s.position(n)` |
| `isinstance(node, Tag)` | `s.is_tag(n)` |
| `isinstance(node, Comment)` | `s.kind(n) is .Comment` |

## Moving around

| Beautiful Soup | bsoup |
| --- | --- |
| `tag.contents`, `tag.children` | `s.children(n)` |
| `tag.descendants` | `s.descendants(n)` |
| `tag.parent`, `tag.parents` | `s.parent(n)`, `s.parents(n)` |
| `tag.next_sibling`, `tag.previous_sibling` | `s.next_sibling(n)`, `s.previous_sibling(n)` |
| `tag.next_element`, `tag.previous_element` | `s.next_element(n)`, `s.previous_element(n)` |
| `tag.parent.index(tag)` | `s.index(n)` |

## Searching

| Beautiful Soup | bsoup |
| --- | --- |
| `tag.find("a")` | `s.find_tag(n, "a")` |
| `tag.find_all("a")` | `s.find_all_tags(n, "a")` |
| `tag.find_all("a", limit=2)` | `s.find_along(n, .Descendants, Filter.tag("a"), 2)` |
| `tag.find_all("a", recursive=False)` | `s.find_children(n, Filter.tag("a"))` |
| `tag.find_all(lambda t: ...)` | `s.find_where(n, .Descendants, { s, n => ... })` |
| `find_parent`, `find_next_sibling`, `find_all_next` and the rest | The same names, with a `Filter` |

For anything but a name, give `s.find(n, filter)` or `s.find_all(n, filter)` a `Filter`:

| In `find` or `find_all` | The `Filter` |
| --- | --- |
| `["h1", "h2"]` | `Filter.tags(["h1", "h2"])` |
| `"a", class_="x"` | `Filter.tag("a").with_class("x")` |
| `id="x"` | `Filter.any().with_id("x")` |
| `href=True` | `Filter.any().having_attr("href")` |
| `"a", href=None` | `Filter.tag("a").with_attr_rule("href", .Absent)` |
| `re.compile("^h")` | `Filter.name_rule(Rule.regex("^h")?)` |
| `"a", href=re.compile("pdf$")` | `Filter.tag("a").with_attr_rule("href", Rule.regex("pdf$")?)` |
| `"a", string="Next"` | `Filter.tag("a").with_string("Next")` |
| `string="Next"` | `Filter.string("Next")` |

## CSS selectors

| Beautiful Soup | bsoup |
| --- | --- |
| `soup.select(css)` | `s.query(css)?` |
| `soup.select_one(css)` | `s.query_one(css)?` |
| `tag.select(css)` | `s.select(n, css)?` |
| `tag.select_one(css)` | `s.select_one(n, css)?` |
| `[t.get_text(" ", strip=True) for t in soup.select(css)]` | `s.query_text(css)?` |
| `[t["href"] for t in soup.select("a[href]")]` | `s.query_attr("a", "href")?` |
| `soupsieve.compile(css)` | `Selector.compile(css)?` |
| `soupsieve.compile(css, namespaces, custom={":--dish": "li"})` | `Selector.compile_custom(css, namespaces, [(":--dish", "li")])?` |
| `soupsieve.escape(text)` | `Selector.escape(text)` |

A compiled selector has `select`, `select_one`, `match` (here `matches`), `closest` and `filter`, as in
Soup Sieve. Each takes the `Soup` and a node: `sel.closest(s, n)`.

## Editing

| Beautiful Soup | bsoup |
| --- | --- |
| `tag["id"] = "x"` | `s.set_attr(n, "id", "x")` |
| `tag["class"] = ["a", "b"]` | `s.set_attr_list(n, "class", ["a", "b"])` |
| `del tag["id"]` | `s.remove_attr(n, "id")` |
| `tag.name = "p"` | `s.set_name(n, "p")` |
| `tag.string = "x"` | `s.set_string(n, "x")?` |
| `soup.new_tag("a", href="/x")` | `s.new_tag("a", [("href", "/x")])` |
| `soup.new_tag("thumb", namespace="urn:m", nsprefix="m")` | `s.new_tag_in_namespace("urn:m", "m:thumb", [])` |
| `Comment("x")` | `s.new_string_of(.Comment, "x")` |
| `tag.append(child)`, `tag.append("text")` | `s.append(n, child)?`, `s.append_text(n, "text")?` |
| `tag.insert_before(a, b)` | `s.insert_before(n, [a, b])?` |
| `insert`, `insert_after`, `replace_with`, `wrap`, `unwrap`, `extract`, `decompose`, `clear`, `smooth` | The same names |
| `copy.copy(tag)` | `s.copy_tree(n)`, or `s.adopt(other, n)` from another document |

## Printing

| Beautiful Soup | bsoup |
| --- | --- |
| `str(tag)` | `s.to_html(n)` |
| `tag.decode_contents()` | `s.inner_html(n)` |
| `tag.prettify()` | `s.prettify(n)` |
| `tag.decode(formatter="html")` | `s.decode(n, DecodeOptions { formatter: Formatter.html() })` |
| `tag.encode("latin-1")` | `s.encode(n, "latin-1", DecodeOptions {})?` |

## Differences

The reference is Beautiful Soup 4.15.0 with Soup Sieve 4.1.6 on Python 3.12.5, and lxml 6.2.1 for XML. [How bsoup is
tested](testing.md) says how the two are compared.

### Left out

- html5lib, and lxml for HTML. There is one parser for HTML, the equivalent of `html.parser`.
- lxml's `huge_tree`: there is no limit but the 1 GB.
- UTF-7, and the encodings of IBM mainframes, such as `cp037`, which fail with `UnsupportedEncoding`.
- Soup Sieve's `ignore`, `max_selectors` and `NOSTRICT` options, and its limit on how many selectors a list
  may have.
- `UnicodeDammit`'s `user_encodings`, and `EntitySubstitution`'s `substitute_xml_containing_entities`.
- The parser options `multi_valued_attributes`, `string_containers`, `element_classes` and
  `store_line_numbers`. In HTML, lists such as `class` are always split, and parsed tags
  always know their line.
- Functions as formatters, in a `Filter` or for repeated attributes, and a formatter's `attributes`. A
  search can use a function, with `find_where`.
- `encode` with another `errors` than `xmlcharrefreplace`.

### Limits

- Markup over 1 GB fails with `ParseError`.
- A selector may go 500 combinators and pseudo-classes deep.
- A document keeps the nodes and the text that edits take out, since you may still hold a `Node` for them.
  To let go of them, [move to a new one](editing.md#edit-for-a-long-time).

### Different answers

- Newer releases of Python read unclosed scripts and comments differently from 3.12.5. bsoup does as
  3.12.5 does.
- XML that isn't well-formed fails with `ParseError`, unless you [ask for
  repairs](parsing.md#xml-that-isnt-well-formed) as Beautiful Soup always does.
- So does using an entity that a DOCTYPE declares, and a repair leaves it out. lxml 6 gives an empty document if there
  is even a declaration of one, and earlier versions leave out what it stands for.
- bsoup reads past what `<!ELEMENT>`, `<!ENTITY>` and `<!NOTATION>` say, so a mistake inside one isn't an error.
- When one namespace has several prefixes, the last one takes the place of the others as in Beautiful Soup, but
  not if it is longer than 64 bytes.
- A DOCTYPE in XML can declare 4 namespaces for a tag, and the rest don't count.
- After its first repair, lxml loses every `&amp;`, `&lt;` and the like. Blank lines before the declaration are
  enough. bsoup keeps them.
- A repair by lxml also loses text before a `]]>`, everything after a comment that ends in `--->`, and nearly always
  everything after a mistake between the brackets of a DOCTYPE. bsoup keeps these.
- When the start tag that a repair broke off declares a namespace, Beautiful Soup may go on using its prefix. In bsoup the
  declaration ends with the tag.
- Beautiful Soup hands lxml 512 characters at a time, and what is made of a broken tag can depend on where they end. In
  bsoup it doesn't.
- With `ParseOptions.only` in a repair, the end of a tag that was left out can close a broken tag of the same name in
  Beautiful Soup. In bsoup it doesn't.
- When three attributes of a tag get the same name because their prefixes go, bsoup may keep the value of another one.
- A number for half a surrogate pair becomes U+FFFD in a repair. Beautiful Soup rejects the markup.
- XML in bytes that aren't valid in its encoding is read with the next guess, as HTML is. Beautiful Soup
  replaces them.
- Regular expressions use the syntax of Blood's `regex` package. There, `$` matches only at the very end, and not
  before a last line break as well.
- In a selector, `\*` is a tag named `*`, as CSS says. Soup Sieve reads it as any tag.
- Writing HZ always turns `~` into `~~`. Python sometimes leaves one out, and then can't read the result.
- The document's `next_element` is its first child. In Python it is `None`.
- The document's first child has no `previous_element`. In Python an edit can give it the document.
- When every encoding it could try is excluded, bsoup reads the bytes as UTF-8 and replaces what it can't
  read. Beautiful Soup rejects the markup.
- An edit that would put a node inside itself, or use a decomposed node, fails and changes nothing.
- `replace_with` and `insert_after` keep several nodes in order in a few cases where Beautiful Soup
  misplaces them.
- `smooth` keeps the first of the strings it joins. In Python all of them are replaced.
- `detwingle` repairs `á`, which Beautiful Soup turns into an invalid byte.
