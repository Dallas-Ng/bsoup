#!/usr/bin/env python3
"""Puts the figures from tools/bench.py into the README, docs/benchmarks.md and the landing page.
It also draws the plots in docs/images and the README's chart, and keeps every attempt in tools/bench/results.json.

usage: python3 tools/publish_bench.py RESULTS.json [--machine TEXT]

RESULTS.json is what `bench.py --save` wrote. --machine says what it ran on in your own words.
"""
import argparse
import json
import math
import re
import statistics
from pathlib import Path

from bench import NAMES, SHARED, STEPS, ms, shared_table, steps_table, summary, table

ROOT = Path(__file__).resolve().parent.parent
MADE = "generated.html"
# Said under the generated page's table, where someone might quote its first row.
CAUTION = """
> [!IMPORTANT]
> Don't quote `parse` from this page. At every closing tag, Beautiful Soup 4.15.0 looks through a list of all
> the `<br>`, `<img>` and `<input>` tags it has met so far (`already_closed_empty_element`), so its time grows
> with the square of the page: 2 s for 4 MB of this markup, 6 s for 8 MB and 20 s for 16 MB. bsoup keeps a
> count instead. On an ordinary page, expect the gain in the first table.
"""


def put(path, *texts):
    """Replaces what is between each pair of marks in a file, in order."""
    file = ROOT / path
    old = file.read_text()
    marks = r"(<!-- figures:.*? -->\n).*?(<!-- /figures -->)"
    assert len(re.findall(marks, old, flags=re.S)) == len(texts), f"{path} needs {len(texts)} pairs of marks"
    left = iter(texts)
    new = re.sub(marks, lambda m: m[1] + next(left) + m[2], old, flags=re.S)
    file.write_text(new)


def title(result):
    name = "The generated page" if result["page"] == MADE else "Wikipedia's article on World War II"
    return f"{name}, {result['bytes'] / 1e6:.1f} MB and {result['answers']['bsoup']['parse']:,} nodes"


def named(facts, machine):
    """What it ran on, in your words if you gave some."""
    if not machine:
        return facts
    return {"Machine": machine, **{k: v for k, v in facts.items() if k not in ("Processor", "Memory", "System", "Load before the run")}}


def machine_table(data):
    facts = dict(data["machine"])
    facts["Runs of each library"] = len(data["results"][0]["ns"]["bsoup"])
    facts["Python's garbage collector"] = "on" if data["gc"] else "off"
    return "| | |\n| --- | --- |\n" + "".join(f"| {k} | {v} |\n" for k, v in facts.items())


def attempts(result):
    """The fastest, the average and the slowest of every attempt in every run, and how many there were."""
    out = {}
    for e, runs in result["ns"].items():
        for s in runs[0]:
            times = [t for r in runs for t in r[s]]
            out.setdefault(e, {})[s] = min(times), statistics.fmean(times), max(times), len(times)
    return out


def fine(n):
    """Three figures, which is enough to tell the fastest attempt from the average."""
    return f"{n:,.0f}" if n >= 100 else f"{n:.{2 - math.floor(math.log10(n))}f}"


def attempts_table(result):
    """Every step of every library, with its fastest, average and slowest attempt."""
    rows = []
    for s in STEPS:
        if not result["answers"]["bsoup"][s]:
            continue
        for e, steps in attempts(result).items():
            if s in steps:
                *times, n = steps[s]
                rows.append([f"`{s}`", NAMES[e][0], *(fine(t / 1e6) for t in times), str(n)])
    return table(["Step", "Library", "Fastest", "Average", "Slowest", "Attempts"], rows, words=2)


