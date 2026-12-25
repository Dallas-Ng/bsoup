# Troubleshooting

What to check when a search finds nothing, when it finds the wrong thing, and when the program doesn't
compile or stops.

## Look at the page first

Most surprises are in the markup. Print what bsoup made of it before you change a selector:

```blood
let s = bsoup.Soup.parse("<title>Shop</title><table><tr><td>Leek</td></tr></table><ul><li>a<li>b</ul>")?
assert s.query_text("title")? == ["Shop"]
assert s.query("td")?.len() == 1
if s.query_one("table")? is .Some(table) {
    assert s.prettify(table) == "<table>\n <tr>\n  <td>\n   Leek\n  </td>\n </tr>\n</table>\n"
}
```

If the title is a surprise, you have another page than you think: a consent form, a login or an error. Then
shorten the selector from the left until it matches, and the part you took off last is the one to look at.

## A search finds nothing

### The content isn't in the page

The browser may show what a script added later. Look for the words in the page as it was sent:

```sh
curl --silent --location https://example.com/ | grep "Leek soup"
```

If they aren't there, look for them in a `<script>`, where they may be [as JSON](recipes.md#read-json-ld-from-a-script-tag).
If not, [let a browser run the page](fetching.md#fetch-with-another-program) first.

### The selector goes through a tag that isn't there

A browser adds `<tbody>`, `<html>`, `<head>` and `<body>` where the page left them out, and its "Copy
selector" goes through them. bsoup doesn't add them.

```blood
assert s.query("table > tbody > tr")?.is_empty()
assert s.query("table tr")?.len() == 1
assert s.query("body ul")?.is_empty()
```

### An unclosed tag took in the next one

`<li>` and `<p>` don't close the one before, as they do in a browser. In `<ul><li>a<li>b</ul>` the second is
inside the first. So look for descendants, not children:

```blood
assert s.query("ul > li")?.len() == 1
assert s.query("ul li")?.len() == 2
```

The text of the first `<li>` then has the second one's too. See [Broken markup](parsing.md#broken-markup).

### The text isn't quite the same

`with_string` and `Filter.string` compare the whole string, with its case and whitespace. `&nbsp;` isn't an
ordinary space. `with_string` also finds nothing if the tag holds several strings.

```blood
let t = bsoup.Soup.parse("<p> Leek </p><p>Pea&nbsp;soup</p><p>Hot <b>soup</b></p>")?
assert t.find(t.root(), bsoup.Filter.tag("p").with_string("Leek")) == .None
assert t.find(t.root(), bsoup.Filter.tag("p").with_string("Pea soup")) == .None
assert t.find(t.root(), bsoup.Filter.tag("p").with_string("Hot soup")) == .None

assert t.query("p:-soup-contains('Leek')")?.len() == 1
assert t.query("p:-soup-contains('Pea\u{a0}soup')")?.len() == 1
assert t.query("p:-soup-contains('Hot soup')")?.len() == 1
```

`:-soup-contains` looks for part of the text, anywhere inside. It minds case too.

### It is inside a template

`query` and `select` don't look inside `<template>`. [Select from the template itself](css-selectors.md#what-never-matches),
or use `find_all`.

### The page was parsed in part

With [`ParseOptions.only`](parsing.md#keep-only-part-of-a-page), what the filter didn't match is gone, and
`class` has to match as it is written.

## A search finds the wrong thing

### The next sibling is whitespace

The line break between two tags is a piece of text. Ask for the next tag:

```blood
let w = bsoup.Soup.parse("<h2>Soup</h2>\n<p>Hot.</p>")?
let .Some(h2) = w.query_one("h2")? else { return }
if w.next_sibling(h2) is .Some(n) { assert !w.is_tag(n) }
if w.find_next_sibling(h2, bsoup.Filter.any()) is .Some(p) { assert w.name(p) == "p" }
```

### Words run together, or come apart

`text` adds nothing between strings, and `clean_text` adds a space between all of them. `block_text` knows
which tags start a new line, and leaves the words in it whole.

```blood
let v = bsoup.Soup.parse("<p>Leek</p><p>Pe<b>a</b></p>")?
assert v.text(v.root()) == "LeekPea"
assert v.clean_text(v.root()) == "Leek Pe a"
assert v.block_text(v.root()) == "Leek\nPea"
```

See [Text block by block](pages-for-models.md#text-block-by-block).

### Two classes find either one

`with_class("a").with_class("b")` finds tags with either. For both, use the selector `.a.b`. See
[Filters](filters.md#by-class-and-attribute).

### The letters are garbled

`CafÃ©` for `Café` means that UTF-8 was read as something else. Give [`from_bytes`](parsing.md#parse-bytes) the
bytes as they came, and don't make them a `str` first. If the page names the wrong encoding, name the right one:

```blood
let page = b"<meta charset=latin-1><p>Caf\xc3\xa9"
let wrong = bsoup.Soup.from_bytes(page, bsoup.ByteOptions {})?
assert wrong.query_text("p")? == ["Caf\u{c3}\u{a9}"]
let right = bsoup.Soup.from_bytes(page, bsoup.ByteOptions { from_encoding: .Some("utf-8") })?
assert right.query_text("p")? == ["Caf\u{e9}"]
```

## The program doesn't compile

### An error is not handled

```text
[check] rejected unhandled_failure: `bsoup.ParseError` is not handled here
```

A call that ends in `?` can fail, and the function it is in has to say so. Name the error in its
`fails` clause:

```blood title="main.blood"
pub fn main() needs { std.sys.Stdio } fails {
    std.sys.IoError, bsoup.ParseError, bsoup.SelectorError,
} {
```

`query`, `select` and the other selector calls add `bsoup.SelectorError`. [Errors](errors.md) says
which call raises what. A test needs no `fails` clause.

### A capability is missing

```text
[check] rejected service_wiring: this call needs `std.sys.Stdio`, which the enclosing definition does not hold
```

Printing needs `needs { std.sys.Stdio }` on the function. Parsing and searching need nothing.

### `type_mismatch`

```text
[check] rejected type_mismatch (app.main) at main.blood:6:36 (expr 15)
```

A common cause is passing what `find` or `query_one` gave, which is an `Option`, where a `Node` is
wanted. Unwrap it first:

```blood
if s.query_one("title")? is .Some(title) { assert s.text(title) == "Shop" }
let .Some(cell) = s.query_one("td")? else { return }
assert s.text(cell) == "Leek"
```

### A view is still live

```text
[access] rejected live_view: cannot mutate or move `s` while a view of it is still live
```

`s.name(n)`, `s.attr(n, name)`, `s.data(n)` and `s.string(n)` give views into the document. To keep one
past an edit, copy it:

```blood
let old = s.data(s.children(cell)[0]).to_owned()
s.set_string(cell, "Pea")?
assert old == "Leek"
```

## The program stops

`index 0 out of bounds` means that a search found nothing. It gives an empty `Vec`, and `[0]` on that stops
the program. Use `query_one`, or check `is_empty()` first.

For errors that a program can catch, such as a bad selector, see [Errors](errors.md).
