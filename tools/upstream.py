#!/usr/bin/env -S uv run
# /// script
# requires-python = "==3.12.5"
# dependencies = ["beautifulsoup4==4.15.0", "soupsieve==4.1.6", "pytest==9.2.0", "pytest-xdist==3.9.0", "lxml==6.2.1", "html5lib==1.1"]
# ///
"""Runs Beautiful Soup's, Soup Sieve's and Python's own tests against bsoup.

usage: uv run tools/upstream.py [--suite bs4|soupsieve|crashes|codecs] [--update] [-k EXPRESSION]

Needs `blood`. uv installs the Python and the packages named above.
Downloads both projects' tests at the versions bsoup follows, and runs them unmodified. While they run,
tools/upstream/recorder.py has bsoup answer the same calls. Python's tests of its East Asian encodings run
on bsoup itself: see tools/upstream/test_codecs.py. Exits 1 if an answer differs, if a test
fails, or if what was left out isn't what tools/upstream/left_out.json and docs/testing.md say. `--update`
writes that file, and the tables in docs/testing.md.
"""
import argparse
import collections
import hashlib
import json
import os
import re
import shutil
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
# The Python that bsoup follows, for the tests of its encodings.
PYTHON = "https://www.python.org/ftp/python/3.12.5/Python-3.12.5.tgz", "38dc4e2c261d49c661196066edbfb70fdb16be4a79cc8220c224dfeb5636d405"
# The published tables that those check with, from where they say. It has no https, so the hashes matter.
TABLES = "http://www.pythontest.net/unicode/", {
    "BIG5.TXT": "f7f83d802c624a73d01b9c68d97b2a178a7608fde52f4f7d4bf2bb668c0a86d2",
    "BIG5HKSCS-2004.TXT": "ccb6fe7b243fe72fa76fc58e7e79c860f066cccc7de9ee5f08338407f48a0b77",
    "CP932.TXT": "c9bc0b0cd42e0fbcb82a09635bb5abed86afbdd4abc9e76fa5716638217cb59f",
    "CP936.TXT": "b86f601c575e9ab457380b6f7abef03c75499cc6075bdc8b4b27f3f2de74bf6a",
    "CP949.TXT": "f57e6fef9d1ed44f445e319a8e1b879ce6b6064520ab571c341e47b892e32abc",
    "CP950.TXT": "ed403857b05e07ecd5667c7eff6b25898cb1fefe2d06cfe718d82d631e6058b6",
    "EUC-CN.TXT": "dfbe6f9676f0c6336cbb3e0fdbfa513f1c0dd54de7ffa694731b1e8650a1acd5",
    "EUC-JISX0213.TXT": "73a52d41ef6afb044bdebf1970a97ebb4872a8719eba3c550ad4049a18012efb",
    "EUC-JP.TXT": "3570b41a22b542be3f8bd9e3624ce8df9460d1396f17ec8ba4c43615d32f5e15",
    "EUC-KR.TXT": "5868184f682d9d61fb7a61385d187d248c19e2b48c9054da63a4e98c95aadbf8",
    "JOHAB.TXT": "298fcd7c904af23eb7e7f1c8e4b48080a4b4081e5d4ed2eac969a2d7492620b7",
    "SHIFTJIS.TXT": "55d52f4e81e827582cc3f05184516b1f57342d5885e8e6c73db890f15372b65b",
    "SHIFT_JISX0213.TXT": "45d5d4ba821925e72740f4ae23130f17e6bbf5be6de1d501709a64a8a75a5c78",
    "gb-18030-2000.xml": "a0eccd5460cff9d5ea32194369971286c11af80fb1b09c4d9d77ff046e22b5cc",
}
PARSERS = ["test_fuzz", "test_html5lib", "test_lxml"]
NOTHING = "nothing that bsoup has"
DOCS = ROOT / "docs" / "testing.md"
MARKS = "<!-- upstream -->", "<!-- /upstream -->"
# Every reason has to be in one of these, so that a new one can't go unnoticed.
GROUPS = {
    "It needs html5lib, lxml's HTML, or something that bsoup's XML doesn't do": [
        "a selector on XML", "XML that isn't well-formed", "a new tag with a namespace", "HTML that a test calls XML", "another parser", "a tree that html.parser can't build", "a piece of another parser's tree",
        "another parser's tree, except for selectors", "another parser's tree after an edit", "an answer that depends on the parser",
        "a document class of the test's own", "skipped: Skipped: html5lib-specific problems",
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
        "a parser option: multi_valued_attributes", "a parser option: string_containers", "a parser option: store_line_numbers", "a parser option: huge_tree",
        "custom selectors that Python has compiled already", "a Soup Sieve option", "an error that isn't about syntax", "a second list of encodings to try",
        "another way to handle encoding errors", "looking for a declared encoding with other options",
        "the text of chosen kinds, joined or stripped", "an encoding that bsoup doesn't have",
    ],
    "bsoup answers differently on purpose": [
        "an escaped star, which is a listed difference", "a DOCTYPE that declares an entity, which is a listed difference",
        "entities that lxml loses, which is a listed difference", "no encoding left to try, which is a listed difference",
    ],
}
GROUP_OF = {why: group for group, reasons in GROUPS.items() for why in reasons}


