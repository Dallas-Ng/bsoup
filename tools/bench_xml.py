#!/usr/bin/env python3
"""Times how bsoup reads XML, against Beautiful Soup and popular XML libraries in other languages.

usage: python tools/bench_xml.py [--runs N] [--size MB] [--only NAME,NAME] [--save FILE.json] [--publish FILE.json]

Needs `blood`, beautifulsoup4 and lxml. The libraries in bench/xml are timed too, if there is node, go, cargo, java
or g++. --publish puts what --save wrote in docs/benchmarks.md, draws the plots in docs/images, and does nothing else.
What it measures and why: docs/benchmarks.md
"""
import argparse
import gc
import hashlib
import io
import json
import random
import re
import shutil
import statistics
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile
from pathlib import Path

import bench
import publish_bench
from bench import ENOUGH, JSOUP, MOST, WARM, cell, machine, peak_of, run, size, summary, table
from build import ROOT, build

STEPS = ["parse", "find_all", "items", "text", "print"]
ITEM = ["title", "link", "pubDate", "dc:creator"]
PUGIXML = "https://github.com/zeux/pugixml/releases/download/v1.15/pugixml-1.15.tar.gz", "655ade57fa703fb421c2eb9a0113b5064bddb145d415dd1f88c79353d90d511a"
RAPIDXML = "https://downloads.sourceforge.net/project/rapidxml/rapidxml/rapidxml%201.13/rapidxml-1.13.zip", "c3f0b886374981bb20fabcf323d755db4be6dba42064599481da64a85f5b3571"
CLDR = "https://raw.githubusercontent.com/unicode-org/cldr/release-46/common/main/en.xml", "db3e463342604bd72ae4f798ecae078a37384a8620f6733b1c83ff20492c2953"
# What each is called, and what it is written in.
NAMES = {
    "bsoup": ("bsoup", "Blood"),
    "bs4": ("Beautiful Soup, `xml`", "Python and C"),
    "lxml": ("lxml", "C, from Python"),
    "elementtree": ("ElementTree", "C, from Python"),
    "pugixml": ("pugixml", "C++"),
    "rapidxml": ("RapidXML", "C++"),
    "roxmltree": ("roxmltree", "Rust"),
    "etree": ("etree", "Go"),
    "jdk": ("The JDK's DOM", "Java"),
    "jsoup": ("jsoup, XML parser", "Java"),
    "xmldom": ("xmldom", "JavaScript"),
    "fast-xml-parser": ("fast-xml-parser", "JavaScript"),
}


def make_feed(megabytes):
    """An RSS feed of about this size, the same every time."""
    r = random.Random(1)
    words = "soup pea leek the a with and of kitchen garden winter bread salt simmer slowly until tender serve warm café".split()
    text = lambda n: " ".join(r.choice(words) for _ in range(n))
    out = ['<?xml version="1.0" encoding="utf-8"?>\n<rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:media="http://search.yahoo.com/mrss/"'
           ' xmlns:content="http://purl.org/rss/1.0/modules/content/">\n<channel>\n<title>Kitchen news</title>\n<link>https://example.com/</link>\n']
    length = 0
    k = 0
    while length < megabytes * 1e6:
        k += 1
        title = f"<![CDATA[{text(5)} & {text(2)}]]>" if r.random() < 0.3 else f"{text(6)} &amp; {text(2)}" if r.random() < 0.2 else text(8)
        body = " ".join(f"&lt;p&gt;{text(r.randint(8, 30))}&lt;/p&gt;" for _ in range(r.randint(1, 3))) if r.random() < 0.5 else text(r.randint(10, 60))
        item = (f'<item>\n  <title>{title}</title>\n  <link>https://example.com/news/{k}?from=feed&amp;n={r.randint(1, 99)}</link>\n'
                f'  <guid isPermaLink="false">{r.getrandbits(64):016x}</guid>\n  <pubDate>Mon, {r.randint(1, 28):02} Jan 2026 {r.randint(0, 23):02}:00:00 GMT</pubDate>\n'
                f'  <dc:creator>{r.choice(["Ann", "Bob", "Zoë", "Chen Wei"])}</dc:creator>\n'
                + "".join(f"  <category>{r.choice(words)}</category>\n" for _ in range(r.randint(0, 3)))
                + f'  <media:content url="https://example.com/i/{k}.jpg" medium="image" width="{r.randint(1, 40) * 40}" height="400"/>\n'
                f'  <description>{body}</description>\n</item>\n')
        out.append(item)
        length += len(item)
    return "".join(out) + "</channel>\n</rss>\n"


