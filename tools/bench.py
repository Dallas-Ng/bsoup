#!/usr/bin/env python3
"""Times bsoup against Python's Beautiful Soup, and against popular HTML libraries in other languages.

usage: python tools/bench.py [PAGE.html ...] [--runs N] [--size MB] [--only NAME,NAME] [--no-gc] [--save FILE.json]

Needs `blood`, and beautifulsoup4 installed. Whatever else is there gets timed too: lxml, cssselect and
selectolax for Python, and node, go, cargo or java for the libraries in bench/others.
What it measures and why: docs/benchmarks.md
"""
import argparse
import gc
import hashlib
import importlib.metadata
import importlib.util
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from bench_page import page as make_page
from build import ROOT, build

# Warm up for this long. Then repeat a step until it has taken `ENOUGH`, or `MOST` times.
# Every library's program does the same.
WARM, ENOUGH, MOST = 2_000_000_000, 500_000_000, 25
STEPS = ["parse", "find_all", "find_regex", "select", "select_hard", "links", "cards", "tables", "comments", "text", "print", "prettify"]
# The steps that every library has a call for.
SHARED = ["parse", "find_all", "select", "select_hard", "links", "text", "print"]
SELECT = "div p > a[href]:not(.external)"
SELECT_HARD = "section:has(> h2[id]) p:nth-of-type(2n+1):not(.note, :empty)"

JSOUP = ("https://repo1.maven.org/maven2/org/jsoup/jsoup/1.24.1/jsoup-1.24.1.jar", "fabbb4aaf7fb5340aed0613826ecd110427999d765d8e0367cedde2950d7097c")


# Each of these gives how to parse, how to count nodes, and the steps, written the way that library's
# documentation does. A step returns a number of tags, or the text a scraper would keep.

def beautiful_soup(builder):
    from bs4 import BeautifulSoup

    # lxml mends some markup differently, so a part can be missing from its tree.
    def text(tag):
        return tag.get_text() if tag else ""

    def links(s):
        return [t for a in s.select("a[href]") for t in (a["href"], a.get_text())]

    def cards(s):
        out = []
        for card in s.select("article.product:not(.sold-out)"):
            out += [card["data-sku"], text(card.select_one("h3 > a")), text(card.select_one("span.price"))]
            out += [t.get_text() for t in card.select(".tags li")]
        return out

    def tables(s):
        return [",".join(c.get_text(strip=True) for c in row.find_all(["td", "th"]))
                for table in s.find_all("table", class_="data") for row in table.find_all("tr")]

    def comments(s):
        out = []
        for c in s.select("li.comment"):
            body = c.select_one(":scope > .body")
            out += [len(c.find_parents("li", class_="comment")), text(c.select_one(":scope > .meta > a.user")),
                    body.get_text(" ", strip=True) if body else ""]
        return out

    return lambda page: BeautifulSoup(page.decode(), builder), lambda s: sum(1 for _ in s.descendants), {
        "find_all": lambda s: len(s.find_all("a")),
        "find_regex": lambda s: len(s.find_all("a", href=re.compile("^https?://"))),
        "select": lambda s: len(s.select(SELECT)),
        "select_hard": lambda s: len(s.select(SELECT_HARD)),
        "links": links,
        "cards": cards,
        "tables": tables,
        "comments": comments,
        "text": lambda s: [s.get_text()],
        "print": lambda s: [str(s)],
        "prettify": lambda s: [s.prettify()],
    }


def lxml():
    import lxml.html
    parser = lxml.html.HTMLParser(encoding="utf-8", huge_tree=True)
    return lambda page: lxml.html.document_fromstring(page, parser=parser), lambda s: sum(1 for _ in s.iter()), {
        "find_all": lambda s: len(s.findall(".//a")),
        "select": lambda s: len(s.cssselect(SELECT)),
        "links": lambda s: [t for a in s.cssselect("a[href]") for t in (a.get("href"), a.text_content())],
        "text": lambda s: [s.text_content()],
        "print": lambda s: [lxml.html.tostring(s, encoding="unicode")],
    }


def selectolax():
    from selectolax.lexbor import LexborHTMLParser
    return LexborHTMLParser, lambda s: sum(1 for _ in s.root.traverse(include_text=True)), {
        "find_all": lambda s: len(s.css("a")),
        "select": lambda s: len(s.css(SELECT)),
        "select_hard": lambda s: len(s.css(SELECT_HARD)),
        "links": lambda s: [t for a in s.css("a[href]") for t in (a.attributes["href"] or "", a.text())],
        "text": lambda s: [s.root.text()],
        "print": lambda s: [s.html],
    }


