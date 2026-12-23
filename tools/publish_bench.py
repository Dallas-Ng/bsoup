#!/usr/bin/env python3
"""Puts the figures from tools/bench.py into the README, docs/benchmarks.md and the landing page.

usage: python3 tools/publish_bench.py RESULTS.json [--machine TEXT]

RESULTS.json is what `bench.py --save` wrote. --machine says what it ran on in your own words.
"""
import argparse
import json
import re
from pathlib import Path

from bench import ms, shared_table, steps_table, summary

ROOT = Path(__file__).resolve().parent.parent
MADE = "generated.html"
STAR = "`*`: another answer than Beautiful Soup's, from another tree or other rules for text.\n"


def put(path, text):
    """Replaces what is between the two marks in a file."""
    file = ROOT / path
    old = file.read_text()
    new, n = re.subn(r"(<!-- figures:.*? -->\n).*?(<!-- /figures -->)", lambda m: m[1] + text + m[2], old, flags=re.S)
    assert n == 1, f"{path} needs one pair of marks"
    file.write_text(new)


def title(result):
    name = "The generated page" if result["page"] == MADE else "Wikipedia's article on World War II"
    return f"{name}, {result['bytes'] / 1e6:.1f} MB and {result['answers']['bsoup']['parse']:,} nodes"


def machine_table(data, machine):
    facts = dict(data["machine"])
    if machine:
        for name in ["Processor", "Memory", "System", "Load before the run"]:
            facts.pop(name)
        facts = {"Machine": machine, **facts}
    facts["Runs of each library"] = len(data["results"][0]["ns"]["bsoup"])
    facts["Python's garbage collector"] = "on" if data["gc"] else "off"
    return "| | |\n| --- | --- |\n" + "".join(f"| {k} | {v} |\n" for k, v in facts.items())


# The landing page's chart: what to call each library there, and the jobs to choose from.
SHORT = {
    "bsoup": ("bsoup", "Blood"),
    "html.parser": ("Beautiful Soup", "Python"),
    "bs4-lxml": ("Beautiful Soup + lxml", "Python and C"),
    "lxml": ("lxml", "C, for Python"),
    "selectolax": ("selectolax", "C, for Python"),
    "scraper": ("scraper", "Rust"),
    "goquery": ("goquery", "Go"),
    "jsoup": ("jsoup", "Java"),
    "cheerio": ("cheerio + parse5", "JavaScript"),
    "cheerio-htmlparser2": ("cheerio + htmlparser2", "JavaScript"),
}
HOMES = {
    "Blood": "https://github.com/anomalyco/blood",
    "Beautiful Soup": "https://www.crummy.com/software/BeautifulSoup/",
    "lxml": "https://lxml.de/",
    "selectolax": "https://github.com/rushter/selectolax",
    "scraper": "https://github.com/rust-scraper/scraper",
    "goquery": "https://github.com/PuerkitoBio/goquery",
    "jsoup": "https://jsoup.org/",
    "cheerio": "https://cheerio.js.org/",
}
JOBS = [("parse", "Read page"), ("select", "Find links"), ("print", "Write HTML"), ("memory", "Memory")]


def linked(name):
    """`name` with a link to the project it starts with, if that has a page."""
    first = name.split(" + ")[0]
    return f'<a href="{HOMES[first]}">{first}</a>{name[len(first):]}' if first in HOMES else name


def against(theirs, ours, more, less):
    """How a library compares with bsoup, in words."""
    ratio = theirs / ours if theirs >= ours else ours / theirs
    return "about the same" if ratio < 1.05 else f"{ratio:,.{0 if ratio >= 10 else 1}f}x {more if theirs > ours else less}"


def chart(figures, unit, more, less):
    """A bar for each library, best first."""
    most = max(figures.values())
    rows = ""
    for e in sorted(figures, key=figures.get):
        name, language = SHORT[e]
        kind = {"bsoup": " us", "html.parser": " them"}.get(e, "")
        words = "" if e == "bsoup" else against(figures[e], figures["bsoup"], more, less)
        value = ms(figures[e] * 1e6) if unit == "MB" else ms(figures[e])
        rows += (f'          <li class="lib{kind}"><span class="who">{linked(name)} <i>{linked(language)}</i></span>'
                 f'<span class="bar-of" style="--of:{figures[e] / most:.4f}"><b>{value.removesuffix(".0")} {unit}</b></span><span class="than">{words}</span></li>\n')
    return f'        <ol class="chart">\n{rows}        </ol>\n'


def page(real):
    """The landing page's section, on the real page, which is the fair one to quote."""
    middle, peak = summary(real)
    ratio = middle["html.parser"]["parse"] / middle["bsoup"]["parse"]
    tabs = panels = ""
    for k, (job, name) in enumerate(JOBS):
        figures = peak if job == "memory" else {e: m[job] for e, m in middle.items()}
        off = "" if k == 0 else ' tabindex="-1"'
        tabs += f'        <button type="button" role="tab" id="t-{job}" aria-controls="p-{job}" aria-selected="{str(k == 0).lower()}"{off}><span>{name}</span></button>\n'
        panels += (f'      <div role="tabpanel" id="p-{job}" aria-labelledby="t-{job}"{"" if k == 0 else " hidden"}>\n'
                   + (chart(figures, "MB", "more", "less") if job == "memory" else chart(figures, "ms", "slower", "faster")) + "      </div>\n")
    return f'''    <div class="about stay">
      <h2>{ratio:.0f} times faster than Beautiful Soup in Python</h2>
      <p>Every library gets the same {real['bytes'] / 1e6:.1f} MB page, Wikipedia’s article on World War II. Shorter bars are better.</p>
      <p>bsoup and Beautiful Soup give exactly the same output. Most of the others build the tree a browser would, which is more work. Each time is the median of {len(real['ns']['bsoup'])} runs.</p>
      <p><a href="https://github.com/Dallas-Ng/bsoup/blob/main/docs/benchmarks.md">How we benchmark, and what it doesn’t show</a></p>
    </div>
    <div data-tabs>
      <div class="tabs" role="tablist" aria-label="What to compare">
{tabs}      </div>
{panels}    </div>
'''


def main():
    ap = argparse.ArgumentParser(usage=__doc__.split("usage: ")[1].splitlines()[0])
    ap.add_argument("results", type=Path)
    ap.add_argument("--machine")
    a = ap.parse_args()
    data = json.loads(a.results.read_text())
    made = next(r for r in data["results"] if r["page"] == MADE)
    real = next(r for r in data["results"] if r["page"] != MADE)
    put("docs/benchmarks.md", machine_table(data, a.machine) + "\nEverything below is in milliseconds. " + STAR
        + "".join(f"\n### {title(r)}\n\n{steps_table(r)}\nAgainst other libraries:\n\n{shared_table(r)}" for r in [real, made]))
    put("README.md", f"{title(real)}:\n\n{steps_table(real)}\nThe same page in other libraries:\n\n{shared_table(real)}\n{STAR}")
    put("site/www/index.html", page(real))


if __name__ == "__main__":
    main()
