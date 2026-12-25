# Contributing

[AGENTS.md](AGENTS.md) has the rules for the code, where things are in `pkg/bsoup/src/`, and the checks to run for
each kind of change. They are the same for people and for agents.

## Folders

| Folder | What it is |
| --- | --- |
| `pkg/bsoup/` | The package `bsoup`, and all that `blood pkg add` installs: the library in `src/`, the skill for agents in `skills/` |
| `docs/` | The documentation, with the order of its pages in `site.toml` and the words it explains in `terms.toml` |
| `changelog/` | [What changed](#changelog): a file for each version, and one for what comes next |
| `examples/` | Short programs with tests, and a scraper to copy |
| `tests/` | The tests of `bsoup` that only use what is public |
| `site/` | The landing page and the look of the documentation. [Its README](site/README.md) has how to run it |
| `tools/` | Scripts, listed below, the site's builder in `site/`, and the Blood programs that some of the scripts run |

| Script in `tools/` | What it does |
| --- | --- |
| `conformance.py` | [Compares bsoup with Beautiful Soup](docs/testing.md#compare-with-python) |
| `upstream.py` | [Runs Beautiful Soup's and Soup Sieve's own tests](docs/testing.md#beautiful-soups-and-soup-sieves-own-tests) on bsoup |
| `check_docs.py` | [Runs the samples in the documentation](docs/testing.md#the-documentation) |
| `bench.py`, `publish_bench.py` | [Time bsoup and other libraries](docs/benchmarks.md#run-it), and write the figures into the pages |
| `bench_xml.py` | [Times how bsoup and other libraries read XML](docs/benchmarks.md#xml), writes the figures into the page and draws the plots |
| `release.py` | Gives the package its next version. The `release` workflow runs it |
| `build.py` | Compiles the Blood half of `conformance.py`, `upstream.py` and the benchmarks |
| `well_formed.py` | Says for the first two whether XML is well-formed, by asking lxml |
| `blood_versions.py` | Writes [which versions of Blood work](docs/blood-versions.md). The `blood` workflow runs it |
| `gen_tables.py` | Writes `pkg/bsoup/src/**/*_data.blood` from Python's own tables |

## Set up

You need Blood 0.0.21, and [uv](https://docs.astral.sh/uv/) for the scripts that compare with Python. uv
installs the Python and the packages that each script names at its top.

```sh
blood pkg fetch
```

## Send a change

```sh
blood test && blood check && blood lint
uv run tools/check_docs.py
```

Commit before the second line, since it installs your last commit in a new project. On a pull
request, GitHub runs this and [the comparison with Python](docs/testing.md#on-github).

### Pull request titles

Titles follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/), and the `title` check enforces it:

```
type(scope): summary
```

The type is one of `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or
`revert`. The scope is optional, such as `parser` or `css`. Add `!` before the colon for a breaking change.
Write the summary as an instruction, with no full stop: `fix(parser): keep a stray </p>`.

Fill in every section of the pull request template.

## Changelog

If a user would notice your change, add a line to [changelog/unreleased.md](changelog/unreleased.md) in the
same pull request. Put it under one of these headings, in this order, and add the heading if it isn't there:

| Heading | What goes there |
| --- | --- |
| `## Breaking` | What a program has to change for, and how |
| `## Added` | New calls, options and pages |
| `## Changed` | What works differently, or faster |
| `## Fixed` | Wrong answers and crashes |

The `note` check asks for a line when the title starts with `feat` or `fix`, or has a `!`. If no user would
notice the change, write `Changelog: none` on a line of its own in the description of the pull request.

Write links in full, since the text is also shown on GitHub's releases page. Leave
[CHANGELOG.md](CHANGELOG.md) alone: it lists the versions, and [a release](#release) adds to it.

## The site

`blood run site.preview.main` serves the landing page and the documentation at <http://localhost:8000/>.
[site/README.md](site/README.md) has the rest: building it, adding a page, and how it is published.

## A new version of Blood

Every day the `blood` workflow looks for new releases of Blood. It lists each one in
[Blood versions](docs/blood-versions.md) as pending, runs all the checks on it, writes the result there and
opens an issue with it. If a run stops halfway, the version stays pending until the next one.

To start it yourself, open Actions on GitHub, choose `blood` and "Run workflow". Name a version to test it
again, such as one that failed before a fix, or leave it empty for those that are pending. Like
[a release](#release), it pushes to `main` with the deploy key.

To test a version by hand, install it and put it first in your `PATH`, since some checks start `blood` a second
time and would get your default version:

```sh
blood toolchain install 0.0.22
export PATH="$HOME/.blood/toolchains/v0.0.22:$PATH"
```

Then change `toolchain` in `workspace.blood`, run `blood pkg update`, commit, and run
[every check](docs/testing.md). Write the result down with the commit of bsoup that you tested:

```sh
python3 tools/blood_versions.py --record 0.0.22 works $(git rev-parse main)
```

To move bsoup to it:

1. Change `toolchain` in `workspace.blood`, and run `blood pkg update`.
2. Run the checks above, and [the benchmark](docs/benchmarks.md#run-it).
3. Change the number everywhere else that `git grep` finds the old one, except in the benchmark's results and
   `docs/blood-versions.md`.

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

The text of the release is [changelog/unreleased.md](changelog/unreleased.md), and without any there is no
release. The workflow moves it to a file named after the version, such as `changelog/0.1.0.md`, lists that in
[CHANGELOG.md](CHANGELOG.md), and leaves `unreleased.md` empty for the next one.
