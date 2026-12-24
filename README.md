# bsoup

Beautiful Soup for [Blood](https://github.com/anomalyco/blood). Give it HTML, however broken, and get
back a tree you can search, edit and print.

- **The same answers as Python.** bsoup is a port of [Beautiful Soup 4](https://www.crummy.com/software/BeautifulSoup/)
  and its CSS engine, [Soup Sieve](https://github.com/facelessuser/soupsieve), and is
  [compared with them](docs/testing.md) on random, broken pages.
- **Fast.** It reads a 2 MB page in 1.4 ms, [135 times faster](#speed) than Beautiful Soup.
- **No capabilities.** It is written only in Blood, and can't touch your files or the network.

Try it in your browser on the [landing page](https://dallas-ng.github.io/bsoup/).

## Install

You need Blood 0.0.21. In a project (`blood new app` makes one):

```sh
blood pkg add github:Dallas-Ng/bsoup@v0.1.0
```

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

## Documentation

| Page | Read it to |
| --- | --- |
| [Getting started](docs/getting-started.md) | Write a first program, step by step |
| [Guide](docs/guide.md) | Look up parsing, searching, selectors, editing, printing or encodings |
| [Reading a page from the web](docs/fetching.md) | Download a page with Blood's `http` |
| [Coming from Python](docs/from-python.md) | Find what a Beautiful Soup call is here, and what differs |
| [Skill for coding agents](skills/bsoup/SKILL.md) | Get the API on one page, with the mistakes to avoid |
| [Examples](examples/README.md) | Copy a scraper, or run short programs |
| [Testing](docs/testing.md) | See how the answers are checked, and check them yourself |
| [Benchmarks](docs/benchmarks.md) | See every figure, how it was measured, and what it doesn't show |

## Speed

Milliseconds for each step, and memory to parse the page. Smaller is better.

<!-- figures: written by tools/publish_bench.py -->
Wikipedia's article on World War II, 2.1 MB and 32,698 nodes:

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

[Benchmarks](docs/benchmarks.md) says what each step does, how it is kept fair and what it doesn't show.

## Status

Version 0.1.0. The API may still change. There is one parser, the equivalent of Python's
`html.parser`, so there is no XML mode, and multi-byte East Asian encodings can't be read yet.
[Differences](docs/from-python.md#differences) has the whole list.

- To change bsoup, see [CONTRIBUTING.md](CONTRIBUTING.md).
- To report a vulnerability, see [SECURITY.md](SECURITY.md).
- For what changed, see [CHANGELOG.md](CHANGELOG.md).

## Licence

[MIT](LICENSE). bsoup is an independent port, not made or endorsed by the authors of Beautiful Soup. It
derives from Beautiful Soup, Soup Sieve and Python, whose notices are in
[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
