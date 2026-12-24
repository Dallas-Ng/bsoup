#!/usr/bin/env python3
"""Runs Beautiful Soup's and Soup Sieve's own tests against bsoup.

usage: python tools/upstream.py [--suite bs4|soupsieve] [--update] [-k EXPRESSION]

Needs `blood`, and beautifulsoup4, soupsieve, pytest, lxml and html5lib installed.
Downloads both projects' tests at the versions bsoup follows, and runs them unmodified. While they run,
tools/upstream/recorder.py has bsoup answer the same calls. Exits 1 if an answer differs, if a test
fails, or if what was left out isn't what tools/upstream/left_out.json and docs/testing.md say. `--update`
writes that file, and the tables in docs/testing.md.
"""
import argparse
import collections
import hashlib
import json
import os
import subprocess
import sys
import tarfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from build import ROOT, build

HERE = ROOT / "tools" / "upstream"
LIST = HERE / "left_out.json"
SOURCES = {
    "bs4": ("beautifulsoup4", "4.15.0", "288e3ca7d54b06f2ac191970bc275c1939cb46d450b255bf6718b04aa37ab4f7", "bs4/tests"),
    "soupsieve": ("soupsieve", "4.1.6", "7bf8e1f92ffd3fffa5ed6e6bea5522ffebb7ea54e1d50e53552f3f5973bd6290", "tests"),
}
PARSERS = ["test_fuzz", "test_html5lib", "test_lxml"]
NOTHING = "nothing that bsoup has"
DOCS = ROOT / "docs" / "testing.md"
MARKS = "<!-- upstream -->", "<!-- /upstream -->"
# Every reason has to be in one of these, so that a new one can't go unnoticed.
GROUPS = {
    "It needs lxml, html5lib or XML. bsoup only has the equivalent of `html.parser`": [
        "XML", "another parser", "a tree that html.parser can't build", "a piece of another parser's tree",
        "another parser's tree, except for selectors", "another parser's tree after an edit", "an answer that depends on the parser",
        "a strainer given a prefix, which only XML has", "a document class of the test's own", "skipped: Skipped: html5lib-specific problems",
        "skipped: Skipped: lxml not installed, cannot parse XML document",
    ],
    "It is about Python itself: its classes, functions, types, pickles or memory": [
        NOTHING, "a search with a Python function", "a formatter with a Python function", "a formatter class of the test's own",
        "a parser option with a Python function", "a dictionary class of the test's own", "a node class of the test's own",
        "node classes of the test's own", "a parser made by the test", "a document loaded from a pickle", "a test of Python's memory",
        "an attribute value that isn't text", "a tag made invisible by hand", "a tree changed by hand", "text given to UnicodeDammit",
        "a node of another document",
    ],
    "It uses an option or an encoding that bsoup doesn't have": [
        "a parser option: multi_valued_attributes", "a parser option: string_containers", "a parser option: store_line_numbers",
        "a custom selector", "a Soup Sieve option", "an error that isn't about syntax", "a second list of encodings to try",
        "another way to handle encoding errors", "looking for a declared encoding with other options",
        "the text of chosen kinds, joined or stripped", "an encoding that bsoup doesn't have",
        "smart_quotes_to, which is a listed difference",
    ],
    "bsoup answers differently on purpose": [
        "an escaped star, which is a listed difference", "no encoding left to try, which is a listed difference",
    ],
}
GROUP_OF = {why: group for group, reasons in GROUPS.items() for why in reasons}


def download(url, digest, to):
    """Gets a file, unless it is there. Nothing in it runs or is kept before it matches `digest`."""
    data = to.read_bytes() if to.exists() else subprocess.run(["curl", "-fsSL", "--retry", "5", "--max-time", "120", url], capture_output=True, check=True).stdout
    if hashlib.sha256(data).hexdigest() != digest:
        sys.exit(f"{to if to.exists() else url} isn't what was expected")
    to.write_bytes(data)
    return to


def fetch(suite):
    """The folder with a project's source, from PyPI, checked against the hash above."""
    name, version, digest, _ = SOURCES[suite]
    folder = ROOT / "build" / "upstream"
    file = f"{name}-{version}.tar.gz"
    folder.mkdir(parents=True, exist_ok=True)
    archive = download(f"https://files.pythonhosted.org/packages/source/{name[0]}/{name}/{file}", digest, folder / file)
    # Again each time, so that nobody's change to a test counts.
    with tarfile.open(archive) as t:
        t.extractall(folder, filter="data")
    return folder / f"{name}-{version}"


def run(job):
    """Runs some test files in one process, and returns what became of each test."""
    suite, folder, files, binary, only = job
    # Beautiful Soup's tests use lxml if it is there. Only the tests of other parsers get to see it.
    parsers = "1" if files[0].stem in PARSERS else ""
    out = ROOT / "build" / "upstream" / f"{suite}-{files[0].stem}.json"
    out.unlink(missing_ok=True)
    env = os.environ | {"UPSTREAM_SUITE": suite, "UPSTREAM_PARSERS": parsers, "UPSTREAM_BINARY": str(binary), "UPSTREAM_RESULTS": str(out),
                        "PYTHONPATH": os.pathsep.join([str(HERE), str(folder)]), "PYTHONHASHSEED": "0"}
    command = [sys.executable, "-m", "pytest", "-p", "recorder", "-p", "no:cacheprovider", "-q", "--tb=short", *(["-k", only] if only else []), *files]
    r = subprocess.run(command, cwd=folder, env=env, capture_output=True, text=True)
    # 5 is no tests in these files.
    if r.returncode not in (0, 1, 5) or not out.exists():
        return {}, r.stdout + r.stderr
    return json.loads(out.read_text()), r.stdout if r.returncode == 1 else ""


