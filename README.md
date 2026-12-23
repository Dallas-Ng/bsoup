# bsoup

Beautiful Soup for [Blood](https://github.com/anomalyco/blood). Give it HTML, however broken, and
get back a tree you can search, edit and print.

`bsoup` is a port of Python's [Beautiful Soup 4](https://www.crummy.com/software/BeautifulSoup/) and
its CSS selector engine, [Soup Sieve](https://github.com/facelessuser/soupsieve). It builds the same
tree from the same markup, because it follows the same rules for mending it, and it is compared with
the Python original on random documents. It is written only in Blood and asks for no capabilities, so
it can't touch your files or the network.

The [landing page](https://dallas-ng.github.io/bsoup/) has a live demo that runs in your browser.

This is an independent port, not made or endorsed by the authors of Beautiful Soup.

## Install

In a project (`blood new app` makes one):

```sh
blood pkg add github:Dallas-Ng/bsoup@v0.1.0
```

Needs Blood 0.0.19.

Or paste this into your coding agent:

```text
Add bsoup (Beautiful Soup for Blood) to this project with `blood pkg add github:Dallas-Ng/bsoup@v0.1.0`. Before you write code with it, read https://raw.githubusercontent.com/Dallas-Ng/bsoup/v0.1.0/skills/bsoup/SKILL.md
```

## Use

```blood
namespace app

pub fn main() needs { std.sys.Stdio } fails { std.sys.IoError, bsoup.ParseError, bsoup.SelectorError } {
    let s = bsoup.Soup.parse("<p class=intro>Hello <a href=/docs>the docs</a><p>Bye")?

    for a in s.select(s.root(), "p.intro > a[href]")? {
        std.sys.Stdio.write_out("${s.text(a)}: ${s.attr(a, "href") ?? ""}\n")?
    }
}
```

This prints `the docs: /docs`.

- [Getting started](docs/getting-started.md): a first program, step by step
- [Reading a page from the web](docs/fetching.md): downloading with Blood's `http`
- [Guide](docs/guide.md): parsing, searching, selectors, editing, printing and encodings
- [Coming from Python](docs/from-python.md): what each call is here, and what differs
- [For coding agents](skills/bsoup/SKILL.md): the API on one page, and the mistakes to avoid
- [Examples](examples): short programs, run with `blood run examples.links.main` in this repository

## The command

`cli/` holds a small command that prints the parts of a page that match a selector:

```sh
blood build --release bsoup.cli.main -o bsoup

./bsoup 'a[href]' page.html            # each match as HTML
./bsoup -a href 'nav a' < page.html    # one attribute
./bsoup -t h1 page.html                # text
```

## Benchmarks

Milliseconds for each step, on an Apple M3 Pro with Blood 0.0.19, Python 3.12.5 and Beautiful Soup
4.15.0. Each figure is the best of three rounds, and both sides have to give the same answers.

The English Wikipedia article on World War II (2.1 MB, 32,640 nodes):

| Step | bsoup | Python, `html.parser` | Python, `lxml` | Against `html.parser` |
| --- | ---: | ---: | ---: | ---: |
| Parse | 9.4 | 187 | 138 | 20x faster |
| `find_all("a")` | 0.2 | 2 | 2 | 11x faster |
| CSS select | 0.5 | 23 | 23 | 48x faster |
| Text | 0.3 | 3 | 3 | 11x faster |
| Print | 4.1 | 97 | 96 | 24x faster |
| Prettify | 5.4 | 111 | 109 | 21x faster |

A generated page of small rows (5.2 MB, 440,006 nodes):

| Step | bsoup | Python, `html.parser` | Python, `lxml` | Against `html.parser` |
| --- | ---: | ---: | ---: | ---: |
| Parse | 60.5 | 3,175 | 1,579 | 52x faster |
| `find_all("a")` | 2.3 | 29 | 28 | 13x faster |
| CSS select | 5.6 | 323 | 297 | 58x faster |
| Text | 1.9 | 39 | 36 | 20x faster |
| Print | 17.6 | 894 | 809 | 51x faster |
| Prettify | 23.6 | 1,206 | 968 | 51x faster |

The `lxml` column is Beautiful Soup with its lxml parser, which mends some markup differently, so its
answers aren't compared. [CONTRIBUTING.md](CONTRIBUTING.md#timing) says how to run this yourself.

## Status

Version 0.1.0. The API may still change. There is one parser, the equivalent of Python's
`html.parser`, so no XML mode, and multi-byte East Asian encodings aren't read yet.
[Coming from Python](docs/from-python.md#differences) lists every known difference.

To work on it, see [CONTRIBUTING.md](CONTRIBUTING.md). To report a vulnerability, see
[SECURITY.md](SECURITY.md).

## Licence

[MIT](LICENSE). It derives from Beautiful Soup, Soup Sieve and Python, whose notices are in
[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
