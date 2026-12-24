# Contributing

[AGENTS.md](AGENTS.md) has the rules for the code, where things are in `pkg/bsoup/src/`, and the checks to run for
each kind of change. They are the same for people and for agents.

## Folders

| Folder | What it is |
| --- | --- |
| `pkg/bsoup/` | The package `bsoup`, and all that `blood pkg add` installs: the library in `src/`, the skill for agents in `skills/` |
| `docs/` | The guides |
| `examples/` | Short programs with tests, and a scraper to copy |
| `site/` | The landing page: `www/`, and in `live/` the part that runs in the browser |
| `tools/` | Scripts, listed below |

| Script in `tools/` | What it does |
| --- | --- |
| `conformance.py` | [Compares bsoup with Beautiful Soup](docs/testing.md#compare-with-python) |
| `upstream.py` | [Runs Beautiful Soup's and Soup Sieve's own tests](docs/testing.md#beautiful-soups-and-soup-sieves-own-tests) on bsoup |
| `check_docs.py` | [Runs the samples in the documentation](docs/testing.md#the-documentation) |
| `bench.py`, `publish_bench.py` | [Time bsoup and other libraries](docs/benchmarks.md#run-it), and write the figures into the pages |
| `build_site.py` | Builds the landing page |
| `release.py` | Gives the package its next version. The `release` workflow runs it |
| `gen_tables.py` | Writes `pkg/bsoup/src/**/*_data.blood` from Python's own tables |

## Set up

You need Blood 0.0.21. The scripts that compare with Python also need Python 3.12.5 and these:

```sh
blood pkg fetch
python3 -m venv .venv
.venv/bin/pip install beautifulsoup4==4.15.0 soupsieve==4.1.6 pytest==9.2.0 lxml==6.2.1 html5lib==1.1
```

## Send a change

```sh
blood test && blood check && blood lint
python3 tools/check_docs.py
```

Commit before the second line, since it installs your last commit in a new project. On a pull
request, GitHub runs whatever your change can affect of this and
[the comparison with Python](docs/testing.md#on-github).

### Pull request titles

Titles follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/), and a check enforces it:

```
type(scope): summary
```

The type is one of `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or
`revert`. The scope is optional, such as `parser` or `css`. Add `!` before the colon for a breaking change.
Write the summary as an instruction, with no full stop: `fix(parser): keep a stray </p>`.

Fill in every section of the pull request template.

## Landing page

```sh
python3 tools/build_site.py
python3 -m http.server -d build/site
```

The page is `site/www/index.html`. It runs bsoup as WebAssembly, so building it needs `wasm-ld`:
`brew install lld`, or name one in `BLOOD_WASM_LD`. The `site` workflow publishes it to GitHub Pages when
a change to the page or the library is merged into `main`. You can also run it yourself.

If the site or its demo starts to store or send something, or to load it from elsewhere, change
`site/www/privacy.html` and its date in the same pull request.

## A new version of Blood

Every day the `blood` workflow looks for a new release of Blood. If there is one, it runs all the checks
on it and opens an issue that says whether they pass. To test the latest again, run the workflow yourself.

To move bsoup to it:

1. Change `toolchain` in `workspace.blood`, and run `blood pkg update`.
2. Run the checks above, and [the benchmark](docs/benchmarks.md#run-it).
3. Change the number everywhere else that `git grep` finds the old one, except in the benchmark's results.

GitHub turns a daily workflow off when a repository has had no commits for 60 days. Turn it on again under
Actions.

## Release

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
published. "Only check" stops before publishing. The push also starts the `site` workflow, so that the landing
page gives the new version too.

`main` only takes pull requests, so the workflow pushes with a deploy key, which the ruleset lets through.
The private half is the secret `RELEASE_KEY` in the `release` environment. The ruleset lets every deploy
key with write access through, so don't add another.

Write what changed under `## Unreleased` at the top of [CHANGELOG.md](CHANGELOG.md) as you go. That
becomes the text of the release, and without it there is no release.
