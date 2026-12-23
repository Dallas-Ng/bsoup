# Getting started

## Make a project

```sh
blood new app && cd app
blood pkg add github:Dallas-Ng/bsoup@v0.1.0
```

## Parse and look around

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

Looking for one thing gives an `Option`, since it may not be there. Looking for many gives a `Vec`.

```blood
let items = s.find_all_tags(root, "li")
assert items.len() == 2
assert s.text(items[1]) == "Pear"
assert s.attr(items[1], "id") == .Some("p")
```

## Search with CSS

```blood
let pear = s.query("ul > li#p")?
assert s.text(pear[0]) == "Pear"

assert s.query_text("li")? == ["Apple", "Pear"]
assert s.query_attr("li", "id")? == ["a", "p"]
```

`query` looks through the whole document. `s.select(n, css)` looks inside one node.

## Change it and print it

```blood
s.set_attr(pear[0], "class", "ripe")
assert s.to_html(pear[0]) == "<li class=\"ripe\" id=\"p\">Pear</li>"
```

Next: the [guide](guide.md).
