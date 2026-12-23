#!/usr/bin/env python3
"""Times bsoup against Python's Beautiful Soup on the same pages.

usage: python tools/bench.py BINARY [PAGE.html ...] [--rounds N] [--size MB]

BINARY is `blood build --release bench.main -o BINARY`. Needs beautifulsoup4, and lxml for its column.
Always runs the page that bench_page.py writes, 50 MB unless told otherwise. Each figure is the best of N rounds, and the answers have to match.
"""
import argparse
import gc
import importlib.util
import re
import subprocess
import tempfile
import time
from pathlib import Path

from bs4 import BeautifulSoup

from bench_page import page as make_page

def size(texts):
    return sum(len(t.encode()) for t in texts)


def cards(s):
    total = 0
    for card in s.select("article.product:not(.sold-out)"):
        total += size([card["data-sku"], card.select_one("h3 > a").get_text(), card.select_one("span.price").get_text()])
        total += size(t.get_text() for t in card.select(".tags li"))
    return total


def tables(s):
    return size(",".join(c.get_text(strip=True) for c in row.find_all(["td", "th"]))
                for table in s.find_all("table", class_="data") for row in table.find_all("tr"))


def comments(s):
    total = 0
    for c in s.select("li.comment"):
        total += len(c.find_parents("li", class_="comment"))
        total += size([c.select_one(":scope > .meta > a.user").get_text(), c.select_one(":scope > .body").get_text(" ", strip=True)])
    return total


# The same as in bench/main.blood.
STEPS = {
    "parse": None,
    "find_all": lambda s: len(s.find_all("a")),
    "find_regex": lambda s: len(s.find_all("a", href=re.compile("^https?://"))),
    "select": lambda s: len(s.select("div p > a[href]:not(.external)")),
    "select_hard": lambda s: len(s.select("section:has(> h2[id]) p:nth-of-type(2n+1):not(.note, :empty)")),
    "links": lambda s: size(t for a in s.select("a[href]") for t in (a["href"], a.get_text())),
    "cards": cards,
    "tables": tables,
    "comments": comments,
    "text": lambda s: size([s.get_text()]),
    "print": lambda s: size([str(s)]),
    "prettify": lambda s: size([s.prettify()]),
}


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
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--size", type=float, default=50, help="megabytes of generated page, or 0 for none")
    a = ap.parse_args()
    lxml = importlib.util.find_spec("lxml") is not None
    with tempfile.TemporaryDirectory() as d:
        made = Path(d) / "generated.html"
        if a.size:
            made.write_text(make_page(a.size), encoding="utf-8")
        for path in [made] * bool(a.size) + [*map(Path, a.pages)]:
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
