#!/usr/bin/env python3
"""Builds the documentation into build/site/docs, from the pages that docs/site.toml names.

usage: python3 tools/build_docs.py

Needs what tools/requirements.txt names. Run alone, it also copies the landing page's files, without the
part that runs in the browser, so you can work on the pages without Blood.
To look at it: python3 -m http.server -d build/site
"""
import html
import json
import posixpath
import re
import shutil
import sys
import tomllib
from pathlib import Path
from urllib.parse import unquote

from markdown_it import MarkdownIt
from markdown_it.token import Token

from highlight import KEYWORDS, colour

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://bsoup.dallasng.me/"
REPO = "https://github.com/dallas-ng/bsoup"
RAW = "https://raw.githubusercontent.com/dallas-ng/bsoup/main/"
IMAGE = (".png", ".svg", ".jpg", ".jpeg", ".gif", ".webp")
# Left out of llms-full.txt: long, and no help in writing a program.
NOT_IN_FULL = ("benchmarks", "changelog", "security")
MARKDOWN = MarkdownIt("commonmark", {"html": True}).enable(["table", "strikethrough"])


def slug(text, used):
    """A heading's id, by GitHub's rules."""
    base = re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")
    found, n = base, 0
    while found in used:
        n += 1
        found = f"{base}-{n}"
    used.add(found)
    return found


def plain(inline):
    """The words of an inline token, without their markup."""
    return "".join(c.content if c.type in ("text", "code_inline", "image") else " " if c.type.endswith("break") else ""
                   for c in inline.children or [])


def headings(tokens):
    """Gives every heading its id. Returns (level, id, text) of each."""
    used, found = set(), []
    for i, token in enumerate(tokens):
        if token.type == "heading_open":
            text = plain(tokens[i + 1])
            token.attrSet("id", slug(text, used))
            found.append((int(token.tag[1]), token.attrGet("id"), text))
    return found


# Reference pages

def closing(text, at):
    """The offset after the bracket that closes the one at `at`."""
    depth = 0
    for m in re.compile(r'"(?:\\.|[^"\\])*"|//[^\n]*|[{}]').finditer(text, at):
        depth += {"{": 1, "}": -1}.get(m[0], 0)
        if depth == 0:
            return m.end()
    raise ValueError("unclosed brace")


def signature(text, at):
    """A function's declaration from `at`, up to the brace that opens its body."""
    depth, skip = 0, 0
    for m in re.compile(r'"(?:\\.|[^"\\])*"|//[^\n]*|[()\[\]{]').finditer(text, at):
        if m.start() < skip:
            continue
        if m[0] in "([":
            depth += 1
        elif m[0] in ")]":
            depth -= 1
        elif m[0] == "{" and depth == 0:
            # `fails { ... }` and `needs { ... }` belong to the signature.
            if not re.search(r"\b(fails|needs)\s*$", text[at:m.start()]):
                return text[at:m.start()].rstrip()
            skip = closing(text, m.start())
    raise ValueError("no body")


def declaration(text):
    """A struct or enum without its private fields, and a note if it had any."""
    head, body = text.split("{", 1)
    body = body.rsplit("}", 1)[0]
    if "\n" not in body:
        fields = [f.strip() for f in body.split(",")]
        shown = [f for f in fields if not f.startswith("priv ")]
        if len(shown) == len(fields):
            return text, ""
        inside = ", ".join(shown) or "..."
        return f"{head}{{ {inside} }}", "Some of its fields are private." if shown else "Its fields are private."
    kept, comments, hidden = [], [], False
    for line in body.split("\n"):
        word = line.strip()
        if word.startswith("//"):
            comments.append(line)
        elif word.startswith("priv "):
            comments, hidden = [], True
        elif word:
            kept += [c for c in comments if c.strip().startswith("///")] + [line]
            comments = []
    if not hidden:
        return text, ""
    if not kept:
        return f"{head}{{ ... }}", "Its fields are private."
    return "\n".join([head + "{", *kept, "}"]), "Some of its fields are private."


