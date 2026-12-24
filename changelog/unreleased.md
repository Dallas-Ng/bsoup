# Unreleased

## Added

- A [documentation site](https://bsoup.dallasng.me/docs/) with search and explained terms. It has new pages
  on parsing, moving around, selectors, filters, editing, printing, errors, recipes, coding agents and
  preparing pages for a model, and says which tool to fetch a page with. A tutorial builds a whole scraper, and
  two more pages cover testing your own and what to check when a search finds nothing.
- [Blood versions](https://bsoup.dallasng.me/docs/blood-versions/) lists which versions of Blood bsoup works with. Each new one
  is tested within a day.

## Changed

- Copying an edited document to a new `Soup` with `adopt` and `append` now rebuilds the search lookup, so
  searches in the copy are as fast as after a parse, until something is put into it. Adding a new node at
  the end of a parsed document keeps them fast too.
