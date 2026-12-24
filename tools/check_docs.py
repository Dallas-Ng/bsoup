#!/usr/bin/env python3
"""Uses this package from a new project, as the docs say to, and runs every sample in them.

usage: python3 tools/check_docs.py [--network]

--network also runs the program that downloads a page.
It takes the package from the last commit, so commit first. Needs `blood` and `git`.
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FETCHING = "docs/fetching.md"
SITE = "site/www/index.html"
# Pages that build a project: a title on a block names the file it adds to.
PROJECTS = ["docs/tutorial.md", "docs/test-your-scraper.md"]
# Every page with samples. Fetching has a program of its own, which is checked separately.
DOCS = [
    page for page in sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "docs").glob("*.md"))
    if page != FETCHING and "```blood\n" in (ROOT / page).read_text()
] + ["pkg/bsoup/skills/bsoup/SKILL.md"]


# A new project takes the default Blood of the machine. These should have the one bsoup is made with.
os.environ.setdefault("BLOOD_TOOLCHAIN", re.search(r'toolchain: "(.*?)"', (ROOT / "workspace.blood").read_text())[1])


def blood(*args, cwd):
    run = subprocess.run(["blood", *args], cwd=cwd, capture_output=True, text=True)
    if run.returncode:
        sys.exit(f"blood {' '.join(args)} failed:\n{run.stdout}{run.stderr}")
    return run.stdout


def samples(path):
    """The samples of a page. One with a title, such as part of a file, doesn't run."""
    return re.findall(r"```blood\n(.*?)```", (ROOT / path).read_text(), re.S)


def project_files(path):
    """The files that a page builds, each from its blocks in order."""
    files = {}
    for name, block in re.findall(r'^```\w+ title="([\w./-]+)"\n(.*?)^```', (ROOT / path).read_text(), re.S | re.M):
        files[name] = f"{files[name]}\n{block}" if name in files else block
    assert {"main.blood", "main_tests.blood"} <= files.keys(), f"{path} names {sorted(files)}"
    return files


def site_samples():
    found = re.findall(r'<code class="blood">(.*?)</code>', (ROOT / SITE).read_text(), re.S)
    out = [html.unescape(re.sub(r"</?b>", "", code)) for code in found]
    # The first program is the README's, which runs on its own.
    program, = samples("README.md")
    out.remove(program.rstrip())
    # What the page says broken markup turns into.
    for pair in re.findall(r'<code class="before">(.*?)</code><code class="after">(.*?)</code>', (ROOT / SITE).read_text()):
        before, after = (json.dumps(html.unescape(x)) for x in pair)
        out.append(f"let s = bsoup.Soup.parse({before})?\nassert s.to_html(s.root()) == {after}\n")
    return out


def main():
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    with tempfile.TemporaryDirectory() as d:
        blood("new", "app", cwd=d)
        app = Path(d) / "app"
        blood("pkg", "add", ROOT.as_uri(), "--rev", commit, "--path", "pkg/bsoup", "--name", "bsoup", cwd=app)
        for old in app.rglob("*.blood"):
            if old.name != "package.blood" and ".blood" not in old.relative_to(app).parts:
                old.unlink()
        program, = samples("README.md")
        assert program in (ROOT / "docs/getting-started.md").read_text(), "Getting started has another program than the README"
        (app / "main.blood").write_text(program)
        # Each page is one test, since its samples follow on from each other.
        for page in DOCS:
            body = "\n".join(samples(page))
            (app / f"{Path(page).stem.replace('-', '_')}_tests.blood").write_text(f'namespace app\n\ntest "{page}" {{\n{body}}}\n')
        # The landing page's samples stand alone.
        tests = [f'test "{SITE} {i}" {{\n{body}}}\n' for i, body in enumerate(site_samples())]
        assert tests, f"no samples in {SITE}"
        (app / "site_tests.blood").write_text("namespace app\n\n" + "\n".join(tests))
        out = blood("run", "app.main", cwd=app)
        assert out.endswith("the docs: /docs\n"), out
        print(blood("test", cwd=app).strip())

        # Fetching has a program and a manifest of its own. Its test doesn't use the network.
        for old in app.glob("*_tests.blood"):
            old.unlink()
        program, = samples(FETCHING)
        (app / "main.blood").write_text(program)
        extra = re.search(r"```blood title=\"package.blood\"\n    deps: \[\n(.*?)    \]\n(.*?)```", (ROOT / FETCHING).read_text(), re.S)
        manifest = app / "package.blood"
        text, n = re.subn(r"deps: \[\s*(.*?),?\s*\]\s*\}\s*$", lambda m: f"deps: [\n        {m[1]},\n{extra[1]}    ]\n{extra[2]}}}\n", manifest.read_text(), flags=re.S)
        assert n == 1, manifest.read_text()
        manifest.write_text(text)
        blood("pkg", "lock", cwd=app)
        print(blood("check", cwd=app).strip())
        print(blood("test", cwd=app).strip())
        if "--network" in sys.argv:
            print(blood("run", "app.main", cwd=app).strip())

        # These have the same manifest, and tests that don't use the network either.
        for page in PROJECTS:
            for name, text in project_files(page).items():
                file = app / name
                file.parent.mkdir(exist_ok=True)
                file.write_text(text)
            print(blood("check", cwd=app).strip())
            print(blood("test", cwd=app).strip())
            if "--network" in sys.argv and "pub fn main()" in (app / "main.blood").read_text():
                print(blood("run", "app.main", cwd=app).strip())

        # The example that is a project of its own, with this commit in place of the release.
        scrape = Path(d) / "scrape"
        shutil.copytree(ROOT / "examples/scrape", scrape)
        manifest = scrape / "package.blood"
        text, n = re.subn(r'url: "[^"]*/bsoup.git", tag: "[^"]*"', f'url: "{ROOT.as_uri()}", rev: "{commit}"', manifest.read_text())
        assert n == 1, manifest.read_text()
        manifest.write_text(text)
        blood("pkg", "lock", cwd=scrape)
        print(blood("check", cwd=scrape).strip())
        print(blood("test", cwd=scrape).strip())
        if "--network" in sys.argv:
            print(blood("run", "scrape.main", cwd=scrape).strip()[:400])
    print("ok: a new project can use the package, and every sample works")


if __name__ == "__main__":
    main()