def items(path):
    """Every public item of a source file, as (kind, name, code, comment, note)."""
    text = path.read_text()
    for m in re.finditer(r"^pub (?:unsafe )?(fn|struct|enum|const) ([\w.]+)", text, re.M):
        kind, name = m[1], m[2]
        above, derives = [], []
        for line in reversed(text[:m.start()].split("\n")[:-1]):
            if line.startswith("///"):
                above.append(line[4:])
            elif line.startswith("@"):
                derives.append(line)
            else:
                break
        if any(d.startswith("@test") for d in derives):
            continue
        note = ""
        if kind == "fn":
            code = signature(text, m.start())
        elif kind == "const":
            code = text[m.start():].split("\n", 1)[0]
        else:
            code, note = declaration(text[m.start():closing(text, text.index("{", m.start()))])
            code = "\n".join([*reversed(derives), code])
        # A `<` outside a code span is a sign, not the start of a tag.
        comment = re.sub(r"(`+[^`]*`+)|<", lambda c: c[1] or "\\<", "\n".join(reversed(above)))
        yield kind, name, code, comment, note


def reference(entry):
    """A reference page as Markdown, with its count and the names that have no comment."""
    files = [f"src/{s}.blood" for s in entry["source"]]
    links = ", ".join(f"[{f}](../{f})" for f in files)
    types, groups, bare, count = {}, {}, [], 0
    for file in files:
        for kind, name, code, comment, note in items(ROOT / file):
            count += 1
            if not comment:
                bare.append(name)
            part = f"```blood\n{code}\n```\n\n" + (f"{comment}\n\n" if comment else "") + (f"{note}\n\n" if note else "")
            if kind in ("struct", "enum"):
                types[name] = part
                groups.setdefault(name, [])
            else:
                receiver = name.rsplit(".", 1)[0] if "." in name else "Functions" if kind == "fn" else "Constants"
                groups.setdefault(receiver, []).append(f"### {name}\n\n{part}")
    out = f"# {entry['title']}\n\n{entry['summary']}\n\nThis page is written from the source: {links}.\n\n"
    for group in sorted(groups, key=lambda g: g in ("Functions", "Constants")):
        out += f"## {group}\n\n" + types.get(group, "") + "".join(groups[group])
    return out.rstrip() + "\n", count, bare


# Pages and links

class Page:
    """One page: where it comes from, and what is in it."""

    def __init__(self, name, group, source, text, edit, title=None, summary=None):
        self.name, self.group, self.source, self.edit = name, group, source, edit
        self.folder = "docs" if name == "README" else f"docs/{name}"
        self.url = self.folder + "/"
        self.markdown = "docs/index.md" if name == "README" else f"docs/{name}.md"
        front = re.match(r"---\n.*?\n---\n", text, re.S)
        self.front = front[0] if front else ""
        self.text = text[len(self.front):]
        self.tokens = MARKDOWN.parse(self.text)
        self.headings = headings(self.tokens)
        self.ids = {i for _, i, _ in self.headings} | set(re.findall(r'<[^>]+\s(?:id|name)="([^"]+)"', self.text))
        self.title = title or (self.headings[0][2] if self.headings else name)
        self.summary = summary or next((words for i, t in enumerate(self.tokens)
                                        if t.type == "paragraph_open" and t.level == 0
                                        and (words := " ".join(plain(self.tokens[i + 1]).split()))), self.title)


def description(text):
    """The summary cut to whole sentences, for a search engine."""
    if len(text) <= 160:
        return text
    ends = [m.end() for m in re.finditer(r"[.!?](?= )", text)]
    end = max([e for e in ends if e <= 160], default=ends[0] if ends else 0)
    return text[:end] if 0 < end <= 200 else text[:157].rsplit(" ", 1)[0] + "..."


def relative(target, folder):
    """A link to a path of the site, from a page in `folder`. Without a folder, from the site's root."""
    if folder is None:
        return "/" + target
    found = posixpath.relpath(target or ".", folder)
    if target.endswith("/") or not target:
        found = "./" if found == "." else found + "/"
    return found


