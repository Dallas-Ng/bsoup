# Recipes

Short, tested answers to common scraping jobs: links, tables, metadata, JSON-LD, images, removing parts
of a page and more.

```blood
let s = bsoup.Soup.parse("""
<html><head>
<title>Fruit shop</title>
<meta name=description content="Fresh fruit daily.">
<meta property=og:title content="The fruit shop">
<meta property=og:image content=https://shop.example/a.png>
<script type=application/ld+json>{"@type": "Store", "name": "Fruit shop"}</script>
</head><body>
<nav><a href=/>Home</a> <a href=//cdn.example/list>List</a> <a href=https://other.example/>Friend</a></nav>
<h2>Apples</h2>
<p>Crisp.</p>
<p>Local.</p>
<h2>Pears</h2>
<p>Soft.</p>
<table>
  <tr><th>Fruit</th><th>Price</th></tr>
  <tr><td>Apple</td><td>2</td></tr>
  <tr><td><b>Pear</b></td><td>3</td></tr>
</table>
<dl><dt>Open</dt><dd>9 to 5</dd><dt>Phone</dt><dd>555 0100</dd></dl>
<img src=/a.png alt="A red apple"><img src=/b.png>
<a rel=next href="?page=2">Next page</a>
</body></html>
""")?
```

The [examples](../examples/README.md) have whole programs to run.

## Collect links and make them absolute

`query_attr` collects the values, and `std.url.resolve` joins each to the address of the page.

```blood
let links: Vec<str> = []
for href in s.query_attr("a", "href")? {
    let url = try { std.url.resolve("https://shop.example/fruit/", href)? } catch { std.Malformed { .. } => continue }
    if url.scheme == "https" || url.scheme == "http" { links.push(url.text.clone()) }
}
assert links == [
    "https://shop.example/", "https://cdn.example/list", "https://other.example/", "https://shop.example/fruit/?page=2",
]
```

The check of the scheme leaves out `mailto:` and `javascript:` links. If the page has a `<base href>`, join
to that instead. [examples/links.blood](../examples/links.blood) picks links by their attributes.

## Read a table into rows

`table_rows` gives the text of every cell, row by row.

```blood
if s.query_one("table")? is .Some(table) {
    assert s.table_rows(table) == [["Fruit", "Price"], ["Apple", "2"], ["Pear", "3"]]
}
```

- A cell with a `colspan` or `rowspan` is repeated in every place it covers, so columns stay in line.
- Rows can differ in length. A row without cells is empty.
- The text of a table inside a cell is part of that cell. Rows in a `<template>` are left out.
- It reads a table whose `</td>` and `</tr>` tags are missing too.

A page can ask for a huge table with a few spans. Past a limit that ordinary tables don't reach, a cell is
no longer repeated. [examples/table.blood](../examples/table.blood) is a whole program.

## Follow a next page link

Ask for the `rel=next` link first, and fall back to the words on it.

```blood
let rel = s.query_one("a[rel~=next]")?
let next: Option<bsoup.Node> = if rel is .Some(a) { .Some(a) } else { s.query_one("a:-soup-contains('Next')")? }
let .Some(link) = next else { return }
assert s.attr(link, "href") == .Some("?page=2")
```

When there is no such link, `next` is `None` and you are on the last page. The address may be relative,
as here. The [tutorial](tutorial.md) follows such links from page to page.

## Read a definition list

Pair each `<dt>` with the `<dd>` after it. The same works for any label followed by its value.

```blood
let pairs: Vec<(str, str)> = []
for dt in s.query("dl > dt")? {
    let .Some(dd) = s.find_next_sibling(dt, bsoup.Filter.tag("dd")) else { continue }
    pairs.push((s.clean_text(dt), s.clean_text(dd)))
}
assert pairs == [("Open", "9 to 5"), ("Phone", "555 0100")]
```

A `<dt>` with no `<dd>` of its own takes the next one.

## Group items under headings

Walk the siblings after each heading until the next heading.

```blood
let groups: Vec<str> = []
for h2 in s.query("h2")? {
    let line = "${s.clean_text(h2)}:"
    for n in s.find_next_siblings(h2, bsoup.Filter.any()) {
        if s.name(n) != "p" { break }
        line.push(" ${s.clean_text(n)}")
    }
    groups.push(line)
}
assert groups == ["Apples: Crisp. Local.", "Pears: Soft."]
```

## Get the title, description and Open Graph tags

Metadata lives in attributes of `<meta>`.

```blood
if s.query_one("title")? is .Some(t) { assert s.clean_text(t) == "Fruit shop" }
assert s.query_attr("meta[name=description]", "content")? == ["Fresh fruit daily."]

let og: Vec<(str, str)> = []
for m in s.query("meta[property^='og:']")? {
    og.push(((s.attr(m, "property") ?? "").to_owned(), (s.attr(m, "content") ?? "").to_owned()))
}
assert og == [("og:title", "The fruit shop"), ("og:image", "https://shop.example/a.png")]
```

## Read JSON-LD from a script tag

`text` of a `<script>` is its code. bsoup gives it as a string; parsing the JSON is your program's job.

```blood
let data: Vec<str> = []
for n in s.query("script[type='application/ld+json']")? { data.push(s.text(n)) }
assert data == ["{\"@type\": \"Store\", \"name\": \"Fruit shop\"}"]
```

## Get every image with its alt text

Missing `alt` text becomes an empty string here.

```blood
let images: Vec<(str, str)> = []
for img in s.query("img[src]")? {
    images.push(((s.attr(img, "src") ?? "").to_owned(), (s.attr(img, "alt") ?? "").to_owned()))
}
assert images == [("/a.png", "A red apple"), ("/b.png", "")]
```

A page may keep the real address in another attribute, such as `data-src`, for lazy loading.

## Find the row that contains some text

`:-soup-contains` matches a tag by the text anywhere inside it.

```blood
let .Some(row) = s.query_one("tr:has(> td:-soup-contains('Pear'))")? else { return }
assert s.clean_text(row) == "Pear 3"
```

It matches parts of words and minds case. For an exact cell, use a
[filter with a string](filters.md#by-text) and then `find_parent`.

## Remove parts of a page

`decompose` takes each match out. Do this to a page you have finished reading, since it can't be undone.

```blood
for n in s.query("nav, script, img")? { s.decompose(n) }
assert s.query("nav, script, img")?.is_empty()
```

This is not a way to make HTML safe to show. See [Security](../SECURITY.md) and
[examples/clean.blood](../examples/clean.blood).

## Read a page that isn't UTF-8

Give `from_bytes` the bytes as they came, and it works out the encoding.

```blood
let old = bsoup.Soup.from_bytes(b"<meta charset=windows-1251><p>\xcf\xf0\xe8\xe2\xe5\xf2", bsoup.ByteOptions {})?
assert old.text(old.root()) == "\u{41f}\u{440}\u{438}\u{432}\u{435}\u{442}"
```

[Parsing](parsing.md#parse-bytes) covers the options and what can't be read, and
[examples/bytes.blood](../examples/bytes.blood) is a whole program.

## Download a page

bsoup can't. [Reading a page from the web](fetching.md) does it with Blood's `http`, `curl` or a
browser.
