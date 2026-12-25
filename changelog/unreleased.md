# Unreleased

## Added

- A [playground](https://bsoup.dallasng.me/#playground) on the landing page. It searches a web page, a file or your own HTML
  with a CSS selector, times bsoup against your browser, and writes the same thing as a program in Blood
  and in Python.
- `block_text` gives the text of a page as a reader sees it: a line for each block, a tab between the cells of
  a row, and words left whole. See
  [Text block by block](https://bsoup.dallasng.me/docs/pages-for-models/#text-block-by-block).
- `table_rows` reads a table into rows of text. It fills in `colspan` and `rowspan`, keeps nested tables apart, and
  copes with missing `</td>` and `</tr>` tags. See
  [Read a table into rows](https://bsoup.dallasng.me/docs/recipes/#read-a-table-into-rows).
