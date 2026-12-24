# Filters

Search without CSS, with `find` and `find_all`: by name, attribute, string, regular expression or your
own function, inside a node or in any direction from it.

```blood
let s = bsoup.Soup.parse("""
<h1>Shop</h1><h2>Fruit</h2>
<ul>
  <li class="item sale" data-price=2>Apple</li>
  <li class=item data-price=3>Pear</li>
  <li class=item>Plum</li>
</ul>
""")?
let root = s.root()
```

## By name

```blood
assert s.find_all_tags(root, "li").len() == 3
if s.find_tag(root, "h1") is .Some(h1) { assert s.text(h1) == "Shop" }
assert s.find_all(root, bsoup.Filter.tags(["h1", "h2"])).len() == 2
```

## By class and attribute

A `Filter` says what to look for. Start with `tag`, `tags` or `any`, then add to it. Everything you add
has to hold.

```blood
assert s.find_all(root, bsoup.Filter.tag("li").with_class("sale")).len() == 1
assert s.find_all(root, bsoup.Filter.any().with_attr("data-price", "3")).len() == 1
assert s.find_all(root, bsoup.Filter.tag("li").having_attr("data-price")).len() == 2
assert s.find(root, bsoup.Filter.any().with_id("none")) == .None
```

| Start with | Looks for |
| --- | --- |
| `Filter.any()` | Every tag |
| `Filter.tag(name)`, `Filter.tags(names)` | Tags with that name, or one of them |
| `Filter.name_rule(rule)` | Tags whose name passes a rule |
| `Filter.string(text)`, `Filter.string_rule(rule)` | Text nodes, not tags |

| Then add | To require |
| --- | --- |
| `with_class(c)` | The class is one of the tag's classes, or the whole `class` value |
| `with_id(id)` | That `id` |
| `with_attr(name, value)` | That value, or a list that holds it |
| `having_attr(name)` | The attribute, with any value |
| `with_attr_rule(name, rule)` | The attribute passes a rule |
| `with_string(text)`, `with_string_rule(rule)` | The tag's `string` is the text, or passes a rule |

> [!WARNING]
> Two tests of one attribute are alternatives. `with_class("sale").with_class("item")` finds tags
> with either class. For both, use the selector `.sale.item`.

```blood
assert s.find_all(root, bsoup.Filter.tag("li").with_class("sale").with_class("item")).len() == 3
assert s.query("li.sale.item")?.len() == 1
```

## Rules

A `Rule` is one test of a name, a value or a string.

| Rule | Passes |
| --- | --- |
| `.Exactly("x")` | The whole value is this text |
| `Rule.regex("^h[1-6]$")?` | The pattern matches somewhere in the value |
| `.Present` | There is a value, whatever it is. Python's `True` |
| `.Absent` | There is none. Python's `None` |
| `.Never` | Nothing |

```blood
let headings = bsoup.Filter.name_rule(bsoup.Rule.regex("^h[1-6]$")?)
assert s.find_all(root, headings).len() == 2

let unpriced = bsoup.Filter.tag("li").with_attr_rule("data-price", .Absent)
assert [s.text(n) for n in s.find_all(root, unpriced)] == ["Plum"]
```

Regular expressions use the syntax of Blood's `regex` package. `Rule.regex` fails with `regex.Refused`
when the pattern can't be compiled.

## By text

With `with_string`, a filter finds tags whose one string matches. With `Filter.string`, it finds the
text nodes themselves.

```blood
let pear = s.find_all(root, bsoup.Filter.tag("li").with_string("Pear"))
assert s.attr(pear[0], "data-price") == .Some("3")

let words = s.find_all(root, bsoup.Filter.string_rule(bsoup.Rule.regex("^P")?))
assert [s.data(n).to_owned() for n in words] == ["Pear", "Plum"]
assert s.is_tag(words[0]) == false
```

Both compare with the whole string, whitespace included. A tag with several children has no one string:
to find it by what it contains, use `:-soup-contains` in a [selector](css-selectors.md#syntax).

## By a function

When no filter says it, `find_where` takes a function. It is given the `Soup` and each node, text nodes
included.

```blood
let cheap = s.find_where(root, .Descendants) { d, n => d.attr(n, "data-price") == .Some("2") }
assert cheap.len() == 1
assert s.text(cheap[0]) == "Apple"
```

## Other directions

Each search takes the node to start from and a filter.

| To look | The first match | Every match |
| --- | --- | --- |
| Inside a node | `find` | `find_all` |
| Among the tags around it | `find_parent` | `find_parents` |
| Among the siblings after it | `find_next_sibling` | `find_next_siblings` |
| Among the siblings before it | `find_previous_sibling` | `find_previous_siblings` |
| Through the rest of the document | `find_next` | `find_all_next` |
| Through what comes before it | `find_previous` | `find_all_previous` |
| Among its direct children | `find_one_along` | `find_children` |

```blood
let .Some(second) = s.find(root, bsoup.Filter.any().with_attr("data-price", "3")) else { return }
assert s.find_parent(second, bsoup.Filter.tag("ul")) != .None
assert s.find_previous_siblings(second, bsoup.Filter.tag("li")).len() == 1
if s.find_previous(second, bsoup.Filter.tag("h2")) is .Some(h) { assert s.text(h) == "Fruit" }
if s.find_next(second, bsoup.Filter.tag("li")) is .Some(n) { assert s.text(n) == "Plum" }
```

Searches that go backwards give the nearest first.

`find_along(n, axis, filter, limit)` is the call behind all of these. It stops after `limit` matches,
or takes them all when `limit` is 0. `find_one_along(n, axis, filter)` gives the first as an `Option`.

```blood
assert s.find_along(root, .Descendants, bsoup.Filter.tag("li"), 2).len() == 2
assert s.find_one_along(root, .Children, bsoup.Filter.tag("li")) == .None
```

`filter.matches(s, n)` asks about one node, and `find_all_tags` and `find_tag` are short for a filter on
the name.
