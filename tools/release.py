#!/usr/bin/env python3
"""Gives the package its next version everywhere it is written. The `release` workflow runs this.

usage: python3 tools/release.py patch|minor|major|first
       python3 tools/release.py --check
       python3 tools/release.py --notes

`first` keeps the version there is, for a package that was never released. --check says whether every
file names the same version. --notes prints what the changelog says about the latest one.
"""
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Where the version is written, and around what. The package's own comes first.
PLACES = {
    "pkg/bsoup/package.blood": ['version: "{}"'],
    "README.md": ["bsoup@v{}", r"Version {}\."],
    "pkg/bsoup/README.md": ["bsoup@v{}", r"Version {}\."],
    "docs/getting-started.md": ["bsoup@v{}"],
    "docs/tutorial.md": ["bsoup@v{}"],
    "examples/scrape/package.blood": ['bsoup.git", tag: "v{}"'],
    "site/www/index.html": ["bsoup@v{}"],
    "site/www/llms.txt": ["bsoup@v{}", "bsoup/v{}/"],
    "pkg/bsoup/skills/bsoup/SKILL.md": ["bsoup@v{}"],
}
NUMBER = r"(\d+\.\d+\.\d+)"


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()


def current():
    """The version of the package. Stops if another file names a different one."""
    found = []
    for path, forms in PLACES.items():
        text = (ROOT / path).read_text()
        for form in forms:
            numbers = re.findall(form.format(NUMBER), text)
            if not numbers:
                sys.exit(f"{path} should name the version")
            found += [(path, n) for n in numbers]
    version = found[0][1]
    wrong = sorted({f"{path} says {n}" for path, n in found if n != version})
    if wrong:
        sys.exit(f"pkg/bsoup/package.blood says {version}, but {', '.join(wrong)}")
    for path in git("grep", "-lE", r'bsoup(@|/|\.git", tag: ")v[0-9]+\.[0-9]+\.[0-9]+'):
        if path not in PLACES:
            sys.exit(f"{path} names a version, so add it to PLACES in tools/release.py")
    return version


def raised(version, part):
    major, minor, patch = map(int, version.split("."))
    return {"major": f"{major + 1}.0.0", "minor": f"{major}.{minor + 1}.0", "patch": f"{major}.{minor}.{patch + 1}"}[part]


def sections():
    """The changelog, as {heading: text}, newest first."""
    parts = re.split(r"^## (.*)\n", (ROOT / "CHANGELOG.md").read_text(), flags=re.M)[1:]
    return {head: text.strip() for head, text in zip(parts[::2], parts[1::2])}


def main():
    what = sys.argv[1] if len(sys.argv) == 2 else ""
    if what not in ("patch", "minor", "major", "first", "--check", "--notes"):
        sys.exit(__doc__.split("\n\n")[1])
    old = current()
    if what == "--check":
        return print(f"ok: every file says {old}")
    if what == "--notes":
        return print(next(text for head, text in sections().items() if head.split()[0] == old))
    tags = git("tag", "--list", "v*")
    if what == "first" and tags:
        sys.exit(f"{tags[-1]} is out already, so choose patch, minor or major")
    if what != "first" and f"v{old}" not in tags:
        sys.exit(f"{old} was never released, so choose first")
    if not sections().get("Unreleased"):
        sys.exit('CHANGELOG.md has nothing under "## Unreleased"')
    new = old if what == "first" else raised(old, what)
    for path, forms in PLACES.items():
        text = (ROOT / path).read_text()
        for form in forms:
            text = re.sub(form.format(NUMBER), lambda m: m[0].replace(old, new), text)
        (ROOT / path).write_text(text)
    log = ROOT / "CHANGELOG.md"
    log.write_text(log.read_text().replace("## Unreleased\n", f"## {new} ({date.today()})\n", 1))
    print(current())


if __name__ == "__main__":
    main()
