# Contributing

[AGENTS.md](AGENTS.md) has the rules for the code, where things are in `pkg/bsoup/src/`, and the checks to run for
each kind of change. They are the same for people and for agents.

## Folders

| Folder | What it is |
| --- | --- |
| `pkg/bsoup/` | The package `bsoup`, and all that `blood pkg add` installs: the library in `src/`, the skill for agents in `skills/` |
| `docs/` | The documentation, with the order of its pages in `site.toml` and the words it explains in `terms.toml` |
| `examples/` | Short programs with tests, and a scraper to copy |
| `site/` | The site: the landing, privacy and terms pages in `www/`, its part that runs in the browser in `live/`, and the look of the documentation in `docs/` |
| `tools/` | Scripts, listed below, the site's builder in `site/`, and the Blood programs that two of the scripts run |

| Script in `tools/` | What it does |
| --- | --- |
| `conformance.py` | [Compares bsoup with Beautiful Soup](docs/testing.md#compare-with-python) |
| `upstream.py` | [Runs Beautiful Soup's and Soup Sieve's own tests](docs/testing.md#beautiful-soups-and-soup-sieves-own-tests) on bsoup |
| `check_docs.py` | [Runs the samples in the documentation](docs/testing.md#the-documentation) |
| `bench.py`, `publish_bench.py` | [Time bsoup and other libraries](docs/benchmarks.md#run-it), and write the figures into the pages |
| `release.py` | Gives the package its next version. The `release` workflow runs it |
| `build.py` | Compiles the Blood half of `conformance.py`, `upstream.py` and `bench.py` |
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

## The site

To preview it, from the root of the repository:

```sh
blood run site.preview.main
```

Open <http://localhost:8000/> for the landing page, or <http://localhost:8000/docs/>. When you save a source, open pages reload by themselves. If
a link is broken, they say which. After a change to `tools/site/`, the preview compiles itself again and
carries on. For another port, add `-- 8001`.

`tools/site/` builds it. The landing page is `site/www/index.html`. Its demo runs
bsoup as WebAssembly, which needs `wasm-ld`. The one that comes with Rust is found by itself. Without Rust,
run `brew install lld`, or name one in `BLOOD_WASM_LD`. The preview works without it, but the demo doesn't.

To build the site without serving it, run `blood run site.main`. With `-- --docs` it leaves the demo out.

The documentation is the Markdown in `docs/`, a few files elsewhere, and reference pages written from the
`///` comments in `pkg/bsoup/src/`. To add a page, write `docs/NAME.md` and name it in
[docs/site.toml](docs/site.toml). The build stops if a page is missing there, or if a link or an anchor
goes nowhere.

To link a name such as Blood, or to explain a technical word when a reader points at it, add it to
[docs/terms.toml](docs/terms.toml). The build marks the first use on each page, and the Markdown stays as
it is.

To show several ways to do one thing in one box with tabs, write their code blocks one after the other and
give each a title: ```` ```sh title="Terminal" ````. GitHub shows them one below the other, without titles.

Every ```` ```blood ```` sample runs as part of its page's test. One that can't, such as a part of `package.blood`,
needs a title, which also keeps it out of the test. In the tutorial and in Test your scraper, a title names a
file: the blocks for each file are joined in order, and the result is tested as a project.

The build also writes the 404 page, `sitemap.xml` and the `llms.txt` files, and makes links to other sites
open a new tab, so none of that is done by hand.

The `site` workflow publishes the site to GitHub Pages when a change to it or to the library is merged
into `main`. You can also run it yourself.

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
published. "Only check" stops before publishing. Run the `site` workflow afterwards, so that the landing
page gives the new version too.

Write what changed under `## Unreleased` at the top of [CHANGELOG.md](CHANGELOG.md) as you go. That
becomes the text of the release, and without it there is no release.
