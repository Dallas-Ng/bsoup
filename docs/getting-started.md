# Getting started

A first program, from an empty folder to a changed page.

## Make a project

In a terminal, or by asking your [coding agent](agents.md):

```sh title="Terminal"
blood new app && cd app
blood pkg add github:dallas-ng/bsoup@v0.1.0 --path pkg/bsoup
```

```text title="Agent"
Make a Blood project called app, add bsoup from https://github.com/dallas-ng/bsoup and read its skill.
```

The samples below go inside `main`. For a whole program to paste in, see the
[README](../README.md#use).

## Parse

A `Soup` is a parsed document. It owns every node, and a `Node` is a small handle that you pass back
to it. So where Python says `tag.parent`, you say `s.parent(tag)`.

```blood
let s = bsoup.Soup.parse("<title>Shop</title><ul><li id=a>Apple</li><li id=p>Pear</ul>")?
let root = s.root()

if s.find_tag(root, "title") is .Some(title) {
    assert s.name(title) == "title"
    assert s.text(title) == "Shop"
}
```

## Find tags by name

Looking for one thing gives an `Option`, since it may not be there. Looking for many gives a `Vec`.

```blood
let items = s.find_all_tags(root, "li")
assert items.len() == 2
assert s.text(items[1]) == "Pear"
assert s.attr(items[1], "id") == .Some("p")
```

## Find tags with CSS

```blood
let pear = s.query("ul > li#p")?
assert s.text(pear[0]) == "Pear"

assert s.query_text("li")? == ["Apple", "Pear"]
assert s.query_attr("li", "id")? == ["a", "p"]
```

`query` looks through the whole document, and `s.select(n, css)` inside one node.

## Change and print

```blood
s.set_attr(pear[0], "class", "ripe")
assert s.to_html(pear[0]) == "<li class=\"ripe\" id=\"p\">Pear</li>"
```

## If something goes wrong

### The compiler says an error is not handled

```text
[check] rejected unhandled_failure: `bsoup.ParseError` is not handled here
```

A call that ends in `?` can fail, and the function it is in has to say so. Name the error in its
`fails` clause:

```text
pub fn main() needs { std.sys.Stdio } fails { std.sys.IoError, bsoup.ParseError, bsoup.SelectorError }
```

`query`, `select` and the other selector calls add `bsoup.SelectorError`. [Errors](errors.md) says
which call raises what. A test needs no `fails` clause.

### The compiler says a capability is missing

```text
[check] rejected service_wiring: this call needs `std.sys.Stdio`, which the enclosing definition does not hold
```

Printing needs `needs { std.sys.Stdio }` on the function. Parsing and searching need nothing.

### The compiler says `type_mismatch`

```text
[check] rejected type_mismatch (app.main) at main.blood:6:36 (expr 15)
```

A common cause is passing what `find` or `query_one` gave, which is an `Option`, where a `Node` is
wanted. Unwrap it first:

```blood
if s.find_tag(root, "title") is .Some(title) { assert s.text(title) == "Shop" }
let .Some(first) = s.query_one("li")? else { return }
assert s.text(first) == "Apple"
```

### The compiler says a view is still live

```text
[access] rejected live_view: cannot mutate or move `s` while a view of it is still live
```

`s.name(n)`, `s.attr(n, name)`, `s.data(n)` and `s.string(n)` give views into the document. To keep one
past an edit, copy it:

```blood
let id = (s.attr(pear[0], "id") ?? "").to_owned()
s.set_attr(pear[0], "id", "ripe-pear")
assert id == "p"
```

### The program stops with `index 0 out of bounds`

A search that found nothing gives an empty `Vec`, and `[0]` on it stops the program. Use `query_one`,
or check `is_empty()` first.

## Where next

- [How bsoup works](guide.md): the ideas behind the calls, and a map of the guide
- [Reading a page from the web](fetching.md): get a real page to work on
- [Recipes](recipes.md): links, tables, metadata and more
- [Coming from Python](from-python.md): if you know Beautiful Soup
