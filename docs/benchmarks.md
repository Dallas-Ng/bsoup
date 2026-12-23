# Benchmarks

## The question

If you move a program from Beautiful Soup to `bsoup`, keep the same calls and get the same answers, how
much less time does it take? That is what `bsoup` is for, so Python's Beautiful Soup is what it is
measured against.

The second question is where that leaves it among the HTML libraries people use in other languages.
Those do a different job, so read that table as a guide to scale, not as a race with one winner.

## Results

<!-- figures: written by tools/publish_bench.py -->
| | |
| --- | --- |
| Machine | A laptop in everyday use. A run on a server is to replace these. |
| bsoup | be49f1d-dirty |
| Blood | blood 0.0.19 (#54f5e63e, store vintage #c0ae8ad1) |
| Python | 3.12.5, Clang 13.0.0 (clang-1300.0.29.30) |
| beautifulsoup4 | 4.15.0 |
| soupsieve | 4.1.6 |
| lxml | 6.2.1 |
| cssselect | 1.6.0 |
| selectolax | 1.0.2 |
| scraper | 0.29.0, rustc 1.99.1 (58cf8f9c3 2026-10-13) |
| goquery | 1.14.0, go version go1.27.5 darwin/arm64 |
| jsoup | 1.24.1, openjdk 27.0.1.1 2026-11-17 |
| cheerio | 1.2.0, Node v26.7.0 |
| Runs of each library | 3 |
| Python's garbage collector | on |

Everything below is in milliseconds. `*`: another answer than Beautiful Soup's, from another tree or other rules for text.

### Wikipedia's article on World War II, 2.1 MB and 32,640 nodes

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

Against other libraries:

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

### The generated page, 50.0 MB and 2,572,001 nodes

| Step | bsoup | Beautiful Soup, `html.parser` | Beautiful Soup, `lxml` | bsoup against `html.parser` |
| --- | ---: | ---: | ---: | ---: |
| `parse` | 216 | 180,862 | 9,093* | 836x faster |
| `find_all` | 10.4 | 162 | 159 | 16x faster |
| `find_regex` | 21.0 | 482 | 471 | 23x faster |
| `select` | 27.4 | 818 | 824 | 30x faster |
| `select_hard` | 26.4 | 926 | 699 | 35x faster |
| `links` | 32.6 | 597 | 591* | 18x faster |
| `cards` | 26.2 | 988 | 949* | 38x faster |
| `tables` | 33.1 | 1,162 | 1,148* | 35x faster |
| `comments` | 52.3 | 1,672 | 1,705 | 32x faster |
| `text` | 18.1 | 244 | 236* | 13x faster |
| `print` | 90.3 | 4,772 | 4,703* | 53x faster |
| `prettify` | 125 | 5,560 | 5,529* | 45x faster |
| Memory to parse it, MB | 547 | 1,827 | 1,768 | 3.3x less |

Against other libraries:

| Library | Written in | `parse` | `find_all` | `select` | `select_hard` | `links` | `text` | `print` | Memory, MB | Largest spread |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| bsoup | Blood | 216 | 10.4 | 27.4 | 26.4 | 32.6 | 18.1 | 90.3 | 547 | 6% |
| Beautiful Soup, `html.parser` | Python | 180,862 | 162 | 818 | 926 | 597 | 244 | 4,772 | 1,827 | 4% |
| Beautiful Soup, `lxml` | Python and C | 9,093* | 159 | 824 | 699 | 591* | 236* | 4,703* | 1,768 | 2% |
| lxml | C, from Python | 554* | 69.6 | 9,119 | - | 313* | 34.6* | 371* | 735 | 5% |
| selectolax (lexbor) | C, from Python | 257* | 33.7 | 31.4 | 31.6 | 77.8* | 47.5* | 129* | 852 | 4% |
| scraper (html5ever) | Rust | 579* | 8.6 | 11.1 | 13.6 | 16.1* | 17.6* | 64.8* | 540 | 4% |
| goquery | Go | 583* | 17.0 | 36.1 | - | 35.1* | 22.5* | 103* | 514 | 7% |
| jsoup | Java | 361* | 33.9 | 50.2 | 50.0 | 68.7* | 73.3* | 323* | 688 | 17% |
| cheerio (parse5) | JavaScript | 1,803* | 211 | 209 | 271 | 288* | 328* | 700* | 1,980 | 26% |
| cheerio (htmlparser2) | JavaScript | 802* | 119 | 130 | 145 | 186* | 146* | 529* | 951 | 1% |
<!-- /figures -->

**Don't quote the huge page's `parse`.** At every closing tag, Beautiful Soup 4.15.0 looks through a
list of all the `<br>`, `<img>` and `<input>` tags it has met so far
(`already_closed_empty_element`), so its time grows with the square of the page: 2 s for 4 MB of this
markup, 6 s for 8 MB and 20 s for 16 MB. `bsoup` keeps a count instead. That matters if you read pages
this big. On an ordinary page the gain is the one in the first table.

## What each step does

| Step | What is timed |
| --- | --- |
| `parse` | Text in memory to a finished tree |
| `find_all` | Every `<a>` |
| `find_regex` | Every `<a>` whose `href` matches `^https?://` |
| `select` | `div p > a[href]:not(.external)` |
| `select_hard` | `section:has(> h2[id]) p:nth-of-type(2n+1):not(.note, :empty)` |
| `links` | The address and text of every link |
| `cards` | The number, name, price and tags of every product that isn't sold out |
| `tables` | Every data table, as rows of cells |
| `comments` | Who wrote each comment, how deep it is, and what it says |
| `text` | All the text |
| `print` | The tree back to HTML |
| `prettify` | The tree to indented HTML |

A step that finds nothing on a page is left out. A dash means the library has no call for that step, or
doesn't take that selector.

## How it is kept fair

- **The answers are checked.** `bsoup` and Beautiful Soup with `html.parser` have to give the same
  number of nodes, matches and bytes at every step, and exactly the same text, HTML and indented HTML,
  or the script stops without printing a figure. [Testing](testing.md) says how the answers are compared
  on many more pages.
- **Each run is a new process,** and the library that goes first changes from run to run.
- **Everyone warms up** for two seconds on a small page, so Java and JavaScript are timed after their
  compilers have worked.
- **The figure is a median, not a best.** Each step is repeated until it has taken half a second, up to
  25 times. The table has the median of all the runs. "Largest spread" is the gap between a library's
  fastest and slowest run, for the step where that was widest.
- **Both compiled the same way.** `bsoup` is built with `--release --lto full --opt 3`, and the Rust
  library with its release profile, `lto = true` and one codegen unit.
- **Usual settings.** Python's garbage collector is on, as it is in your program. `--no-gc` turns it off.
  Every library is used as its own documentation shows, and in its current release.
- **One page is real.** The other is generated to be huge and varied, by
  [a script](../tools/bench_page.py) that anyone can read, and is the same every time.
- **Outside the clock:** reading the file, starting the process, freeing the last tree and checking the
  answer. `parse` for Beautiful Soup includes decoding the bytes, which is under 1% of it.
- **Memory** is the most a process used to read the page and parse it once. Java and JavaScript take
  more than they need while there is plenty.

## What it doesn't show

- **Not the same trees.** scraper, goquery, jsoup, selectolax and cheerio with parse5 follow the HTML5
  rules, which say in detail how to mend a page and cost time to follow. `bsoup` follows Python's
  `html.parser`, whose rules are simpler. Part of its lead in `parse` is that. If you need the tree a
  browser would build, use one of those.
- **Not the languages.** Python spends its time building an object for every node. This says how much a
  scraper gains, not how fast Blood or Python is.
- **Not your whole program.** Downloading a page often takes longer than parsing it in any of these.
- **One thread, two pages.** Other pages will give other ratios. Try yours.
- The author of `bsoup` wrote this benchmark. The programs are short so that you can check them:
  [Blood](../tools/bench/main.blood), [Python](../tools/bench.py) and [the others](../tools/bench/others).

## Run it

You need Blood 0.0.19 and Python. Node, Go, Rust and Java are optional: a library is left out when
its language isn't there.

```sh
python3 -m venv .venv
.venv/bin/pip install beautifulsoup4==4.15.0 soupsieve==4.1.6 lxml cssselect selectolax
curl -o world-war-ii.html 'https://en.wikipedia.org/w/index.php?title=World_War_II&oldid=1392914230'
.venv/bin/python tools/bench.py world-war-ii.html --save results.json
```

It prints the machine and every version, then the tables. `results.json` has each measurement, and
`python3 tools/publish_bench.py results.json` puts them in this page, the README and the landing page.
`--only lxml,jsoup` picks libraries, `--size 5` makes a smaller page, and `--runs 1` is quicker.

For figures you mean to publish, use a machine that is doing nothing else, with a fixed processor speed
if it lets you set one, and publish the whole output.
