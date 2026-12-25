# Moving around

Go from one node to its parent, children and neighbours, read a tag's attributes, and get the text out
of any part of a page.

```blood
let s = bsoup.Soup.parse("""
<article id=a1 class="post featured">
  <h2>Soup</h2>
  <p>Boil <b>water</b>.</p>
  <!-- add salt -->
</article>
""")?
let .Some(article) = s.find_tag(s.root(), "article") else { return }
let .Some(p) = s.find_tag(article, "p") else { return }
```

## Move between nodes

| Call | Gives |
| --- | --- |
| `parent`, `first_child`, `last_child`, `next_sibling`, `previous_sibling` | One node or `None` |
| `next_element`, `previous_element` | The node after or before it in the document, or `None` |
| `children`, `descendants`, `parents` | A `Vec` of nodes |
| `index` | A node's place among its parent's children |

```blood
assert s.parent(p) == .Some(article)
assert s.parents(p) == [article, s.root()]
assert s.children(p).len() == 3
```

A sibling is a node with the same parent. The next element is the next node in the markup, which is
inside this one if it holds anything.

```blood
if s.next_element(p) is .Some(n) { assert s.data(n) == "Boil " }
```

`nodes_along` walks in any of the directions, named by `Axis`: `.Descendants`, `.Children`,
`.Parents`, `.NextSiblings`, `.PreviousSiblings`, `.NextElements` and `.PreviousElements`.

## Whitespace is a node

The line break after `<article>` is a piece of text, so the first child is not the `<h2>`. As in Beautiful
Soup, a string of nothing but whitespace is kept as one newline or one space, except inside `<pre>`
and `<textarea>`.

```blood
if s.first_child(article) is .Some(first) {
    assert !s.is_tag(first)
    assert s.data(first) == "\n"
}
```

To skip text, ask for a tag instead. `find_next_sibling` and `find_children` look past the whitespace.

```blood
if s.find_tag(article, "h2") is .Some(h2) {
    assert s.find_next_sibling(h2, bsoup.Filter.any()) == .Some(p)
}
let tags = s.find_children(article, bsoup.Filter.any())
assert tags.len() == 2
```

## What a node is

`is_tag` is the common test, and it is true of the document too. `kind` says exactly what a node is:
`.Document`, `.Tag`, `.Text`, `.Comment`, `.CData`, `.Doctype`, `.Declaration`,
`.ProcessingInstruction`, `.Script`, `.Stylesheet`, `.Template`, `.RubyText` or `.RubyParenthesis`.
The last five are text inside `<script>`, `<style>`, `<template>`, `<rt>` and `<rp>`.

```blood
assert s.name(p) == "p"
assert s.kind(p) == .Tag
let comments = s.find_where(article, .Descendants, { d, n => d.kind(n) is .Comment })
assert s.data(comments[0]) == " add salt "
```

`name` is empty for text. `data` is the text of a string node, and empty for a tag.

## Read attributes

```blood
assert s.attr(article, "id") == .Some("a1")
assert s.attr(article, "title") == .None
assert s.has_attr(article, "class")
assert s.attr(article, "class") == .Some("post featured")
assert s.attr_list(article, "class") == ["post", "featured"]
```

| Call | Gives |
| --- | --- |
| `attr` | The value as one string, or `None` |
| `attr_list` | The items of `class`, `rel` and the other space-separated attributes. An empty `Vec` if missing |
| `attr_value` | The value with its shape: `.One`, `.Many`, `.Charset` or `.ContentType` |
| `attrs` | All of them, in the order of the page |
| `has_attr` | Whether it is there |

```blood
let names = [a.name.clone() for a in s.attrs(article)]
assert names == ["id", "class"]
assert s.attrs(article)[1].value.to_text() == "post featured"
```

Attribute names are lower case after parsing. A missing attribute and an empty one differ: `<input
disabled>` has `disabled` with the value `""`.

## Read text

```blood
assert s.text(p) == "Boil water."
assert s.clean_text(p) == "Boil water ."
assert s.block_text(article) == "Soup\nBoil water."
assert s.text_with(p, bsoup.TextOptions { separator: "|", strip: true }) == "Boil|water|."
assert s.stripped_strings(p) == ["Boil", "water", "."]
```

| Call | Gives |
| --- | --- |
| `text` | All the text inside a node, run together |
| `clean_text` | The strings with the whitespace around each removed, and one space between them |
| `block_text` | The text as a reader sees it: a line for each block, and words left whole |
| `text_with` | The text with your own separator |
| `string` | The one string inside a tag, or `None` if there are several |
| `string_node` | The node that holds that string |
| `strings`, `stripped_strings` | Each string on its own |
| `text_of` | Only the kinds you name, such as comments |

`clean_text` puts a space wherever two strings meet, as above before the full stop. It leaves the
whitespace inside a string as it is, line breaks included. Use `text` or `block_text` where words mustn't be split.

`block_text` starts a line at tags such as `<p>`, `<li>`, `<h1>` and `<tr>`, and at `<br>`. It puts a tab between the
cells of a table row, makes every other run of whitespace one space, and keeps the whitespace in `<pre>` and
`<textarea>`. To get the cells themselves, use [`table_rows`](recipes.md#read-a-table-into-rows).

`string` looks through single children, so a `<p><b>x</b></p>` has the string `x`.

```blood
if s.find_tag(article, "h2") is .Some(h2) { assert s.string(h2) == .Some("Soup") }
assert s.string(p) == .None
assert s.text_of(article, [.Comment]) == " add salt "
```

`text` leaves out comments, and the contents of scripts, styles and templates, unless you ask a
`<script>`, `<style>` or `<template>` for its own.

```blood
let code = bsoup.Soup.parse("<p>Hi</p><script>go()</script>")?
assert code.text(code.root()) == "Hi"
if code.find_tag(code.root(), "script") is .Some(script) { assert code.text(script) == "go()" }
```

## Compare two trees

`same_tree` asks whether two nodes have the same names, attributes and text, wherever they are. The
order of attributes doesn't count, and a comment equals a piece of text that says the same.

```blood
let twins = bsoup.Soup.parse("<b x=1 y=2>k</b><b y=2 x=1>k</b>")?
let b = twins.find_all_tags(twins.root(), "b")
assert b[0] != b[1]
assert twins.same_tree(b[0], b[1])
```