PYTHON = {
    "html.parser": lambda: beautiful_soup("html.parser"), "bs4-lxml": lambda: beautiful_soup("lxml"),
    "lxml": lxml, "selectolax": selectolax,
}
# What each is called, and what it is written in.
NAMES = {
    "bsoup": ("bsoup", "Blood"),
    "html.parser": ("Beautiful Soup, `html.parser`", "Python"),
    "bs4-lxml": ("Beautiful Soup, `lxml`", "Python and C"),
    "lxml": ("lxml", "C, from Python"),
    "selectolax": ("selectolax (lexbor)", "C, from Python"),
    "scraper": ("scraper (html5ever)", "Rust"),
    "goquery": ("goquery", "Go"),
    "jsoup": ("jsoup", "Java"),
    "cheerio": ("cheerio (parse5)", "JavaScript"),
    "cheerio-htmlparser2": ("cheerio (htmlparser2)", "JavaScript"),
}


def size(answer):
    """One number for an answer, to compare it by: tags counted, and bytes of text."""
    parts = answer if isinstance(answer, list) else [answer]
    return sum(p if isinstance(p, int) else len(p.encode()) for p in parts)


def measure(engine, path, small, folder):
    """One run of a Python library, in a process of its own. Prints what bench/main.blood prints."""
    parse, nodes, steps = PYTHON[engine]()
    page = Path(path).read_bytes()
    if not small:
        soup = parse(page)
        return
    small = Path(small).read_bytes()
    begun = time.perf_counter_ns()
    while time.perf_counter_ns() - begun < WARM:
        soup = parse(small)
        for step in steps.values():
            step(soup)
    soup = None

    def show(name, job, answer_of):
        times = []
        while not times or sum(times) < ENOUGH and len(times) < MOST:
            answer = None
            gc.collect()
            start = time.perf_counter_ns()
            answer = job()
            times.append(time.perf_counter_ns() - start)
        print(name, answer_of(answer), *times, flush=True)
        return answer
    soup = show("parse", lambda: parse(page), nodes)
    for name, step in steps.items():
        show(name, lambda: step(soup), size)
    if folder:
        for name in ["text", "print", "prettify"]:
            Path(folder, name).write_bytes(steps[name](soup)[0].encode())


def commands(gc_on):
    """The command that times each library, for those that can run here."""
    bench = ROOT / "tools" / "bench" / "others"
    out = ROOT / "build" / "others"
    shutil.copytree(bench, out, dirs_exist_ok=True)

    def sh(*command, folder):
        subprocess.run(command, cwd=out / folder, check=True, stdout=sys.stderr)
    have = {"html.parser": "bs4", "bs4-lxml": "lxml", "lxml": "cssselect", "selectolax": "selectolax"}
    found = {"bsoup": [build("bench")]}
    for name, module in have.items():
        if importlib.util.find_spec(module):
            found[name] = [sys.executable, __file__, *([] if gc_on else ["--no-gc"]), "--engine", name]
    if shutil.which("cargo"):
        sh("cargo", "build", "--release", "--locked", "--quiet", folder="rust")
        found["scraper"] = [out / "rust" / "target" / "release" / "bench"]
    if shutil.which("go"):
        sh("go", "build", "-o", "bench", ".", folder="go")
        found["goquery"] = [out / "go" / "bench"]
    if shutil.which("javac"):
        jar = out / "java" / "jsoup.jar"
        if not jar.exists():
            data = subprocess.run(["curl", "-fsSL", JSOUP[0]], capture_output=True, check=True).stdout
            assert hashlib.sha256(data).hexdigest() == JSOUP[1], "not the jsoup that was expected"
            jar.write_bytes(data)
        sh("javac", "-cp", "jsoup.jar", "Main.java", folder="java")
        found["jsoup"] = ["java", "-cp", f"{jar}{os.pathsep}{jar.parent}", "Main"]
    if shutil.which("npm"):
        sh("npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund", "--silent", folder="node")
        for name, parser in [("cheerio", "parse5"), ("cheerio-htmlparser2", "htmlparser2")]:
            found[name] = ["node", out / "node" / "main.mjs", parser]
    return found


def run(command):
    """What the command prints, as {step: (answer, [ns])}."""
    child = subprocess.Popen(command, stdout=subprocess.PIPE, text=True)
    steps = {name: (int(answer), [*map(int, times)]) for name, answer, *times in map(str.split, child.stdout)}
    if child.wait():
        sys.exit(f"failed: {' '.join(map(str, command))}")
    return steps