class Links:
    """Where each link goes, and which go nowhere."""

    def __init__(self, pages):
        self.pages = {p.source: p for p in pages}
        self.urls = {u: p for p in pages for u in (p.url, p.markdown)}
        self.slugs, self.broken = {}, {}

    def fail(self, source, dest, why):
        self.broken[f"{source}: {dest}: {why}"] = True

    def find(self, dest, source):
        """A link as (page, anchor), (path in the repository, anchor) or (None, dest) when it leaves."""
        where, _, anchor = dest.partition("#")
        anchor = unquote(anchor)
        ours = re.match(rf"{REPO}/(?:blob|tree)/main/(.*)", where)
        if where.startswith(SITE + "docs/"):
            path = where[len(SITE):]
            if path not in self.urls:
                self.fail(source, dest, "no such page")
                return None, dest
            found = self.urls[path]
        elif ours:
            found = self.repository(unquote(ours[1]).rstrip("/"), source, dest)
        elif re.match(r"[a-z][a-z0-9+.-]*:|//", where, re.I):
            return None, dest
        elif not where:
            found = self.pages.get(source, source)
        else:
            path = unquote(where)
            path = posixpath.normpath(path[1:] if path.startswith("/") else posixpath.join(posixpath.dirname(source), path))
            found = self.repository(path, source, dest)
        if anchor and found is not None:
            ids = found.ids if isinstance(found, Page) else self.anchors(found)
            if ids is not None and anchor not in ids:
                self.fail(source, dest, "no heading has that anchor")
        return (found, anchor) if found is not None else (None, dest)

    def repository(self, path, source, dest):
        if path in self.pages:
            return self.pages[path]
        if path.startswith("..") or not (ROOT / path).exists():
            self.fail(source, dest, "no such file")
            return None
        return path

    def anchors(self, path):
        if not path.endswith(".md"):
            return None
        if path not in self.slugs:
            self.slugs[path] = {i for _, i, _ in headings(MARKDOWN.parse((ROOT / path).read_text()))}
        return self.slugs[path]

    def on_github(self, path):
        if path.lower().endswith(IMAGE):
            return RAW + path
        return f"{REPO}/{'tree' if (ROOT / path).is_dir() else 'blob'}/main/{path}"

    def for_html(self, dest, page):
        found, anchor = self.find(dest, page.source)
        tail = f"#{anchor}" if anchor else ""
        if found is None:
            return dest
        if isinstance(found, Page):
            return tail if found is page and tail else relative(found.url, page.folder) + tail
        if found.startswith("docs/images/"):
            return relative(found, page.folder)
        return self.on_github(found) + tail

    def for_markdown(self, dest, page):
        """The same, made absolute, so that the Markdown can be followed on its own."""
        if dest.startswith("#"):
            return dest
        found, anchor = self.find(dest, page.source)
        tail = f"#{anchor}" if anchor else ""
        if found is None:
            return dest
        return (SITE + found.markdown if isinstance(found, Page) else self.on_github(found)) + tail


def twin(page, links):
    """The page's Markdown with its links made absolute. Code is left as it is."""
    lines = page.text.splitlines(keepends=True)
    code = {n for t in page.tokens if t.type in ("fence", "code_block") for n in range(*t.map)}
    pattern = re.compile(r"(?P<code>(?<!`)(`+)(?!`)(?:(?!\n[ \t]*\n)[\s\S])*?(?<!`)\2(?!`))"
                         r'|(?P<before>\]\(\s*<?|\b(?:href|src)="|^ {0,3}\[[^\]\n]+\]:[ \t]*<?)(?P<dest>[^)\s">]+)', re.M)

    def swap(m):
        return m["code"] or m["before"] + links.for_markdown(m["dest"], page)

    out, start = "", 0
    for n in range(len(lines) + 1):
        if n == len(lines) or n in code:
            out += pattern.sub(swap, "".join(lines[start:n])) + (lines[n] if n < len(lines) else "")
            start = n + 1
    return page.front + out