def download(url, digest, to):
    """Gets a file, unless it is there. Nothing in it runs or is kept before it matches `digest`."""
    data = to.read_bytes() if to.exists() else subprocess.run(["curl", "-fsSL", "--retry", "5", "--retry-all-errors", "--max-time", "120", url], capture_output=True, check=True).stdout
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


def fetch_codecs():
    """The folder with Python's tests of its East Asian encodings, and the tables they check with."""
    folder = ROOT / "build" / "upstream" / "python"
    tables = folder / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    url, digests = TABLES
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda f: download(url + f, digests[f], tables / f), digests))
    with tarfile.open(download(*PYTHON, folder / "python.tgz")) as t:
        for m in t:
            m.name = m.name.partition("/Lib/")[2]
            if re.match(r"test/(__init__\.py|support/|cjkencodings/|multibytecodec_support|test_codec(encodings|maps)_)", m.name):
                t.extract(m, folder, filter="data")
    return folder


def run(suite, folder, files, binary, only, processes):
    """Runs some test files, and returns what became of each test."""
    # Beautiful Soup's tests use lxml if it is there. Only the tests of other parsers get to see it.
    parsers = "1" if files[0].stem in PARSERS else ""
    # Each process writes what it ran to a file of its own.
    out = ROOT / "build" / "upstream" / "results"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    env = os.environ | {"UPSTREAM_SUITE": suite, "UPSTREAM_PARSERS": parsers, "UPSTREAM_BINARY": str(binary), "UPSTREAM_RESULTS": str(out),
                        "UPSTREAM_TABLES": str(ROOT / "build" / "upstream" / "python" / "tables"),
                        "PYTHONPATH": os.pathsep.join([str(HERE), str(folder), str(ROOT / "tools")]), "PYTHONHASHSEED": "0"}
    command = [sys.executable, "-m", "pytest", "-p", "recorder", "-p", "no:cacheprovider", "-n", str(processes), "--maxschedchunk", "1", "-q", "--tb=short", *(["-k", only] if only else []), *files]
    r = subprocess.run(command, cwd=folder, env=env, capture_output=True, text=True)
    # 5 is no tests in these files.
    found = [json.loads(f.read_text()) for f in out.iterdir()]
    if r.returncode not in (0, 1, 5) or not found:
        return {}, r.stdout + r.stderr
    return dict(collections.ChainMap(*found)), r.stdout if r.returncode == 1 else ""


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


def columns(table, suites):
    """What a table from `tables` says about these suites."""
    keep = [1] + [2 + list(SOURCES).index(s) for s in suites]
    rows = [line.split("|") for line in table.split("\n")]
    return [[row[k] for k in keep] if len(row) == 5 else row for row in rows]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", choices=[*SOURCES, "crashes", "codecs"])
    ap.add_argument("--update", action="store_true")
    ap.add_argument("-k", dest="only")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    a = ap.parse_args()
    if a.update and a.only:
        ap.error("--update needs every test, so it doesn't go with -k")
    binary = build("conformance", lto="off")
    suites = [a.suite] if a.suite in SOURCES else [] if a.suite else list(SOURCES)
    jobs = []
    for suite in suites:
        folder = fetch(suite)
        files = sorted((folder / SOURCES[suite][3]).rglob("test_*.py"))
        parsers = [f for f in files if f.stem in PARSERS]
        jobs += [(suite, folder, group) for group in ([f for f in files if f not in parsers], parsers) if group]
    if a.suite in (None, "crashes"):
        # Not one of theirs, so it isn't in their numbers.
        jobs.append(("crashes", fetch("bs4"), [HERE / "test_crashes.py"]))
    if a.suite in (None, "codecs"):
        jobs.append(("codecs", fetch_codecs(), [HERE / "test_codecs.py"]))
    results, failed = {s: {} for s in [*suites, "crashes", "codecs"]}, False
    for job in jobs:
        found, log = run(*job, binary, a.only, a.jobs)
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
    codecs = collections.Counter(r["status"] for r in results["codecs"].values())
    if codecs:
        print(f"Python's East Asian encodings: {codecs.total()} tests, {codecs.total() - codecs['same'] - codecs['skipped']} fail, {codecs['skipped']} skipped by the test itself")
    if suites and not a.only and not failed:
        text = DOCS.read_text()
        start, end = text.index(MARKS[0]) + len(MARKS[0]), text.index(MARKS[1])
        table = "\n" + tables({s: results.get(s, {}) for s in SOURCES})
        if a.update and len(suites) == len(SOURCES):
            DOCS.write_text(text[:start] + table + text[end:])
        elif not a.update and columns(text[start:end], suites) != columns(table, suites):
            failed = True
            print("The tables in docs/testing.md are out of date. Run this again with --update.")
    if a.update and not failed:
        LIST.write_text(json.dumps(known, indent=1, ensure_ascii=False) + "\n")
    if not failed:
        print("ok: bsoup gives the answers that the tests expect")
    sys.exit(failed)


if __name__ == "__main__":
    main()
