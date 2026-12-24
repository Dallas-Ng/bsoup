# Contributing

| Folder | What it is |
| --- | --- |
| `src/` | The library, package `bsoup` |
| `examples/` | Short programs, with tests |
| `docs/` | The guides |
| `site/` | The landing page: `www/`, and in `live/` what it runs in the browser |
| `skills/` | The skill for agents that use the package |
| `tools/` | Scripts that compare with Python, time, check the docs and build the page, and the generator for the `*_data.blood` tables |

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

The page runs `bsoup` as WebAssembly, so this needs `wasm-ld`: `brew install lld`, or name one
in `BLOOD_WASM_LD`. The page itself is `site/www/index.html`. The `site` workflow publishes it to GitHub
Pages when you run it.

## Releasing

A release is a tag such as `v0.1.0`, which is what `blood pkg add` takes. To make one, open Actions on
GitHub, choose `release` and "Run workflow", and say what kind it is:

| Choice | When | From 0.1.0 |
| --- | --- | --- |
| `patch` | Fixes that no program has to change for | 0.1.1 |
| `minor` | New calls. Before 1.0, also changes that break programs | 0.2.0 |
| `major` | Changes that break programs, once past 1.0. Before that, the step to 1.0 | 1.0.0 |
| `first` | Only the first release, which keeps the version there is | 0.1.0 |

The workflow writes the new version in every file that names it and runs all the checks on the result.
Then it pushes that commit with its tag, and publishes the release. If a check fails, nothing is
published. "Only check" stops before publishing. Run the `site` workflow afterwards, so that the landing
page gives the new version too.

Write what changed under `## Unreleased` at the top of [CHANGELOG.md](CHANGELOG.md) as you go. That
becomes the text of the release, and without it there is no release.

## Comparing with Python

A change to parsing, searching, editing or printing has to agree with Beautiful Soup:

```sh
python3 -m venv .venv && .venv/bin/pip install beautifulsoup4==4.15.0 soupsieve==4.1.6
.venv/bin/python tools/conformance.py
```

The exact reference is Python 3.12.5. [docs/testing.md](docs/testing.md) says what each
suite compares. Where `bsoup` differs on purpose, say so in
[docs/from-python.md](docs/from-python.md#differences).

If it could change the speed, time it before and after with `.venv/bin/python tools/bench.py --only ''`.
[docs/benchmarks.md](docs/benchmarks.md) has the rest.
