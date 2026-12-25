# Security

## Report a problem

Report it privately through
[GitHub's security advisories](https://github.com/dallas-ng/bsoup/security/advisories/new), with the
smallest page or selector that shows it. Please don't open a public issue. Only the latest release gets
fixes.

bsoup reads pages from strangers, so these all count:

- A page or a selector that crashes or hangs the program.
- Time or memory that grows much faster than the page.
- A result that differs from Beautiful Soup's in a way that could let unwanted markup through.

## What bsoup does

- It has no capabilities, so it can't read files or use the network.
- Reading a page takes time and memory in proportion to its size. Over 1 GB fails with `ParseError`.
- In XML, it never replaces an entity that the document declares, and never loads another file.

## What is left to you

- **Don't use it as a sanitiser.** Removing `<script>` doesn't make a page safe to show to other people,
  because there are many other ways to run code from HTML. The same is true of Beautiful Soup.
- **Limit what you download.** A page may use memory in proportion to its size.
- **Print pages from strangers with `to_html`.** `prettify` indents each tag by its depth, as Python
  does, so a 60 KB page of 20,000 nested tags becomes 400 MB.
- **Escape what goes into a selector.** Put text you don't control through `bsoup.Selector.escape`.
- **Limit the time for selectors that strangers write.** A long one can look at every tag of the page for
  each of its parts.

Blood itself is early pre-alpha, and has
[its own security policy](https://github.com/anomalyco/blood/blob/HEAD/.github/SECURITY.md).
