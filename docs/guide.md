# How bsoup works

The few ideas behind every call: a `Soup` owns the document, a `Node` is a handle into it, and the
parser accepts almost anything. Each area then has its own page.

The samples on a page follow on from one another, and every one of them is run as a test.

## One owner, many handles

A `Soup` is a parsed document. It owns every node. A `Node` is a small `Copy` handle that means nothing
without its `Soup`, so where Python says `tag.name`, you say `s.name(tag)`.

```blood
let page = "<div><p class=big id=a>One <b>bold</b></p><p>Two</p></div><!-- end -->"
let s = bsoup.Soup.parse(page)?
let root = s.root()
```

`root` is the document itself, the node that holds everything else.

- Pass handles around as you like. Copying one copies no part of the page.
- A handle stays good when its node moves, and after `extract` takes it out of the tree. After
  `decompose` it names an empty, dead node.
- Don't use a handle with another `Soup`. [Editing](editing.md#move-a-node-between-documents) shows how
  to copy a node across.

## One or many

A call that looks for one thing gives an `Option`, since it may not be there. A call that looks for
many gives a `Vec`, which may be empty.

```blood
assert s.find_tag(root, "table") == .None
assert s.find_all_tags(root, "p").len() == 2
if s.find_tag(root, "b") is .Some(b) { assert s.text(b) == "bold" }
```

## Views and copies

`name`, `attr`, `data` and `string` don't copy. They give a `view str` into the document, which lasts
until you edit. The compiler refuses an edit while a view is still in use, so copy what you want to
keep.

```blood
let p = s.find_all_tags(root, "p")[0]
let id = (s.attr(p, "id") ?? "").to_owned()
s.set_attr(p, "id", "first")
assert id == "a"
assert s.attr(p, "id") == .Some("first")
```

`text`, `clean_text`, `to_html` and the calls that give a `Vec` give you copies of your own.

## Text and comments are nodes

The tree holds more than tags. Each run of text is a node, and so is each comment.

```blood
let div = s.find_all_tags(root, "div")[0]
assert s.children(root).len() == 2
assert s.kind(s.children(root)[1]) == .Comment
assert s.data(s.children(root)[1]) == " end "

let kids = s.children(p)
assert kids.len() == 2
assert !s.is_tag(kids[0])
assert s.data(kids[0]) == "One "
```

A line break between two tags is text too, which surprises people who ask for the next sibling. See
[Moving around](navigating.md#whitespace-is-a-node).

## Document order

Every search gives nodes in document order: the order in which their start tags appear. A tag comes
before what is inside it.

```blood
let names = [s.name(n).to_owned() for n in s.find_all(div, bsoup.Filter.any())]
assert names == ["p", "b", "p"]
```

## Broken markup

`Soup.parse` closes what was left open and drops end tags that match nothing. It doesn't add
`<html>`, `<head>` or `<body>`, and it doesn't know that a new `<li>` or `<p>` ends the last one.

```blood
let broken = bsoup.Soup.parse("<ul><li>a<li>b</ul></p>")?
assert broken.to_html(broken.root()) == "<ul><li>a<li>b</li></li></ul>"
```

These are the rules of Python's `html.parser`. [Parsing](parsing.md#broken-markup) has more.

## The guide

| Page | What it covers |
| --- | --- |
| [Parsing](parsing.md) | Text and bytes, encodings, XML, parsing part of a page |
| [Moving around](navigating.md) | Parents and siblings, attributes, text |
| [CSS selectors](css-selectors.md) | `query`, `select`, the syntax, compiled selectors |
| [Filters](filters.md) | `find`, `find_all`, `Filter`, `Rule` and functions |
| [Editing](editing.md) | Changing, making, moving and removing nodes |
| [Printing](printing.md) | Markup, indented markup, formatters, bytes |
| [Errors](errors.md) | What can fail, and how to handle it |
| [Troubleshooting](troubleshooting.md) | Why a search finds nothing, or the wrong thing |

`blood map bsoup --docs`, in a project that uses bsoup, lists every call.
