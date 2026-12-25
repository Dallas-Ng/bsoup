---
name: bsoup
description: Use when Blood code needs to scrape, search, edit or clean up HTML, to read XML such as RSS or Atom feeds and sitemaps, or when porting Python that uses BeautifulSoup (`bs4`).
---

# bsoup

Beautiful Soup 4 for Blood.

- **Install:** `blood pkg add github:dallas-ng/bsoup@v0.2.0 --path pkg/bsoup`, with Blood 0.0.21.
- **Get the HTML yourself.** bsoup has no capabilities, so it can't fetch a page or open a file.
  [Use Blood's `http`, `curl` or a browser](https://github.com/dallas-ng/bsoup/blob/main/docs/fetching.md).
- **Look up a call:** `blood map bsoup --sig` lists every signature, and `--docs` what each one does.

## The one idea

The `Soup` owns every node. A `Node` is a small `Copy` handle that means nothing without its `Soup`,
so Python's `tag.method()` is `s.method(tag)`.

```blood
let s = bsoup.Soup.parse("<ul id=menu><li class='dish new'><a href=/leek>Leek</a></li><li class=dish>Pea</li></ul>")?
let root = s.root()

for a in s.query("li.new > a[href]")? {
    assert s.text(a) == "Leek"
    assert s.attr(a, "href") == .Some("/leek")
}
```

## Write this, not that

| Write | Not |
| --- | --- |
| `s.text(n)`, `s.parent(n)`, `s.attr(n, "href")` | `n.text`, `n.parent`, `n["href"]` |
| `s.query("a")?` for the document, `s.select(n, "a")?` inside `n` | `s.select("a")` |
| `s.query_attr("a", "href")?`, `s.query_text("h1")?` | A loop to collect them |
| `s.attr(n, "href") ?? ""` | Treating an attribute as a `str`: it is an `Option<view str>` |
| `s.attr_list(n, "class")` for the classes | Splitting `attr(n, "class")` |
| `if s.select_one(root, "h1")? is .Some(h) { ... }` | Indexing a `Vec` that may be empty: `[0]` traps |
| `s.clean_text(n)` for tidy text | `s.text(n)` when words in separate tags must not run together |
| `s.block_text(n)` for the text of a page or article, a line for each block | `s.clean_text(n)`, which splits `bak<b>ing</b>` and loses the paragraphs |
| `s.table_rows(table)` for the cells of a table, spans filled in | Loops over `tr` and `td` |
| `s.query(".dish.new")?` for tags with both classes | `with_class("dish").with_class("new")`, which finds either |
| `s.find_next_sibling(n, bsoup.Filter.any())` for the next tag | `s.next_sibling(n)`, which is often a line break |
| `s.set_attr_list(n, "class", ["dish", "hot"])` | `s.set_attr(n, "class", "dish hot")`, which `with_class("dish")` misses |
| `std.url.resolve(address, href)?.text` for a full address | Joining strings |
| `s.name(n).to_owned()` to keep it past an edit | Holding the view that `name`, `data`, `attr` or `string` gives |
| `bsoup.Selector.escape(id)` inside a selector | Pasting text you don't control into a selector |
| `bsoup.Soup.from_bytes(data, bsoup.ByteOptions {})?` for a download | Turning bytes into a `str` yourself |
| `bsoup.Soup.parse_xml(feed)?` for RSS, Atom, sitemaps and other XML | `Soup.parse`, which reads it as HTML and gives wrong answers |

## Search

```blood
assert s.find_all_tags(root, "li").len() == 2
assert s.find_all(root, bsoup.Filter.tag("li").with_class("new")).len() == 1
assert s.find_all(root, bsoup.Filter.any().having_attr("href")).len() == 1
assert s.find_all(root, bsoup.Filter.name_rule(bsoup.Rule.regex("^(ul|a)$")?)).len() == 2

let dish = bsoup.Selector.compile(".dish")?
assert dish.select(s, root).len() == 2
assert s.query("li:-soup-contains('Pea')")?.len() == 1
```

- `find*` takes a `Filter` and gives an `Option`; `find_all*`, `query` and `select` give a `Vec`.
- Compile a selector that you use more than once. `Selector.compile_custom` adds pseudo-classes of your own.
- `sel.filter(s, n)` looks at `n`'s direct children, `sel.closest(s, n)` looks upwards.

## XML

```blood
let feed = bsoup.Soup.parse_xml("<item xmlns:dc='urn:dc'><link>https://example.com/</link><dc:creator>Ann</dc:creator></item>")?
let .Some(link) = feed.find_tag(feed.root(), "link") else { return }
let .Some(by) = feed.find_tag(feed.root(), "dc:creator") else { return }
assert feed.text(link) == "https://example.com/"
assert feed.name(by) == "creator" && feed.prefix(by) == "dc" && feed.namespace(by) == "urn:dc"
```

- For bytes: `from_bytes(data, bsoup.ByteOptions { parse: bsoup.ParseOptions { xml: true } })`.
- Anything that isn't well-formed fails with `ParseError`, a bare `&` and `&nbsp;` too. `ParseOptions { xml: true,
  repair: true }` reads on, but can drop text, or all that follows. Use it only after strict parsing fails.
- Case counts: `pubDate`, not `pubdate`. `find*` takes `dc:creator` or `creator`, and a selector `dc|creator` or
  `creator`. `query*` and `select*` know the document's prefixes, and `Selector.compile_with` takes them.
- `new_tag_in_namespace` and `set_attr_in_namespace` make tags and attributes in a namespace.
- `class` is one string, and `position` gives `None`.

## Edit and print

```blood
let .Some(menu) = s.select_one(root, "#menu")? else { return }
let li = s.new_tag("li", [("class", "dish")])
s.set_string(li, "Fish & chips")?
s.append(menu, li)?
for n in s.select(root, ".new")? { s.decompose(n) }
assert s.to_html(root) == "<ul id=\"menu\"><li class=\"dish\">Pea</li><li class=\"dish\">Fish &amp; chips</li></ul>"
```

- `extract` takes a node out to use again. `decompose` destroys it.
- Make nodes with the `Soup` they go into. To bring one from another document, use `s.adopt(other, n)`.
- `to_html` changes nothing about the spacing. `prettify` adds line breaks, so use it for people only.

## Errors

| Error | From |
| --- | --- |
| `bsoup.ParseError { at }` | `parse`, `from_bytes`: only for a malformed `<![...]>` section, or over 1 GB. `parse_xml`: whatever isn't well-formed. With `repair`, only the size |
| `bsoup.SelectorError { at, reason }` | `query*`, `select`, `select_one`, `Selector.compile*` |
| `bsoup.EditError` | `set_string`, `append`, `insert`, `wrap` and the like, which then change nothing |
| `bsoup.UnsupportedEncoding { name }` | `from_bytes`, `decode_markup`, `encode` |
| `regex.Refused` | `Rule.regex` |

Name them in the function's `fails { ... }`.

## Surprises

- It is Python's `html.parser`, not a browser. A new `<li>` or `<p>` doesn't close the last one, so in
  `<ul><li>a<li>b</ul>` the second `li` is inside the first and `ul > li` finds one.
- No `<html>`, `<head>` or `<body>` is added, so don't select through them unless the page has them.
- Text and comments are nodes too: check `s.is_tag(n)` when you walk `children` or `descendants`.
- `with_string` compares the whole string, spaces and case included. `:-soup-contains` finds part of one.
- `s.table_rows(n)` takes the `<table>` itself. For the document it gives no rows. In XML it needs the namespace of XHTML, and so do the lines of
  `block_text`.

## Check your work

- **Nothing found?** `curl` the page and look for the text: JavaScript may add it. Then print the tree with
  `s.prettify(n)`. It isn't an error to bsoup, so fail yourself if a page should have items.
- **Test on saved HTML,** and assert the number of results. Keep downloading in a function of its own.

## More

In <https://github.com/dallas-ng/bsoup/blob/main/docs/>: `css-selectors.md` (syntax), `recipes.md` (tables, links,
metadata), `from-python.md` (each `bs4` call), `tutorial.md`, `test-your-scraper.md` and `troubleshooting.md`.
