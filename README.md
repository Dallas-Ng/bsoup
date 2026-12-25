# bsoup

Beautiful Soup for [Blood](https://github.com/anomalyco/blood). Give it HTML, however broken, and get
back a tree you can search, edit and print. It reads XML too, such as RSS and Atom feeds.

- **The same answers as Python.** bsoup is a port of [Beautiful Soup 4](https://www.crummy.com/software/BeautifulSoup/)
  and its CSS engine, [Soup Sieve](https://github.com/facelessuser/soupsieve), and is
  [compared with them](docs/testing.md) on random, broken pages and on their own tests.
- **Fast.** It reads a page [over 100 times faster](#speed) than Beautiful Soup.
- **No capabilities.** It is written only in Blood, and can't touch your files or the network.

**[Try it in the playground](https://bsoup.dallasng.me/#playground)**, on a web page or your own HTML. It shows what comes back and how
fast, races bsoup against your browser, and writes the program for you.

## Speed

<!-- figures: written by tools/publish_bench.py -->
Time to read Wikipedia's article on World War II, 2.1 MB and 32,706 nodes. Shorter is better.

[![A bar for each library. bsoup takes 1.2 ms and Beautiful Soup takes 184 ms.](docs/images/benchmark-parse.svg)](docs/benchmarks.md#results)

Each bar is the median of 10 runs. bsoup and Beautiful Soup give exactly the same output. Most of the others
build the tree a browser would, which is more work.
<!-- /figures -->

[Benchmarks](docs/benchmarks.md) has searching, printing and memory too, how it is kept fair and what it
doesn't show. It also has [how XML compares](docs/benchmarks.md#xml): bsoup reads a 10 MB feed in 15 ms, and Beautiful
Soup in 4.1 seconds.

## Install

You need Blood 0.0.21, or [another version that works](docs/blood-versions.md). In a project (`blood new app`
makes one):

```sh
blood pkg add github:dallas-ng/bsoup@v0.3.0 --path pkg/bsoup
```

Or paste this into your coding agent:

```text
Add bsoup from https://github.com/dallas-ng/bsoup and read its skill.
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

The documentation is at [bsoup.dallasng.me/docs](https://bsoup.dallasng.me/docs/), and in this
repository:

| Page | Read it to |
| --- | --- |
| [Introduction](docs/README.md) | See what bsoup is, what it isn't, and where to start |
| [Getting started](docs/getting-started.md) | Write a first program, step by step |
| [Tutorial](docs/tutorial.md) | Build a scraper that follows pages, with tests |
| [Coming from Python](docs/from-python.md) | Find what a Beautiful Soup call is here, and what differs |
| [How bsoup works](docs/guide.md) | Learn the ideas, and find the page for parsing, selectors, editing and the rest |
| [CSS selectors](docs/css-selectors.md) | See the syntax that works |
| [Recipes](docs/recipes.md) | Read tables, links, metadata and more |
| [Reading a page from the web](docs/fetching.md) | Get a page with Blood's `http`, `curl` or a browser |
| [Test your scraper](docs/test-your-scraper.md) | Check your program on saved pages, without the network |
| [Troubleshooting](docs/troubleshooting.md) | Find out why a search finds nothing |
| [Use bsoup with a coding agent](docs/agents.md) | Set up your agent, and check its work |
| [Prepare web pages for a model](docs/pages-for-models.md) | Turn pages into text and chunks |
| [Skill for coding agents](pkg/bsoup/skills/bsoup/SKILL.md) | Get the API on one page, with the mistakes to avoid |
| [Examples](examples/README.md) | Copy a scraper, or run short programs |
| [How bsoup is tested](docs/testing.md) | See how the answers are checked, and check them yourself |
| [Benchmarks](docs/benchmarks.md) | See every figure, how it was measured, and what it doesn't show |

## Status

Version 0.3.0. The API may still change. HTML is read as Python's `html.parser` does, and
[XML](docs/parsing.md#parse-xml) as lxml does. XML that isn't well-formed is an error unless you ask for repairs.
[Differences](docs/from-python.md#differences) has the whole list.

- To change bsoup, see [CONTRIBUTING.md](CONTRIBUTING.md).
- To report a vulnerability, see [SECURITY.md](SECURITY.md).
- For what changed, see [CHANGELOG.md](CHANGELOG.md).

## Licence

[MIT](LICENSE). bsoup is an independent port, not made or endorsed by the authors of Beautiful Soup. It
derives from Beautiful Soup, Soup Sieve and Python, whose notices are in
[THIRD-PARTY-NOTICES.md](pkg/bsoup/THIRD-PARTY-NOTICES.md).
