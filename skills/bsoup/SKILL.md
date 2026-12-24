---
name: bsoup
description: Use this whenever Blood code has to deal with HTML - scraping a web page, pulling links, prices, tables or text out of markup, finding tags with CSS selectors, cleaning up or rewriting broken HTML, or porting Python that imports `bs4` or BeautifulSoup. Also use it when a project depends on `bsoup`, or before writing an HTML parser or regular expressions for HTML by hand. Not for downloading pages or running their JavaScript.
---

# bsoup

Beautiful Soup 4 for Blood.

- **Install:** `blood pkg add github:Dallas-Ng/bsoup@v0.1.0`, with Blood 0.0.19.
- **Get the HTML yourself.** bsoup has no capabilities, so it can't fetch a page or open a file.
  [Download it with Blood's `http`](https://github.com/Dallas-Ng/bsoup/blob/main/docs/fetching.md), say.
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
| `s.query_attr("a", "href")?`, `s.query_text("h1")?` | A loop that only collects one attribute or the text |
| `s.attr(n, "href") ?? ""` | Treating an attribute as a `str`: it is an `Option<view str>` |
| `s.attr_list(n, "class")` for the classes | Splitting `attr(n, "class")` |
| `if s.select_one(root, "h1")? is .Some(h) { ... }` | Indexing a `Vec` that may be empty: `[0]` traps |
| `s.clean_text(n)` for tidy text | `s.text(n)` when words in separate tags must not run together |
| `s.name(n).to_owned()` to keep it past an edit | Holding the view that `s.name(n)`, `s.data(n)`, `s.attr(n, "href")` or `s.string(n)` gives |
| `bsoup.Selector.escape(id)` inside a selector | Pasting text you don't control into a selector |
| `bsoup.Soup.from_bytes(data, bsoup.ByteOptions {})?` for a download | Turning bytes into a `str` yourself |

## Search

```blood
assert s.find_all_tags(root, "li").len() == 2
assert s.find_all(root, bsoup.Filter.tag("li").with_class("new")).len() == 1
assert s.find_all(root, bsoup.Filter.any().having_attr("href")).len() == 1
assert s.find_all(root, bsoup.Filter.name_rule(bsoup.Rule.regex("^(ul|a)$")?)).len() == 2

let dish = bsoup.Selector.compile(".dish")?
assert dish.select(s, root).len() == 2
```

- `find*` takes a `Filter` and gives an `Option`; `find_all*`, `query` and `select` give a `Vec`.
- Compile a selector that you use more than once.
- `sel.filter(s, n)` looks at `n`'s direct children, `sel.closest(s, n)` looks upwards.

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
| `bsoup.ParseError { at }` | `parse`, only for a malformed `<![...]>` section |
| `bsoup.SelectorError { at, reason }` | `query*`, `select`, `select_one`, `Selector.compile` |
| `bsoup.EditError` | `append`, `insert`, `wrap` and the like, which then change nothing |
| `bsoup.UnsupportedEncoding { name }` | `from_bytes`, `encode` |

Name them in the function's `fails { ... }`.

## Surprises

- It is Python's `html.parser`, not a browser. A new `<li>` or `<p>` doesn't close the last one, so in
  `<ul><li>a<li>b</ul>` the second `li` is inside the first and `ul > li` finds one.
- No `<html>`, `<head>` or `<body>` is added, so don't select through them unless the page has them.
- Text and comments are nodes too: check `s.is_tag(n)` when you walk `children` or `descendants`.
- There is no XML mode, and no Shift JIS, GB or other multi-byte East Asian encodings.

## More

- [Guide](https://github.com/Dallas-Ng/bsoup/blob/main/docs/guide.md): every area, with samples
- [Coming from Python](https://github.com/Dallas-Ng/bsoup/blob/main/docs/from-python.md): what each `bs4`
  call is here, and every known difference
