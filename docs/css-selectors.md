# CSS selectors

Find nodes the way a stylesheet names them: which call to use, the syntax that works, compiling a
selector once, escaping text you don't control, and what a bad selector tells you.

```blood
let s = bsoup.Soup.parse("""
<nav id=top><a href=/ class=home>Home</a></nav>
<main>
  <ul class="menu today">
    <li data-price=4><a href=/leek.pdf>Leek</a> <em>new</em></li>
    <li data-price=6><a href=https://example.com/pea>Pea</a></li>
    <li class=off>Onion</li>
  </ul>
  <form><input type=checkbox checked><input name=q required></form>
</main>
""")?
```

## Which call

| To look | Every match | The first |
| --- | --- | --- |
| Through the whole document | `s.query(css)?` | `s.query_one(css)?` |
| Inside a node | `s.select(n, css)?` | `s.select_one(n, css)?` |

Two more read what they find. `query_text` gives the `clean_text` of each match, and `query_attr` gives
one attribute of each match that has it.

```blood
assert s.query("ul.menu > li")?.len() == 3
assert s.query_text("li a")? == ["Leek", "Pea"]
assert s.query_attr("a", "href")? == ["/", "/leek.pdf", "https://example.com/pea"]

let .Some(menu) = s.query_one(".menu")? else { return }
assert s.select(menu, "a")?.len() == 2
assert s.query_one("table")? == .None
```

`select` looks at what is inside a node, not at the node itself. The whole selector is still tested
against the document, so `main a` works inside `menu`. `:scope` is the node you search from.

```blood
assert s.select(menu, "main a")?.len() == 2
assert s.select(menu, ":scope > li")?.len() == 3
```

## Syntax

