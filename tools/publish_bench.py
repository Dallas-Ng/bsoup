#!/usr/bin/env python3
"""Puts the figures from tools/bench.py into the README, docs/benchmarks.md and the landing page.

usage: python3 tools/publish_bench.py RESULTS.json [--machine TEXT]

RESULTS.json is what `bench.py --save` wrote. --machine says what it ran on in your own words.
"""
import argparse
import json
import re
from pathlib import Path

from bench import NAMES, ms, shared_table, steps_table, summary

ROOT = Path(__file__).resolve().parent.parent
MADE = "generated.html"
STAR = "`*`: another answer than Beautiful Soup's, from another tree or other rules for text.\n"
# Said wherever the huge page's figures are, so that nobody takes them for the usual gain.
SQUARE = "Beautiful Soup’s time to parse grows with the square of a page this big, so its first figure says little about ordinary pages."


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


def code(text):
    return re.sub("`(.*?)`", r"<code>\1</code>", text)


def bars(result):
    """Every step against Beautiful Soup. Each bar is Python's time, with ours marked on it."""
    middle, _ = summary(result)
    rows = []
    for s in result["answers"]["bsoup"]:
        if not result["answers"]["bsoup"][s]:
            continue
        ours, theirs = middle["bsoup"][s], middle["html.parser"][s]
        rows.append(f'          <div class="race" role="row"><span role="cell">{s}</span><span class="bar" role="cell" style="--of:{ours / theirs:.4f}"></span>'
                    f'<span role="cell">{ms(ours)}</span><span class="py" role="cell">{ms(theirs)}</span><strong role="cell">{theirs / ours:,.0f}x</strong></div>\n')
    return ('        <div class="races" role="table" aria-label="Milliseconds for each step">\n'
            '          <div class="race head" role="row"><span role="columnheader">Step</span><span class="bar" role="columnheader">ms</span><span role="columnheader">bsoup</span>'
            '<span class="py" role="columnheader">Python</span><span role="columnheader">Faster</span></div>\n' + "".join(rows) + "        </div>\n")


def libraries(result):
    """Every library's time to parse, select and print."""
    middle, _ = summary(result)
    order = sorted(middle, key=lambda e: middle[e]["parse"])
    most = middle[order[-1]]["parse"]
    rows = "".join(
        f'          <div class="race lib{" us" if e == "bsoup" else ""}" role="row"><span role="rowheader">{code(NAMES[e][0])}<i>{NAMES[e][1]}</i></span>'
        f'<span class="bar" role="cell" style="--of:{middle[e]["parse"] / most:.4f}"></span>'
        + "".join(f'<span role="cell">{ms(middle[e][s])}</span>' for s in ["parse", "select", "print"]) + "</div>\n" for e in order)
    return ('        <div class="races" role="table" aria-label="Milliseconds for each library">\n'
            '          <div class="race lib head" role="row"><span role="columnheader">Library</span><span class="bar" role="columnheader">ms</span>'
            '<span role="columnheader">parse</span><span role="columnheader">select</span><span role="columnheader">print</span></div>\n' + rows + "        </div>\n"
            f'        <p class="note">Most of these follow the HTML5 rules and build a browser’s tree, which is more work than building Python’s, as bsoup does. All on the Wikipedia page.</p>\n')


def page(real, made):
    """The landing page's section. The heading is about the real page, which is the fair one to quote."""
    middle, _ = summary(real)
    ratio = middle["html.parser"]["parse"] / middle["bsoup"]["parse"]
    panels = [("real", "Wikipedia", bars(real)),
              ("made", f"{made['bytes'] / 1e6:.0f} MB page", bars(made) + f'        <p class="note">{SQUARE}</p>\n'),
              ("libs", "Other libraries", libraries(real))]
    tabs = "".join(f'        <button type="button" role="tab" id="t-{i}" aria-controls="p-{i}" aria-selected="{str(k == 0).lower()}"{"" if k == 0 else " tabindex=" + chr(34) + "-1" + chr(34)}><span>{name}</span></button>\n'
                   for k, (i, name, _) in enumerate(panels))
    shown = "".join(f'      <div role="tabpanel" id="p-{i}" aria-labelledby="t-{i}"{"" if k == 0 else " hidden"}>\n{body}      </div>\n' for k, (i, _, body) in enumerate(panels))
    return f'''    <div class="top">
      <h2>{ratio:.0f} times faster than Python on a real page</h2>
      <p class="lead">That is the time to parse Wikipedia’s article on World War II, {real['bytes'] / 1e6:.1f} MB. bsoup and Beautiful Soup do the same jobs, and have to give the same answers. Each figure is the median of {len(real['ns']['bsoup'])} runs.</p>
      <p><a class="go" href="https://github.com/Dallas-Ng/bsoup/blob/main/docs/benchmarks.md">How it was measured, and how to run it</a></p>
    </div>
    <div data-tabs>
      <div class="tabs" role="tablist" aria-label="What to compare">
{tabs}      </div>
{shown}    </div>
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
    put("site/www/index.html", page(real, made))


if __name__ == "__main__":
    main()
