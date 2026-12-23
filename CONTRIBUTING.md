# Contributing

| Folder | What it is |
| --- | --- |
| `src/` | The library, package `bsoup` |
| `cli/` | The `bsoup` command |
| `examples/` | Short programs, with tests |
| `docs/` | The guides |
| `conformance/`, `bench/` | Programs that `tools/` compares and times against Python |
| `site/` | The landing page, and its demo in Blood |
| `skills/` | The skill for agents that use the package |
| `tools/` | Scripts, and the generator for the `*_data.blood` tables |

Before you send a change:

```sh
blood check && blood lint && blood test
python3 tools/check_docs.py
```

`check_docs.py` makes a new project, adds this package to it from your last commit, and runs the
README's program and every sample in `docs/`, the skill and the landing page.

## The landing page

```sh
python3 tools/build_site.py
python3 -m http.server -d build/site
```

The demo is `bsoup` and Blood's `ui` package, built to WebAssembly, so this needs `wasm-ld`: `brew
install lld`, or name one in `BLOOD_WASM_LD`. The page itself is `site/www/index.html`. The `site`
workflow publishes it to GitHub Pages when you run it.

## Comparing with Python

A change to parsing, searching, editing or printing has to agree with Beautiful Soup:

```sh
python3 -m venv .venv && .venv/bin/pip install beautifulsoup4==4.15.0 soupsieve==4.1.6 lxml
blood build --release conformance.main -o build/conformance
.venv/bin/python tools/conformance.py build/conformance --cases 100000
```

The exact reference is Python 3.12.5. Where `bsoup` differs on purpose, say so in
[docs/from-python.md](docs/from-python.md#differences).

## Timing

```sh
blood build --release bench.main -o build/bench
.venv/bin/python tools/bench.py build/bench page.html
```
