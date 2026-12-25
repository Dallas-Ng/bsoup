# Benchmarks

How much time does a program save by moving from Beautiful Soup to bsoup, with the same calls and the same
answers? That is what this measures.

Popular HTML libraries in other languages are timed too. Most of them do a different job, so read those
figures as a guide to scale, not as a race.

- [Results](#results)
- [What each step does](#what-each-step-does)
- [What it doesn't show](#what-it-doesnt-show)
- [How it is kept fair](#how-it-is-kept-fair)
- [Every attempt](#every-attempt)
- [What it ran on](#what-it-ran-on)
- [Run it](#run-it)
- [XML](#xml)

## Results

<!-- figures: written by tools/publish_bench.py -->
Every time is in milliseconds, the median of 10 runs. Lower is better.

- **Wikipedia** is its article on World War II, 2.1 MB and 32,706 nodes.
- **The generated page** is 50.0 MB and 2,572,001 nodes.
- `*` marks a different answer from Beautiful Soup's, because the library builds another tree or has other
  rules for text.
- `-` means that the library has no call for the step, or doesn't take that selector.
- "Largest spread" is the gap between a library's fastest and slowest run, for the step where that was widest.

### Wikipedia: bsoup and Beautiful Soup

![A row for each step, with how long bsoup and Beautiful Soup take. The table below has the same figures.](images/benchmark-real-steps.svg)

<details>
<summary>The same figures as a table, with Beautiful Soup on lxml too</summary>

| Step | bsoup | Beautiful Soup, `html.parser` | Beautiful Soup, `lxml` | bsoup against `html.parser` |
| --- | ---: | ---: | ---: | ---: |
| `parse` | 1.2 | 184 | 137* | 154x faster |
| `find_all` | 0.003 | 1.9 | 1.9 | 735x faster |
| `find_regex` | 0.085 | 8.4 | 8.3 | 99x faster |
| `select` | 0.018 | 23.0 | 22.9 | 1,285x faster |
| `links` | 0.20 | 15.2 | 15.0 | 75x faster |
| `text` | 0.055 | 2.7 | 2.7* | 49x faster |
| `print` | 0.55 | 95.3 | 94.5* | 172x faster |
| `prettify` | 0.80 | 108 | 107* | 134x faster |
| Memory to parse it, MB | 9 | 66 | 68 | 7.1x less |

</details>

### Wikipedia: every library

![A panel for each step and one for memory, with each library's fastest, median and slowest. The table below has the medians.](images/benchmark-real.svg)

<details>
<summary>The medians as a table</summary>

| Library | Written in | `parse` | `find_all` | `select` | `links` | `text` | `print` | Memory, MB | Largest spread |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| bsoup | Blood | 1.2 | 0.003 | 0.018 | 0.20 | 0.055 | 0.55 | 9 | 3% |
| Beautiful Soup, `html.parser` | Python | 184 | 1.9 | 23.0 | 15.2 | 2.7 | 95.3 | 66 | 5% |
| Beautiful Soup, `lxml` | Python and C | 137* | 1.9 | 22.9 | 15.0 | 2.7* | 94.5* | 68 | 8% |
| lxml | C, from Python | 18.6* | 1.2 | 3.0 | 9.4* | 0.45* | 13.6* | 50 | 30% |
| selectolax (lexbor) | C, from Python | 6.1* | 0.44 | 0.45 | 2.3* | 0.47* | 5.0* | 50 | 39% |
| scraper (html5ever) | Rust | 15.4* | 0.12 | 0.24 | 0.52* | 0.18* | 2.3* | 18 | 7% |
| goquery | Go | 17.6* | 0.20 | 0.58 | 0.53* | 0.21* | 3.7* | 25 | 11% |
| jsoup | Java | 8.2 | 0.44 | 0.92 | 1.2* | 0.75* | 7.7* | 87 | 50% |
| cheerio (parse5) | JavaScript | 55.5* | 1.7 | 1.9 | 3.6* | 1.9* | 9.4* | 198 | 14% |
| cheerio (htmlparser2) | JavaScript | 21.4 | 1.5 | 1.8 | 3.3* | 1.4* | 11.5* | 112 | 6% |

</details>

### The generated page: bsoup and Beautiful Soup

![A row for each step, with how long bsoup and Beautiful Soup take. The table below has the same figures.](images/benchmark-generated-steps.svg)

<details>
<summary>The same figures as a table, with Beautiful Soup on lxml too</summary>

| Step | bsoup | Beautiful Soup, `html.parser` | Beautiful Soup, `lxml` | bsoup against `html.parser` |
| --- | ---: | ---: | ---: | ---: |
| `parse` | 49.3 | 181,822 | 9,163* | 3,690x faster |
| `find_all` | 0.053 | 162 | 159 | 3,048x faster |
| `find_regex` | 3.5 | 477 | 471 | 135x faster |
| `select` | 3.2 | 822 | 826 | 258x faster |
| `select_hard` | 0.79 | 921 | 697 | 1,167x faster |
| `links` | 7.9 | 599 | 599* | 76x faster |
| `cards` | 5.7 | 993 | 953* | 174x faster |
| `tables` | 7.6 | 1,156 | 1,135* | 151x faster |
| `comments` | 14.0 | 1,678 | 1,696 | 120x faster |
| `text` | 6.3 | 242 | 238* | 39x faster |
| `print` | 16.8 | 4,780 | 4,725* | 284x faster |
| `prettify` | 31.7 | 5,575 | 5,573* | 176x faster |
| Memory to parse it, MB | 212 | 1,828 | 1,764 | 8.6x less |

</details>

> [!IMPORTANT]
> Don't quote `parse` from this page. At every closing tag, Beautiful Soup 4.15.0 looks through a list of all
> the `<br>`, `<img>` and `<input>` tags it has met so far (`already_closed_empty_element`), so its time grows
> with the square of the page: 2 s for 4 MB of this markup, 6 s for 8 MB and 20 s for 16 MB. bsoup keeps a
> count instead. On an ordinary page, expect the gain in the first chart.

### The generated page: every library

![A panel for each step and one for memory, with each library's fastest, median and slowest. The table below has the medians.](images/benchmark-generated.svg)

<details>
<summary>The medians as a table</summary>

| Library | Written in | `parse` | `find_all` | `select` | `select_hard` | `links` | `text` | `print` | Memory, MB | Largest spread |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| bsoup | Blood | 49.3 | 0.053 | 3.2 | 0.79 | 7.9 | 6.3 | 16.8 | 212 | 10% |
| Beautiful Soup, `html.parser` | Python | 181,822 | 162 | 822 | 921 | 599 | 242 | 4,780 | 1,828 | 7% |
| Beautiful Soup, `lxml` | Python and C | 9,163* | 159 | 826 | 697 | 599* | 238* | 4,725* | 1,764 | 3% |
| lxml | C, from Python | 563* | 70.9 | 9,352 | - | 311* | 34.9* | 376* | 735 | 8% |
| selectolax (lexbor) | C, from Python | 257* | 33.7 | 31.5 | 31.7 | 77.8* | 46.6* | 132* | 852 | 5% |
| scraper (html5ever) | Rust | 582* | 8.5 | 11.2 | 13.6 | 16.0* | 17.6* | 64.4* | 541 | 4% |
| goquery | Go | 591* | 17.2 | 36.2 | - | 35.0* | 20.9* | 99.5* | 514 | 11% |
| jsoup | Java | 394* | 35.2 | 53.2 | 52.9 | 70.2* | 72.8* | 302* | 686 | 37% |
| cheerio (parse5) | JavaScript | 1,840* | 214 | 214 | 245 | 291* | 332* | 729* | 1,979 | 19% |
| cheerio (htmlparser2) | JavaScript | 804* | 119 | 130 | 145 | 185* | 147* | 530* | 951 | 7% |

</details>
<!-- /figures -->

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

A step that finds nothing on a page is left out. So is one that few libraries have a call for, when every
library is compared.

## What it doesn't show

- **Not the same trees.** scraper, goquery, jsoup, selectolax and cheerio with parse5 follow the HTML5
  rules for mending a page, which take longer than the simpler ones of Python's `html.parser` that bsoup
  follows. Part of its lead in `parse` is that. If you need the tree a browser would build, use one of those.
- **`find_all` by name is a look-up.** bsoup notes which tags have each name while it parses, so
  `find_all("a")` copies a list where the others walk the tree. The cost of the notes is in `parse`.
- **Not the languages.** Python spends its time building an object for every node. This says how much a
  scraper gains, not how fast Blood or Python is.
- **Not your whole program.** Downloading a page often takes longer than parsing it in any of these.
- **One thread, two pages.** Other pages will give other ratios. Try yours.
- **Not an outsider's view.** The author of bsoup wrote this benchmark. The programs are short so that you
  can check them: [Blood](../tools/bench/main.blood), [Python](../tools/bench.py) and
  [the others](../tools/bench/others).

## How it is kept fair

### The work is the same

- bsoup and Beautiful Soup with `html.parser` have to give the same number of nodes, matches and bytes at
  every step, and exactly the same text and HTML, or the script stops without printing a figure.
- One page is real. The other is made to be huge and varied by [a script](../tools/bench_page.py), and is
  the same every time.
- Every library is used as its own documentation shows. Python's garbage collector is on, as it is in your
  program. `--no-gc` turns it off.
- bsoup is built with `--release --lto full --opt 3`, and the Rust library with its release profile,
  `lto = true` and one codegen unit.

### The timing is the same

- Each run is a new process, and the library that goes first changes from run to run.
- Every library warms up for two seconds on a small page, so Java and JavaScript are timed after their
  compilers have worked.
- Each step is repeated until it has taken half a second, up to 25 times.
- Reading the file, starting the process, freeing the last tree and checking the answer aren't timed.
  `parse` for Beautiful Soup includes decoding the bytes, which is under 1% of it.
- Memory is the most that a process used to read the page and parse it once. Java and JavaScript take more
  than they need while there is plenty.

## Every attempt

The results above are medians, because a few slow attempts, mostly in Java, pull an average up. These tables
have the fastest, average and slowest of all the attempts.

[results.json](../tools/bench/results.json) has each one.

<!-- figures: written by tools/publish_bench.py -->

<details>
<summary>Wikipedia's article on World War II, 2.1 MB and 32,706 nodes</summary>

| Step | Library | Fastest | Average | Slowest | Attempts |
| --- | --- | ---: | ---: | ---: | ---: |
| `parse` | bsoup | 1.15 | 1.22 | 1.60 | 250 |
| `parse` | Beautiful Soup, `html.parser` | 183 | 184 | 188 | 30 |
| `parse` | Beautiful Soup, `lxml` | 135 | 136 | 139 | 40 |
| `parse` | lxml | 18.5 | 18.7 | 20.4 | 250 |
| `parse` | selectolax (lexbor) | 6.00 | 6.15 | 6.48 | 250 |
| `parse` | scraper (html5ever) | 15.2 | 15.5 | 16.2 | 250 |
| `parse` | goquery | 17.0 | 17.6 | 18.8 | 250 |
| `parse` | jsoup | 8.01 | 9.46 | 30.2 | 250 |
| `parse` | cheerio (parse5) | 52.3 | 57.0 | 66.0 | 90 |
| `parse` | cheerio (htmlparser2) | 19.0 | 21.1 | 26.8 | 240 |
| `find_all` | bsoup | 0.00242 | 0.00260 | 0.00746 | 250 |
| `find_all` | Beautiful Soup, `html.parser` | 1.82 | 1.89 | 2.36 | 250 |
| `find_all` | Beautiful Soup, `lxml` | 1.79 | 1.88 | 2.25 | 250 |
| `find_all` | lxml | 1.15 | 1.25 | 1.97 | 250 |
| `find_all` | selectolax (lexbor) | 0.427 | 0.489 | 1.30 | 250 |
| `find_all` | scraper (html5ever) | 0.117 | 0.121 | 0.151 | 250 |
| `find_all` | goquery | 0.192 | 0.217 | 0.640 | 250 |
| `find_all` | jsoup | 0.418 | 0.459 | 1.80 | 250 |
| `find_all` | cheerio (parse5) | 1.53 | 1.74 | 3.98 | 250 |
| `find_all` | cheerio (htmlparser2) | 1.42 | 1.51 | 3.46 | 250 |
| `find_regex` | bsoup | 0.0833 | 0.0868 | 0.106 | 250 |
| `find_regex` | Beautiful Soup, `html.parser` | 8.30 | 8.46 | 9.24 | 250 |
| `find_regex` | Beautiful Soup, `lxml` | 8.11 | 8.37 | 9.64 | 250 |
| `select` | bsoup | 0.0177 | 0.0182 | 0.0237 | 250 |
| `select` | Beautiful Soup, `html.parser` | 22.5 | 23.1 | 25.0 | 220 |
| `select` | Beautiful Soup, `lxml` | 22.3 | 23.0 | 24.8 | 221 |
| `select` | lxml | 2.96 | 3.06 | 3.85 | 250 |
| `select` | selectolax (lexbor) | 0.441 | 0.482 | 0.960 | 250 |
| `select` | scraper (html5ever) | 0.233 | 0.248 | 0.495 | 250 |
| `select` | goquery | 0.563 | 0.579 | 0.667 | 250 |
| `select` | jsoup | 0.873 | 1.04 | 2.53 | 250 |
| `select` | cheerio (parse5) | 1.79 | 1.96 | 3.51 | 250 |
| `select` | cheerio (htmlparser2) | 1.70 | 1.79 | 2.48 | 250 |
| `links` | bsoup | 0.195 | 0.207 | 0.284 | 250 |
| `links` | Beautiful Soup, `html.parser` | 14.9 | 15.3 | 17.0 | 250 |
| `links` | Beautiful Soup, `lxml` | 14.6 | 15.1 | 17.9 | 250 |
| `links` | lxml | 9.04 | 9.50 | 11.1 | 250 |
| `links` | selectolax (lexbor) | 2.29 | 2.42 | 3.30 | 250 |
| `links` | scraper (html5ever) | 0.517 | 0.531 | 0.611 | 250 |
| `links` | goquery | 0.502 | 0.597 | 1.25 | 250 |
| `links` | jsoup | 1.10 | 1.49 | 3.61 | 250 |
| `links` | cheerio (parse5) | 3.45 | 3.64 | 4.44 | 250 |
| `links` | cheerio (htmlparser2) | 3.25 | 3.33 | 3.65 | 250 |
| `text` | bsoup | 0.0533 | 0.0582 | 0.112 | 250 |
| `text` | Beautiful Soup, `html.parser` | 2.60 | 2.70 | 3.45 | 250 |
| `text` | Beautiful Soup, `lxml` | 2.56 | 2.71 | 3.60 | 250 |
| `text` | lxml | 0.406 | 0.483 | 1.02 | 250 |
| `text` | selectolax (lexbor) | 0.451 | 0.479 | 0.727 | 250 |
| `text` | scraper (html5ever) | 0.169 | 0.186 | 0.271 | 250 |
| `text` | goquery | 0.168 | 0.268 | 0.798 | 250 |
| `text` | jsoup | 0.685 | 0.762 | 1.98 | 250 |
| `text` | cheerio (parse5) | 1.74 | 2.09 | 3.72 | 250 |
| `text` | cheerio (htmlparser2) | 1.33 | 1.48 | 1.79 | 250 |
| `print` | bsoup | 0.548 | 0.572 | 0.866 | 250 |
| `print` | Beautiful Soup, `html.parser` | 94.0 | 95.3 | 96.8 | 60 |
| `print` | Beautiful Soup, `lxml` | 93.9 | 94.8 | 96.9 | 60 |
| `print` | lxml | 13.2 | 13.7 | 17.1 | 250 |
| `print` | selectolax (lexbor) | 4.96 | 5.09 | 5.94 | 250 |
| `print` | scraper (html5ever) | 2.25 | 2.29 | 2.48 | 250 |
| `print` | goquery | 3.51 | 3.71 | 4.36 | 250 |
| `print` | jsoup | 6.98 | 9.41 | 23.6 | 250 |
| `print` | cheerio (parse5) | 9.05 | 9.84 | 20.8 | 250 |
| `print` | cheerio (htmlparser2) | 11.0 | 11.6 | 13.0 | 250 |
| `prettify` | bsoup | 0.797 | 0.822 | 1.13 | 250 |
| `prettify` | Beautiful Soup, `html.parser` | 106 | 109 | 130 | 50 |
| `prettify` | Beautiful Soup, `lxml` | 106 | 107 | 111 | 50 |

</details>

<details>
<summary>The generated page, 50.0 MB and 2,572,001 nodes</summary>

| Step | Library | Fastest | Average | Slowest | Attempts |
| --- | --- | ---: | ---: | ---: | ---: |
| `parse` | bsoup | 48.2 | 50.1 | 58.5 | 102 |
| `parse` | Beautiful Soup, `html.parser` | 179,547 | 182,443 | 189,421 | 10 |
| `parse` | Beautiful Soup, `lxml` | 9,122 | 9,175 | 9,288 | 10 |
| `parse` | lxml | 551 | 562 | 573 | 10 |
| `parse` | selectolax (lexbor) | 253 | 258 | 265 | 20 |
| `parse` | scraper (html5ever) | 574 | 583 | 596 | 10 |
| `parse` | goquery | 584 | 595 | 613 | 10 |
| `parse` | jsoup | 349 | 385 | 425 | 20 |
| `parse` | cheerio (parse5) | 1,794 | 1,854 | 1,922 | 10 |
| `parse` | cheerio (htmlparser2) | 797 | 807 | 831 | 10 |
| `find_all` | bsoup | 0.0483 | 0.0529 | 0.0860 | 250 |
| `find_all` | Beautiful Soup, `html.parser` | 159 | 162 | 168 | 39 |
| `find_all` | Beautiful Soup, `lxml` | 156 | 159 | 162 | 40 |
| `find_all` | lxml | 68.8 | 70.9 | 76.9 | 78 |
| `find_all` | selectolax (lexbor) | 33.0 | 33.8 | 38.6 | 151 |
| `find_all` | scraper (html5ever) | 8.50 | 8.56 | 9.90 | 250 |
| `find_all` | goquery | 16.7 | 17.5 | 37.4 | 250 |
| `find_all` | jsoup | 33.1 | 37.4 | 72.3 | 139 |
| `find_all` | cheerio (parse5) | 209 | 215 | 229 | 30 |
| `find_all` | cheerio (htmlparser2) | 116 | 121 | 136 | 50 |
| `find_regex` | bsoup | 3.41 | 3.56 | 3.80 | 250 |
| `find_regex` | Beautiful Soup, `html.parser` | 472 | 477 | 488 | 20 |
| `find_regex` | Beautiful Soup, `lxml` | 465 | 470 | 477 | 20 |
| `select` | bsoup | 3.03 | 3.20 | 3.46 | 250 |
| `select` | Beautiful Soup, `html.parser` | 807 | 820 | 828 | 10 |
| `select` | Beautiful Soup, `lxml` | 817 | 827 | 841 | 10 |
| `select` | lxml | 8,941 | 9,288 | 9,580 | 10 |
| `select` | selectolax (lexbor) | 30.8 | 31.6 | 35.7 | 161 |
| `select` | scraper (html5ever) | 11.1 | 11.4 | 16.3 | 250 |
| `select` | goquery | 35.7 | 36.3 | 38.3 | 140 |
| `select` | jsoup | 50.2 | 55.7 | 93.9 | 93 |
| `select` | cheerio (parse5) | 208 | 221 | 288 | 30 |
| `select` | cheerio (htmlparser2) | 126 | 134 | 167 | 40 |
| `select_hard` | bsoup | 0.732 | 0.850 | 1.71 | 250 |
| `select_hard` | Beautiful Soup, `html.parser` | 911 | 926 | 959 | 10 |
| `select_hard` | Beautiful Soup, `lxml` | 691 | 697 | 701 | 10 |
| `select_hard` | selectolax (lexbor) | 30.8 | 31.8 | 36.4 | 162 |
| `select_hard` | scraper (html5ever) | 13.5 | 13.7 | 15.8 | 250 |
| `select_hard` | jsoup | 50.0 | 53.4 | 60.7 | 99 |
| `select_hard` | cheerio (parse5) | 234 | 254 | 315 | 26 |
| `select_hard` | cheerio (htmlparser2) | 140 | 149 | 209 | 39 |
| `links` | bsoup | 7.08 | 7.91 | 10.0 | 250 |
| `links` | Beautiful Soup, `html.parser` | 591 | 600 | 610 | 10 |
| `links` | Beautiful Soup, `lxml` | 586 | 598 | 604 | 10 |
| `links` | lxml | 302 | 312 | 327 | 20 |
| `links` | selectolax (lexbor) | 77.3 | 78.1 | 79.6 | 70 |
| `links` | scraper (html5ever) | 15.8 | 16.1 | 18.5 | 250 |
| `links` | goquery | 33.9 | 36.2 | 54.8 | 141 |
| `links` | jsoup | 59.5 | 75.2 | 125 | 70 |
| `links` | cheerio (parse5) | 286 | 292 | 302 | 20 |
| `links` | cheerio (htmlparser2) | 183 | 186 | 221 | 30 |
| `cards` | bsoup | 5.51 | 5.85 | 7.28 | 250 |
| `cards` | Beautiful Soup, `html.parser` | 972 | 991 | 1,004 | 10 |
| `cards` | Beautiful Soup, `lxml` | 945 | 953 | 960 | 10 |
| `tables` | bsoup | 7.56 | 7.71 | 8.42 | 250 |
| `tables` | Beautiful Soup, `html.parser` | 1,137 | 1,158 | 1,202 | 10 |
| `tables` | Beautiful Soup, `lxml` | 1,129 | 1,135 | 1,147 | 10 |
| `comments` | bsoup | 13.7 | 14.2 | 16.3 | 250 |
| `comments` | Beautiful Soup, `html.parser` | 1,656 | 1,679 | 1,726 | 10 |
| `comments` | Beautiful Soup, `lxml` | 1,688 | 1,697 | 1,709 | 10 |
| `text` | bsoup | 6.23 | 6.35 | 6.92 | 250 |
| `text` | Beautiful Soup, `html.parser` | 240 | 243 | 248 | 30 |
| `text` | Beautiful Soup, `lxml` | 236 | 239 | 246 | 30 |
| `text` | lxml | 33.6 | 34.9 | 38.5 | 150 |
| `text` | selectolax (lexbor) | 45.4 | 46.9 | 52.2 | 110 |
| `text` | scraper (html5ever) | 17.3 | 17.6 | 18.2 | 250 |
| `text` | goquery | 19.4 | 28.1 | 78.3 | 181 |
| `text` | jsoup | 63.2 | 72.6 | 89.8 | 74 |
| `text` | cheerio (parse5) | 298 | 329 | 388 | 20 |
| `text` | cheerio (htmlparser2) | 144 | 156 | 214 | 39 |
| `print` | bsoup | 16.6 | 17.1 | 20.7 | 250 |
| `print` | Beautiful Soup, `html.parser` | 4,681 | 4,796 | 4,930 | 10 |
| `print` | Beautiful Soup, `lxml` | 4,686 | 4,729 | 4,793 | 10 |
| `print` | lxml | 366 | 377 | 387 | 20 |
| `print` | selectolax (lexbor) | 127 | 135 | 146 | 40 |
| `print` | scraper (html5ever) | 62.9 | 64.7 | 80.8 | 80 |
| `print` | goquery | 96.5 | 101 | 107 | 55 |
| `print` | jsoup | 224 | 298 | 368 | 21 |
| `print` | cheerio (parse5) | 692 | 729 | 755 | 10 |
| `print` | cheerio (htmlparser2) | 529 | 533 | 546 | 10 |
| `prettify` | bsoup | 31.4 | 32.1 | 37.4 | 160 |
| `prettify` | Beautiful Soup, `html.parser` | 5,495 | 5,614 | 5,907 | 10 |
| `prettify` | Beautiful Soup, `lxml` | 5,538 | 5,594 | 5,692 | 10 |

</details>
<!-- /figures -->

## What it ran on

<!-- figures: written by tools/publish_bench.py -->
| | |
| --- | --- |
| Machine | A laptop, with its usual apps open. A run on a server is to replace these. |
| bsoup | v0.2.0-2-g6360bb6 |
| Blood | blood 0.0.21 (#6a1e4800, store vintage #84dcf744) |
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
| Runs of each library | 10 |
| Python's garbage collector | on |
<!-- /figures -->

## Run it

You need Blood 0.0.21 and Python. Node, Go, Rust and Java are optional: a library is left out when its
language isn't there.

```sh
python3 -m venv .venv
.venv/bin/pip install beautifulsoup4==4.15.0 soupsieve==4.1.6 lxml cssselect selectolax
curl -o world-war-ii.html 'https://en.wikipedia.org/w/index.php?title=World_War_II&oldid=1392914230'
.venv/bin/python tools/bench.py world-war-ii.html --runs 10 --save results.json
```

It prints the machine, every version and the tables. Ten runs take about two hours, much of it Beautiful
Soup on the huge page.

| Option | What it does |
| --- | --- |
| `--runs 1` | Makes this many runs, instead of 5 |
| `--size 5` | Makes the generated page this many MB, instead of 50. `0` leaves it out |
| `--only lxml,jsoup` | Times these, bsoup and Beautiful Soup. `--only ''` times only those two |
| `--save FILE` | Writes every attempt to a file |

To publish the figures, use a machine that is doing nothing else, with a fixed processor speed if it lets
you set one. Then this puts them in this page, the README and the landing page:

```sh
python3 tools/publish_bench.py results.json
```

## XML

`Soup.parse_xml` is timed against Beautiful Soup and popular XML libraries in other languages. bsoup and Beautiful
Soup have to give the same number of nodes and matches, and exactly the same text and XML, or the script stops.

<!-- xml figures: written by tools/bench_xml.py -->
Every time is in milliseconds, the median of 10 runs. Lower is better.

### RSS feed: bsoup and Beautiful Soup

10.0 MB and 414,946 nodes.

![A row for each step, with how long bsoup and Beautiful Soup take. The table below has the same figures.](images/benchmark-feed-steps.svg)

<details>
<summary>The same figures as a table</summary>

| Step | bsoup | Beautiful Soup, `xml` | bsoup against Beautiful Soup |
| --- | ---: | ---: | ---: |
| `parse` | 15.4 | 4,139 | 269x faster |
| `find_all` | 0.016 | 64.2 | 3,964x faster |
| `items` | 3.3 | 806 | 247x faster |
| `text` | 2.4 | 124 | 52x faster |
| `print` | 12.5 | 2,055 | 165x faster |
| Memory to parse it, MB | 52 | 306 | 5.9x less |

</details>

### RSS feed: every library

![A panel for each step and one for memory, with each library's fastest, median and slowest. The tables below have the first two.](images/benchmark-feed.svg)

<details>
<summary>The medians as a table</summary>

| Library | Written in | `parse` | `find_all` | `items` | `text` | `print` | Memory, MB | `parse` against bsoup's |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| bsoup | Blood | 15.4 | 0.016 | 3.3 | 2.4 | 12.5 | 52 |  |
| pugixml | C++ | 25.2* | 2.7 | 5.2 | 14.3* | 14.5* | 53 | 1.6x |
| RapidXML | C++ | 26.2* | 2.2 | 3.6 | 4.1* | 32.9* | 52 | 1.7x |
| roxmltree | Rust | 87.2 | 1.3 | 4.3 | 2.3* | - | 51 | 5.7x |
| The JDK's DOM | Java | 92.7 | 6.0 | 21.5 | 29.4* | 142* | 153 | 6.0x |
| jsoup, XML parser | Java | 106* | 19.1 | 91.6 | 35.9* | 113* | 149 | 6.8x |
| lxml | C, from Python | 142* | 17.1 | 174 | 97.1* | 41.0* | 122 | 9.2x |
| etree | Go | 352* | 21.0 | 26.4 | 15.8* | 69.3* | 78 | 22.8x |
| ElementTree | C, from Python | 353* | 4.0 | 147 | 11.8* | 257* | 105 | 22.9x |
| fast-xml-parser | JavaScript | 548* | 28.0 | 37.1 | 30.4* | 365* | 167 | 35.5x |
| xmldom | JavaScript | 1,106* | 71.1 | 267 | 104* | 295* | 320 | 71.8x |
| Beautiful Soup, `xml` | Python and C | 4,139 | 64.2 | 806 | 124 | 2,055 | 306 | 268.6x |

</details>

<details>
<summary>The fastest of all the attempts</summary>

| Library | Written in | `parse` | `find_all` | `items` | `text` | `print` | `parse` against bsoup's |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| bsoup | Blood | 13.8 | 0.008 | 2.4 | 2.1 | 11.6 |  |
| RapidXML | C++ | 22.0* | 2.1 | 3.3 | 3.8* | 30.0* | 1.6x |
| pugixml | C++ | 23.6* | 2.5 | 4.7 | 11.4* | 13.0* | 1.7x |
| The JDK's DOM | Java | 67.3 | 5.1 | 14.0 | 24.3* | 119* | 4.9x |
| roxmltree | Rust | 68.3 | 1.2 | 3.7 | 2.1* | - | 5.0x |
| jsoup, XML parser | Java | 82.9* | 16.8 | 68.9 | 30.9* | 96.0* | 6.0x |
| lxml | C, from Python | 99.7* | 15.2 | 157 | 92.2* | 38.3* | 7.2x |
| ElementTree | C, from Python | 270* | 3.6 | 101 | 8.8* | 212* | 19.6x |
| etree | Go | 292* | 10.8 | 15.2 | 8.3* | 53.5* | 21.2x |
| fast-xml-parser | JavaScript | 505* | 25.8 | 33.8 | 24.4* | 320* | 36.7x |
| xmldom | JavaScript | 985* | 66.4 | 238 | 92.7* | 249* | 71.6x |
| Beautiful Soup, `xml` | Python and C | 3,061 | 56.6 | 663 | 96.3 | 1,486 | 222.5x |

</details>

### CLDR file: bsoup and Beautiful Soup

0.4 MB and 25,294 nodes.

![A row for each step, with how long bsoup and Beautiful Soup take. The table below has the same figures.](images/benchmark-cldr-steps.svg)

<details>
<summary>The same figures as a table</summary>

| Step | bsoup | Beautiful Soup, `xml` | bsoup against Beautiful Soup |
| --- | ---: | ---: | ---: |
| `parse` | 0.73 | 183 | 251x faster |
| `find_all` | 0.001 | 3.0 | 3,252x faster |
| `text` | 0.083 | 6.5 | 78x faster |
| `print` | 0.49 | 153 | 310x faster |

</details>

### CLDR file: every library

![A panel for each step, with each library's fastest, median and slowest. The tables below have the first two.](images/benchmark-cldr.svg)

<details>
<summary>The medians as a table</summary>

| Library | Written in | `parse` | `find_all` | `text` | `print` | `parse` against bsoup's |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| bsoup | Blood | 0.73 | 0.001 | 0.083 | 0.49 |  |
| RapidXML | C++ | 1.2* | 0.11 | 0.15* | 1.5* | 1.6x |
| pugixml | C++ | 1.2* | 0.17 | 0.29* | 1.1* | 1.6x |
| roxmltree | Rust | 4.0* | 0.069 | 0.14* | - | 5.5x |
| lxml | C, from Python | 5.6* | 0.38 | 5.7* | 2.5* | 7.7x |
| The JDK's DOM | Java | 10.1 | 1.6 | 2.2* | 26.0* | 13.9x |
| jsoup, XML parser | Java | 11.7* | 0.66 | 1.7* | 6.0* | 16.1x |
| etree | Go | 21.1* | 1.5 | 0.35* | 2.3* | 28.9x |
| ElementTree | C, from Python | 21.7* | 0.34 | 0.80* | 26.8* | 29.8x |
| fast-xml-parser | JavaScript | 35.0* | 1.1 | 0.97* | 23.4* | 48.0x |
| xmldom | JavaScript | 81.4* | 2.2 | 3.3* | 12.8* | 111.8x |
| Beautiful Soup, `xml` | Python and C | 183 | 3.0 | 6.5 | 153 | 251.1x |

</details>

<details>
<summary>The fastest of all the attempts</summary>

| Library | Written in | `parse` | `find_all` | `text` | `print` | `parse` against bsoup's |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| bsoup | Blood | 0.65 | 0.001 | 0.058 | 0.43 |  |
| pugixml | C++ | 0.81* | 0.15 | 0.23* | 0.73* | 1.3x |
| RapidXML | C++ | 0.83* | 0.088 | 0.12* | 0.83* | 1.3x |
| roxmltree | Rust | 2.5* | 0.040 | 0.094* | - | 3.8x |
| lxml | C, from Python | 4.1* | 0.30 | 4.3* | 1.9* | 6.3x |
| The JDK's DOM | Java | 4.9 | 0.31 | 0.76* | 7.9* | 7.5x |
| jsoup, XML parser | Java | 5.5* | 0.48 | 1.0* | 2.7* | 8.6x |
| ElementTree | C, from Python | 12.6* | 0.19 | 0.49* | 13.2* | 19.5x |
| etree | Go | 15.0* | 0.38 | 0.21* | 1.4* | 23.2x |
| fast-xml-parser | JavaScript | 25.2* | 0.70 | 0.70* | 17.9* | 39.0x |
| xmldom | JavaScript | 62.3* | 1.6 | 2.6* | 9.4* | 96.3x |
| Beautiful Soup, `xml` | Python and C | 136 | 2.3 | 3.7 | 86.8 | 210.7x |

</details>

<details>
<summary>What it ran on</summary>

| | |
| --- | --- |
| Processor | Intel(R) Xeon(R) Processor @ 2.10GHz, 4 threads |
| Memory | 16 GB |
| System | Linux 6.18.44-fc-v5705 x86_64 |
| Load before the run | 1.9 |
| bsoup | 2bcfe54 |
| Blood | blood 0.0.21 (#ecd70744, store vintage #84dcf744) |
| Python | 3.12.5, Clang 18.1.8  |
| beautifulsoup4 | 4.15.0 |
| lxml | 6.2.1 |
| jsoup | 1.24.1, openjdk 21.0.13.1 2026-11-17 |
| C++ | g++ (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0 |
| Rust | rustc 1.97.0 (2d8144b78 2026-07-07) |
| Go | go version go1.27.5 linux/amd64 |
| Node | v22.24.0 |
| pugixml | 1.15 |
| RapidXML | 1.13 |
| roxmltree | 0.21.3 |
| etree | 1.8.1 |
| xmldom | 0.9.12 |
| fast-xml-parser | 5.12.2 |
| Runs of each library | 10 |

</details>
<!-- /xml figures -->

- **The feed** is made up by the script, and is the same every time. **The other file** is `en.xml` of the
  [Unicode CLDR](https://cldr.unicode.org), release 46.
- `parse` makes a tree out of the page. `find_all` finds every `<title>`, or every `<language>` in the second file.
  `items` gets the title, link, date and author of every item of the feed. `text` joins all the text, and `print` writes
  the document out.
- `*` marks a different answer from bsoup's. Each library counts nodes and writes XML in its own way, and some leave
  out the blank text between tags.
- `-` means that the library has no call for the step.

What to keep in mind:

- **bsoup isn't ahead at everything.** roxmltree joins the text of the feed as fast.
- **It ran on a shared virtual machine**, not on the computer of the figures for HTML, so don't compare the two. How busy
  the machine is changes the times by up to 1.7 times from one second to the next. That is why the fastest attempts are
  here too: they say more about the library, and less about the neighbours.
- **pugixml and RapidXML check less.** They know nothing of namespaces, and take much XML that isn't well-formed.
  bsoup resolves every prefix and stops at the first mistake.
- **`find_all` by name is a look-up** in bsoup, as it is for HTML. The notes it needs are made in `parse`.
- The timing is as [for HTML](#the-timing-is-the-same), and memory too.
  [Blood](../tools/bench/xml.blood), [Python](../tools/bench_xml.py) and [the others](../tools/bench/xml) have the programs,
  and [results.json](../tools/bench/xml/results.json) has every attempt.

To run it, you need what the benchmark for HTML does. pugixml and RapidXML also need `g++`.

```sh
.venv/bin/python tools/bench_xml.py --runs 10 --save results.json
```
