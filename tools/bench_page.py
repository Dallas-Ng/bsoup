#!/usr/bin/env python3
"""Writes a huge page that mixes what real ones are made of, for tools/bench.py.

usage: python tools/bench_page.py OUT.html [MEGABYTES]

Product cards, data tables, nested comments, articles in several scripts, forms, inline SVG, scripts,
styles, and markup that is broken the way people break it. The same size always gives the same page.
"""
import json
import random
import sys

WORDS = """the of and to in is that for it as was with be by on not he his but at are this have from or had an they
which one you were all her she there would their we him been has when who will no more if out so up said what its
about than into them can only other time new some could these two may first then do any like my now over such our man
even most made after also did many off before must well back through years much where your way down should because
long each just state those people too mr how little good world make very year still see own work men day get here""".split()
OTHER = ["今日は天気がいいですね", "Быстрая коричневая лиса", "Ça coûte 25 € à l'hôtel", "مرحبا بالعالم", "안녕하세요 세계",
         "Größe und Übermaß", "naïve café déjà vu", "🚀 launch 🎉", "Ελληνικά γράμματα", "&eacute;t&eacute; &mdash; &copy; 2026"]


class Page:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.n = 0

    def id(self):
        self.n += 1
        return self.n

    def text(self, least, most):
        r = self.r
        words = r.choices(WORDS, k=r.randint(least, most))
        words[0] = words[0].capitalize()
        if r.random() < 0.15:
            words.insert(len(words) // 2, r.choice(OTHER))
        if r.random() < 0.1:
            words.append("Fish &amp; chips &lt;3")
        return " ".join(words) + "."

    def rich(self, least, most):
        r, out = self.r, []
        for _ in range(r.randint(1, 4)):
            out.append(self.text(least, most))
            out.append(r.choice([
                f' <a href="/wiki/{r.choice(WORDS)}_{self.id()}" title="{r.choice(WORDS)}">{r.choice(WORDS)}</a> ',
                f' <a class="external text" rel="nofollow noopener" href="https://example.com/{self.id()}?a=1&amp;b=2">{r.choice(WORDS)}</a> ',
                f" <b>{r.choice(WORDS)}</b> <i>{r.choice(WORDS)}</i> ", " <br> ", f"<sup id=cite-{self.id()}>[{r.randint(1, 99)}]</sup> "]))
        return "".join(out)

    def article(self):
        r = self.r
        body = "".join(f'<p{r.choice(["", " class=note", " class=lead"])}>{self.rich(12, 45)}</p>\n' for _ in range(r.randint(3, 8)))
        return (f'<section class="article"><h2 id="s{self.id()}">{self.text(3, 7)}</h2>\n{body}'
                f"<blockquote cite=/q/{self.id()}><p>{self.text(8, 20)}</blockquote></section>\n")

    def products(self):
        r, out = self.r, ['<div class="grid products" data-view=\'{"cols": 4}\'>\n']
        for _ in range(r.randint(8, 24)):
            i = self.id()
            out.append(
                f'  <article class="card product{r.choice(["", " sale", " sold-out"])}" data-sku="SKU-{i:07}" data-stock={r.randint(0, 99)}>\n'
                f'    <a href="/p/{i}"><img src="/img/{i}.webp" alt="{self.text(2, 5)}" loading=lazy width=320 height=240></a>\n'
                f'    <h3><a href="/p/{i}">{self.text(2, 6)}</a></h3>\n'
                f'    <span class="price" data-currency="USD">${r.randint(1, 999)}.{r.randint(0, 99):02}</span>\n'
                f'    <ul class="tags">{"".join(f"<li>{r.choice(WORDS)}" for _ in range(r.randint(0, 5)))}</ul>\n'
                f'    <button type="button" class="btn btn-primary" onclick="add({i})" disabled>Add to cart</button>\n  </article>\n')
        return "".join(out) + "</div>\n"

    def table(self):
        r, columns = self.r, self.r.randint(3, 9)
        head = "".join(f'<th scope="col">{r.choice(WORDS)}' for _ in range(columns))
        rows = "".join(
            f'<tr class="{"odd" if i % 2 else "even"}">' + "".join(f"<td>{r.random() * 1000:.2f}</td>" for _ in range(columns)) + "</tr>\n"
            for i in range(r.randint(10, 60)))
        return f'<table class="data"><caption>{self.text(3, 8)}</caption><thead><tr>{head}</thead><tbody>\n{rows}</tbody></table>\n'

    def comments(self, depth=0):
        r, out = self.r, ['<ol class="thread">']
        for _ in range(r.randint(1, 4)):
            out.append(f'<li class="comment" id=c{self.id()}><div class="meta"><a class=user href="/u/{r.choice(WORDS)}">{r.choice(WORDS)}</a> '
                       f'<time datetime="2026-0{r.randint(1, 9)}-1{r.randint(0, 9)}T10:00:00Z">{r.randint(1, 23)}h</time></div>'
                       f'<div class="body"><p>{self.rich(5, 30)}<p>{self.text(4, 20)}</div>')
            if depth < 8 and r.random() < 0.35:
                out.append(self.comments(depth + 1))
            out.append("</li>")
        return "".join(out) + "</ol>\n"

    def form(self):
        r = self.r
        options = "".join(f"<option value={i}{' selected' if i == 3 else ''}>{r.choice(WORDS)}" for i in range(r.randint(3, 30)))
        inputs = "".join(f'<label for=f{i}>{r.choice(WORDS)}</label><input id=f{i} type={r.choice(["text", "checkbox checked", "radio", "email"])} name="{r.choice(WORDS)}">'
                         for i in (self.id() for _ in range(r.randint(2, 9))))
        return f'<form action="/search" method=post><fieldset><legend>{self.text(1, 3)}</legend>{inputs}<select name=s>{options}</select><textarea>\n  {self.text(5, 9)}\n</textarea></fieldset></form>\n'

    def code(self):
        r = self.r
        data = [{"id": self.id(), "name": self.text(1, 4), "tags": r.sample(WORDS, 3)} for _ in range(r.randint(2, 20))]
        return (f'<script type="application/ld+json">{json.dumps(data)}</script>\n<script>if (a < b && c > d) {{ document.write("<p>" + x + "<\\/p>") }}</script>\n'
                f"<style>.c{self.id()} > a:hover {{ color: #{r.randint(0, 0xffffff):06x} }}</style>\n<!-- build {self.id()} {self.text(2, 9)} -->\n"
                f"<pre><code>for x in range({r.randint(1, 99)}):\n    print(x &lt; 3)\n</code></pre>\n")

    def drawing(self):
        r = self.r
        paths = "".join(f'<path d="M{" ".join(f"{r.randint(0, 999)},{r.randint(0, 999)}" for _ in range(r.randint(5, 60)))}z" fill="none"/>' for _ in range(r.randint(1, 6)))
        return f'<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><title>{r.choice(WORDS)}</title><g>{paths}</g></svg>\n'

    def broken(self):
        return self.r.choice([
            "<b><i>crossed</b></i> <p>one<p>two</div></span>", "<a href='/x?a=1&b=2&copy=3>unclosed quote' class=q>text</a>", "5 < 6 & 7 > 2 &nosuch; &#x1F600; &#0;",
            "<p class=a class=b id>twice</p></p>", "<table><tr><td>cell<tr><td>cell</table></td>", "<![CDATA[ raw ]]><!doctype html><?php echo 1 ?>",
            "<DIV CLASS=Shout>LOUD</DIV><br/><br></br>", "<ul><li>a<li>b<ul><li>c</ul></ul></li>"]) + "\n"


def page(megabytes):
    """The markup, a little over `megabytes` long."""
    p = Page(2026)
    parts = ['<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Everything &amp; more</title>'
             '<link rel="stylesheet" href="/a.css"></head>\n<body><nav><ul>'
             + "".join(f'<li><a href="/{w}">{w}</a></li>' for w in WORDS[:40]) + "</ul></nav>\n<main>\n"]
    kinds = [p.article, p.products, p.table, p.comments, p.form, p.code, p.drawing, p.broken]
    size, target = 0, megabytes * 1_000_000
    while size < target:
        # Its own `<div>` keeps a tag that never closes from swallowing the rest of the page.
        part = '<div class="block">' + p.r.choices(kinds, weights=[8, 5, 6, 8, 3, 3, 2, 4])[0]() + '</div>\n'
        parts.append(part)
        size += len(part.encode())
    return "".join(parts) + "</main></body></html>\n"


if __name__ == "__main__":
    with open(sys.argv[1], "w", encoding="utf-8") as out:
        out.write(page(float(sys.argv[2]) if len(sys.argv) > 2 else 50))
