# Editing

Change a parsed page: set attributes and text, make new tags, move them about, take things out, and copy
nodes from another document.

```blood
let s = bsoup.Soup.parse("<ul id=menu><li class=dish>Leek <i>soup</i></li></ul>")?
let .Some(menu) = s.query_one("#menu")? else { return }
let .Some(leek) = s.query_one("li")? else { return }
```

## Change a tag

| Call | What it does |
| --- | --- |
| `set_attr`, `set_attr_list`, `remove_attr` | Sets or removes an attribute |
| `set_name` | Renames the tag |
| `set_string` | Replaces everything inside it with text |

```blood
s.set_attr(leek, "data-price", "4")
s.set_attr_list(leek, "class", ["dish", "hot"])
assert s.remove_attr(menu, "id")
s.set_name(menu, "ol")
assert s.to_html(menu) == "<ol><li class=\"dish hot\" data-price=\"4\">Leek <i>soup</i></li></ol>"
```

- **Set several classes with `set_attr_list`.** `set_attr(n, "class", "dish hot")` prints the same, but
  stores one value, as in Python, so `with_class("dish")` no longer finds the tag.
- **Give `set_string` the text you mean, not entities.** Text is escaped when it is printed.
- **Text has no attributes,** so setting one on it does nothing.

## Make nodes

| Call | Makes |
| --- | --- |
| `new_tag`, `new_string` | A tag or a piece of text, outside the tree until you place it |
| `new_string_of` | A comment, CDATA section or other kind of string |
| `new_tag_with_prefix` | A tag that prints as `prefix:name`, in no namespace |
| `new_tag_in_namespace` | A tag in a namespace of XML. Declare it yourself as well, with an `xmlns` attribute |
| `copy_tree` | A copy of a node and everything inside it |
| `adopt` | A copy of a node from another `Soup` |

```blood
let pea = s.new_tag("li", [("class", "dish new")])
s.set_string(pea, "Fish & chips")?
s.append(menu, pea)?
assert s.to_html(pea) == "<li class=\"dish new\">Fish &amp; chips</li>"
assert s.attr_list(pea, "class") == ["dish", "new"]

s.insert(menu, 0, s.new_string_of(.Comment, " today "))?
assert s.inner_html(menu).starts_with("<!-- today -->")
```

In XML, `set_attr_in_namespace` does the same for an attribute. Both take the namespace first, and then the name with
its prefix:

```blood
let feed = bsoup.Soup.parse_xml("<feed xmlns:m='urn:m' xmlns:l='urn:l'/>")?
let .Some(top) = feed.find_tag(feed.root(), "feed") else { return }
let thumb = feed.new_tag_in_namespace("urn:m", "m:thumb", [])
feed.set_attr_in_namespace(thumb, "urn:l", "l:href", "/pea.png")
feed.append(top, thumb)?
assert feed.to_html(thumb) == "<m:thumb l:href=\"/pea.png\"/>"
assert feed.query("m|thumb[l|href]")?.len() == 1
```

## Place nodes

| Call | Puts a node |
| --- | --- |
| `append`, `extend`, `append_text` | Last inside another |
| `insert` | Inside another, at an index |
| `insert_before`, `insert_after` | Next to another |
| `replace_with` | Where another was |
| `wrap` | Around another |

A node that is already in the tree moves. It is never in two places.

```blood
s.insert_before(leek, [pea])?
assert s.find_all_tags(menu, "li") == [pea, leek]

let div = s.new_tag("div", [])
s.wrap(menu, div)?
assert s.parent(menu) == .Some(div)

let _ = s.append_text(leek, " (vegan)")?
assert s.text(leek) == "Leek soup (vegan)"
```

## Remove nodes

| Call | What it does |
| --- | --- |
| `extract` | Takes a node out, so that you can place it again |
| `decompose` | Takes a node out and destroys it |
| `clear` | Empties a tag |
| `unwrap` | Removes a tag and keeps what is inside it |

```blood
if s.find_tag(leek, "i") is .Some(i) { s.unwrap(i)? }
assert s.inner_html(leek) == "Leek soup (vegan)"

s.extract(pea)
assert s.parent(pea) == .None
s.append(menu, pea)?

s.decompose(pea)
assert s.is_decomposed(pea)
assert s.find_all_tags(menu, "li") == [leek]
```

To remove many, loop over a search result. The `Vec` doesn't change while you edit.

```blood
for n in s.select(div, "li")? { s.decompose(n) }
assert s.to_html(div) == "<div><ol><!-- today --></ol></div>"
```

## Join strings

Edits can leave neighbouring pieces of text. `smooth` joins them.

```blood
let t = bsoup.Soup.parse("<p>a</p>")?
let .Some(p) = t.query_one("p")? else { return }
let _ = t.append_text(p, "b")?
assert t.children(p).len() == 2
t.smooth(p)
assert t.children(p).len() == 1
```

## Move a node between documents

A handle only means something to its own `Soup`. `adopt` copies a node, and everything inside it, from
another one.

```blood
let other = bsoup.Soup.parse("<p>From <b>elsewhere</b></p>")?
let .Some(there) = other.query_one("p")? else { return }
let here = s.adopt(other, there)
s.append(div, here)?
assert s.to_html(here) == "<p>From <b>elsewhere</b></p>"
assert other.to_html(there) == "<p>From <b>elsewhere</b></p>"

let again = s.copy_tree(here)
s.append(div, again)?
assert s.same_tree(here, again)
```

## Edits that can't work

Putting a tag inside itself, putting something into text, placing beside a node that has no parent, or
using a decomposed node fails with `EditError` and changes nothing.

```blood
let outcome = try {
    s.append(leek, div)?
    "done"
} catch {
    bsoup.EditError.Cycle => "inside itself"
    bsoup.EditError.NotATag => "not a tag"
    bsoup.EditError.NoParent => "no parent"
    bsoup.EditError.Decomposed => "destroyed"
}
assert outcome == "destroyed"
```

`leek` was decomposed above. [Errors](errors.md#editerror) lists the variants.

## Edit for a long time

A `Soup` keeps what edits take out, because you may still hold a `Node` for it. So a document that a
program goes on editing keeps growing. Copy it to a new one now and then, and let the old one go. The
nodes of the old one mean nothing in the new one. The copy keeps only the live nodes, and searches in
it are as fast as in a fresh parse until you next put something into it. For XML, start the new one with
`bsoup.Soup.parse_xml("")?`, so that it prints as XML too.

```blood
let fresh = bsoup.Soup.new()
let kept = fresh.adopt(s, s.root())
fresh.append(fresh.root(), kept)?
assert fresh.to_html(fresh.root()) == s.to_html(s.root())
```