# HTML

def block(language, source):
    """A code sample with its language and a button to copy it."""
    language = language.split()[0] if language.strip() else "text"
    inside = colour(language, source) if language in KEYWORDS else html.escape(source, quote=False)
    return (f'<div class="code"><div class="code-head"><span>{html.escape(language)}</span>'
            f'<button type="button" class="copy js-only">Copy</button></div>'
            f'<pre><code class="{html.escape(language)}">{inside.rstrip()}</code></pre></div>\n')


def raw(content):
    token = Token("html_block", "", 0)
    token.content = content
    return token


def prepare(page, links):
    """The page's tokens with links rewritten, alerts marked, and code and tables wrapped."""

    def rewrite(token):
        if token.type in ("html_block", "html_inline"):
            token.content = re.sub(r'\b(href|src)="([^"]*)"',
                                   lambda m: f'{m[1]}="{html.escape(links.for_html(html.unescape(m[2]), page))}"',
                                   token.content)
        for key in ("href", "src"):
            if token.attrGet(key) is not None:
                token.attrSet(key, links.for_html(token.attrGet(key), page))
        style = token.attrs.pop("style", None)
        if style:
            # The Content-Security-Policy refuses inline styles.
            token.attrSet("class", "r" if "right" in style else "c" if "center" in style else "l")
        for child in token.children or []:
            rewrite(child)

    out, alerts = [], []
    tokens = MARKDOWN.parse(page.text)
    headings(tokens)
    for i, token in enumerate(tokens):
        rewrite(token)
        if token.type == "blockquote_open":
            inline = tokens[i + 2] if i + 2 < len(tokens) else None
            kind = inline and re.match(r"\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\][ \t]*(\n|$)", inline.content)
            alerts.append(bool(kind))
            if kind:
                inline.children = inline.children[2:]
                out.append(raw(f'<div class="alert {kind[1].lower()}"><p class="label">{kind[1].title()}</p>\n'))
                continue
        elif token.type == "blockquote_close" and alerts.pop():
            out.append(raw("</div>\n"))
            continue
        if token.type == "fence" or token.type == "code_block":
            out.append(raw(block(token.info, token.content)))
        elif token.type == "table_open":
            out += [raw('<div class="table">\n'), token]
        elif token.type == "table_close":
            out += [token, raw("</div>\n")]
        elif token.type == "heading_close":
            level, anchor = int(token.tag[1]), tokens[i - 2].attrGet("id")
            if level > 1:
                link = Token("html_inline", "", 0)
                link.content = f'<a class="anchor" href="#{anchor}" aria-label="Link to this section">#</a>'
                out[-1].children = [*out[-1].children, link]
            out.append(token)
        else:
            out.append(token)
    return out


def render(tokens):
    return MARKDOWN.renderer.render(tokens, MARKDOWN.options, {})


def contents(page):
    """The list of the page's sections."""
    found = [(level, i, text) for level, i, text in page.headings if level in (2, 3)]
    if len(found) < 2:
        return ""
    rows = "".join(f'<li class="l{level}"><a href="#{i}">{html.escape(text)}</a></li>' for level, i, text in found)
    return f"<ul>{rows}</ul>"


def sidebar(groups, current, folder):
    out = ""
    for title, pages in groups:
        rows = ""
        for p in pages:
            here = ' aria-current="page"' if p is current else ""
            rows += f'<li><a href="{relative(p.url, folder)}"{here}>{html.escape(p.title)}</a></li>'
        out += f'<p class="group">{html.escape(title)}</p><ul>{rows}</ul>'
    return out


def fill(template, values):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values[m[1]], template)


