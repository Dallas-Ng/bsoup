# Changelog

## Unreleased

- A [documentation site](https://bsoup.dallasng.me/docs/) with search and explained terms. It has new pages
  on parsing, moving around, selectors, filters, editing, printing, errors, recipes, coding agents and
  preparing pages for a model, and says which tool to fetch a page with. A tutorial builds a whole scraper, and
  two more pages cover testing your own and what to check when a search finds nothing.

## 0.1.0 (2026-12-24)

The first version.

- Parsing with the rules of Python's `html.parser`, from text or from bytes in many encodings, those of
  East Asia too: Shift JIS, EUC-JP, ISO-2022-JP, GB2312, GBK, GB 18030, HZ, Big5, EUC-KR, CP949, Johab,
  ISO-2022-KR and their variants.
- Searching with filters, and with the CSS selectors that Soup Sieve supports. `Selector.compile_custom`
  takes pseudo-classes of your own, as Soup Sieve's `custom` does.
- Editing the tree, and printing it as HTML or indented, in any of those encodings.
- `ByteOptions.smart_quotes_to` turns curly quotes into ASCII or entities, as `UnicodeDammit` does.
  `decode_markup_with` takes it too, and gives the text before it is parsed.
- `query` and its relatives, which do in one call what Beautiful Soup takes a loop for.
- A skill for coding agents.
