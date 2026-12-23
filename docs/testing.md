# Testing

`bsoup` promises the same answers as Python's Beautiful Soup. This page says how that is checked, how to
check it yourself, and what the checks can't show. For speed, see [Benchmarks](benchmarks.md).

## Compared with the original

[`tools/conformance.py`](../tools/conformance.py) makes up random documents, gives each one to Beautiful
Soup and to `bsoup`, and compares the two answers character by character. The documents are broken on
purpose: tags left open or closed in the wrong order, missing quotes, half-written comments, bad
entities, odd characters and names.

| Suite | What it does | What has to be the same |
| --- | --- | --- |
| `tree` | Parses a document | Every node with its attributes and its line and column, the text, and the page as printed by `str`, `prettify` and the `html`, `html5` and `None` formatters, with different indentation |
| `css` | Runs a random CSS selector | Which tags it finds |
| `find` | Searches with random names, attributes, strings and regular expressions, inside a tag and in every direction from it | Which nodes it finds, and in what order |
| `edit` | Makes a run of random changes | The whole tree afterwards, and the last node taken out |
| `bytes` | Reads and writes documents in many encodings, some of them damaged | The encoding it detects, the text, and the bytes it writes |

A full run is 100,000 cases for each suite. If any answer differs, the script prints the shortest
document that shows it, with both answers, and fails.

```sh
python3 -m venv .venv
.venv/bin/pip install beautifulsoup4==4.15.0 soupsieve==4.1.6
.venv/bin/python tools/conformance.py
```

- `--seed 7` makes other documents. The same seed always makes the same ones.
- `--suite css` runs one suite, and `--cases 5000` makes it shorter.

The reference is Beautiful Soup 4.15.0 and Soup Sieve 4.1.6 on Python 3.12.5. Other releases of Python
read a few broken pages differently, so use that one if you want every case to agree.

## Tests in Blood

```sh
blood test
```

These cover what random documents rarely reach: long texts, very deep pages, input made to be slow,
and bugs the comparison has found. They also run the [examples](../examples).

## The documentation

```sh
python3 tools/check_docs.py
```

This starts a new project, adds the package from your last commit, and runs the README's program and
every sample in the guides, the skill and the landing page. It also checks each repair the landing page
shows.

## Is it faster?

[`tools/bench.py`](../tools/bench.py) times `bsoup`, Beautiful Soup and other libraries on the same
pages. It compares the answers first: if `bsoup` prints one byte that Beautiful Soup doesn't, it stops
without giving a figure. [Benchmarks](benchmarks.md) has the results and the method.

## What this can't show

- Random documents find a lot, but not everything. A page that breaks `bsoup` may still be out there. If you
  have one, please [open an issue](https://github.com/Dallas-Ng/bsoup/issues) with it.
- Beautiful Soup's own test suite has not been run against `bsoup`.
- Some things differ on purpose, and the comparison leaves them out.
  [They are listed](from-python.md#differences).
