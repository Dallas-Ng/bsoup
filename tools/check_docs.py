#!/usr/bin/env python3
"""Uses this package from a new project, as the docs say to, and runs every sample in them.

usage: python3 tools/check_docs.py

It takes the package from the last commit, so commit first. Needs `blood` and `git`.
"""
import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ["docs/getting-started.md", "docs/guide.md", "skills/bsoup/SKILL.md"]
SITE = "site/www/index.html"


def blood(*args, cwd):
    run = subprocess.run(["blood", *args], cwd=cwd, capture_output=True, text=True)
    if run.returncode:
        sys.exit(f"blood {' '.join(args)} failed:\n{run.stdout}{run.stderr}")
    return run.stdout


def samples(path):
    return re.findall(r"```blood\n(.*?)```", (ROOT / path).read_text(), re.S)


def site_samples():
    found = re.findall(r'<code class="blood">(.*?)</code>', (ROOT / SITE).read_text(), re.S)
    return [html.unescape(re.sub(r"</?b>", "", code)) for code in found]


def main():
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    with tempfile.TemporaryDirectory() as d:
        blood("new", "app", cwd=d)
        app = Path(d) / "app"
        blood("pkg", "add", ROOT.as_uri(), "--rev", commit, "--name", "bsoup", cwd=app)
        for old in app.rglob("*.blood"):
            if old.name != "package.blood" and ".blood" not in old.relative_to(app).parts:
                old.unlink()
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
        print(blood("test", cwd=app).strip())
    print("ok: a new project can use the package, and every sample works")


if __name__ == "__main__":
    main()
