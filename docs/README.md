# Introduction

bsoup is Beautiful Soup for Blood: give it HTML, however broken, and get back a tree that you can
search, edit and print.

It is a port of [Beautiful Soup 4](https://www.crummy.com/software/BeautifulSoup/) and its CSS engine,
[Soup Sieve](https://github.com/facelessuser/soupsieve), and aims to give the same answers as they do.
You can try it in your browser on the [landing page](https://bsoup.dallasng.me/).

## A first look

```blood
let s = bsoup.Soup.parse("""
<h1>Menu</h1>
<ul><li><a href=/leek>Leek soup</a><li class=new>Pea soup</ul>
""")?

assert s.query_text("h1")? == ["Menu"]
assert s.query_attr("a", "href")? == ["/leek"]

if s.query_one("li.new")? is .Some(dish) {
    assert s.text(dish) == "Pea soup"
    s.set_attr(dish, "class", "seen")
    assert s.to_html(dish) == "<li class=\"seen\">Pea soup</li>"
}
```

Neither `<li>` was closed, and the page still reads.

## Where to start

| You | Read |
| --- | --- |
| Are new to bsoup | [Getting started](getting-started.md), then the [tutorial](tutorial.md) and [How bsoup works](guide.md) |
| Know Beautiful Soup | [Coming from Python](from-python.md) |
| Work with a coding agent | [Use bsoup with a coding agent](agents.md) |
| Have a job to do | [Recipes](recipes.md) and [Reading a page from the web](fetching.md) |
| Are stuck | [Troubleshooting](troubleshooting.md) |
| Feed pages to a model | [Prepare web pages for a model](pages-for-models.md) |
| Want to look up a call | The [reference](https://bsoup.dallasng.me/docs/api-parse/), or `blood map bsoup --docs` in your project |

## What it isn't

- **It doesn't fetch pages.** It has no capabilities, so it can't use the network or read a file. You
  get the page, and give bsoup the text or the bytes. Blood's `http` package, `curl` or a browser can
  get it: [pick a way to fetch](fetching.md#pick-a-way-to-fetch).
- **It doesn't run JavaScript.** A page that builds itself in the browser is mostly empty to bsoup.
- **It isn't a sanitiser.** Removing `<script>` doesn't make HTML safe to show. See
  [Security](../SECURITY.md).
- **It isn't a browser.** It reads HTML as Python's `html.parser` does, so a few broken pages read
  differently from what a browser shows.
- **It doesn't repair XML.** It [reads feeds, sitemaps and other XML](parsing.md#parse-xml), but fails where
  they aren't well-formed.

## Status

bsoup is young and its API may still change. [Differences](from-python.md#differences) lists what
it leaves out or does differently from Beautiful Soup, and the [changelog](../CHANGELOG.md) says what
changed.