def left_out(results):
    """Each reason that some of a test wasn't compared, with the tests."""
    out = collections.defaultdict(list)
    for test, r in sorted(results.items()):
        if r["status"] == "skipped":
            out["skipped: " + r["why"][0]].append(test)
        elif r["status"] == "same":
            for why in r["why"] or ([] if r["answers"] else [NOTHING]):
                out[why].append(test)
    return dict(sorted(out.items()))


def numbers(all_of):
    """How many tests there are, and how many were compared in full, in part, not at all, and skipped."""
    same = [r for r in all_of if r["status"] == "same"]
    return [len(all_of), sum(bool(r["answers"] and not r["why"]) for r in same), sum(bool(r["answers"] and r["why"]) for r in same),
            sum(not r["answers"] for r in same), sum(r["status"] == "skipped" for r in all_of)]


def tables(results):
    """What docs/testing.md says about both projects' tests."""
    counts = [numbers(results[s].values()) for s in SOURCES]
    out = ["", "| Tests | Beautiful Soup | Soup Sieve |", "| --- | --- | --- |"]
    for name, *row in zip(["All of them", "Compared in full", "Compared in part", "Not compared", "Skip themselves"], *counts):
        out.append(f"| {name} | {row[0]} | {row[1]} |")
    out += ["", "| Why something is left out | Beautiful Soup | Soup Sieve |", "| --- | --- | --- |"]
    groups = [collections.defaultdict(set) for _ in SOURCES]
    for suite, group in zip(SOURCES, groups):
        for why, tests in left_out(results[suite]).items():
            group[GROUP_OF[why]].update(tests)
    for group in GROUPS:
        out.append(f"| {group} | {len(groups[0][group])} | {len(groups[1][group])} |")
    return "\n".join(out + ["", ""])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", choices=SOURCES)
    ap.add_argument("--update", action="store_true")
    ap.add_argument("-k", dest="only")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    a = ap.parse_args()
    if a.update and a.only:
        ap.error("--update needs every test, so it doesn't go with -k")
    binary = build("conformance")
    suites = [a.suite] if a.suite else list(SOURCES)
    jobs = []
    for suite in suites:
        folder = fetch(suite)
        files = sorted((folder / SOURCES[suite][3]).rglob("test_*.py"), key=lambda f: -f.stat().st_size)
        alone = [[f] for f in files if f.stem in PARSERS]
        files = [f for f in files if [f] not in alone]
        shards = [files[i::a.jobs] for i in range(min(a.jobs, len(files)))] + alone
        jobs += [(suite, folder, shard, binary, a.only) for shard in shards]
    if "bs4" in suites:
        # Not one of theirs, so it isn't in their numbers.
        jobs.append(("crashes", fetch("bs4"), [HERE / "test_crashes.py"], binary, a.only))
    results, failed = {s: {} for s in [*suites, "crashes"]}, False
    with ThreadPoolExecutor(a.jobs) as pool:
        for job, (found, log) in zip(jobs, pool.map(run, jobs)):
            results[job[0]] |= found
            if log:
                failed = True
                print(log)
    known = json.loads(LIST.read_text()) if LIST.exists() else {}
    for suite in suites:
        name, version, *_ = SOURCES[suite]
        all_of = results[suite].values()
        total, full, part, none, skipped = numbers(all_of)
        print(f"{name} {version}: {total} tests, {sum(r['status'] == 'differs' for r in all_of)} differ")
        print(f"  {full} compared in full and {part} in part, with {sum(r.get('answers', 0) for r in all_of):,} answers the same")
        print(f"  {none} not compared, and {skipped} skipped by the test itself")
        found = left_out(results[suite])
        for why in found.keys() - GROUP_OF.keys():
            failed = True
            print(f"  A new reason to leave something out, which needs a place in GROUPS: {why}")
        if a.update:
            known[suite] = found
        elif not a.only and found != known.get(suite):
            failed = True
            old = {(why, t) for why, tests in known.get(suite, {}).items() for t in tests}
            new = {(why, t) for why, tests in found.items() for t in tests}
            print("  This isn't what tools/upstream/left_out.json says. If it is right, run this again with --update.")
            for sign, rows in ("+", new - old), ("-", old - new):
                for why, t in sorted(rows)[:20]:
                    print(f"  {sign} {t}: {why}")
    crashes = results["crashes"].values()
    if crashes:
        print(f"Files from fuzzers: {len(crashes)}, {sum(r['status'] != 'same' or bool(r['why']) for r in crashes)} differ")
        failed |= any(r["status"] != "same" or r["why"] for r in crashes)
    if len(suites) == len(SOURCES) and not a.only and not failed:
        text = DOCS.read_text()
        start, end = text.index(MARKS[0]) + len(MARKS[0]), text.index(MARKS[1])
        table = "\n" + tables(results)
        if a.update:
            DOCS.write_text(text[:start] + table + text[end:])
        elif text[start:end] != table:
            failed = True
            print("The tables in docs/testing.md are out of date. Run this again with --update.")
    if a.update and not failed:
        LIST.write_text(json.dumps(known, indent=1, ensure_ascii=False) + "\n")
    sys.exit(failed)


if __name__ == "__main__":
    main()
