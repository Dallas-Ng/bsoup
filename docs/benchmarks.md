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

- **Wikipedia** is its article on World War II, 2.1 MB and 32,698 nodes.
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
| `parse` | 1.4 | 184 | 134* | 135x faster |
| `find_all` | 0.002 | 1.8 | 1.8 | 815x faster |
| `find_regex` | 0.080 | 8.4 | 8.2 | 105x faster |
| `select` | 0.020 | 22.7 | 22.6 | 1,137x faster |
| `links` | 0.21 | 15.0 | 14.8 | 71x faster |
| `text` | 0.076 | 2.6 | 2.6* | 34x faster |
| `print` | 0.87 | 95.0 | 94.3* | 109x faster |
| `prettify` | 0.97 | 107 | 107* | 110x faster |
| Memory to parse it, MB | 9 | 66 | 69 | 7.2x less |

</details>

### Wikipedia: every library

![A panel for each step and one for memory, with each library's fastest, median and slowest. The table below has the medians.](images/benchmark-real.svg)

<details>
<summary>The medians as a table</summary>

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

</details>

### The generated page: bsoup and Beautiful Soup

![A row for each step, with how long bsoup and Beautiful Soup take. The table below has the same figures.](images/benchmark-generated-steps.svg)

<details>
<summary>The same figures as a table, with Beautiful Soup on lxml too</summary>

| Step | bsoup | Beautiful Soup, `html.parser` | Beautiful Soup, `lxml` | bsoup against `html.parser` |
| --- | ---: | ---: | ---: | ---: |
| `parse` | 66.8 | 180,325 | 9,091* | 2,700x faster |
| `find_all` | 0.051 | 160 | 157 | 3,121x faster |
| `find_regex` | 5.6 | 477 | 474 | 85x faster |
| `select` | 3.6 | 822 | 824 | 227x faster |
| `select_hard` | 0.90 | 919 | 698 | 1,017x faster |
| `links` | 8.0 | 604 | 596* | 75x faster |
| `cards` | 8.1 | 988 | 952* | 121x faster |
| `tables` | 13.6 | 1,148 | 1,146* | 84x faster |
| `comments` | 21.3 | 1,671 | 1,702 | 78x faster |
| `text` | 7.4 | 241 | 238* | 33x faster |
| `print` | 35.1 | 4,764 | 4,749* | 136x faster |
| `prettify` | 39.4 | 5,546 | 5,538* | 141x faster |
| Memory to parse it, MB | 212 | 1,828 | 1,772 | 8.6x less |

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
| bsoup | Blood | 66.8 | 0.051 | 3.6 | 0.90 | 8.0 | 7.4 | 35.1 | 212 | 25% |
| Beautiful Soup, `html.parser` | Python | 180,325 | 160 | 822 | 919 | 604 | 241 | 4,764 | 1,828 | 2% |
| Beautiful Soup, `lxml` | Python and C | 9,091* | 157 | 824 | 698 | 596* | 238* | 4,749* | 1,772 | 7% |
| lxml | C, from Python | 491* | 73.9 | 7,900 | - | 306* | 39.7* | 316* | 727 | 32% |
| selectolax (lexbor) | C, from Python | 255* | 32.8 | 30.6 | 31.2 | 77.0* | 46.0* | 131* | 853 | 6% |
| scraper (html5ever) | Rust | 570* | 8.5 | 11.2 | 13.6 | 15.1* | 17.4* | 64.3* | 541 | 6% |
| goquery | Go | 584* | 17.1 | 36.1 | - | 34.7* | 20.7* | 100* | 514 | 13% |
| jsoup | Java | 398* | 35.8 | 57.6 | 53.2 | 68.4* | 73.0* | 330* | 688 | 23% |
| cheerio (parse5) | JavaScript | 1,857* | 215 | 213 | 242 | 294* | 307* | 711* | 1,979 | 17% |
| cheerio (htmlparser2) | JavaScript | 792* | 118 | 128 | 143 | 184* | 144* | 526* | 950 | 5% |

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
<summary>Wikipedia's article on World War II, 2.1 MB and 32,698 nodes</summary>

| Step | Library | Fastest | Average | Slowest | Attempts |
| --- | --- | ---: | ---: | ---: | ---: |
| `parse` | bsoup | 1.36 | 1.39 | 1.72 | 250 |
| `parse` | Beautiful Soup, `html.parser` | 183 | 184 | 185 | 30 |
| `parse` | Beautiful Soup, `lxml` | 133 | 134 | 135 | 40 |
| `parse` | lxml | 15.8 | 16.0 | 16.5 | 250 |
| `parse` | selectolax (lexbor) | 5.94 | 6.07 | 6.49 | 250 |
| `parse` | scraper (html5ever) | 14.8 | 15.1 | 15.8 | 250 |
| `parse` | goquery | 16.6 | 17.6 | 20.1 | 250 |
| `parse` | jsoup | 7.96 | 9.53 | 24.3 | 250 |
| `parse` | cheerio (parse5) | 53.6 | 57.1 | 66.5 | 90 |
| `parse` | cheerio (htmlparser2) | 18.9 | 21.0 | 26.7 | 242 |
| `find_all` | bsoup | 0.00217 | 0.00231 | 0.00442 | 250 |
| `find_all` | Beautiful Soup, `html.parser` | 1.77 | 1.85 | 2.09 | 250 |
| `find_all` | Beautiful Soup, `lxml` | 1.78 | 1.84 | 2.11 | 250 |
| `find_all` | lxml | 1.11 | 1.16 | 1.33 | 250 |
| `find_all` | selectolax (lexbor) | 0.402 | 0.461 | 0.972 | 250 |
| `find_all` | scraper (html5ever) | 0.118 | 0.121 | 0.148 | 250 |
| `find_all` | goquery | 0.180 | 0.222 | 0.611 | 250 |
| `find_all` | jsoup | 0.413 | 0.465 | 1.99 | 250 |
| `find_all` | cheerio (parse5) | 1.62 | 1.76 | 4.88 | 250 |
| `find_all` | cheerio (htmlparser2) | 1.45 | 1.50 | 3.08 | 250 |
| `find_regex` | bsoup | 0.0787 | 0.0812 | 0.0940 | 250 |
| `find_regex` | Beautiful Soup, `html.parser` | 8.26 | 8.43 | 8.95 | 250 |
| `find_regex` | Beautiful Soup, `lxml` | 8.06 | 8.24 | 8.97 | 250 |
| `select` | bsoup | 0.0197 | 0.0203 | 0.0297 | 250 |
| `select` | Beautiful Soup, `html.parser` | 22.2 | 22.8 | 24.3 | 222 |
| `select` | Beautiful Soup, `lxml` | 22.2 | 22.7 | 23.8 | 226 |
| `select` | lxml | 2.34 | 2.53 | 2.91 | 250 |
| `select` | selectolax (lexbor) | 0.418 | 0.455 | 0.719 | 250 |
| `select` | scraper (html5ever) | 0.233 | 0.245 | 0.461 | 250 |
| `select` | goquery | 0.531 | 0.577 | 0.663 | 250 |
| `select` | jsoup | 0.878 | 1.04 | 1.81 | 250 |
| `select` | cheerio (parse5) | 1.81 | 1.94 | 3.36 | 250 |
| `select` | cheerio (htmlparser2) | 1.69 | 1.78 | 2.34 | 250 |
| `links` | bsoup | 0.203 | 0.216 | 0.301 | 250 |
| `links` | Beautiful Soup, `html.parser` | 14.8 | 15.1 | 16.0 | 250 |
| `links` | Beautiful Soup, `lxml` | 14.5 | 14.9 | 18.6 | 250 |
| `links` | lxml | 7.28 | 7.49 | 8.46 | 250 |
| `links` | selectolax (lexbor) | 2.29 | 2.35 | 2.76 | 250 |
| `links` | scraper (html5ever) | 0.472 | 0.497 | 0.583 | 250 |
| `links` | goquery | 0.472 | 0.594 | 1.24 | 250 |
| `links` | jsoup | 1.10 | 1.44 | 4.33 | 250 |
| `links` | cheerio (parse5) | 3.52 | 3.64 | 4.38 | 250 |
| `links` | cheerio (htmlparser2) | 3.25 | 3.33 | 3.49 | 250 |
| `text` | bsoup | 0.0757 | 0.0800 | 0.124 | 250 |
| `text` | Beautiful Soup, `html.parser` | 2.56 | 2.65 | 3.35 | 250 |
| `text` | Beautiful Soup, `lxml` | 2.53 | 2.63 | 3.03 | 250 |
| `text` | lxml | 0.321 | 0.400 | 0.681 | 250 |
| `text` | selectolax (lexbor) | 0.431 | 0.477 | 0.779 | 250 |
| `text` | scraper (html5ever) | 0.167 | 0.187 | 0.264 | 250 |
| `text` | goquery | 0.159 | 0.265 | 0.674 | 250 |
| `text` | jsoup | 0.684 | 0.736 | 0.866 | 250 |
| `text` | cheerio (parse5) | 1.80 | 2.07 | 3.59 | 250 |
| `text` | cheerio (htmlparser2) | 1.33 | 1.48 | 1.83 | 250 |
| `print` | bsoup | 0.854 | 0.886 | 1.13 | 250 |
| `print` | Beautiful Soup, `html.parser` | 93.6 | 95.0 | 96.6 | 60 |
| `print` | Beautiful Soup, `lxml` | 93.2 | 94.3 | 96.0 | 60 |
| `print` | lxml | 11.0 | 11.2 | 11.6 | 250 |
| `print` | selectolax (lexbor) | 4.89 | 5.06 | 5.83 | 250 |
| `print` | scraper (html5ever) | 2.24 | 2.29 | 2.51 | 250 |
| `print` | goquery | 3.50 | 3.71 | 4.65 | 250 |
| `print` | jsoup | 7.28 | 9.25 | 23.5 | 250 |
| `print` | cheerio (parse5) | 8.96 | 9.76 | 20.2 | 250 |
| `print` | cheerio (htmlparser2) | 11.2 | 11.5 | 12.9 | 250 |
| `prettify` | bsoup | 0.959 | 0.985 | 1.23 | 250 |
| `prettify` | Beautiful Soup, `html.parser` | 106 | 107 | 109 | 50 |
| `prettify` | Beautiful Soup, `lxml` | 106 | 107 | 109 | 50 |

</details>

<details>
<summary>The generated page, 50.0 MB and 2,572,001 nodes</summary>

| Step | Library | Fastest | Average | Slowest | Attempts |
| --- | --- | ---: | ---: | ---: | ---: |
| `parse` | bsoup | 66.5 | 67.6 | 74.3 | 80 |
| `parse` | Beautiful Soup, `html.parser` | 178,916 | 180,109 | 180,858 | 10 |
| `parse` | Beautiful Soup, `lxml` | 9,053 | 9,090 | 9,125 | 10 |
| `parse` | lxml | 478 | 491 | 501 | 18 |
| `parse` | selectolax (lexbor) | 251 | 255 | 261 | 20 |
| `parse` | scraper (html5ever) | 564 | 571 | 579 | 10 |
| `parse` | goquery | 580 | 585 | 595 | 10 |
| `parse` | jsoup | 352 | 391 | 421 | 20 |
| `parse` | cheerio (parse5) | 1,832 | 1,870 | 1,913 | 10 |
| `parse` | cheerio (htmlparser2) | 757 | 788 | 796 | 10 |
| `find_all` | bsoup | 0.0478 | 0.0512 | 0.0610 | 250 |
| `find_all` | Beautiful Soup, `html.parser` | 158 | 159 | 161 | 40 |
| `find_all` | Beautiful Soup, `lxml` | 155 | 158 | 163 | 40 |
| `find_all` | lxml | 66.7 | 73.4 | 78.0 | 72 |
| `find_all` | selectolax (lexbor) | 32.2 | 33.0 | 34.2 | 157 |
| `find_all` | scraper (html5ever) | 8.49 | 8.58 | 8.93 | 250 |
| `find_all` | goquery | 16.5 | 17.6 | 37.1 | 250 |
| `find_all` | jsoup | 32.5 | 36.3 | 68.6 | 142 |
| `find_all` | cheerio (parse5) | 213 | 215 | 219 | 30 |
| `find_all` | cheerio (htmlparser2) | 114 | 120 | 133 | 50 |
| `find_regex` | bsoup | 5.38 | 5.59 | 6.02 | 250 |
| `find_regex` | Beautiful Soup, `html.parser` | 474 | 478 | 485 | 20 |
| `find_regex` | Beautiful Soup, `lxml` | 469 | 476 | 502 | 19 |
| `select` | bsoup | 3.46 | 3.62 | 4.12 | 250 |
| `select` | Beautiful Soup, `html.parser` | 813 | 821 | 826 | 10 |
| `select` | Beautiful Soup, `lxml` | 814 | 827 | 861 | 10 |
| `select` | lxml | 7,788 | 7,913 | 8,184 | 10 |
| `select` | selectolax (lexbor) | 30.1 | 31.0 | 33.1 | 166 |
| `select` | scraper (html5ever) | 11.1 | 11.4 | 15.7 | 250 |
| `select` | goquery | 35.5 | 36.2 | 38.3 | 140 |
| `select` | jsoup | 49.5 | 59.8 | 94.8 | 86 |
| `select` | cheerio (parse5) | 210 | 216 | 287 | 30 |
| `select` | cheerio (htmlparser2) | 124 | 133 | 154 | 41 |
| `select_hard` | bsoup | 0.817 | 0.946 | 1.90 | 250 |
| `select_hard` | Beautiful Soup, `html.parser` | 915 | 919 | 924 | 10 |
| `select_hard` | Beautiful Soup, `lxml` | 693 | 701 | 733 | 10 |
| `select_hard` | selectolax (lexbor) | 30.4 | 31.2 | 32.4 | 165 |
| `select_hard` | scraper (html5ever) | 13.4 | 13.7 | 15.2 | 250 |
| `select_hard` | jsoup | 49.2 | 53.4 | 62.7 | 99 |
| `select_hard` | cheerio (parse5) | 238 | 255 | 315 | 27 |
| `select_hard` | cheerio (htmlparser2) | 137 | 143 | 174 | 40 |
| `links` | bsoup | 7.82 | 8.15 | 14.7 | 250 |
| `links` | Beautiful Soup, `html.parser` | 597 | 604 | 610 | 10 |
| `links` | Beautiful Soup, `lxml` | 589 | 598 | 628 | 10 |
| `links` | lxml | 289 | 315 | 388 | 20 |
| `links` | selectolax (lexbor) | 75.9 | 77.1 | 78.2 | 70 |
| `links` | scraper (html5ever) | 14.8 | 15.1 | 16.4 | 250 |
| `links` | goquery | 33.4 | 35.8 | 53.0 | 146 |
| `links` | jsoup | 58.6 | 73.7 | 124 | 70 |
| `links` | cheerio (parse5) | 289 | 297 | 334 | 20 |
| `links` | cheerio (htmlparser2) | 178 | 184 | 188 | 30 |
| `cards` | bsoup | 7.91 | 8.46 | 11.6 | 250 |
| `cards` | Beautiful Soup, `html.parser` | 980 | 987 | 992 | 10 |
| `cards` | Beautiful Soup, `lxml` | 949 | 957 | 1,000 | 10 |
| `tables` | bsoup | 13.4 | 13.8 | 15.7 | 250 |
| `tables` | Beautiful Soup, `html.parser` | 1,143 | 1,148 | 1,154 | 10 |
| `tables` | Beautiful Soup, `lxml` | 1,141 | 1,149 | 1,183 | 10 |
| `comments` | bsoup | 20.9 | 21.6 | 24.0 | 238 |
| `comments` | Beautiful Soup, `html.parser` | 1,656 | 1,671 | 1,682 | 10 |
| `comments` | Beautiful Soup, `lxml` | 1,690 | 1,710 | 1,787 | 10 |
| `text` | bsoup | 7.35 | 7.48 | 8.70 | 250 |
| `text` | Beautiful Soup, `html.parser` | 236 | 241 | 244 | 30 |
| `text` | Beautiful Soup, `lxml` | 234 | 239 | 245 | 30 |
| `text` | lxml | 34.6 | 39.6 | 43.7 | 131 |
| `text` | selectolax (lexbor) | 45.0 | 46.1 | 49.3 | 110 |
| `text` | scraper (html5ever) | 16.7 | 17.4 | 18.5 | 250 |
| `text` | goquery | 18.9 | 27.3 | 66.6 | 188 |
| `text` | jsoup | 62.9 | 72.0 | 89.5 | 76 |
| `text` | cheerio (parse5) | 301 | 317 | 378 | 20 |
| `text` | cheerio (htmlparser2) | 139 | 150 | 176 | 40 |
| `print` | bsoup | 34.9 | 35.3 | 37.4 | 150 |
| `print` | Beautiful Soup, `html.parser` | 4,729 | 4,768 | 4,812 | 10 |
| `print` | Beautiful Soup, `lxml` | 4,731 | 4,772 | 4,938 | 10 |
| `print` | lxml | 312 | 322 | 447 | 20 |
| `print` | selectolax (lexbor) | 126 | 134 | 146 | 40 |
| `print` | scraper (html5ever) | 63.4 | 64.4 | 65.4 | 80 |
| `print` | goquery | 95.9 | 99.8 | 106 | 55 |
| `print` | jsoup | 277 | 320 | 339 | 20 |
| `print` | cheerio (parse5) | 683 | 714 | 760 | 10 |
| `print` | cheerio (htmlparser2) | 510 | 524 | 530 | 10 |
| `prettify` | bsoup | 39.2 | 39.9 | 57.5 | 129 |
| `prettify` | Beautiful Soup, `html.parser` | 5,521 | 5,560 | 5,619 | 10 |
| `prettify` | Beautiful Soup, `lxml` | 5,499 | 5,543 | 5,611 | 10 |

</details>
<!-- /figures -->

## What it ran on

<!-- figures: written by tools/publish_bench.py -->
| | |
| --- | --- |
| Machine | A laptop, left alone for the run. A run on a server is to replace these. |
| bsoup | 35add73 |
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

### RSS feed: 10.0 MB, 414,946 nodes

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

### CLDR file: 0.4 MB, 25,294 nodes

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
