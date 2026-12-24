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
DOCS = ["docs/getting-started.md", "docs/guide.md", "pkg/bsoup/skills/bsoup/SKILL.md"]
FETCHING = "docs/fetching.md"
SITE = "site/www/index.html"


# A new project takes the default Blood of the machine. These should have the one bsoup is made with.
os.environ.setdefault("BLOOD_TOOLCHAIN", re.search(r'toolchain: "(.*?)"', (ROOT / "workspace.blood").read_text())[1])


def blood(*args, cwd):
    run = subprocess.run(["blood", *args], cwd=cwd, capture_output=True, text=True)
    if run.returncode:
        sys.exit(f"blood {' '.join(args)} failed:\n{run.stdout}{run.stderr}")
    return run.stdout


def samples(path):
    return re.findall(r"```blood\n(.*?)```", (ROOT / path).read_text(), re.S)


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


def check_guides(folder, commit):
    """The README's program, and the samples in the guides, the skill and the landing page."""
    app = new_project(folder, commit)
    program, = samples("README.md")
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


def check_fetching(folder, commit):
    """Fetching has a program and a manifest of its own. Its test doesn't use the network."""
    app = new_project(folder, commit)
    program, = samples(FETCHING)
    (app / "main.blood").write_text(program)
    extra = re.search(r"```text\n    deps: \[\n(.*?)    \]\n(.*?)```", (ROOT / FETCHING).read_text(), re.S)
    edit_manifest(app, r"deps: \[\s*(.*?),?\s*\]\s*\}\s*$", lambda m: f"deps: [\n        {m[1]},\n{extra[1]}    ]\n{extra[2]}}}\n")
    out = blood("check", cwd=app) + blood("test", cwd=app)
    return out + (blood("run", "app.main", cwd=app) if "--network" in sys.argv else "")


def check_scrape(folder, commit):
    """The example that is a project of its own, with this commit in place of the release."""
    shutil.copytree(ROOT / "examples/scrape", folder)
    edit_manifest(folder, r'url: "[^"]*/bsoup.git", tag: "[^"]*"', f'url: "{ROOT.as_uri()}", rev: "{commit}"')
    out = blood("check", cwd=folder) + blood("test", cwd=folder)
    return out + (blood("run", "scrape.main", cwd=folder)[:400] if "--network" in sys.argv else "")


def main():
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    checks = [check_guides, check_fetching, check_scrape]
    with tempfile.TemporaryDirectory() as d, ThreadPoolExecutor() as pool:
        for out in [pool.submit(check, Path(d) / check.__name__, commit) for check in checks]:
            print(out.result().strip())
    print("ok: a new project can use the package, and every sample works")


if __name__ == "__main__":
    main()
