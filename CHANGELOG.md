# Changelog

## Unreleased

- A [documentation site](https://bsoup.dallasng.me/docs/) with search and explained terms. It has new pages
  on parsing, moving around, selectors, filters, editing, printing, errors, recipes, coding agents and
  preparing pages for a model, and says which tool to fetch a page with. A tutorial builds a whole scraper, and
  two more pages cover testing your own and what to check when a search finds nothing.
- The package is now in `pkg/bsoup`, so installing it no longer brings the website, tools and the rest of
  the repository. Add `--path pkg/bsoup` to `blood pkg add`, or `path: "pkg/bsoup"` to its line in
  `package.blood`.
- Reading and writing the multi-byte encodings of East Asia: Shift JIS, EUC-JP, ISO-2022-JP, GB2312, GBK,
  GB 18030, HZ, Big5, EUC-KR, CP949, Johab, ISO-2022-KR and their variants.
- `Selector.compile_custom` takes pseudo-classes of your own, as Soup Sieve's `custom` does.
- `ByteOptions.smart_quotes_to` turns curly quotes into ASCII or entities, as `UnicodeDammit` does. The new
  `decode_markup_with` takes it too, and gives the text before it is parsed.
- `encode` refuses `x-sjis`, a name that Python only reads.
- `:in-range` and `:out-of-range` no longer match an input inside a `<datalist>`.
- A decomposed tag, or one named `""` or `[document]`, prints its own name, not the start of the page.
- `contains_replacement_characters` is true for a page of no bytes, as in Python.
- `:nth-child()` and its relatives refuse numbers of more than 4,300 digits, as Soup Sieve does.

## 0.1.0 (2026-12-24)

The first version.

- Parsing with the rules of Python's `html.parser`, from text or from bytes in many encodings.
- Searching with filters, and with the CSS selectors that Soup Sieve supports.
- Editing the tree, and printing it as HTML or indented.
- `query` and its relatives, which do in one call what Beautiful Soup takes a loop for.
- A skill for coding agents.
