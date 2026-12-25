# Errors

Each error that bsoup raises, which calls raise it, and how to pass it on or handle it with `try` and
`catch`.

| Error | From | When |
| --- | --- | --- |
| `bsoup.ParseError { at }` | `parse`, `parse_xml`, `parse_with`, `from_bytes` | A malformed `<![...]>` section, XML that isn't well-formed unless you ask for [repairs](parsing.md#xml-that-isnt-well-formed), or over 1 GB |
| `bsoup.UnsupportedEncoding { name }` | `from_bytes`, `decode_markup*`, `encode` | An encoding that bsoup can't read or write, such as UTF-7 |
| `bsoup.SelectorError { at, reason }` | `query*`, `select`, `select_one`, `Selector.compile*` | A bad selector |
| `bsoup.EditError` | `set_string`, and the calls that place, wrap or unwrap a node | An edit that can't work |
| `regex.Refused` | `Rule.regex` | A pattern that can't be compiled |

A search that finds nothing is not an error: it gives `None` or an empty `Vec`. `at` is a byte offset.

## Pass it on

`?` hands an error to the caller. The function names each one in `fails`:

```blood title="A function that can fail"
fn titles(html: str) -> Vec<str> fails { bsoup.ParseError, bsoup.SelectorError } {
    let s = bsoup.Soup.parse(html)?
    s.query_text("h2")?
}
```

In a `test` block you need no `fails`: a `?` that fails there fails the test.

## Handle it

`try` runs a block, and `catch` says what to do for each error. The `catch` has to cover every error
that the block can raise, or end with `_ => ?` to pass the others on.

```blood
let found = try {
    let s = bsoup.Soup.parse("<h2>Menu</h2>")?
    let n = s.query("h2 >")?.len()
    "$n headings"
} catch {
    bsoup.SelectorError { at, reason } => "bad selector: $reason at offset $at"
    bsoup.ParseError { at } => "can't parse past offset $at"
}
assert found == "bad selector: a combinator needs a selector on each side at offset 2"
```

[examples/select.blood](../examples/select.blood) handles a bad selector this way, and passes the rest
on.

## ParseError

Python's `html.parser` gives up on very little, and bsoup gives up where it does. XML is stricter: see
[XML that isn't well-formed](parsing.md#xml-that-isnt-well-formed).

```blood
let at = try {
    let _ = bsoup.Soup.parse("ab<![oops x]>")?
    0
} catch {
    bsoup.ParseError { at } => at
}
assert at == 2
```

`position` turns `at` into a line, counted from 1, and a column, counted from 0:

```blood
assert bsoup.ParseError { at: 5 }.position("<a>\n<b") == bsoup.Position { line: 2, column: 1 }
```

## UnsupportedEncoding

Raised for an encoding that Python can read and bsoup can't, such as UTF-7. See
[Encodings](parsing.md#encodings), and
[examples/bytes.blood](../examples/bytes.blood).

```blood
let e = bsoup.Soup.parse("<p>x</p>")?
let name = try {
    let _ = e.encode(e.root(), "utf-7", bsoup.DecodeOptions {})?
    ""
} catch {
    bsoup.UnsupportedEncoding { name } => name
}
assert name == "utf-7"
```

## SelectorError

Check a selector that someone else wrote before you rely on it: `Selector.compile` needs no document.
See [Bad selectors](css-selectors.md#bad-selectors).

## EditError

| Variant | Why |
| --- | --- |
| `NoParent` | The node is not in a tree, so there is no place beside it |
| `NotATag` | Only a tag or the document can hold other nodes |
| `Cycle` | The node would end up inside itself |
| `Decomposed` | `decompose` destroyed the node |

A failed edit changes nothing. See [Edits that can't work](editing.md#edits-that-cant-work).

## What stops the program

Indexing past the end of a `Vec` is not an error you can catch: it stops the program. Check a result
before you take `[0]` from it, or use `query_one`, `find` or `find_tag`.
