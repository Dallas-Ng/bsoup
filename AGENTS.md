# bsoup

Beautiful Soup 4 and Soup Sieve, ported to Blood. To use the package, read
[skills/bsoup/SKILL.md](skills/bsoup/SKILL.md) instead: this file is for changing it.

## Rules

- **Python decides.** The right answer is whatever Beautiful Soup 4.15.0 and Soup Sieve 4.1.6 give on
  Python 3.12.5 with `html.parser`. Look at their source before you change behaviour. A deliberate
  difference goes in [docs/from-python.md](docs/from-python.md#differences).
- **No capabilities.** `package.blood` has `caps: []`. The library never reads files, the network, the
  clock or the environment.
- **No quadratic scans.** Pages can be hostile. Remember a search that failed (see `no_gt` and its
  neighbours in `src/parser.blood`), and bound anything that recurses.
- **No symbolic links.** Blood won't install a package that has one.
- **Don't edit `*_data.blood`.** `tools/gen_tables.py` writes them.
- **Don't index a const `[str; N]` in a loop.** Blood 0.0.19 copies the whole array for each read. Use
  one `str` and offsets, as the tables do.

## Check a change

```sh
blood test                      # while you work
blood check && blood lint       # once, at the end. Not at the same time as blood test
python3 tools/check_docs.py     # commit first: it installs the last commit in a new project
```

A change to parsing, searching, editing, printing or encodings also needs the comparison with Python.
[CONTRIBUTING.md](CONTRIBUTING.md) has the commands and says what each folder is.
