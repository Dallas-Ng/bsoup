#!/usr/bin/env python3
"""Times bsoup against Python's Beautiful Soup on the same pages.

usage: python tools/bench.py BINARY [PAGE.html ...] [--rounds N]

BINARY is `blood build --release bench.main -o BINARY`. Needs beautifulsoup4, and lxml for its column.
Always runs a generated 5 MB page. Each figure is the best of N rounds, and the answers have to match.
"""
import argparse
import gc
import importlib.util
import subprocess
import tempfile
import time
from pathlib import Path

from bs4 import BeautifulSoup

STEPS = {
    "parse": None,
    "find_all": lambda s: len(s.find_all("a")),
    "select": lambda s: len(s.select("div p > a[href]:not(.external)")),
    "text": lambda s: len(s.get_text().encode()),
    "print": lambda s: len(str(s).encode()),
    "prettify": lambda s: len(s.prettify().encode()),
}


def generated():
    rows = (f'<div class="row r{i % 7}" id="d{i}"><p>Some text &amp; more <a href="/x/{i}" class="link">link {i}</a></p>'
            f"<ul><li>a<li>b</ul></div>\n" for i in range(40000))
    return "<!DOCTYPE html><html><head><title>t</title></head><body>" + "".join(rows) + "</body></html>"


def python(page, builder, rounds):
    best, counts = dict.fromkeys(STEPS, float("inf")), {}
    for _ in range(rounds):
        soup = None
        gc.collect()
        for name, step in STEPS.items():
            start = time.perf_counter()
            if step is None:
                soup = BeautifulSoup(page, builder)
            else:
                counts[name] = step(soup)
            best[name] = min(best[name], time.perf_counter() - start)
        counts["parse"] = sum(1 for _ in soup.descendants)
    return best, counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("binary")
    ap.add_argument("pages", nargs="*")
    ap.add_argument("--rounds", type=int, default=5)
    a = ap.parse_args()
    lxml = importlib.util.find_spec("lxml") is not None
    with tempfile.TemporaryDirectory() as d:
        made = Path(d) / "generated.html"
        made.write_text(generated())
        for path in [made, *map(Path, a.pages)]:
            # As Python's text mode reads it, so both sides get the same characters.
            page = path.read_text(encoding="utf-8")
            same = Path(d) / "page.html"
            same.write_text(page, encoding="utf-8")
            run = subprocess.run([a.binary, same, str(a.rounds)], capture_output=True, text=True, check=True)
            blood = {n: (int(t) / 1e9, int(c)) for n, t, c in map(str.split, run.stdout.splitlines())}
            best, counts = python(page, "html.parser", a.rounds)
            other = python(page, "lxml", a.rounds)[0] if lxml else None
            print(f"\n{path.name}, {len(page.encode()) / 1e6:.1f} MB, {counts['parse']:,} nodes\n")
            print("| Step | bsoup | Python, `html.parser` | Python, `lxml` | Against `html.parser` |\n| --- | ---: | ---: | ---: | ---: |")
            for n in STEPS:
                assert blood[n][1] == counts[n], (n, blood[n][1], counts[n])
                third = f"{other[n] * 1e3:,.0f} ms" if other else "-"
                print(f"| {n} | {blood[n][0] * 1e3:,.1f} ms | {best[n] * 1e3:,.0f} ms | {third} | {best[n] / blood[n][0]:,.0f}x faster |")


if __name__ == "__main__":
    main()
