# Testing

bsoup promises the same answers as Python's Beautiful Soup. This page says how that is checked, how to
check it yourself, and what the checks can't show. For speed, see [Benchmarks](benchmarks.md).

## Compare with Python

[`tools/conformance.py`](../tools/conformance.py) makes up random documents, gives each one to Beautiful
Soup and to bsoup, and compares the two answers character by character. The documents are broken on
purpose: tags left open or closed in the wrong order, missing quotes, half-written comments, bad
entities, odd characters and names.

### Run it

```sh
python3 -m venv .venv
.venv/bin/pip install beautifulsoup4==4.15.0 soupsieve==4.1.6
.venv/bin/python tools/conformance.py
```

| Option | What it does |
| --- | --- |
| `--suite css` | Runs one suite |
| `--cases 5000` | Runs this many cases for each suite, instead of 100,000 |
| `--seed 7` | Makes other documents. The same seed always makes the same ones |

If any answer differs, the script prints the shortest document that shows it, with both answers, and
fails.

Use Python 3.12.5 if you want every case to agree. Other releases read a few broken pages differently.

### Suites

| Suite | What it does | What has to be the same |
| --- | --- | --- |
| `tree` | Parses a document | Every node with its attributes, line and column. The text. The page as printed by `str`, `prettify` and the `html`, `html5` and `None` formatters, with different indentation |
| `css` | Runs a random CSS selector | Which tags it finds |
| `find` | Searches with random names, attributes, strings and regular expressions, inside a tag and in every direction from it | Which nodes it finds, and in what order |
| `edit` | Makes a run of random changes | The whole tree afterwards, and the last node taken out |
| `bytes` | Reads and writes documents in many encodings, some of them damaged | The encoding it detects, the text, and the bytes it writes |

## Tests in Blood

```sh
blood test
```

These cover what random documents rarely reach: long texts, very deep pages, input made to be slow, and
bugs that the comparison has found. They also run the [examples](../examples/README.md).

## The documentation

```sh
python3 tools/check_docs.py
```

This installs your last commit in a new project, then runs the README's program and every sample in the
guides, the skill and the landing page. It also checks each repair that the landing page shows.

## On GitHub

| When | What runs |
| --- | --- |
| A pull request, or a push to `main` | The same checks as a release, but only those its files can affect |
| A release, or a new version of Blood | Everything on this page, on Linux, and the tests in Blood on macOS too |
| Every Monday | The same, but the comparison makes a million new cases for each suite |

A pull request, or a push to `main`, runs only the checks that its files can affect. A change to a guide
or the landing page skips the library's tests, and a change to nothing but text that no check reads, such
as this page, skips them all. The `changes` job in `ci.yml` has the list.

## What this can't show

- Random documents find a lot, but not everything. If a page breaks bsoup, please
  [open an issue](https://github.com/dallas-ng/bsoup/issues) with it.
- Beautiful Soup's own test suite has not been run against bsoup.
- Some things differ on purpose, and the comparison leaves them out. They are
  [listed here](from-python.md#differences).
