# Unreleased

## Added

- `Soup.parse_xml` reads RSS and Atom feeds, sitemaps and other well-formed XML, as `BeautifulSoup(markup, "xml")`
  does: names keep their case, CDATA is text, and no tag has HTML's rules. `ParseOptions { xml: true }` does the
  same for `parse_with` and `from_bytes`. `namespace` and `attr_namespace` give the namespace of a tag and an
  attribute, and `is_xml` says how a document was read. See
  [Parse XML](https://bsoup.dallasng.me/docs/parsing/#parse-xml).
- `ParseOptions.repair` reads XML that isn't well-formed the way lxml repairs it, instead of failing.
- Selectors on XML mind the case, and take namespaces: `query("dc|creator")` and `query("[xlink|href]")`.
- `new_tag_in_namespace` and `set_attr_in_namespace` make tags and attributes in a namespace of XML.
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