# Each of these gives how to parse, how to count nodes, and the steps, as its documentation has them.

def beautiful_soup(tag):
    from bs4 import BeautifulSoup

    def items(s):
        return [found.get_text() if (found := item.find(name)) else "" for item in s.find_all("item") for name in ITEM]
    return lambda page: BeautifulSoup(page.decode(), "xml"), lambda s: sum(1 for _ in s.descendants), {
        "find_all": lambda s: len(s.find_all(tag)), "items": items, "text": lambda s: [s.get_text()], "print": lambda s: [str(s)],
    }


def tree_of(module, tag):
    spaces = {"dc": "http://purl.org/dc/elements/1.1/"}
    return module.fromstring, lambda s: sum(1 for _ in s.iter()), {
        "find_all": lambda s: len(s.findall(f".//{tag}")),
        "items": lambda s: [item.findtext(name, "", spaces) for item in s.iter("item") for name in ITEM],
        "text": lambda s: ["".join(s.itertext())],
        "print": lambda s: [module.tostring(s, encoding="unicode")],
    }


def lxml(tag):
    from lxml import etree
    parse, nodes, steps = tree_of(etree, tag)
    return lambda page: parse(page, etree.XMLParser(huge_tree=True)), nodes, steps


def elementtree(tag):
    from xml.etree import ElementTree
    return tree_of(ElementTree, tag)


PYTHON = {"bs4": beautiful_soup, "lxml": lxml, "elementtree": elementtree}


def fetch(source):
    """A file from the network, kept in build/, that has to be the one that was expected."""
    url, digest = source
    to = ROOT / "build" / "downloads" / digest[:16]
    if not to.exists():
        to.parent.mkdir(parents=True, exist_ok=True)
        data = subprocess.run(["curl", "-fsSL", "--retry", "5", "--retry-all-errors", url], capture_output=True, check=True).stdout
        assert hashlib.sha256(data).hexdigest() == digest, f"{url} isn't what was expected"
        to.write_bytes(data)
    return to


def commands():
    """The command that times each library, for those that can run here."""
    out = ROOT / "build" / "xml"
    shutil.copytree(ROOT / "tools" / "bench" / "xml", out, dirs_exist_ok=True)

    def sh(*command, folder):
        subprocess.run(command, cwd=out / folder, check=True, stdout=sys.stderr)
    found = {"bsoup": [build("bench")]}
    for name in PYTHON:
        found[name] = [sys.executable, __file__, "--engine", name]
    if shutil.which("g++"):
        tarfile.open(fetch(PUGIXML)).extractall(out / "cpp", filter="data")
        zipfile.ZipFile(io.BytesIO(fetch(RAPIDXML).read_bytes())).extractall(out / "cpp")
        pugi = "pugixml-1.15/src"
        sh("g++", "-O3", "-march=native", "-flto", "-DNDEBUG", "-std=c++17", "-I", pugi, "-I", "rapidxml-1.13", "main.cpp", f"{pugi}/pugixml.cpp", "-o", "bench", folder="cpp")
        found |= {name: [out / "cpp" / "bench", name] for name in ("pugixml", "rapidxml")}
    if shutil.which("cargo"):
        sh("cargo", "build", "--release", "--locked", "--quiet", folder="rust")
        found["roxmltree"] = [out / "rust" / "target" / "release" / "bench-xml"]
    if shutil.which("go"):
        sh("go", "build", "-o", "bench", ".", folder="go")
        found["etree"] = [out / "go" / "bench"]
    if shutil.which("javac"):
        shutil.copy(fetch(JSOUP), out / "java" / "jsoup.jar")
        sh("javac", "-cp", "jsoup.jar", "Main.java", folder="java")
        for name in "jdk", "jsoup":
            found[name] = ["java", "-Xss64m", "-Djdk.xml.maxGeneralEntitySizeLimit=0", "-Djdk.xml.totalEntitySizeLimit=0", "-cp", f"{out / 'java' / 'jsoup.jar'}:{out / 'java'}", "Main", name]
    if shutil.which("npm"):
        sh("npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund", "--silent", folder="node")
        for name in "xmldom", "fast-xml-parser":
            found[name] = ["node", "--stack-size=4000", out / "node" / "main.mjs", name]
    return found