def shell(template, groups, page, folder, article, toc, title, summary, head):
    """A whole document around an article."""
    return fill(template, {
        "title": html.escape(title),
        "description": html.escape(description(summary)),
        "head": head,
        "assets": relative("docs/", folder),
        "fonts": relative("fonts/", folder),
        "home": relative("", folder),
        "docs": relative("docs/", folder),
        "agents": relative("docs/agents/", folder),
        "changelog": relative("docs/changelog/", folder),
        "llms": relative("llms.txt", folder),
        "sidebar": sidebar(groups, page, folder),
        "article": article,
        "toc": f'<p class="group">On this page</p>{toc}' if toc else "",
    })


def document(template, groups, page, previous, following, links):
    tokens = prepare(page, links)
    title = ""
    if len(tokens) > 2 and tokens[0].type == "heading_open" and tokens[0].tag == "h1":
        title, tokens = render(tokens[:3]), tokens[3:]
    if page.title != (page.headings[0][2] if page.headings else ""):
        title = f"<h1>{html.escape(page.title)}</h1>\n"
    toc = contents(page)
    markdown = relative(page.markdown, page.folder)
    edits = ", ".join(f'<a href="{REPO}/edit/main/{f}">{f}</a>' for f in page.edit)
    edit = f'<a href="{REPO}/edit/main/{page.edit[0]}">Edit this page</a>' if len(page.edit) == 1 else f"Edit this page: {edits}"
    cards = ""
    for other, label, kind in ((previous, "Previous", "previous"), (following, "Next", "next")):
        if other:
            cards += (f'<a class="{kind}" href="{relative(other.url, page.folder)}">'
                      f"<em>{label}</em><b>{html.escape(other.title)}</b></a>")
    article = (f'<p class="group">{html.escape(page.group)}</p>\n{title}'
               f'<div class="page-tools"><button type="button" class="copy-page js-only" data-markdown="{markdown}">Copy page</button>'
               f'<a href="{markdown}">View as Markdown</a></div>\n'
               + (f'<details class="toc-inline"><summary>On this page</summary>{toc}</details>\n' if toc else "")
               + render(tokens)
               + f'<p class="edit">{edit}</p>\n<nav class="pager" aria-label="Previous and next">{cards}</nav>\n')
    name = f"{page.title} | bsoup docs"
    url, summary = SITE + page.url, html.escape(description(page.summary))
    head = (f'<link rel="canonical" href="{url}">\n'
            f'<link rel="alternate" type="text/markdown" href="{markdown}">\n'
            f'<meta property="og:title" content="{html.escape(name)}">\n'
            f'<meta property="og:description" content="{summary}">\n'
            f'<meta property="og:type" content="article">\n'
            f'<meta property="og:url" content="{url}">\n'
            f'<meta property="og:image" content="{SITE}card.png">\n'
            f'<meta name="twitter:card" content="summary_large_image">')
    return shell(template, groups, page, page.folder, article, toc, name, page.summary, head)


def sections(page):
    """The search entries of a page: one for the top, and one for each heading down to h3."""
    url = relative(page.url, "docs")
    found = [{"title": page.title, "heading": "", "url": url, "text": [], "group": page.group}]
    tokens = page.tokens
    for i, token in enumerate(tokens):
        if token.type == "heading_open" and token.tag in ("h2", "h3"):
            found.append({"title": page.title, "heading": plain(tokens[i + 1]),
                          "url": f"{url}#{token.attrGet('id')}", "text": [], "group": page.group})
        elif token.type == "inline" and tokens[i - 1].type != "heading_open":
            found[-1]["text"].append(plain(token))
        elif token.type == "fence":
            found[-1]["text"].append(token.content)
    for entry in found:
        text = " ".join(" ".join(entry["text"]).split())
        entry["text"] = text if len(text) <= 400 else text[:400].rsplit(" ", 1)[0]
    return found