Everything that Soup Sieve supports for HTML works.
[Try them on a menu like this one](https://bsoup.dallasng.me/#playground?html=%3Cnav+id%3Dtop%3E%3Ca+href%3D%2F+class%3Dhome%3EHome%3C%2Fa%3E%3C%2Fnav%3E%0A%3Cul+class%3D%22menu+today%22%3E%0A++%3Cli+data-price%3D4%3E%3Ca+href%3D%2Fleek.pdf%3ELeek%3C%2Fa%3E+%3Cem%3Enew%3C%2Fem%3E%3C%2Fli%3E%0A++%3Cli+data-price%3D6%3E%3Ca+href%3Dhttps%3A%2F%2Fexample.com%2Fpea%3EPea%3C%2Fa%3E%3C%2Fli%3E%0A++%3Cli+class%3Doff%3EOnion%3C%2Fli%3E%0A%3C%2Ful%3E&css=li%3Ahas%28%3E+em%29+a), in your browser.

| Selector | Matches |
| --- | --- |
| `li`, `*` | Tags by name, or any tag |
| `#top`, `.menu`, `.menu.today` | By id, by class, by both classes |
| `[href]` | Has the attribute |
| `[type="checkbox"]`, `[href!="/"]` | Is the value, is not the value |
| `[href^="https:"]`, `[href$=".pdf"]`, `[href*="example"]` | Starts with, ends with, contains |
| `[class~="today"]`, `[lang\|="en"]` | Has the word, is it or starts with it and `-` |
| `[href$=".PDF" i]`, `[type="a" s]` | Ignoring case, or not |
| `a b`, `a > b`, `a + b`, `a ~ b` | Inside, child of, right after, after |
| `a, b` | Either |
| `:first-child`, `:last-child`, `:only-child` | By place among the tags beside it |
| `:first-of-type`, `:last-of-type`, `:only-of-type` | The same, counting one tag name |
| `:nth-child(2n+1)`, `:nth-last-child(2)`, `:nth-of-type(odd)` | By number |
| `:nth-child(2 of .off)` | By number among those that match |
| `:not(a, b)`, `:is(a, b)`, `:where(a, b)` | None of them, or any of them |
| `:has(> a)`, `:has(+ p)`, `:has(a)` | Has such a child, neighbour or descendant |
| `:empty`, `:root` | Holds nothing, is the top tag |
| `:scope`, `:defined` | The node you search from, or any HTML tag |
| `:-soup-contains("x", "y")` | Contains either text, anywhere inside |
| `:-soup-contains-own("x")` | Contains the text outside its child tags |
| `:lang(fr)`, `:dir(rtl)` | By language or direction |
| `:link`, `:any-link` | `<a>` and `<area>` with `href` |
| `:checked` | Ticked boxes and chosen options |
| `:indeterminate` | Radio buttons with none of their group chosen, and `<progress>` without `value` |
| `:default` | What a form starts with: its submit button, and the boxes and options that are on |
| `:disabled`, `:enabled` | Form fields and buttons that are off, by themselves or with their `<fieldset>`, or that aren't |
| `:required`, `:optional` | Form fields with `required`, or without |
| `:read-write`, `:read-only` | What a visitor could type in, or everything else |
| `:placeholder-shown` | Empty text fields that have a `placeholder` |
| `:in-range`, `:out-of-range` | Inputs whose value is within their `min` and `max`, or not |
| `:open` | `<details>` and `<dialog>` with `open` |
| `:muted` | `<audio>` and `<video>` with `muted` |

```blood
assert s.query("[href$='.pdf']")?.len() == 1
assert s.query("[href$='.PDF' i]")?.len() == 1
assert s.query("a:not(.home)")?.len() == 2
assert s.query("li:nth-child(2)")?.len() == 1
assert s.query("li:nth-last-of-type(1)")?.len() == 1
assert s.query_text("li:has(> em) a")? == ["Leek"]
assert s.query("li:-soup-contains('Pea', 'Onion')")?.len() == 2
assert s.query("input:checked, input:required")?.len() == 2
```

`[href!="/"]` also matches a tag that has no `href`. Quote attribute values: `[href$=.pdf]` is a bad
selector, since `.pdf` isn't a name.

Text matching is exact about case: `:-soup-contains("leek")` doesn't find `Leek`.

### `:has` takes one step

Inside `:has()`, you may start with `>`, `+` or `~` and give alternatives with commas, but you can't
join two selectors. `div:has(p a)` and `div:has(> p > a)` are refused, as Soup Sieve refuses them.
Put the longer selector inside `:is()`:

```blood
assert s.query("main:has(:is(li > a))")?.len() == 1
```

`:has()` can't go inside another `:has()`.

### What never matches

`:hover`, `:focus`, `:visited`, `:active`, `:target` and the other states of a live page are accepted
and match nothing. Pseudo-elements, such as `::before`, are an error.

```blood
assert s.query("a:hover")?.is_empty()
```

`<template>` holds markup that isn't part of the page yet, so `select` and `query` don't look inside
it. Select from the template itself to search it. `find_all` looks everywhere.

```blood
let t = bsoup.Soup.parse("<template><p>later</p></template>")?
assert t.query("p")?.is_empty()
assert t.find_all_tags(t.root(), "p").len() == 1
if t.query_one("template")? is .Some(tpl) { assert t.select(tpl, "p")?.len() == 1 }
```

## Compile once

Each `query` or `select` compiles its selector. To use one many times, compile it yourself.

```blood
let link = bsoup.Selector.compile("li > a")?
assert link.select(s, menu).len() == 2
```

| Call | Gives |
| --- | --- |
| `sel.select(s, n)` | Every match inside `n` |
| `sel.select_one(s, n)` | The first |
| `sel.matches(s, n)` | Whether `n` itself matches |
| `sel.closest(s, n)` | `n`, or the nearest tag around it, that matches |
| `sel.filter(s, n)` | The direct children of `n` that match |

```blood
let item = bsoup.Selector.compile("li")?
let .Some(leek) = link.select_one(s, menu) else { return }
assert link.matches(s, leek)
if item.closest(s, leek) is .Some(li) { assert s.attr(li, "data-price") == .Some("4") }
assert item.filter(s, menu).len() == 3
```

## Pseudo-classes of your own

`compile_custom` gives a selector that you use often a name. The name starts with `:--`, and a later one
may use the ones before it. The `Map` is for [namespaces](#namespaces), and may be empty.

```blood
let custom: Vec<(str, str)> = [(":--dish", "li[data-price]")]
let priced = bsoup.Selector.compile_custom(":--dish > a", Map.new(), custom)?
assert priced.select(s, s.root()) == s.query("li[data-price] > a")?
assert !priced.select(s, s.root()).is_empty()
```

## Escape what goes into a selector

Text from a page or a person may hold `.`, `:`, `#` or quotes, which mean something in a selector. Put
it through `Selector.escape` first. It escapes a name: an id, a class or an attribute value written
without quotes.

```blood
let odd = bsoup.Soup.parse("<p id='price:2.50'>x</p>")?
let id = bsoup.Selector.escape("price:2.50")
assert id == "price\\:2\\.50"
assert odd.query("#$id")?.len() == 1
assert odd.query("[id=$id]")?.len() == 1
```

## Namespaces

`compile_with` takes the namespaces that prefixes such as `html|a` stand for. In HTML every tag is in
`http://www.w3.org/1999/xhtml`, including what is inside `<svg>`, so there you will rarely need it.

```blood
let names: Map<str, str> = Map.new()
names.insert("h", "http://www.w3.org/1999/xhtml")
let prefixed = bsoup.Selector.compile_with("h|a", names)?
assert prefixed.select(s, s.root()).len() == 3
assert s.query("h|a")?.is_empty()
```

A prefix that you didn't name matches nothing. For XML, `query` and `select` already know those of the document.

## In XML

Selectors work on [XML](parsing.md#parse-xml) too. There, the case of names and values counts. A prefix is
written with `|`, not `:`.

```blood
let feed = bsoup.Soup.parse_xml("<item xmlns:dc='urn:dc'><pubDate>Mon</pubDate><dc:creator>Ann</dc:creator></item>")?
assert feed.query_text("item > pubDate")? == ["Mon"]
assert feed.query("pubdate")?.is_empty()
assert feed.query_text("dc|creator")? == ["Ann"]
assert feed.query_text("creator")? == ["Ann"]
```

- A name without a prefix finds a tag in any namespace. `|name` finds one that has none.
- `[xlink|href]` finds an attribute in a namespace, `[href]` one without, and `[*|href]` both.
- `query` and `select` know the prefixes that the document declares. If it declares one twice, the first counts for
  a search of the whole document, and the one in force at a tag for a search inside that tag. A `Selector` that you
  compile yourself has to be told them, with `compile_with`.
- Selectors about forms and links, such as `:checked` and `:any-link`, find nothing unless the outermost tag is one
  of XHTML.

## Bad selectors

A selector that can't be compiled fails with `SelectorError`. `reason` says what is wrong and `at` is
the byte offset.

```blood
let why = try {
    let _ = s.query("li:frist-child")?
    "fine"
} catch {
    bsoup.SelectorError { at, reason } => "$reason at $at"
}
assert why == "unknown pseudo-class :frist-child at 2"
```

A selector that is valid but matches nothing is not an error. If one finds less than you expect, look at
the tree with `prettify`: see [Troubleshooting](troubleshooting.md#a-search-finds-nothing).

## Limits

- A selector may go 500 combinators and pseudo-classes deep, and have 8,192 parts.
- A long selector can look at every tag of the page for each of its parts. Limit the time if a
  stranger writes it.

## When a filter is better

A [filter](filters.md) is the better choice when:

- you need a regular expression, or a test that only code can express
- the value you look for comes from input, and escaping it would be noise
- you want text nodes, not tags
- you search up or sideways, such as for the next heading