def measure(engine, path, small=None, tag="", folder=None):
    """One run of a Python library, in a process of its own. Prints what bench/xml.blood prints."""
    parse, nodes, steps = PYTHON[engine](tag)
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
        answer = show(name, lambda: step(soup), size)
        if folder and name in ("text", "print"):
            Path(folder, name).write_bytes(answer[0].encode())


def compare(path, small, tag, found, runs, folder):
    """Runs every library on the page `runs` times, and checks that bsoup answers as Beautiful Soup does."""
    names = list(found)
    done, peaks = {e: [] for e in names}, {e: [] for e in names}
    for k in range(runs):
        # Whoever goes first changes, so that a machine which warms up slows everyone alike.
        for e in names[k % len(names):] + names[:k % len(names)]:
            command = [*found[e], path, small, tag]
            if k == 0 and e in ("bsoup", "bs4"):
                (folder / e).mkdir(exist_ok=True)
                command.append(folder / e)
            print(f"{path.name}, run {k + 1} of {runs}: {NAMES[e][0]}", file=sys.stderr)
            done[e].append(run(command))
            peaks[e].append(peak_of([*found[e], path]))
    answers = {e: {s: answer for s, (answer, _) in done[e][0].items()} for e in names}
    assert answers["bsoup"] == answers["bs4"], f"bsoup gives {answers['bsoup']} and Beautiful Soup {answers['bs4']}"
    for name in ["text", "print"]:
        assert (folder / "bsoup" / name).read_bytes() == (folder / "bs4" / name).read_bytes(), f"{name} differs"
    return {"page": path.name, "tag": tag, "bytes": path.stat().st_size, "answers": answers, "peak_bytes": peaks,
            "ns": {e: [{s: t for s, (_, t) in r.items()} for r in done[e]] for e in names}}


def figures(result, times, peak=None):
    steps = [s for s in STEPS if result["answers"]["bsoup"][s]]
    order = sorted(times, key=lambda e: times[e]["parse"])
    ours = times["bsoup"]["parse"]
    return table(["Library", "Written in", *(f"`{s}`" for s in steps), *(["Memory, MB"] if peak else []), "`parse` against bsoup's"],
                 [[*NAMES[e], *(cell(result, times, e, s) for s in steps), *([f"{peak[e]:,.0f}"] if peak else []),
                   "" if e == "bsoup" else f"{times[e]['parse'] / ours:,.1f}x"] for e in order], words=2)


def against(result, middle, peak):
    """Every step, for bsoup and Beautiful Soup."""
    rows = [[f"`{s}`", *(cell(result, middle, e, s) for e in ("bsoup", "bs4")), f"{middle['bs4'][s] / middle['bsoup'][s]:,.0f}x faster"]
            for s in STEPS if result["answers"]["bsoup"][s]]
    if peak:
        rows.append(["Memory to parse it, MB", *(f"{peak[e]:,.0f}" for e in ("bsoup", "bs4")), f"{peak['bs4'] / peak['bsoup']:.1f}x less"])
    return table(["Step", "bsoup", NAMES["bs4"][0], "bsoup against Beautiful Soup"], rows)


def plots(data):
    """The plots of each page, by what comes after `benchmark-` in their names."""
    names = {e: name.replace("`", "") for e, (name, _) in NAMES.items()}
    out = {}
    for r, name, last in (data["results"][0], "feed", ["memory"]), (data["results"][1], "cldr", []):
        out[f"{name}-steps"] = publish_bench.steps_plot(r, STEPS, "bs4", names["bs4"])
        out[name] = publish_bench.plot(r, STEPS + last, names)
    return out