def load():
    """The pages of docs/site.toml, in their groups. Stops if one is missing."""
    groups, wrong, notes, named = [], [], [], set()
    for group in tomllib.loads((ROOT / "docs" / "site.toml").read_text())["group"]:
        pages = []
        for entry in group["pages"]:
            entry = {"page": entry} if isinstance(entry, str) else entry
            name = entry["page"]
            source = entry.get("file", f"docs/{name}.md")
            named.add(source)
            if "source" in entry:
                missing = [f"src/{s}.blood" for s in entry["source"] if not (ROOT / f"src/{s}.blood").is_file()]
                if missing:
                    wrong += [f"{name}: {f} is missing" for f in missing]
                    continue
                text, count, bare = reference(entry)
                edit = [f"src/{s}.blood" for s in entry["source"]]
                notes.append(f"{name}: {count} items" + (f", no comment on {', '.join(bare)}" if bare else ""))
            elif (ROOT / source).is_file():
                text, edit = (ROOT / source).read_text(), [source]
            else:
                wrong.append(f"{name}: {source} is missing")
                continue
            pages.append(Page(name, group["title"], source, text, edit, entry.get("title"), entry.get("summary")))
        groups.append((group["title"], pages))
    wrong += [f"docs/{f.name} is not named in docs/site.toml" for f in sorted((ROOT / "docs").glob("*.md"))
              if f"docs/{f.name}" not in named]
    return groups, wrong, notes


def build(out):
    """Writes the documentation, llms.txt, the sitemap and the 404 page into `out`."""
    groups, wrong, notes = load()
    pages = [p for _, found in groups for p in found]
    links = Links(pages)
    template = (ROOT / "site" / "docs" / "page.html").read_text()
    files, search = {}, []
    for n, page in enumerate(pages):
        previous = pages[n - 1] if n else None
        following = pages[n + 1] if n + 1 < len(pages) else None
        files[page.url + "index.html"] = document(template, groups, page, previous, following, links)
        files[page.markdown] = twin(page, links)
        search += sections(page)

    # The landing page's own links into the documentation.
    for dest in re.findall(r'href="(docs/[^"]*)"', (ROOT / "site" / "www" / "index.html").read_text()):
        links.find(SITE + dest, "site/www/index.html")
    if wrong or links.broken:
        # A missing page breaks every link to it, so those come first.
        sys.exit("The documentation can't be built:\n  " + "\n  ".join(wrong + list(links.broken)))

    llms = (ROOT / "site" / "www" / "llms.txt").read_text().rstrip() + "\n"
    for title, found in groups:
        llms += f"\n## {title}\n\n" + "".join(f"- [{p.title}]({SITE}{p.markdown}): {p.summary}\n" for p in found)
    files["llms.txt"] = llms
    files["llms-full.txt"] = "\n".join(files[p.markdown][len(p.front):].rstrip() + "\n" for p in pages
                                       if p.name not in NOT_IN_FULL)
    urls = "".join(f"<url><loc>{SITE}{u}</loc></url>\n" for u in ["", *(p.url for p in pages)])
    files["sitemap.xml"] = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                            f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')
    lost = ('<p class="group">Error 404</p>\n<h1>Page not found</h1>\n'
            "<p>There is no page at this address. It may have moved.</p>\n"
            '<p><a href="/docs/">Read the documentation</a>, <button type="button" class="link js-only" data-search>'
            'search it</button>, or go to the <a href="/">front page</a>.</p>\n')
    files["404.html"] = shell(template, groups, None, None, lost, "", "Page not found | bsoup docs",
                              "There is no page at this address.", '<meta name="robots" content="noindex">')
    files["docs/search.json"] = json.dumps(search, ensure_ascii=False, separators=(",", ":"))

    for name, text in files.items():
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        (out / name).write_text(text)
    for name in ("docs.css", "docs.js"):
        shutil.copy(ROOT / "site" / "docs" / name, out / "docs" / name)
    shutil.copytree(ROOT / "docs" / "images", out / "docs" / "images", dirs_exist_ok=True)
    for note in notes:
        print(f"note: {note}")
    print(f"ok: {len(pages)} pages of documentation")


def main():
    import build_site

    build_site.landing(build_site.OUT)
    build(build_site.OUT)
    print(f"ok: {build_site.OUT.relative_to(ROOT)}, without live.wasm")


if __name__ == "__main__":
    main()
