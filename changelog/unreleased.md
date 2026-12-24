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
- Parsing, printing, collecting text and most searches are faster, with the same answers and no more memory.
  On the pages of [the benchmark](https://bsoup.dallasng.me/docs/benchmarks/), parsing is about 1.4 times as
  fast as before, printing 1.6 times, `prettify` 1.2 times, collecting text 1.3 to 1.7 times, and jobs made
  of many small searches 1.4 to 1.8 times.

## Fixed

- A page whose first attribute had a name made up for the purpose could crash the parser. It now reads such a
  name like any other.
