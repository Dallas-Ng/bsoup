# Getting started

A first program, from an empty folder to a changed page.

## Make a project

You need Blood 0.0.21. In a terminal, or by asking your [coding agent](agents.md):

```sh title="Terminal"
blood new app && cd app
blood pkg add github:dallas-ng/bsoup@v0.2.0 --path pkg/bsoup
```

```text title="Agent"
Make a Blood project called app, add bsoup from https://github.com/dallas-ng/bsoup and read its skill.
```

Put this in `main.blood`:

```blood title="main.blood"
namespace app

pub fn main() needs { std.sys.Stdio } fails {
    std.sys.IoError, bsoup.ParseError, bsoup.SelectorError,
} {
    let page = "<p>Read <a href=/docs>the docs</a> first"
    let s = bsoup.Soup.parse(page)?

    for a in s.query("p > a[href]")? {
        let link = s.attr(a, "href") ?? ""
        std.sys.Stdio.write_out("${s.text(a)}: $link\n")?
    }
}
```

```sh
blood run app.main
```

It prints `the docs: /docs`. The rest of this page takes the steps one at a time. To try a sample, put it
inside `main`.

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

[Troubleshooting](troubleshooting.md) has what the [compiler says](troubleshooting.md#the-program-doesnt-compile)
most often and what to do about it, and what to check when a search finds nothing.

## Where next

- [Build a scraper](tutorial.md): a whole program, step by step, with tests
- [How bsoup works](guide.md): the ideas behind the calls, and a map of the guide
- [Reading a page from the web](fetching.md): get a real page to work on
- [Recipes](recipes.md): links, tables, metadata and more
- [Coming from Python](from-python.md): if you know Beautiful Soup
