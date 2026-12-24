# Changelog

## Unreleased

- A [documentation site](https://bsoup.dallasng.me/docs/) with search and explained terms. It has new pages
  on parsing, moving around, selectors, filters, editing, printing, errors, recipes, coding agents and
  preparing pages for a model, and says which tool to fetch a page with.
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