def plot(result):
    """An SVG with a panel for each step: a line from the fastest attempt to the slowest, and a dot at the average."""
    every = attempts(result)
    steps = [s for s in SHARED if result["answers"]["bsoup"][s]]
    row, name_w, axis_w, value_w, gap, top = 22, 158, 250, 62, 20, 58
    panel_w, panel_h = name_w + axis_w + value_w, 58 + row * len(every) + 34
    height = top + panel_h * math.ceil(len(steps) / 2)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {2 * panel_w + 3 * gap} {height}" font-family="system-ui, sans-serif" font-size="13" role="img">',
           f"<title>{title(result)}: the fastest, average and slowest attempt of each library</title>",
           "<style>.ground{fill:#fff}text{fill:#24272d}.soft{fill:#5d6470}.rule{stroke:#e3e5e9}.line{stroke:#8a919d;stroke-width:3;stroke-linecap:round}.dot{fill:#5d6470}"
           ".us .line{stroke:#d3203a}.us .dot{fill:#d3203a}.us text,.step{font-weight:700}.step{font-size:16px}"
           "@media(prefers-color-scheme:dark){.ground{fill:#0e0f11}text{fill:#eceef1}.soft{fill:#a3a9b3}.rule{stroke:#2b2e34}.line{stroke:#7d8490}.dot{fill:#c3c8d0}.us .line{stroke:#f23b53}.us .dot{fill:#f23b53}}</style>",
           '<rect class="ground" width="100%" height="100%"/>',
           f'<text class="soft" x="{gap}" y="30">Milliseconds. A line runs from the fastest attempt to the slowest, and the dot and the figure are the average. Each gridline is ten times the last.</text>']
    for k, s in enumerate(steps):
        found = sorted(((e, *v[s]) for e, v in every.items() if s in v), key=lambda f: f[2])
        low = math.floor(math.log10(min(f[1] for f in found) / 1e6))
        high = math.ceil(math.log10(max(f[3] for f in found) / 1e6))
        x0, y0 = gap + k % 2 * (panel_w + gap), top + k // 2 * panel_h

        def at(ns):
            return x0 + name_w + (math.log10(ns / 1e6) - low) / (high - low) * axis_w
        out.append(f'<text class="step" x="{x0}" y="{y0 + 16}">{s}</text>')
        bottom = y0 + 34 + row * len(found)
        for d in range(low, high + 1):
            x = at(10.0 ** (d + 6))
            out.append(f'<path class="rule" d="M{x:.1f} {y0 + 30}V{bottom}"/>')
            # Room for every other label when there are many.
            if high - low <= 4 or (high - d) % 2 == 0:
                out.append(f'<text class="soft" font-size="11" text-anchor="middle" x="{x:.1f}" y="{bottom + 16}">{10.0 ** d:,.{max(0, -d)}f}</text>')
        for j, (e, least, average, most, _) in enumerate(found):
            y = y0 + 45 + j * row
            name = SHORT[e][0]
            out.append(f'<g{" class=" + chr(34) + "us" + chr(34) if e == "bsoup" else ""}><text x="{x0}" y="{y + 4}">{name}</text>'
                       f'<path class="line" d="M{at(least):.1f} {y}H{at(most):.1f}"/><circle class="dot" cx="{at(average):.1f}" cy="{y}" r="4.5"/>'
                       f'<text text-anchor="end" x="{x0 + panel_w}" y="{y + 4}">{fine(average / 1e6)}</text></g>')
    return "\n".join(out) + "\n</svg>\n"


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


