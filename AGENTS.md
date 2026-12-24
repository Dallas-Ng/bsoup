# Working on bsoup

bsoup is Beautiful Soup 4 and Soup Sieve, ported to Blood. This file is for changing it. To use it in
another project, read [skills/bsoup/SKILL.md](skills/bsoup/SKILL.md) instead.

## Rules

- **Python decides.** The right answer is whatever Beautiful Soup 4.15.0 and Soup Sieve 4.1.6 give on
  Python 3.12.5 with `html.parser`. Read their source before you change behaviour. List a deliberate
  difference in [docs/from-python.md](docs/from-python.md#differences).
- **No capabilities.** `package.blood` has `caps: []`. The library never reads files, the network, the
  clock or the environment.
- **No quadratic scans.** Pages can be hostile. Remember a search that failed (see `no_gt` and its
  neighbours in `src/parser.blood`), and bound anything that recurses.
- **No symbolic links.** Blood won't install a package that has one.
- **Don't edit `*_data.blood`.** `tools/gen_tables.py` writes them.
- **Don't edit between `<!-- figures -->` marks.** `tools/publish_bench.py` writes what is there.
- **Don't index a const `[str; N]` in a loop.** Blood 0.0.19, which bsoup still works with, can copy the
  whole array for each read. Use one `str` and offsets, as the tables do.

## Commits and pull requests

Commit subjects and PR titles follow [Conventional Commits](CONTRIBUTING.md#pull-request-titles). A PR
body uses [the template](.github/pull_request_template.md), including when you create it from a tool.

## Where things are

| File in `src/` | What it does |
| --- | --- |
| `tree.blood` | `Soup`, `Node`, attributes, text, and moving around |
| `parser.blood`, `scan.blood`, `names.blood` | Markup to a tree |
| `encoding.blood` | Bytes to text, and back |
| `filter.blood`, `search.blood` | `Filter`, `Rule`, and the `find` calls |
| `css/` | Selectors: `parse.blood` compiles them, `match.blood` runs them |
| `query.blood` | `query` and its relatives, which Beautiful Soup doesn't have |
| `edit.blood` | Changing the tree |
| `output.blood`, `sink.blood`, `entity.blood` | A tree to markup |
| `bsoup_tests.blood` | The tests |

[CONTRIBUTING.md](CONTRIBUTING.md) has the other folders.

## Check a change

```sh
blood test                      # while you work
blood check && blood lint       # once, at the end. Not at the same time as blood test
python3 tools/check_docs.py     # commit first: it installs the last commit in a new project
```

| If you change | Also |
| --- | --- |
| Parsing, searching, editing, printing or encodings | Run [the comparison with Python](docs/testing.md#compare-with-python) and [the projects' own tests](docs/testing.md#beautiful-soups-and-soup-sieves-own-tests) |
| Anything that could affect speed | Run [the benchmark](docs/benchmarks.md#run-it) before and after |
| A public name | Update its `///` comment, `docs/`, `skills/bsoup/SKILL.md`, `README.md`, `examples/` and `site/www/index.html` |
| A page of documentation | Write `docs/NAME.md`, name it in `docs/site.toml`, put words to link or explain in `docs/terms.toml`, and run `blood run site.main -- --docs`, which checks the links. `blood run site.preview.main` serves the site, and reloads it as you edit |
| What a user would notice | Add a line under `## Unreleased` in [CHANGELOG.md](CHANGELOG.md) |
