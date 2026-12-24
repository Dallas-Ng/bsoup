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

| Beautiful Soup | bsoup |
| --- | --- |
| `BeautifulSoup(text, "html.parser")` | `Soup.parse(text)?` |
| `BeautifulSoup(data, "html.parser")` for bytes | `Soup.from_bytes(data, ByteOptions {})?` |
| `BeautifulSoup(text, "html.parser", parse_only=...)` | `Soup.parse_with(text, ParseOptions { only: .Some(filter) })?` |
| `UnicodeDammit`, `UnicodeDammit.detwingle` | `decode_markup`, `detwingle` |
| `UnicodeDammit(data, smart_quotes_to="html")` | `decode_markup_with(data, ByteOptions { smart_quotes_to: .Some(.Html) })?` |

## Reading

| Beautiful Soup | bsoup |
| --- | --- |
| `tag.name`, `tag["href"]`, `tag["class"]` | `s.name(n)`, `s.attr(n, "href")`, `s.attr_list(n, "class")` |
| `tag.string`, `tag.get_text()`, `tag.stripped_strings` | `s.string(n)`, `s.text(n)`, `s.stripped_strings(n)` |
| `tag.get_text(separator, strip=True)` | `s.text_with(n, TextOptions { separator, strip: true })` |
| `tag.contents`, `.parent`, `.next_sibling`, `.next_element` | `s.children(n)`, `s.parent(n)`, `s.next_sibling(n)`, `s.next_element(n)` |

## Searching

| Beautiful Soup | bsoup |
| --- | --- |
| `tag.find(...)`, `find_all`, `find_parent`, `find_next_siblings` | The same names, with a `Filter` |
| `find_all("a", class_="x", href=True)` | `Filter.tag("a").with_class("x").having_attr("href")` |
| `re.compile(...)`, `True`, `None` in a search | `Rule.regex(...)?`, `Rule.Present`, `Rule.Absent` |
| A function in a search | `s.find_where(n, .Descendants, { s, n => ... })` |

## CSS selectors

| Beautiful Soup | bsoup |
| --- | --- |
| `soup.select(css)`, `soup.select_one(css)` on the whole document | `s.query(css)?`, `s.query_one(css)?` |
| `tag.select(css)`, `select_one`, `soupsieve.compile` | `s.select(n, css)?`, `s.select_one(n, css)?`, `Selector.compile(css)?` |
| `soupsieve.compile(css, namespaces, custom={":--dish": "li"})` | `Selector.compile_custom(css, namespaces, [(":--dish", "li")])?` |
| `[t.get_text(" ", strip=True) for t in soup.select(css)]` | `s.query_text(css)?`, or `s.clean_text(n)` for one node |
| `[t["href"] for t in soup.select("a[href]")]` | `s.query_attr("a", "href")?` |

## Editing

| Beautiful Soup | bsoup |
| --- | --- |
| `tag["id"] = "x"`, `del tag["id"]` | `s.set_attr(n, "id", "x")`, `s.remove_attr(n, "id")` |
| `append`, `insert`, `insert_before`, `replace_with`, `wrap`, `unwrap`, `extract`, `decompose`, `clear`, `smooth` | The same names |
| `copy.copy(tag)` | `s.copy_tree(n)`, or `s.adopt(other, n)` from another document |

## Printing

| Beautiful Soup | bsoup |
| --- | --- |
| `str(tag)`, `prettify()`, `decode(formatter="html")`, `encode("latin-1")` | `s.to_html(n)`, `s.prettify(n)`, `s.decode(n, options)`, `s.encode(n, "latin-1", options)?` |
| `tag.decode_contents()` | `s.inner_html(n)` |

## Differences

The reference is Beautiful Soup 4.15.0 with Soup Sieve 4.1.6 on Python 3.12.5. [Testing](testing.md)
says how the two are compared.

### Left out

- lxml, html5lib and XML. There is one parser, the equivalent of `html.parser`.
- UTF-7, and the encodings of IBM mainframes, such as `cp037`, which fail with `UnsupportedEncoding`.
- Soup Sieve's `ignore`, `max_selectors` and `NOSTRICT` options, and its limit on how many selectors a list
  may have.
- `UnicodeDammit`'s `user_encodings`, and `EntitySubstitution`'s `substitute_xml_containing_entities`.
- The parser options `multi_valued_attributes`, `string_containers`, `element_classes` and
  `store_line_numbers`. Lists such as `class` are always split, and parsed tags always know their line.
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
- Regular expressions use the syntax of Blood's `regex` package.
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
