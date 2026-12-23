# Security

`bsoup` reads pages from strangers, so please report anything that a page or a selector can do to a
program that uses it: a crash, a hang, time that grows much faster than the page, or memory that does.
A result that differs from Beautiful Soup's in a way that could let unwanted markup through counts too.

Report it privately through
[GitHub's security advisories](https://github.com/Dallas-Ng/bsoup/security/advisories/new), with the
smallest page that shows it. Please don't open a public issue. Only the latest release gets fixes.

## What it does and doesn't do

- It has no capabilities, so it can't read files or use the network.
- **It isn't a sanitiser.** Removing `<script>` doesn't make a page safe to show to other people: there
  are many other ways to run code from HTML. The same is true of Beautiful Soup.
- A page may use memory in proportion to its size. Limit what you download, to 4 GB at the very most.
- **`prettify` can write far more than the page.** It indents each tag by its depth, as Python does, so
  a 60 KB page of 20,000 nested tags becomes 400 MB. Use `to_html` on pages from strangers.
- Put text you don't control through `bsoup.Selector.escape` before it goes into a selector. Limit the
  time and memory you give to selectors that strangers write: a long one can need several bytes for
  each of its parts and each tag of the page.
- Blood itself is early pre-alpha. See
  [its own security policy](https://github.com/anomalyco/blood/blob/HEAD/.github/SECURITY.md).
