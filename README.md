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
Add bsoup (Beautiful Soup for Blood) to this project with `blood pkg add github:Dallas-Ng/bsoup@v0.1.0`. Before you write code with it, read https://raw.githubusercontent.com/Dallas-Ng/bsoup/v0.1.0/skills/bsoup/SKILL.md
```

## Use

```blood
namespace app

pub fn main() needs { std.sys.Stdio } fails { std.sys.IoError, bsoup.ParseError, bsoup.SelectorError } {
    let s = bsoup.Soup.parse("<p class=intro>Hello <a href=/docs>the docs</a><p>Bye")?

    for a in s.query("p.intro > a[href]")? {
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
- [Testing](docs/testing.md): how it is compared with Beautiful Soup, and how to run that yourself
- [Benchmarks](docs/benchmarks.md): every figure, how it was measured, and what it doesn't show

## Benchmarks

Moving a program from Beautiful Soup to `bsoup`, with the same calls and the same answers. Milliseconds
for each step, smaller is better. [How it was measured](docs/benchmarks.md), and what it doesn't show.

<!-- figures: written by tools/publish_bench.py -->
Wikipedia's article on World War II, 2.1 MB and 32,640 nodes:

| Step | bsoup | Beautiful Soup, `html.parser` | Beautiful Soup, `lxml` | bsoup against `html.parser` |
| --- | ---: | ---: | ---: | ---: |
| `parse` | 5.8 | 184 | 135* | 32x faster |
| `find_all` | 0.16 | 1.9 | 1.9 | 12x faster |
| `find_regex` | 0.25 | 8.5 | 8.3 | 34x faster |
| `select` | 0.34 | 23.1 | 22.9 | 68x faster |
| `links` | 0.55 | 15.2 | 14.9 | 28x faster |
| `text` | 0.20 | 2.7 | 2.6* | 13x faster |
| `print` | 2.6 | 95.0 | 93.8* | 37x faster |
| `prettify` | 3.1 | 107 | 107* | 35x faster |
| Memory to parse it, MB | 16 | 66 | 68 | 4.0x less |

The same page in other libraries:

| Library | Written in | `parse` | `find_all` | `select` | `links` | `text` | `print` | Memory, MB | Largest spread |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| bsoup | Blood | 5.8 | 0.16 | 0.34 | 0.55 | 0.20 | 2.6 | 16 | 5% |
| Beautiful Soup, `html.parser` | Python | 184 | 1.9 | 23.1 | 15.2 | 2.7 | 95.0 | 66 | 3% |
| Beautiful Soup, `lxml` | Python and C | 135* | 1.9 | 22.9 | 14.9 | 2.6* | 93.8* | 68 | 3% |
| lxml | C, from Python | 18.6* | 1.2 | 3.0 | 9.4* | 0.46* | 13.7* | 50 | 9% |
| selectolax (lexbor) | C, from Python | 6.2* | 0.45 | 0.45 | 2.3* | 0.47* | 5.0* | 50 | 8% |
| scraper (html5ever) | Rust | 15.4* | 0.12 | 0.24 | 0.52* | 0.18* | 2.2* | 18 | 6% |
| goquery | Go | 17.5* | 0.20 | 0.57 | 0.52* | 0.20* | 3.7* | 25 | 8% |
| jsoup | Java | 8.3 | 0.47 | 0.94 | 1.2* | 0.74* | 11.0* | 86 | 37% |
| cheerio (parse5) | JavaScript | 55.4* | 1.7 | 1.9 | 3.6* | 2.0* | 9.4* | 198 | 16% |
| cheerio (htmlparser2) | JavaScript | 21.3 | 1.5 | 1.8 | 3.3* | 1.4* | 11.5* | 112 | 20% |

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