# On Linux a process starts with the peak memory of the one that starts it, so something small has to.
SMALL_START = "import os, sys; pid = os.posix_spawnp(sys.argv[1], sys.argv[1:], os.environ); _, status, usage = os.wait4(pid, 0); print(usage.ru_maxrss, file=sys.stderr); sys.exit(status != 0)"


def peak_of(command):
    """The most memory that the command uses, in bytes."""
    done = subprocess.run([sys.executable, "-ISc", SMALL_START, *map(str, command)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, check=True)
    return int(done.stderr.split()[-1]) * (1 if sys.platform == "darwin" else 1024)


def machine(timed):
    """Everything about this run that could change its figures."""
    def ask(*command):
        try:
            return subprocess.run(command, capture_output=True, text=True, cwd=ROOT).stdout.strip()
        except OSError:
            return ""
    model = ask("sysctl", "-n", "machdep.cpu.brand_string")
    if Path("/proc/cpuinfo").exists():
        found = re.search(r"model name\s*: (.*)", Path("/proc/cpuinfo").read_text())
        model = found[1] if found else platform.machine()
    facts = {
        "Processor": f"{model}, {os.cpu_count()} threads",
        "Memory": f"{os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 2**30:.0f} GB",
        "System": f"{platform.system()} {platform.release()} {platform.machine()}",
        "Load before the run": f"{os.getloadavg()[0]:.1f}",
        "bsoup": ask("git", "describe", "--always", "--dirty"),
        "Blood": ask("blood", "--version"),
        "Python": f"{platform.python_version()}, {platform.python_compiler()}",
    }
    for name in ["beautifulsoup4", "soupsieve", "lxml", "cssselect", "selectolax"]:
        if importlib.util.find_spec({"beautifulsoup4": "bs4"}.get(name, name)):
            facts[name] = importlib.metadata.version(name)
    others = ROOT / "tools" / "bench" / "others"
    if "scraper" in timed:
        facts["scraper"] = re.search(r'scraper = "=(.*)"', (others / "rust/Cargo.toml").read_text())[1] + ", " + ask("rustc", "--version")
    if "goquery" in timed:
        facts["goquery"] = re.search(r"goquery v(\S+)", (others / "go/go.mod").read_text())[1] + ", " + ask("go", "version")
    if "jsoup" in timed:
        facts["jsoup"] = JSOUP[0].split("/")[-2] + ", " + ask("java", "--version").split("\n")[0]
    if "cheerio" in timed:
        facts["cheerio"] = json.loads((others / "node/package.json").read_text())["dependencies"]["cheerio"] + ", Node " + ask("node", "--version")
    return facts


def ms(ns):
    n = ns / 1e6
    return f"{n:.3f}" if n < 0.1 else f"{n:.2f}" if n < 1 else f"{n:,.1f}" if n < 100 else f"{n:,.0f}"


def table(head, rows, words=1):
    """Markdown, with the first `words` columns to the left and the figures to the right."""
    rule = [" --- |"] * words + [" ---: |"] * (len(head) - words)
    return "".join(f"| {' | '.join(row)} |\n" + (f"|{''.join(rule)}\n" if k == 0 else "") for k, row in enumerate([head, *rows]))


def summary(result):
    """Each step's median in nanoseconds, and each library's peak memory in megabytes."""
    middle = {e: {s: statistics.median(statistics.median(r[s]) for r in runs) for s in runs[0]} for e, runs in result["ns"].items()}
    return middle, {e: statistics.median(m) / 1e6 for e, m in result["peak_bytes"].items()}


def cell(result, middle, e, s):
    if s not in middle[e]:
        return "-"
    return ms(middle[e][s]) + ("" if result["answers"][e][s] == result["answers"]["bsoup"][s] else "*")


def steps_table(result):
    """Every step, against Beautiful Soup."""
    middle, peak = summary(result)
    same = [e for e in middle if e in ("bsoup", "html.parser", "bs4-lxml")]
    # Finding nothing says nothing about speed.
    steps = [s for s in STEPS if result["answers"]["bsoup"][s]]
    return table(["Step", *(NAMES[e][0] for e in same), "bsoup against `html.parser`"],
                 [[f"`{s}`", *(cell(result, middle, e, s) for e in same), f"{middle['html.parser'][s] / middle['bsoup'][s]:,.0f}x faster"] for s in steps]
                 + [["Memory to parse it, MB", *(f"{peak[e]:,.0f}" for e in same), f"{peak['html.parser'] / peak['bsoup']:.1f}x less"]])


def shared_table(result):
    """Every library, on the steps they have in common."""
    middle, peak = summary(result)
    steps = [s for s in SHARED if result["answers"]["bsoup"][s]]

    def spread(e):
        runs = result["ns"][e]
        each = {s: [statistics.median(r[s]) for r in runs] for s in runs[0]}
        return f"{max((max(v) - min(v)) / middle[e][s] for s, v in each.items() if middle[e][s] > 1e5):.0%}"
    return table(["Library", "Written in", *(f"`{s}`" for s in steps), "Memory, MB", "Largest spread"],
                 [[*NAMES[e], *(cell(result, middle, e, s) for s in steps), f"{peak[e]:,.0f}", spread(e)] for e in middle], words=2)


def compare(path, small, found, runs, folder):
    """Runs every library on the page `runs` times, checks the answers, and prints the figures."""
    names = list(found)
    done, peaks = {e: [] for e in names}, {e: [] for e in names}
    for k in range(runs):
        # Whoever goes first changes, so that a machine which warms up slows everyone alike.
        for e in names[k % len(names):] + names[:k % len(names)]:
            command = [*found[e], path, small]
            if k == 0 and e in ("bsoup", "html.parser"):
                (folder / e).mkdir(exist_ok=True)
                command.append(folder / e)
            print(f"{path.name}, run {k + 1} of {runs}: {NAMES[e][0]}", file=sys.stderr)
            done[e].append(run(command))
            peaks[e].append(peak_of([*found[e], path]))
    answers = {e: {s: answer for s, (answer, _) in done[e][0].items()} for e in names}
    for step in STEPS:
        ours, theirs = answers["bsoup"][step], answers["html.parser"][step]
        assert ours == theirs, f"{step}: bsoup gives {ours} and Python {theirs}"
    for name in ["text", "print", "prettify"]:
        assert (folder / "bsoup" / name).read_bytes() == (folder / "html.parser" / name).read_bytes(), f"{name} differs"
    result = {"page": path.name, "bytes": path.stat().st_size, "answers": answers,
              "peak_bytes": peaks, "ns": {e: [{s: t for s, (_, t) in r.items()} for r in done[e]] for e in names}}
    print(f"\n## {path.name}: {path.stat().st_size / 1e6:.1f} MB, {answers['bsoup']['parse']:,} nodes\n")
    print(f"Milliseconds, the median of {runs} runs. `*`: another answer than Beautiful Soup's, from another tree or other rules for text.\n")
    print(steps_table(result) + "\n" + shared_table(result), flush=True)
    return result


def main():
    ap = argparse.ArgumentParser(usage=__doc__.split("usage: ")[1].splitlines()[0])
    ap.add_argument("pages", nargs="*", type=Path)
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--size", type=float, default=50, help="megabytes of generated page, or 0 for none")
    ap.add_argument("--only", help="time only these as well as bsoup and html.parser: " + ", ".join(list(NAMES)[2:]))
    ap.add_argument("--no-gc", action="store_true", help="turn Python's garbage collector off")
    ap.add_argument("--save", type=Path, help="write every measurement here")
    ap.add_argument("--engine", help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.no_gc:
        gc.disable()
    if a.engine:
        return measure(a.engine, *a.pages, *[None] * (3 - len(a.pages)))
    found = commands(not a.no_gc)
    if a.only is not None:
        found = {e: c for e, c in found.items() if e in ("bsoup", "html.parser", *a.only.split(","))}
    facts = machine(found)
    print(table(["This run", ""], [[k, v] for k, v in {**facts, "Python's garbage collector": "off" if a.no_gc else "on"}.items()], words=2))
    with tempfile.TemporaryDirectory() as d:
        small = Path(d) / "small.html"
        small.write_bytes(make_page(0.5).encode())
        pages = []
        if a.size:
            pages.append(Path(d) / "generated.html")
            pages[0].write_bytes(make_page(a.size).encode())
        for k, given in enumerate(a.pages):
            # With the line endings that Python's text mode gives.
            pages.append(Path(d) / str(k) / given.name)
            pages[-1].parent.mkdir()
            pages[-1].write_bytes(given.read_text(encoding="utf-8").encode())
        results = [compare(p, small, found, a.runs, Path(d)) for p in pages]
    if a.save:
        a.save.write_text(json.dumps({"machine": facts, "gc": not a.no_gc, "results": results}))


if __name__ == "__main__":
    main()