def bars(result):
    """The README's chart: the landing page's first one as an SVG, since GitHub drops styles from a README."""
    figures = {e: m["parse"] for e, m in summary(result)[0].items()}
    most = max(figures.values())
    width, row, name_w, value_w, than_w = 760, 46, 190, 78, 104
    bar_w = width - name_w - value_w - than_w
    height = row * len(figures)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width + 40} {height + 32}" font-family="system-ui, sans-serif" font-size="16" role="img">',
           f"<title>{title(result)}: how long each library takes to read it</title>",
           "<style>.ground{fill:#fff}text{fill:#24272d;font-weight:500}.soft{fill:#5d6470;font-weight:400}.bar{fill:#c3c8d0}.them .bar{fill:#7d8490}"
           ".us .bar{fill:#d3203a}.us .main{font-weight:700}"
           "@media(prefers-color-scheme:dark){.ground{fill:#0e0f11}text{fill:#eceef1}.soft{fill:#a3a9b3}.bar{fill:#4a4f59}.them .bar{fill:#a3a9b3}.us .bar{fill:#f23b53}}</style>",
           '<rect class="ground" width="100%" height="100%" rx="8"/>']
    for k, e in enumerate(sorted(figures, key=figures.get)):
        name, language = SHORT[e]
        kind = {"bsoup": ' class="us"', "html.parser": ' class="them"'}.get(e, "")
        y, long = 16 + k * row, max(3, figures[e] / most * bar_w)
        words = "" if e == "bsoup" else against(figures[e], figures["bsoup"], "slower", "faster")
        out.append(f'<g{kind}><text class="main" x="20" y="{y + 20}">{name}</text><text class="soft" font-size="13" x="20" y="{y + 37}">{language}</text>'
                   f'<rect class="bar" x="{20 + name_w}" y="{y + 12}" width="{long:.1f}" height="22"/>'
                   f'<text class="main" x="{30 + name_w + long:.1f}" y="{y + 29}">{ms(figures[e]).removesuffix(".0")} ms</text>'
                   f'<text class="soft" font-size="15" text-anchor="end" x="{width + 20}" y="{y + 29}">{words}</text></g>')
    return "\n".join(out) + "\n</svg>\n"


def readme(real):
    """The README's chart and what to know when you read it."""
    middle, _ = summary(real)
    ours, theirs = (ms(middle[e]["parse"]).removesuffix(".0") for e in ("bsoup", "html.parser"))
    return (f"Time to read {title(real)}. Shorter is better.\n\n"
            f"[![A bar for each library. bsoup takes {ours} ms and Beautiful Soup takes {theirs} ms.](docs/images/benchmark-parse.svg)](docs/benchmarks.md#results)\n\n"
            f"Each bar is the median of {len(real['ns']['bsoup'])} runs. bsoup and Beautiful Soup give exactly the same output. Most of the others\n"
            "build the tree a browser would, which is more work.\n")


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
      <p>bsoup and Beautiful Soup give exactly the same output. Most of the others build the tree a browser would, which is more work.</p>
      <p>Each bar is the median of {len(real['ns']['bsoup'])} runs.</p>
      <p class="go"><a href="https://github.com/dallas-ng/bsoup/blob/main/docs/benchmarks.md">How we benchmark</a><a href="https://github.com/dallas-ng/bsoup/blob/main/docs/benchmarks.md#every-attempt">Min, average and max</a></p>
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
    data["machine"] = named(data["machine"], a.machine)
    (ROOT / "tools/bench/results.json").write_text(json.dumps(data, separators=(",", ":")) + "\n")
    made = next(r for r in data["results"] if r["page"] == MADE)
    real = next(r for r in data["results"] if r["page"] != MADE)
    results = (f"Milliseconds, the median of {len(real['ns']['bsoup'])} runs. Lower is better. `*` marks a different answer from Beautiful Soup's,\n"
               "because the library builds another tree or has other rules for text.\n")
    every = ""
    for r, picture, note in [(real, "images/benchmark-real.svg", ""), (made, "images/benchmark-generated.svg", CAUTION)]:
        (ROOT / "docs" / picture).write_text(plot(r))
        results += f"\n### {title(r)}\n\n{steps_table(r)}{note}\nEvery library, on the steps they share:\n\n{shared_table(r)}"
        every += (f"\n**{title(r)}**\n\n"
                  f"![A panel for each step, with each library's fastest, average and slowest time. The table below has the same figures.]({picture})\n\n"
                  f"<details>\n<summary>The same figures as a table</summary>\n\n{attempts_table(r)}\n</details>\n")
    put("docs/benchmarks.md", results, every, machine_table(data))
    (ROOT / "docs/images/benchmark-parse.svg").write_text(bars(real))
    put("README.md", readme(real))
    put("site/www/index.html", page(real))


if __name__ == "__main__":
    main()