def report(data):
    feed, real = data["results"]
    runs = len(feed["ns"]["bsoup"])
    out = f"Every time is in milliseconds, the median of {runs} runs. Lower is better.\n"
    folded = publish_bench.folded
    for r, name, image in (feed, "RSS feed", "feed"), (real, "CLDR file", "cldr"):
        middle, peak = summary(r)
        # Python alone takes more than any library needs for the small file.
        peak, also = (peak, " and one for memory") if r is feed else (None, "")
        fastest = {e: {s: min(min(run[s]) for run in runs) for s in runs[0]} for e, runs in r["ns"].items()}
        out += (f"\n### {name}: bsoup and Beautiful Soup\n\n{r['bytes'] / 1e6:.1f} MB and {r['answers']['bsoup']['parse']:,} nodes.\n\n"
                f"![A row for each step, with how long bsoup and Beautiful Soup take. The table below has the same figures.](images/benchmark-{image}-steps.svg)\n\n"
                f"{folded('The same figures as a table', against(r, middle, peak))}\n### {name}: every library\n\n"
                f"![A panel for each step{also}, with each library's fastest, median and slowest. The tables below have the first two.](images/benchmark-{image}.svg)\n\n"
                f"{folded('The medians as a table', figures(r, middle, peak))}\n{folded('The fastest of all the attempts', figures(r, fastest))}")
    facts = {**data["machine"], "Runs of each library": runs}
    return out + "\n<details>\n<summary>What it ran on</summary>\n\n| | |\n| --- | --- |\n" + "".join(f"| {k} | {v} |\n" for k, v in facts.items()) + "\n</details>\n"


def versions(found):
    facts = machine({"jsoup"} if "jsoup" in found else {})
    for name in ("soupsieve", "cssselect", "selectolax"):
        facts.pop(name, None)
    here = ROOT / "tools" / "bench" / "xml"
    node = json.loads((here / "node/package.json").read_text())["dependencies"]
    known = {"pugixml": "1.15", "rapidxml": "1.13", "roxmltree": re.search(r'roxmltree = "=(.*)"', (here / "rust/Cargo.toml").read_text())[1],
             "etree": re.search(r"etree v(\S+)", (here / "go/go.mod").read_text())[1], "xmldom": node["@xmldom/xmldom"], "fast-xml-parser": node["fast-xml-parser"]}
    tools = {"C++": ["g++", "--version"], "Rust": ["rustc", "--version"], "Go": ["go", "version"], "Node": ["node", "--version"]}
    for name, command in tools.items():
        if shutil.which(command[0]):
            facts[name] = subprocess.run(command, capture_output=True, text=True).stdout.split("\n")[0]
    return facts | {NAMES[e][0]: v for e, v in known.items() if e in found}


def main():
    if "--engine" in sys.argv:
        return measure(*sys.argv[sys.argv.index("--engine") + 1:])
    ap = argparse.ArgumentParser(usage=__doc__.split("usage: ")[1].splitlines()[0])
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--size", type=float, default=10, help="megabytes of feed")
    ap.add_argument("--only", help="time only these as well as bsoup and bs4: " + ", ".join(list(NAMES)[2:]))
    ap.add_argument("--save", type=Path, help="write every measurement here")
    ap.add_argument("--publish", type=Path, help="put the figures of this file in docs/benchmarks.md")
    a = ap.parse_args()
    if a.publish:
        data = json.loads(a.publish.read_text())
        page = ROOT / "docs" / "benchmarks.md"
        new, count = re.subn(r"(<!-- xml figures:.*? -->\n).*?(<!-- /xml figures -->)", lambda m: m[1] + report(data) + m[2], page.read_text(), flags=re.S)
        assert count == 1, "docs/benchmarks.md needs one pair of marks"
        page.write_text(new)
        for name, svg in plots(data).items():
            (ROOT / f"docs/images/benchmark-{name}.svg").write_text(svg)
        (ROOT / "tools/bench/xml/results.json").write_text(json.dumps(data, separators=(",", ":")) + "\n")
        return
    found = commands()
    if a.only is not None:
        found = {e: c for e, c in found.items() if e in ("bsoup", "bs4", *a.only.split(","))}
    facts = versions(found)
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
        small, feed, cldr = folder / "small.xml", folder / "feed.xml", folder / "en.xml"
        small.write_text(make_feed(0.3), encoding="utf-8")
        feed.write_text(make_feed(a.size), encoding="utf-8")
        cldr.write_bytes(fetch(CLDR).read_bytes())
        results = [compare(feed, small, "title", found, a.runs, folder), compare(cldr, small, "language", found, a.runs, folder)]
    data = {"machine": facts, "results": results}
    print(report(data))
    if a.save:
        a.save.write_text(json.dumps(data))


if __name__ == "__main__":
    main()
