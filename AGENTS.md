# Working on bsoup

bsoup is Beautiful Soup 4 and Soup Sieve, ported to Blood. This file is for changing it. To use it in
another project, read [pkg/bsoup/skills/bsoup/SKILL.md](pkg/bsoup/skills/bsoup/SKILL.md) instead.

## Rules

- **Python decides.** The right answer is whatever Beautiful Soup 4.15.0 and Soup Sieve 4.1.6 give on
  Python 3.12.5: with `html.parser` for HTML, and with `"xml"`, which is lxml 6.2.1, for XML. XML that isn't
  well-formed is a `ParseError` without `Format.RepairedXml`. Read their source before you change behaviour. List a
  deliberate difference in [docs/from-python.md](docs/from-python.md#differences).
- **No capabilities.** `pkg/bsoup/package.blood` has `caps: []`. The library never reads files, the network, the
  clock or the environment.
- **No quadratic scans.** Pages can be hostile. Remember a search that failed (see `no_gt` and its
  neighbours in `pkg/bsoup/src/parser.blood`), and bound anything that recurses.
- **No symbolic links.** Blood won't install a package that has one.
- **Don't edit `*_data.blood`.** `tools/gen_tables.py` writes them.
- **Don't edit between `<!-- figures -->` marks.** `tools/publish_bench.py` writes what is there, and
  `tools/bench_xml.py` between `<!-- xml figures -->` marks.

## Commits and pull requests

Commit subjects and PR titles follow [Conventional Commits](CONTRIBUTING.md#pull-request-titles). A PR
body uses [the template](.github/pull_request_template.md), including when you create it from a tool.

## Where things are

| File in `pkg/bsoup/src/` | What it does |
| --- | --- |
| `tree.blood` | `Soup`, `Node`, attributes, text, and moving around |
| `parser.blood`, `scan.blood`, `names.blood` | HTML to a tree |
| `xml.blood` | XML to a tree, with the builder in `parser.blood` |
| `encoding.blood`, `cjk.blood` | Bytes to text, and back. The second has the encodings of East Asia |
| `packed.blood` | Reads the tables in `*_data.blood` |
| `filter.blood`, `search.blood` | `Filter`, `Rule`, and the `find` calls |
| `css/` | Selectors: `parse.blood` compiles them, `match.blood` runs them |
| `query.blood` | `query` and its relatives, which Beautiful Soup doesn't have |
| `block.blood`, `table.blood` | `block_text` and `table_rows`, which Beautiful Soup doesn't have either |
| `edit.blood` | Changing the tree |
| `output.blood`, `sink.blood`, `entity.blood` | A tree to markup |
| `bsoup_tests.blood`, `xml_tests.blood` | The tests that need something private. The others are in `tests/`, which isn't installed with the package |

[CONTRIBUTING.md](CONTRIBUTING.md) has the other folders.

## Check a change

```sh
blood test                      # while you work
blood check && blood lint       # once, at the end. Not at the same time as blood test
uv run tools/check_docs.py      # commit first: it installs the last commit in a new project
```

| If you change | Also |
| --- | --- |
| Parsing, searching, editing, printing or encodings | Run [the comparison with Python](docs/testing.md#compare-with-python) and [the projects' own tests](docs/testing.md#beautiful-soups-and-soup-sieves-own-tests) |
| Anything that could affect speed | Run [the benchmark](docs/benchmarks.md#run-it) before and after |
| A public name | Update its `///` comment, `docs/`, `pkg/bsoup/skills/bsoup/SKILL.md`, `README.md`, `examples/` and `site/www/index.html` |
| A page of documentation | Follow [site/README.md](site/README.md#write-documentation), then run `blood run site.main -- --docs`, which checks the links |
| What a user would notice | Add a line to [changelog/unreleased.md](changelog/unreleased.md), [under the right heading](CONTRIBUTING.md#changelog) |
