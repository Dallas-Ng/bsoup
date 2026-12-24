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
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FETCHING = "docs/fetching.md"
SITE = "site/www/index.html"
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
    """The files that a page builds. A title on a block names the file it adds to."""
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


def new_project(folder, commit):
    """An empty project that uses this commit of the package."""
    folder.mkdir()
    blood("new", "app", cwd=folder)
    app = folder / "app"
    blood("pkg", "add", ROOT.as_uri(), "--rev", commit, "--path", "pkg/bsoup", "--name", "bsoup", cwd=app)
    for old in app.rglob("*.blood"):
        if old.name != "package.blood" and ".blood" not in old.relative_to(app).parts:
            old.unlink()
    return app


def edit_manifest(project, pattern, new):
    manifest = project / "package.blood"
    text, n = re.subn(pattern, new, manifest.read_text(), flags=re.S)
    assert n == 1, manifest.read_text()
    manifest.write_text(text)
    blood("pkg", "lock", cwd=project)


def check_pages(folder, commit):
    """The README's program, and the samples in the documentation pages, the skill and the landing page."""
    app = new_project(folder, commit)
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
    return blood("test", cwd=app)


def check_program(folder, commit, files):
    """A program that downloads pages, with the manifest that Fetching gives. Its tests don't use the network."""
    app = new_project(folder, commit)
    for name, text in files.items():
        (app / name).parent.mkdir(exist_ok=True)
        (app / name).write_text(text)
    extra = re.search(r"```blood title=\"package.blood\"\n    deps: \[\n(.*?)    \]\n(.*?)```", (ROOT / FETCHING).read_text(), re.S)
    edit_manifest(app, r"deps: \[\s*(.*?),?\s*\]\s*\}\s*$", lambda m: f"deps: [\n        {m[1]},\n{extra[1]}    ]\n{extra[2]}}}\n")
    out = blood("check", cwd=app) + blood("test", cwd=app)
    runs = "--network" in sys.argv and "pub fn main()" in files["main.blood"]
    return out + (blood("run", "app.main", cwd=app) if runs else "")


def check_fetching(folder, commit):
    program, = samples(FETCHING)
    return check_program(folder, commit, {"main.blood": program})


def check_tutorial(folder, commit):
    return check_program(folder, commit, project_files("docs/tutorial.md"))


def check_testing(folder, commit):
    return check_program(folder, commit, project_files("docs/test-your-scraper.md"))


def check_scrape(folder, commit):
    """The example that is a project of its own, with this commit in place of the release."""
    shutil.copytree(ROOT / "examples/scrape", folder)
    edit_manifest(folder, r'url: "[^"]*/bsoup.git", tag: "[^"]*"', f'url: "{ROOT.as_uri()}", rev: "{commit}"')
    out = blood("check", cwd=folder) + blood("test", cwd=folder)
    return out + (blood("run", "scrape.main", cwd=folder)[:400] if "--network" in sys.argv else "")


def main():
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    checks = [check_pages, check_fetching, check_tutorial, check_testing, check_scrape]
    with tempfile.TemporaryDirectory() as d, ThreadPoolExecutor() as pool:
        for out in [pool.submit(check, Path(d) / check.__name__, commit) for check in checks]:
            print(out.result().strip())
    print("ok: a new project can use the package, and every sample works")


if __name__ == "__main__":
    main()
