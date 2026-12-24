#!/usr/bin/env python3
"""Keeps the table in docs/blood-versions.md of which versions of Blood work. The `blood` workflow runs this.

usage: python3 tools/blood_versions.py --look [VERSION]
       python3 tools/blood_versions.py --record VERSION works|fails COMMIT [RUN]

--look adds each new release of Blood as pending, and prints every pending version as JSON. With a VERSION,
that one becomes pending again, and is the only one printed. It needs `gh`.
--record writes a result: the commit of bsoup that was tested, and the address of the run on GitHub.
Without RUN, the table says that it was tested by hand.
"""
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PAGE = Path(__file__).resolve().parent.parent / "docs/blood-versions.md"
REPO = "https://github.com/dallas-ng/bsoup"
HEAD = "| Blood | Result | bsoup | Tested |\n| --- | --- | --- | --- |\n"
BLOCK = re.compile(r"(<!-- versions.*?-->\n)(.*?)(<!-- /versions -->)", re.S)
VERSION = re.compile(r"\d+\.\d+\.\d+")
RESULTS = {"works": "Works", "fails": "**Fails**"}
PENDING = "Pending | | |"


def releases():
    """Every version of Blood that is out, without drafts and previews."""
    ask = ["gh", "api", "--paginate", "repos/anomalyco/blood/releases?per_page=100",
           "--jq", ".[] | select(.draft or .prerelease | not) | .tag_name"]
    tags = subprocess.run(ask, stdout=subprocess.PIPE, text=True, check=True).stdout.split()
    return [tag[1:] for tag in tags if tag[0] == "v" and VERSION.fullmatch(tag[1:])]


def read():
    """What the table says after each version."""
    return dict(re.findall(r"^\| ([\d.]+) \| (.*)$", BLOCK.search(PAGE.read_text())[2], re.M))


def write(rows):
    newest_first = sorted(rows, key=lambda v: [int(n) for n in v.split(".")], reverse=True)
    table = HEAD + "".join(f"| {v} | {rows[v]}\n" for v in newest_first)
    PAGE.write_text(BLOCK.sub(lambda m: m[1] + table + m[3], PAGE.read_text()))


def look(again=None):
    out = releases()
    if again and again not in out:
        sys.exit(f"Blood {again} isn't a release")
    rows = {version: PENDING for version in out} | read()
    if again:
        rows[again] = PENDING
    write(rows)
    print(json.dumps([again] if again else [v for v in rows if rows[v] == PENDING]))


def record(version, result, commit, run=None):
    today = datetime.now(timezone.utc).date()
    tested = f"[{today}]({run})" if run else f"{today}, by hand"
    write(read() | {version: f"{RESULTS[result]} | [`{commit[:7]}`]({REPO}/commit/{commit}) | {tested} |"})


def main():
    match sys.argv[1:]:
        case ["--look"]:
            look()
        case ["--look", version] if VERSION.fullmatch(version):
            look(version)
        case ["--record", version, "works" | "fails" as result, commit, *run] if VERSION.fullmatch(version) and len(run) < 2:
            record(version, result, commit, *run)
        case _:
            sys.exit(__doc__.split("\n\n")[1])


if __name__ == "__main__":
    main()
