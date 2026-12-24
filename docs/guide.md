# Guide

Every area of bsoup, with samples that are run as tests. Each sample continues from the ones above it.

- [Parse](#parse): [options](#keep-only-part-of-a-page), [bytes](#parse-bytes)
- [Look around](#look-around): [move](#move-between-nodes), [attributes](#read-attributes), [text](#read-text)
- [Search](#search): [CSS selectors](#css-selectors), [filters](#filters), [directions](#other-directions)
- [Edit](#edit): [make](#make-nodes), [place](#place-nodes), [remove](#remove-nodes),
  [for a long time](#edit-for-a-long-time)
- [Print](#print): [formatters](#formatters), [encodings](#print-bytes)
- [Errors](#errors)

`blood map bsoup --docs`, in a project that uses bsoup, lists every call.

## Parse

```blood
let s = bsoup.Soup.parse("<div><p class='big red' id=1>One <b>bold</b></p><p id=2>Two</p></div><!-- end -->")?
let root = s.root()
```

`Soup.parse` closes what was left open and accepts nearly anything. It refuses a malformed `<![...]>`
section, as Python does, and markup over 1 GB.

A tag ends at its own end tag, or when a tag around it ends. Unlike a browser, this parser doesn't know
that a new `<li>` or `<p>` ends the last one, so `<li>a<li>b` puts the second inside the first.

### Keep only part of a page

Pass a filter. This is faster on a big page.

```blood
let only = bsoup.ParseOptions { only: .Some(bsoup.Filter.tag("p")) }
let paragraphs = bsoup.Soup.parse_with("<h1>Hi</h1><p>One</p>", move only)?
assert paragraphs.to_html(paragraphs.root()) == "<p>One</p>"
```

When a tag repeats an attribute, the last value counts. `duplicate_attr: .Ignore` keeps the first.

### Parse bytes

A download is bytes. `from_bytes` works out the encoding from a byte order mark, then the document's
own claim, then UTF-8, then Windows-1252.

```blood
let r = bsoup.Soup.from_bytes(b"<meta charset=koi8-r><p>\xf0\xd2\xc9\xd7\xc5\xd4", bsoup.ByteOptions {})?
assert r.original_encoding() == .Some("koi8-r")
assert r.text(r.root()) == "\u{41f}\u{440}\u{438}\u{432}\u{435}\u{442}"
```

| In `ByteOptions` | What it does |
| --- | --- |
| `from_encoding` | Tries this encoding first |
| `exclude` | Doesn't try these |
| `smart_quotes_to` | Turns the curly quotes of Windows-1252 into `.Ascii`, or entities: `.Xml` or `.Html`. Parsing turns an entity back into its quote, so those two are for `decode_markup_with`, which only decodes |
| `parse` | The `ParseOptions` |

Shift JIS, EUC, ISO-2022, GB 18030, Big5 and the other encodings of East Asia work too:

```blood
let j = bsoup.Soup.from_bytes(b"<meta charset=shift_jis><p>\x93\xfa\x96{", bsoup.ByteOptions {})?
assert j.text(j.root()) == "\u{65e5}\u{672c}"
```

`s.contains_replacement_characters()` says whether something could not be decoded.

## Look around

### Move between nodes

| Call | Gives |
| --- | --- |
| `parent`, `first_child`, `last_child`, `next_sibling`, `previous_sibling` | One node or `None` |
| `next_element`, `previous_element` | The node before or after in the document, or `None` |
| `children`, `descendants`, `parents` | A `Vec` of nodes |

Text and comments are nodes too. `s.is_tag(n)` is the common test, and `s.kind(n)` says exactly what a
node is, such as `.Text`, `.Comment` or `.Script`.

### Read attributes

```blood
let p = s.select(root, "p")?[0]
assert s.name(p) == "p"
assert s.attr(p, "id") == .Some("1")
assert s.attr(p, "title") == .None
assert s.attr(p, "class") == .Some("big red")
assert s.attr_list(p, "class") == ["big", "red"]
```

`attrs` gives all of them, in the order of the page.

### Read text

```blood
assert s.text(p) == "One bold"
assert s.clean_text(p) == "One bold"
assert s.text_with(p, bsoup.TextOptions { separator: "|", strip: true }) == "One|bold"
```

| Call | Gives |
| --- | --- |
| `text` | All the text inside a node, run together |
| `clean_text` | The same, tidied: one space between strings, and none around them |
| `text_with` | The text with your own separator |
| `string` | The one string inside a tag, or `None` if there are several |
| `strings`, `stripped_strings` | Each string on its own |
| `text_of` | Only the kinds you name, such as comments |

`text` leaves out comments, and scripts unless you ask a `<script>` for its own.

## Search

### CSS selectors

| To look | Every match | The first |
| --- | --- | --- |
| Through the whole document | `s.query(css)?` | `s.query_one(css)?` |
| Inside a node | `s.select(n, css)?` | `s.select_one(n, css)?` |

```blood
let found = s.query("p:has(> b), p:nth-of-type(2)")?
assert found.len() == 2
assert s.select_one(root, "div p")? == .Some(p)
```

`query_text` and `query_attr` read what they find:

```blood
assert s.query_text("p")? == ["One bold", "Two"]
assert s.query_attr("p", "id")? == ["1", "2"]
```

To use a selector many times, compile it once. A compiled one also has `matches`, `closest` for the
nearest tag around a node, and `filter` for its direct children.

```blood
let bold = bsoup.Selector.compile("p > b")?
assert bold.select(s, root).len() == 1
assert !bold.matches(s, p)
```

Everything that Soup Sieve supports for HTML works, including `:is()`, `:not()`, `:has()`,
`:nth-child(2n of S)`, `:-soup-contains()`, `:lang()`, `:dir()` and the form states.

A pseudo-class of your own saves writing a long selector again. Its name starts with `:--`:

```blood
let custom: Vec<(str, str)> = [(":--big", "p.big, h1")]
let big = bsoup.Selector.compile_custom("div > :--big", Map.new(), custom)?
assert big.select(s, root).len() == 1
```

Put text you don't control through `bsoup.Selector.escape` before you build a selector from it.

### Filters

A `Filter` says what `find` and `find_all` look for.

```blood
assert s.find_all(root, bsoup.Filter.tag("p").with_class("red")).len() == 1
assert s.find_all(root, bsoup.Filter.any().having_attr("id")).len() == 2
assert s.find_all(root, bsoup.Filter.name_rule(bsoup.Rule.regex("^(b|p)$")?)).len() == 3
```

| Start with | Matches |
| --- | --- |
| `Filter.tag(name)`, `Filter.tags(names)` | Tags with this name, or one of these |
| `Filter.any()` | Every tag |
| `Filter.string(text)` | Text that is exactly this |
| `Filter.name_rule(rule)`, `Filter.string_rule(rule)` | Tags or text that pass a `Rule` |

| Then add | Also requires |
| --- | --- |
| `.with_id(id)`, `.with_class(class)` | This `id`, or this class among others |
| `.with_attr(name, value)`, `.having_attr(name)` | An attribute with this value, or with any |
| `.with_string(text)` | Exactly this text inside the tag |
| `.with_attr_rule(name, rule)`, `.with_string_rule(rule)` | An attribute or text that passes a `Rule` |

A `Rule` is one test: `Rule.regex(pattern)?`, `Rule.Exactly { text }`, `Rule.Present` or `Rule.Absent`.

For the plain case, `find_tag` and `find_all_tags` take a name. For a test that a filter can't express,
pass a function:

```blood
assert s.find_all_tags(root, "p").len() == 2
assert s.find_where(root, .Descendants, { d, n => d.kind(n) is .Comment }).len() == 1
```

### Other directions

`find` and `find_all` look inside a node. These start from it and go elsewhere:

| Direction | First | All |
| --- | --- | --- |
| Up | `find_parent` | `find_parents` |
| Along the siblings after it | `find_next_sibling` | `find_next_siblings` |
| Along the siblings before it | `find_previous_sibling` | `find_previous_siblings` |
| Through the rest of the document | `find_next` | `find_all_next` |
| Through what comes before it | `find_previous` | `find_all_previous` |
| Among its direct children | | `find_children` |

## Edit

```blood
let note = s.new_tag("i", [("class", "note")])
s.set_string(note, "new & improved")?
s.append(p, note)?
s.set_attr(p, "id", "first")
if s.find_tag(p, "b") is .Some(b) { s.unwrap(b)? }
assert s.to_html(p) == "<p class=\"big red\" id=\"first\">One bold<i class=\"note\">new &amp; improved</i></p>"
```

An edit that can't work, such as putting a tag inside itself, fails with `EditError` and changes nothing.

### Change a tag

| Call | What it does |
| --- | --- |
| `set_attr`, `set_attr_list`, `remove_attr` | Sets or removes an attribute |
| `set_name` | Renames the tag |
| `set_string` | Replaces everything inside it with text |

### Make nodes

| Call | Makes |
| --- | --- |
| `new_tag`, `new_string` | A tag or a piece of text, outside the tree until you place it |
| `copy_tree` | A copy of a node and everything inside it |
| `adopt` | A copy of a node from another `Soup` |

### Place nodes

| Call | Puts a node |
| --- | --- |
| `append`, `extend`, `append_text` | Last inside another |
| `insert` | Inside another, at an index |
| `insert_before`, `insert_after` | Next to another |
| `replace_with` | Where another was |
| `wrap` | Around another |

### Remove nodes

| Call | What it does |
| --- | --- |
| `extract` | Takes a node out, so that you can place it again |
| `decompose` | Takes a node out and destroys it |
| `clear` | Empties a tag |
| `unwrap` | Removes a tag and keeps what is inside it |

`smooth` joins the neighbouring pieces of text that edits can leave behind.

### Edit for a long time

A `Soup` keeps what edits take out, because you may still hold a `Node` for it. A program that goes on
editing one document can copy it to a new one now and then, and let the old one go. The nodes of the old
one mean nothing in the new one.

```blood
let fresh = bsoup.Soup.new()
let copy = fresh.adopt(s, root)
fresh.append(fresh.root(), copy)?
assert fresh.to_html(fresh.root()) == s.to_html(root)
```

## Print

| Call | Gives |
| --- | --- |
| `to_html` | The node as markup |
| `inner_html` | What is inside it, without its own tag |
| `prettify` | Indented markup, for people. It adds line breaks, so don't parse it again |
| `decode`, `decode_contents`, `prettify_with` | The same, with options |

### Formatters

A formatter decides which characters become entities, and how empty tags look.

```blood
let e = bsoup.Soup.parse("<p>caf\u{e9}<br>")?
assert e.to_html(e.root()) == "<p>caf\u{e9}<br/></p>"
assert e.decode(e.root(), bsoup.DecodeOptions { formatter: bsoup.Formatter.html5() }) == "<p>caf&eacute;<br></p>"
```

| Formatter | What it writes |
| --- | --- |
| `Formatter.minimal()` | Entities for `&`, `<` and `>`. This is the default |
| `Formatter.html()` | A named entity wherever there is one |
| `Formatter.html5()` | The same, with `<br>` in place of `<br/>` |
| `Formatter.raw()` | No entities, so it may not be valid HTML |

### Print bytes

`encode` writes a node in an encoding, with numeric references for characters that it lacks.

```blood
assert e.encode(e.root(), "latin-1", bsoup.DecodeOptions {})? == b"<p>caf\xe9<br/></p>"
```

## Errors

| Error | From | When |
| --- | --- | --- |
| `ParseError` | `parse`, `parse_with`, `from_bytes` | A malformed `<![...]>` section, or over 1 GB |
| `UnsupportedEncoding` | `from_bytes`, `encode` | An encoding that bsoup can't read or write, such as UTF-7 |
| `SelectorError` | `query*`, `select*`, `Selector.compile*` | A bad selector. It has the `reason`, and where: `at` |
| `EditError` | Most edits | An edit that can't work |
