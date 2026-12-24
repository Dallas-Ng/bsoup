# bsoup

Beautiful Soup for [Blood](https://github.com/anomalyco/blood). Give it HTML, however broken, and
get back a tree you can search, edit and print.

`bsoup` is a port of Python's [Beautiful Soup 4](https://www.crummy.com/software/BeautifulSoup/) and
its CSS selector engine, [Soup Sieve](https://github.com/facelessuser/soupsieve). It builds the same
tree from the same markup, because it follows the same rules for mending it, and it is compared with
the Python original on [100,000s of random documents](docs/testing.md). It is written only in Blood and asks for no capabilities, so
it can't touch your files or the network.

The [landing page](https://dallas-ng.github.io/bsoup/) runs `bsoup` in your browser, on itself or on a page you choose.

This is an independent port, not made or endorsed by the authors of Beautiful Soup.

## Install

In a project (`blood new app` makes one):

```sh
blood pkg add github:Dallas-Ng/bsoup@v0.1.0
```

Needs Blood 0.0.19.

Or paste this into your coding agent:

```text
Add bsoup from https://github.com/Dallas-Ng/bsoup and read its skill.
```

## Use

```blood
namespace app

pub fn main() needs { std.sys.Stdio } fails {
    std.sys.IoError, bsoup.ParseError, bsoup.SelectorError,
} {
    let page = "<p>Read <a href=/docs>the docs</a> first"
    let s = bsoup.Soup.parse(page)?

    for a in s.query("p > a[href]")? {
        let link = s.attr(a, "href") ?? ""
        std.sys.Stdio.write_out("${s.text(a)}: $link\n")?
    }
}
```

This prints `the docs: /docs`.

- [Getting started](docs/getting-started.md): a first program, step by step
- [Reading a page from the web](docs/fetching.md): downloading with Blood's `http`
- [Guide](docs/guide.md): parsing, searching, selectors, editing, printing and encodings
- [Coming from Python](docs/from-python.md): what each call is here, and what differs
- [For coding agents](skills/bsoup/SKILL.md): the API on one page, and the mistakes to avoid
- [Examples](examples): short programs to run, and [a scraper to copy](examples/scrape) that downloads a page and prints its table
- [Testing](docs/testing.md): how it is compared with Beautiful Soup, and how to run that yourself
- [Benchmarks](docs/benchmarks.md): every figure, how it was measured, and what it doesn't show

## Benchmarks

Moving a program from Beautiful Soup to `bsoup`, with the same calls and the same answers. Milliseconds
for each step, smaller is better. [How it was measured](docs/benchmarks.md), and what it doesn't show.

<!-- figures: written by tools/publish_bench.py -->
Wikipedia's article on World War II, 2.1 MB and 32,698 nodes:

| Step | bsoup | Beautiful Soup, `html.parser` | Beautiful Soup, `lxml` | bsoup against `html.parser` |
| --- | ---: | ---: | ---: | ---: |
| `parse` | 1.4 | 184 | 134* | 135x faster |
| `find_all` | 0.002 | 1.8 | 1.8 | 815x faster |
| `find_regex` | 0.080 | 8.4 | 8.2 | 105x faster |
| `select` | 0.020 | 22.7 | 22.6 | 1,137x faster |
| `links` | 0.21 | 15.0 | 14.8 | 71x faster |
| `text` | 0.076 | 2.6 | 2.6* | 34x faster |
| `print` | 0.87 | 95.0 | 94.3* | 109x faster |
| `prettify` | 0.97 | 107 | 107* | 110x faster |
| Memory to parse it, MB | 9 | 66 | 69 | 7.2x less |

The same page in other libraries:

| Library | Written in | `parse` | `find_all` | `select` | `links` | `text` | `print` | Memory, MB | Largest spread |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| bsoup | Blood | 1.4 | 0.002 | 0.020 | 0.21 | 0.076 | 0.87 | 9 | 2% |
| Beautiful Soup, `html.parser` | Python | 184 | 1.8 | 22.7 | 15.0 | 2.6 | 95.0 | 66 | 5% |
| Beautiful Soup, `lxml` | Python and C | 134* | 1.8 | 22.6 | 14.8 | 2.6* | 94.3* | 69 | 5% |
| lxml | C, from Python | 16.0* | 1.2 | 2.5 | 7.4* | 0.40* | 11.2* | 51 | 20% |
| selectolax (lexbor) | C, from Python | 6.0* | 0.44 | 0.44 | 2.3* | 0.47* | 5.0* | 50 | 7% |
| scraper (html5ever) | Rust | 15.0* | 0.12 | 0.23 | 0.49* | 0.18* | 2.3* | 18 | 9% |
| goquery | Go | 17.6* | 0.20 | 0.57 | 0.53* | 0.21* | 3.7* | 25 | 16% |
| jsoup | Java | 8.2 | 0.44 | 0.93 | 1.2* | 0.72* | 7.7* | 86 | 51% |
| cheerio (parse5) | JavaScript | 55.5* | 1.7 | 1.9 | 3.6* | 1.9* | 9.3* | 198 | 9% |
| cheerio (htmlparser2) | JavaScript | 21.4 | 1.5 | 1.8 | 3.3* | 1.4* | 11.4* | 112 | 6% |

`*`: another answer than Beautiful Soup's, from another tree or other rules for text.
<!-- /figures -->

## Tested against Beautiful Soup

A script makes up random, broken pages, gives each to Beautiful Soup and to `bsoup`, and compares the
answers exactly: 100,000 cases each for parsing, selectors, searches, edits and encodings.

```sh
.venv/bin/python tools/conformance.py
```

[Testing](docs/testing.md) says how to set it up, what it compares, and what it can't show.

## Status

Version 0.1.0. The API may still change. There is one parser, the equivalent of Python's
`html.parser`, so no XML mode, and multi-byte East Asian encodings aren't read yet.
[Coming from Python](docs/from-python.md#differences) lists every known difference.

To work on it, see [CONTRIBUTING.md](CONTRIBUTING.md). To report a vulnerability, see
[SECURITY.md](SECURITY.md).

## Licence

[MIT](LICENSE). It derives from Beautiful Soup, Soup Sieve and Python, whose notices are in
[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
