# Getting started

A first program, from an empty folder to a changed page.

## Make a project

```sh
blood new app && cd app
blood pkg add github:dallas-ng/bsoup@v0.1.0 --path pkg/bsoup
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

## Where next

- [Guide](guide.md): every area, with samples
- [Reading a page from the web](fetching.md): get a real page to work on
- [Coming from Python](from-python.md): if you know Beautiful Soup
