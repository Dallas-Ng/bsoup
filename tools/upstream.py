#!/usr/bin/env python3
"""Runs Beautiful Soup's and Soup Sieve's own tests against bsoup.

usage: python tools/upstream.py [--suite bs4|soupsieve] [--update] [-k EXPRESSION]

Needs `blood`, and beautifulsoup4, soupsieve, pytest, lxml and html5lib installed.
Downloads both projects' tests at the versions bsoup follows, and runs them unmodified. While they run,
tools/upstream/recorder.py has bsoup answer the same calls. Exits 1 if an answer differs, if a test
fails, or if what was left out isn't what tools/upstream/left_out.json says. `--update` writes that file.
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
NOTHING = "nothing that bsoup has"


def fetch(suite):
    """The folder with a project's source, from PyPI, checked against the hash above."""
    name, version, digest, _ = SOURCES[suite]
    folder = ROOT / "build" / "upstream"
    archive = folder / f"{name}-{version}.tar.gz"
    folder.mkdir(parents=True, exist_ok=True)
    if not archive.exists():
        subprocess.run([sys.executable, "-m", "pip", "download", "--quiet", "--no-deps", "--no-binary", ":all:", "--dest", folder, f"{name}=={version}"], check=True)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != digest:
        sys.exit(f"{archive} isn't the {name} {version} that was expected")
    # Again each time, so that nobody's change to a test counts.
    with tarfile.open(archive) as t:
        t.extractall(folder, filter="data")
    return folder / f"{name}-{version}"


def run(job):
    """Runs some test files in one process, and returns what became of each test."""
    suite, folder, files, binary, only = job
    out = ROOT / "build" / "upstream" / f"{suite}-{files[0].stem}.json"
    out.unlink(missing_ok=True)
    env = os.environ | {"UPSTREAM_SUITE": suite, "UPSTREAM_BINARY": str(binary), "UPSTREAM_RESULTS": str(out),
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
            out["skipped by the test itself"].append(test)
        elif r["status"] == "same":
            for why in r["why"] or ([] if r["answers"] else [NOTHING]):
                out[why].append(test)
    return dict(sorted(out.items()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", choices=SOURCES)
    ap.add_argument("--update", action="store_true")
    ap.add_argument("-k", dest="only")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    a = ap.parse_args()
    binary = build("conformance")
    suites = [a.suite] if a.suite else list(SOURCES)
    jobs = []
    for suite in suites:
        folder = fetch(suite)
        files = sorted((folder / SOURCES[suite][3]).rglob("test_*.py"), key=lambda f: -f.stat().st_size)
        shards = [files[i::a.jobs] for i in range(min(a.jobs, len(files)))]
        jobs += [(suite, folder, shard, binary, a.only) for shard in shards]
    results, failed = {s: {} for s in suites}, False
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
        same = [r for r in all_of if r["status"] == "same" and r["answers"]]
        print(f"{name} {version}: {len(all_of)} tests, {sum(r['status'] == 'differs' for r in all_of)} differ")
        print(f"  {sum(not r['why'] for r in same)} compared in full and {sum(bool(r['why']) for r in same)} in part, with {sum(r['answers'] for r in same):,} answers the same")
        print(f"  {sum(r['status'] == 'same' and not r['answers'] for r in all_of)} not compared, and {sum(r['status'] == 'skipped' for r in all_of)} skipped by the test itself")
        found = left_out(results[suite])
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
    if a.update and not failed:
        LIST.write_text(json.dumps(known, indent=1, ensure_ascii=False) + "\n")
    sys.exit(failed)


if __name__ == "__main__":
    main()
