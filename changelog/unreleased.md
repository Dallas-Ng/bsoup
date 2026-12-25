# Unreleased

## Added

- `Soup.parse_xml` reads RSS and Atom feeds, sitemaps and other well-formed XML, as `BeautifulSoup(markup, "xml")`
  does: names keep their case, CDATA is text, and no tag has HTML's rules. `ParseOptions { format: .Xml }` does
  the same for `parse_with`, and `ByteOptions.xml()` for `from_bytes`. `namespace` and `attr_namespace` give the
  namespace of a tag and an attribute, and `is_xml` says how a document was read. See
  [Parse XML](https://bsoup.dallasng.me/docs/parsing/#parse-xml).
- `ParseOptions { format: .RepairedXml }` reads XML that isn't well-formed the way lxml repairs it, instead of failing.
- Selectors on XML mind the case, and take namespaces: `query("dc|creator")` and `query("[xlink|href]")`.
- `ParseError.position` says on which line and in which column the markup can't be read.
- `new_tag_in_namespace` and `set_attr_in_namespace` make tags and attributes in a namespace of XML.
- [Benchmarks for XML](https://bsoup.dallasng.me/docs/benchmarks/#xml), against Beautiful Soup and ten other libraries.
- A [playground](https://bsoup.dallasng.me/#playground) on the landing page. It searches a web page, a file or your own HTML
  with a CSS selector, times bsoup against your browser, and writes the same thing as a program in Blood
  and in Python.
- `block_text` gives the text of a page as a reader sees it: a line for each block, a tab between the cells of
  a row, and words left whole. See
  [Text block by block](https://bsoup.dallasng.me/docs/pages-for-models/#text-block-by-block).
- `table_rows` reads a table into rows of text. It fills in `colspan` and `rowspan`, keeps nested tables apart, and
  copes with missing `</td>` and `</tr>` tags. See
  [Read a table into rows](https://bsoup.dallasng.me/docs/recipes/#read-a-table-into-rows).

## Changed

- `find_tag` is faster, since it no longer makes a `Filter`. So is `text` on a document with long strings.
