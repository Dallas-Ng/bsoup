# How bsoup is tested

bsoup promises the same answers as Python's Beautiful Soup. This page says how that is checked, how to
check it yourself, and what the checks can't show. To test
a program of your own, see [Test your scraper](test-your-scraper.md). For speed, see
[Benchmarks](benchmarks.md).

## Compare with Python

[`tools/conformance.py`](../tools/conformance.py) makes up random documents, gives each one to Beautiful
Soup and to bsoup, and compares the two answers character by character. The documents are broken on
purpose: tags left open or closed in the wrong order, missing quotes, half-written comments, bad
entities, odd characters and names.

### Run it

```sh
uv run tools/conformance.py
```

[uv](https://docs.astral.sh/uv/) installs Python 3.12.5 and the packages that the script names. For XML that is
lxml 6.2.1.

| Option | What it does |
| --- | --- |
| `--suite css find` | Runs only these suites |
| `--cases 5000` | Runs this many cases for each suite, instead of 100,000 |
| `--seed 7` | Makes other documents. The same seed always makes the same ones |

If any answer differs, the script prints the shortest document that shows it, with both answers, and
fails.

Other releases of Python read a few broken pages differently.

### Suites

| Suite | What it does | What has to be the same |
| --- | --- | --- |
| `tree` | Parses a document | Every node with its attributes, line and column. The text. The page as printed by `str`, `prettify` and the `html`, `html5` and `None` formatters, with different indentation |
| `css` | Runs a random CSS selector | Which tags it finds |
| `find` | Searches with random names, attributes, strings and regular expressions, inside a tag and in every direction from it | Which nodes it finds, and in what order |
| `edit` | Makes a run of random changes | The whole tree afterwards, and the last node taken out |
| `bytes` | Reads and writes documents in many encodings, some of them damaged | The encoding it detects, the text, and the bytes it writes |
| `xml` | Does all of that on XML, with prefixes and namespaces, and on XML that isn't well-formed | The same, with each tag's prefix and namespace. A document that lxml finds something wrong with has to fail, and to be repaired as lxml does it |

## Beautiful Soup's and Soup Sieve's own tests

[`tools/upstream.py`](../tools/upstream.py) downloads the tests that both projects wrote for themselves,
and runs them unmodified on the real libraries.

While a test runs, a
[recorder](../tools/upstream/recorder.py) writes down every call it makes on a document, and what Python
answered. bsoup then gets the same calls in the same order, and the test fails unless every answer is the
same. After a parse and after every edit, the answer is the whole tree: each node's place, name,
attributes and text, and the nodes it links to.

```sh
uv run tools/upstream.py
```

| Option | What it does |
| --- | --- |
| `--suite bs4` | Runs one part: `bs4`, `soupsieve`, `crashes` or [`codecs`](#pythons-tests-of-east-asian-encodings) |
| `-k decompose` | Runs the tests with this in their name |
| `--update` | Writes the list and the tables of what is left out again |

The 16 files from fuzzers that come with Beautiful Soup, which once crashed it or its parsers, are also all
parsed, searched and printed by both. That is the `crashes` part.

### What is left out

A test is left out only where there is nothing to ask bsoup, or where the answer can't be the same. This is
all of it. A test with several reasons is in more than one row, and one that is only partly left out counts
too. In full means every call that bsoup has an equivalent of.

<!-- upstream -->

| Tests | Beautiful Soup | Soup Sieve |
| --- | --- | --- |
| All of them | 905 | 830 |
| Compared in full | 564 | 491 |
| Compared in part | 54 | 297 |
| Not compared | 279 | 42 |
| Skip themselves | 8 | 0 |

| Why something is left out | Beautiful Soup | Soup Sieve |
| --- | --- | --- |
| It needs html5lib, lxml's HTML, or something that bsoup's XML doesn't do | 193 | 285 |
| It is about Python itself: its classes, functions, types, pickles or memory | 139 | 31 |
| It uses an option or an encoding that bsoup doesn't have | 26 | 25 |
| bsoup answers differently on purpose | 2 | 3 |

<!-- /upstream -->

- Tests of lxml's XML parser are compared too, with repairs where the XML isn't well-formed.
- Most of the tests that need another parser are for that parser alone, or repeat a check for each parser.
  Where a test repeats itself, the `html.parser` run is compared. Selectors are compared on the other
  parsers' trees too, when `html.parser` builds the same tree from their markup.
- Tests about Python itself check things like `ResultSet`, the list of installed parsers, warnings, or what
  a class keeps in its fields. bsoup has no equivalent.
- The options that bsoup doesn't have, and what it does differently, are in
  [Differences](from-python.md#differences).

[`left_out.json`](../tools/upstream/left_out.json) names every one of these tests with the exact reason. The
script writes these tables, and fails if a test drops out that isn't in the list, so none can go unnoticed.

### Python's tests of East Asian encodings

The same script takes the tests that Python 3.12.5 has for its East Asian encodings, and
[runs them on bsoup](../tools/upstream/test_codecs.py) in place of Python's. They read and write sample texts,
damaged ones too, and check about 186,000 characters against the published tables of 14 encodings.

- Python's tests of its streams, its incremental codecs and error handlers written in Python are left out.
  bsoup has nothing like them.
- Python has no tests of its own for `iso2022_jp_1` and `iso2022_jp_ext`. The random comparison covers them.

## Tests in Blood

```sh
blood test
```

These cover what random documents rarely reach: long texts, very deep pages, input made to be slow, and
bugs that the comparison has found. They also run the [examples](../examples/README.md).

## The documentation

```sh
uv run tools/check_docs.py
```

This installs your last commit in a new project, then runs the README's program and every sample in the
documentation pages, the skill and the landing page. It also checks each repair that the landing page
shows. The samples of one page run as one test, so a page starts by parsing its own document.

The programs that the [playground](https://bsoup.dallasng.me/#playground) writes are run too, in Blood and in
Python with Beautiful Soup, and have to print the same. That needs Node.js.

```sh
blood run site.main -- --docs
```

This builds the documentation site. It fails if a link or an anchor goes nowhere, a page is missing from
the list, or no page uses a word that the site explains.

## On GitHub

| When | What runs |
| --- | --- |
| A pull request, a release, or a new version of Blood | Everything on this page, on Linux, and the tests in Blood on macOS too |
| Every Monday | The same, but the comparison makes a million new cases for each suite |

The checks run side by side, one for each row of the matrix in `ci.yml`. [Blood versions](blood-versions.md) has
the result for each version of Blood.

## What this can't show

- Random documents find a lot, but not everything. If a page breaks bsoup, please
  [open an issue](https://github.com/dallas-ng/bsoup/issues) with it.
- Part of Beautiful Soup's and Soup Sieve's own tests doesn't apply to bsoup.
  [What is left out](#what-is-left-out) says how much, and why.
- Both comparisons show that bsoup does as Python does, not that Python is right.
- Some things differ on purpose, and the comparison leaves them out. They are
  [listed here](from-python.md#differences).
