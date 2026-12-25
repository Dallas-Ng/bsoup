#!/usr/bin/env -S uv run
# /// script
# requires-python = "==3.12.5"
# dependencies = ["beautifulsoup4==4.15.0", "soupsieve==4.1.6", "lxml==6.2.1"]
# ///
"""Compares bsoup with Python's Beautiful Soup on random documents.

usage: uv run tools/conformance.py [--cases N] [--seed N] [--suite NAME...]

Needs `blood`. uv installs the Python and the packages named above.
Prints every kind of disagreement with its smallest input, and exits 1 if there are any.
"""
import argparse
import codecs
import copy
import html
import json
import logging
import multiprocessing
import os
import random
import re
import subprocess
import sys
import tempfile
import warnings

import bs4
import soupsieve
from bs4 import BeautifulSoup, SoupStrainer, Tag
from bs4.builder import _htmlparser
from bs4.builder._lxml import LXMLTreeBuilderForXML
from bs4.dammit import UnicodeDammit
from bs4.formatter import HTMLFormatter, XMLFormatter

from build import build
from well_formed import loses_entities, loses_text, well_formed

warnings.filterwarnings("ignore")
logging.disable()

KINDS = {
    "BeautifulSoup": "Document", "Tag": "Tag", "NavigableString": "Text", "CData": "CData", "Comment": "Comment",
    "ProcessingInstruction": "ProcessingInstruction", "XMLProcessingInstruction": "ProcessingInstruction", "Declaration": "Declaration", "Doctype": "Doctype",
    "Stylesheet": "Stylesheet", "Script": "Script", "TemplateString": "Template", "RubyTextString": "RubyText",
    "RubyParenthesisString": "RubyParenthesis",
}

TAGS = "a b p div span br img ul li table tr td pre textarea script style template rt rp ruby meta x-y A DIV svg:g".split()
ATTRS = "class id href rel title data-x CLASS accesskey headers charset content http-equiv checked".split()
VALUES = ["", "a", "a b", " a  b ", "x&amp;y", "x&y", "&copy", "&copy;2", "&notit;", "&#65;", "&#x41", "&#128;", "&#0;",
          "&#xD800;", "&#1;", "é", "a\nb", "\xa0", "Content-Type", "text/html; charset=latin-1", "'", '"', "a/b", "=", "<", "&#99999999;"]
JUNK = ["<", ">", "&", "/", "=", "'", '"', "<!", "<?", "</", "<!--", "-->", "-- >", "]]>", "<![CDATA[", "<![if x]>", "<![endif]>",
        "<!DOCTYPE html>", "<!doctype>", "<!---->", "<!-- x -->", "<!-- -->", "<?php x ?>", "</>", "</ p>", "</p x>", "<!x>",
        "&lt;", "&amp;", "&nosuch;", "&nosuch", "&copy", "&copy;", "&eacute;", "&NotSubset;", "&#65;", "&#x41;", "&#65", "&#x;", "&#65z",
        "&#150;", "&#0;", "&#x110000;", "&#11;", "&#127;", "&#xFDD0;", "&#xFDEF;", "&#xFFFE;", "&#x1FFFF;", "&#x10FFFF;", "&#x10FFFE;", "\u1680", "\u2028", "\u202f", "\u205f", "\u3000", "\x85", "&a", "&a-", "&a-b.c;", ";", " ", "\n", "\t", "\r\n", "\x0b", "\x00", "\xa0", "\u2003", "\x1c",
        "é", "日本", "😀", "≂̸", "fj", "text", "a < b", "x", "K", "İ", "Σ", "<br/>", "<br />", "<br//>", "<p/>", "</br>", "<svg:rect/>"]


def attribute(r):
    name = r.choice(ATTRS + ["'", '"x', "é", "="] if r.random() < 0.1 else ATTRS)
    shape = r.random()
    value = r.choice(VALUES)
    if shape < 0.15:
        return name
    eq = r.choice(["=", "=", "=", "=", " = ", "= ", " =", "=="])
    if shape < 0.55:
        return f'{name}{eq}"{value}"'
    if shape < 0.75:
        return f"{name}{eq}'{value}'"
    if shape < 0.8:
        return f'{name}{eq}"{value}'
    return f"{name}{eq}{value}"


def start_tag(r):
    parts = [r.choice(TAGS)] + [attribute(r) for _ in range(r.choice([0, 0, 1, 1, 2, 3]))]
    sep = r.choice([" ", " ", " ", " ", "\n", "  ", "/", ""]) if r.random() < 0.2 else " "
    return "<" + sep.join(parts) + r.choice([">", ">", ">", ">", ">", ">", "/>", " />", " >", "", "\x00>"] if r.random() < 0.5 else [">"])


def document(r):
    out = []
    open_tags = []
    for _ in range(r.randint(1, r.choice([4, 12, 40]))):
        k = r.random()
        if k < 0.4:
            t = start_tag(r)
            out.append(t)
            open_tags.append(t[1:].split(" ")[0].strip("/>"))
        elif k < 0.6 and open_tags:
            out.append(f"</{open_tags.pop() if r.random() < 0.8 else r.choice(TAGS)}>")
        elif k < 0.8:
            out.append(r.choice(JUNK))
        elif k < 0.81:
            out.append(r.choice(["<a ", "<a x='", "<a b=\"", "<![if ]", "<![cdata[ ]", "<!", "<!--", "</", "<?", "<a =", "<a b=1 "]) * r.randint(2, 4))
        elif k < 0.815:
            out.append("<p " + " ".join(f"a{r.randrange(25)}={i}" for i in range(30)) + ">")
        else:
            out.append(r.choice(["text", " ", "\n", "hello world", "a & b", " x ", "\n\n  ", "one two"]))
    return "".join(out)


def dump(soup):
    out = []
    for n in soup.descendants:
        tag = isinstance(n, Tag)
        line = f"{len(list(n.parents))} {KINDS[type(n).__name__]} {n.name if tag else ''}"
        if tag and soup.is_xml:
            line += f" {{{n.prefix or ''}|{n.namespace or ''}}}"
        if tag:
            line += f" {n.sourceline}:{n.sourcepos}" if n.sourceline else ""
            for k, v in n.attrs.items():
                many = isinstance(v, list)
                space = getattr(k, "namespace", None)
                line += f" {k}{'*' if many else ''}{f'{{{space}}}' if space else ''}=<{' '.join(v) if many else v}>"
        out.append(line + f" {'' if tag else str(n)}\n")
    return "".join(out)


def lines_document(r):
    """Nested deeper, with longer names, text and values, than `document` makes them."""
    names = TAGS + ["x" * r.randint(24, 34) for _ in range(3)] + [f"t{i}" for i in range(80)]
    out, open_tags = ["<div>" * r.choice([0, 0, 0, 5, 15, 40])], []
    for _ in range(r.randint(1, 30)):
        k = r.random()
        if k < 0.45:
            name = r.choice(names)
            pad = "v" * r.choice([0, 0, 0, 1, 14, 30, 33, 300])
            out.append(f"<{name}{''.join(' ' + attribute(r) for _ in range(r.choice([0, 0, 1, 3])))}"
                       + (f' z="{pad}{r.choice(VALUES[:-4])}"' if pad else "") + ">")
            open_tags.append(name)
        elif k < 0.65 and open_tags:
            out.append(f"</{open_tags.pop()}>")
        elif k < 0.72:
            out.append(r.choice(JUNK))
        else:
            ends = ["", "", "", " ", "\n", "\xa0", "\u2003", "\x1c", "\x7f", "é", "&nbsp;", "&amp;", "&lt;"]
            out.append(r.choice(ends) + "w" * r.choice([0, 1, 5, 15, 16, 31, 32, 33, 64, 254, 255, 256, 257, 600]) + r.choice(ends))
    return "".join(out)


def lines_args(r):
    indent = r.choice([" ", " ", "", "  ", "\t", "    ", "ab", "é", "0123456789" * 4, "abcdefghijklmnopqrstuvwxyz012345"])
    return [indent, str(r.choice([0, 0, 1, 7, 31, 32, 33])), r.choice(["minimal", "minimal", "html", "html5", "raw"]), str(r.randrange(1000))]


def lines_answer(s, args):
    kind = XMLFormatter if s.is_xml else HTMLFormatter
    named = kind.REGISTRY[None if args[2] == "raw" else args[2]]
    formatter = kind(named.entity_substitution, named.void_element_close_prefix,
                              empty_attributes_are_booleans=named.empty_attributes_are_booleans, indent=args[0])
    tags = [s, *s.find_all(True)]
    n = tags[int(args[3]) % len(tags)]
    whole = n.decode(int(args[1]), formatter=formatter)
    return whole + "|" + n.decode_contents(int(args[1]), formatter=formatter)


def tree_answer(op, markup, args):
    try:
        return ask_tree(BeautifulSoup(markup, "html.parser"), op, args)
    except bs4.ParserRejectedMarkup:
        return "!rejected"


def ask_tree(s, op, args):
    return {
        "str": lambda: str(s),
        "html": lambda: s.decode(formatter="html"),
        "html5": lambda: s.decode(formatter="html5"),
        "raw": lambda: s.decode(formatter=None, eventual_encoding=None),
        "pretty": s.prettify,
        "lines": lambda: lines_answer(s, args),
        "text": s.get_text,
        "stripped": lambda: "|".join(s.stripped_strings),
        "dump": lambda: dump(s),
    }[op]()


def tree_cases(r):
    m = document(r)
    return [(op, m, []) for op in ("dump", "str", "html", "html5", "raw", "pretty", "text", "stripped")] + [("lines", lines_document(r), lines_args(r))]


# CSS

CSS_TAGS = """div p span a b ul li table form input button select option optgroup fieldset legend textarea template bdi
meta head html title progress details dialog video x-y hr label datalist""".split()
CSS_ATTRS = {
    "class": ["a", "b", "a b", "b c", ""], "id": ["x", "y", "z"], "type": """text radio checkbox submit image button reset hidden
search tel url email number range date month week time datetime-local RADIO bogus""".split(), "name": ["g", "h", ""], "checked": [""],
    "selected": [""], "disabled": [""], "readonly": [""], "required": [""], "multiple": [""], "placeholder": ["p", ""], "href": ["#", "/a-b"],
    "lang": ["en", "en-GB", "de-DE-1996", "de-Latn-DE", "", "x!", "EN-us", "zh-x-de"], "dir": ["ltr", "rtl", "auto", "AUTO", "bad"],
    "contenteditable": ["", "true", "false", "plaintext-only", "no"], "open": [""], "muted": [""], "indeterminate": [""],
    "form": ["x", "y", "none"], "size": ["1", "2", "0", " +1", "a", "01"], "title": ["a b", "A", "a-b", "x\n", "é"], "is": ["q"],
    "http-equiv": ["content-language", "Content-Language", "refresh"], "content": ["fr", " de x", "en,fr", ""],
    "min": [], "max": [], "value": [], "command": ["c"], "commandfor": ["c"],
}
AMOUNTS = {
    "number": ["1", "5", "-3", "1.5", "1e3", ".5", "1e999", "x", "", "+1", "5.", "007"], "range": ["1", "50", "200", "-1", "x"],
    "date": ["2020-02-29", "2021-02-29", "1999-12-31", "0000-01-01", "275760-09-13", "275760-09-14", "20-1-1", "2020-13-01"],
    "month": ["2020-02", "1999-12", "2020-00", "275760-10"], "week": ["2020-W53", "2021-W53", "1999-W01", "2020-W00", "275760-W38"],
    "time": ["10:30", "22:00", "06:00", "23:59:59.999", "24:00", "10:30:60", "10:30:15.5"],
    "datetime-local": ["2020-02-29T10:30", "2020-02-29 10:31:00", "2021-02-29T10:30", "1999-01-01T00:00:00.5", "2020-01-01"],
}
CSS_TEXT = ["one", " ", "\n", "one two", "אב", "abc", "123 אב", "<!-- c -->", "<![CDATA[x]]>", "é", "two", "a-b"]


def css_tag(r):
    name = r.choice(CSS_TAGS)
    if name == "input" or r.random() < 0.15:
        name = r.choice(["input", "input", "option", "button", "select"])
    keys = r.sample(list(CSS_ATTRS), r.choice([0, 1, 1, 2, 3]))
    kind = ""
    if name in ("input", "button") and r.random() < 0.8:
        kind = r.choice(CSS_ATTRS["type"])
        keys = ["type", *[k for k in keys if k != "type"]]
        if kind in AMOUNTS:
            keys += r.sample(["min", "max", "value"], r.randint(1, 3))
    parts = [name]
    for k in dict.fromkeys(keys):
        if k == "type" and kind:
            v = kind
        elif k in ("min", "max", "value"):
            v = r.choice(AMOUNTS.get(kind) or ["", "one", "אב", "\n", " "])
        else:
            v = r.choice(CSS_ATTRS[k])
        parts.append(f'{k}="{v}"')
    return name, "<" + " ".join(parts) + ">"


def css_document(r):
    out, stack = [], []
    if r.random() < 0.3:
        out.append(r.choice(["<html><head>", "<html lang=en><head>", "<!DOCTYPE html>\n<html><head>"]))
        out.append(r.choice(["", '<meta http-equiv="content-language" content="fr">']) + "</head><body>")
        stack = ["html", "body"]
    for _ in range(r.randint(1, r.choice([5, 15, 35]))):
        k = r.random()
        if k < 0.55:
            name, tag = css_tag(r)
            out.append(tag)
            if name not in ("input", "meta", "hr"):
                stack.append(name)
        elif k < 0.8 and stack:
            out.append(f"</{stack.pop()}>")
        else:
            out.append(r.choice(CSS_TEXT))
    return "".join(out)


SIMPLE_PSEUDO = """any-link empty first-child first-of-type in-range open out-of-range last-child last-of-type link only-child only-of-type
root checked default disabled enabled indeterminate optional placeholder-shown read-only read-write required scope defined muted hover
visited focus past ROOT Checked""".split()
WS = ["", "", "", "", " ", "\n", "/* c */", "\t "]


def quoted(r, v):
    v = v.replace("\\", "\\\\").replace("\n", "\\a ")
    return r.choice(['"%s"' % v.replace('"', '\\"'), "'%s'" % v.replace("'", "\\'")])


# The names of the custom selectors that a case has, if any.
CUSTOM = []


def simple(r, depth, in_has):
    if CUSTOM and r.random() < 0.25:
        return r.choice(CUSTOM)
    k = r.random()
    if k < 0.12:
        return "." + r.choice(["a", "b", "c", "\\61", "\\000061 ", "é"])
    if k < 0.18:
        return "#" + r.choice(["x", "y", "z", "\\78 "])
    if k < 0.38:
        name = r.choice(list(CSS_ATTRS) + ["TYPE", "*|type", "|class", "html|id", "other|id"])
        w = lambda: r.choice(WS)
        if r.random() < 0.3:
            return f"[{w()}{name}{w()}]"
        value = r.choice(CSS_ATTRS.get(name) or ["", "a", "5", "text"])
        if r.random() < 0.3:
            value = value[: r.randint(0, len(value))]
        shown = value if value.isalpha() and value.isascii() and r.random() < 0.5 else quoted(r, value)
        flag = r.choice(["", "", "", " i", " s", "i" if shown[0] in "'\"" else " I"])
        return f"[{name}{w()}{r.choice(['=', '=', '!=', '^=', '$=', '*=', '~=', '|='])}{w()}{shown}{flag}{w()}]"
    if k < 0.62 or depth <= 0:
        return ":" + r.choice(SIMPLE_PSEUDO)
    if k < 0.75:
        nth = r.choice(["odd", "even", "EVEN", "1", "2", "n", "-n+2", "2n+1", "2n + 1", "3n-1", "+n", "-n", "0n+1", "n+2", "-2n+5", "+3", "0", "-1", "2N", "n/**/+ 1"])
        name = r.choice(["nth-child", "nth-last-child", "nth-of-type", "nth-last-of-type"])
        of = f" of {complex_list(r, depth - 1, in_has)}" if name.endswith("child") and r.random() < 0.4 else ""
        return f":{name}({r.choice(WS)}{nth}{of}{r.choice(WS)})"
    if k < 0.8:
        texts = [quoted(r, r.choice(["one", "two", "e t", "", "é", "netw", "o", "אב"])) for _ in range(r.choice([1, 1, 2]))]
        return f":{r.choice(['-soup-contains', '-soup-contains-own', 'contains'])}({r.choice([',', ' , ']).join(texts)})"
    if k < 0.84:
        langs = [r.choice(["en", "de", "'*-DE'", "de-DE", '""', "fr", "'*'", "en-gb", "'*-*-de'", "zh", "zh-de", "'e_'"]) for _ in range(r.choice([1, 1, 2]))]
        return f":lang({', '.join(langs)})"
    if k < 0.87:
        return f":dir({r.choice(['ltr', 'rtl', ' LTR ', 'bad'])})"
    if k < 0.92 and (not in_has or r.random() < 0.05):
        parts = [r.choice(["", "", "> ", "+ ", "~ ", ">"]) + compound(r, depth - 1, True) for _ in range(r.choice([1, 1, 2]))]
        return f":has({', '.join(parts)})"
    inner = complex_list(r, depth - 1, in_has)
    if r.random() < 0.05:
        inner = r.choice(["", inner + ",", "," + inner])
    return f":{r.choice(['is', 'where', 'not', 'not', 'matches', 'IS'])}({r.choice(WS)}{inner}{r.choice(WS)})"


def fitting(r, tag):
    """A compound that likely matches `tag`."""
    out = tag.name if r.random() < 0.6 else r.choice(["", "", "*"])
    for k, v in r.sample(list(tag.attrs.items()), r.randint(0, len(tag.attrs))):
        v = v if isinstance(v, str) else " ".join(v)
        if k == "class" and v and r.random() < 0.7:
            out += "." + r.choice(v.split() or ["a"])
        elif k == "id" and r.random() < 0.7:
            out += "#" + v
        elif r.random() < 0.3:
            out += f"[{k}]"
        else:
            i = r.randint(0, len(v))
            op, part = r.choice([("=", v), ("^=", v[:i]), ("$=", v[i:]), ("*=", v[i // 2:i]), ("|=", v.split("-")[0]), ("~=", (v.split() or [""])[0]), ("!=", v + "x")])
            out += f"[{k}{op}{quoted(r, part)}]"
    return out


FIT = []


def compound(r, depth, in_has):
    if FIT and r.random() < 0.75:
        out = fitting(r, r.choice(FIT)) + (simple(r, depth, in_has) if r.random() < 0.35 else "")
        return out or "*"
    out = ""
    if r.random() < 0.6:
        out = r.choice(CSS_TAGS + ["*", "*", "*", "DIV", "*|p", "|p", "html|p", "other|p", "nons|*", "input", "option", "b\\6fdy"])
    for _ in range(r.choice([0, 1, 1, 2]) if out else r.choice([1, 1, 2])):
        out += simple(r, depth, in_has)
    if r.random() < 0.02:
        out += "&"
    return out


def complex_list(r, depth, in_has=False):
    parts = []
    for _ in range(r.choice([1, 1, 1, 2, 3])):
        s = compound(r, depth, in_has)
        for _ in range(r.choice([0, 0, 1, 1, 2])):
            s += r.choice([" ", " ", ">", " > ", "+", " + ", "~", " ~ ", " /* c */ "]) + compound(r, depth, in_has)
        parts.append(s)
    return r.choice([",", ", ", " ,"]).join(parts)


def css_cases(r):
    m = css_document(r)
    return css_cases_on(r, "css", m, BeautifulSoup(m, "html.parser"))


def css_cases_on(r, op, m, soup):
    nodes = list(soup.descendants)
    size = len(nodes) + 1
    FIT[:] = [n for n in nodes if isinstance(n, Tag)]
    out = []
    for _ in range(6):
        custom = []
        for name in r.sample([":--a", ":--B", ":--c-d", ":--\\65 ", ":\\2d-f", ":--\0", ":--"], r.choice([1, 2, 3])) if r.random() < 0.15 else []:
            custom += [name, complex_list(r, 1)]
            CUSTOM.append(name)
        if custom and r.random() < 0.1:
            custom += [r.choice([":--A", "--g", ":g", ":--g(", ":--g "]), r.choice(["p", "", "p,", ":is()", ":--g"])]
        if custom and r.random() < 0.1:
            CUSTOM.append(r.choice([":--b", ":--nosuch", ":--a(p)"]))
        # Random selectors rarely match, so many start from one test on any tag.
        sel = complex_list(r, 2) if r.random() < 0.5 else r.choice(["", "*"]) + simple(r, 2, False)
        if r.random() < 0.06:
            i = r.randrange(len(sel) + 1)
            sel = sel[:i] + r.choice(["", "", "(", ")", ",", ">", "[", "]", ":", "::", "\\", '"', "/*", "@", " ", "-", "|", "\0", "1", "\n", "."]) + sel[i + r.randint(0, 2):]
        start = 0 if r.random() < 0.6 else r.randrange(size)
        mode = r.choice(["select", "select", "select", "one", "match", "closest", "filter"])
        if op != "css" and r.random() < 0.3:
            out.append((op, m, [sel.replace("html|", "h|").replace("other|", r.choice(["o|", "s|", "l|", "xml|"])), str(start), "own", ""]))
            CUSTOM.clear()
            continue
        out.append((op, m, [sel, str(start), mode, r.choice([""] * 12 + ["urn:other", XHTML]), *custom]))
        CUSTOM.clear()
    return out


XHTML = "http://www.w3.org/1999/xhtml"


def places(all_nodes, found):
    at = {id(n): i for i, n in enumerate(all_nodes)}
    return "".join(f"{at.get(id(n), '?')} " for n in found)


def css_answer(_op, markup, args):
    return ask_css(BeautifulSoup(markup, "html.parser"), args)


def ask_css(soup, args):
    nodes = [soup, *soup.descendants]
    css, start, mode, default, *rest = args
    ns = {"html": XHTML, "other": "urn:other"} | ({"": default} if default else {})
    try:
        custom = {}
        for k, v in zip(rest[::2], rest[1::2]):
            if k in custom:
                return "!syntax"
            custom[k] = v
        sel = soupsieve.compile(css, ns, custom=custom)
    except (soupsieve.SelectorSyntaxError, NotImplementedError, KeyError):
        return "!syntax"
    if "\\*" in "".join([css, *rest]):
        return None  # Soup Sieve reads an escaped star as any tag.
    n = nodes[int(start)]
    if not isinstance(n, Tag):
        return ""
    if mode == "own":
        return places(nodes, n.select(css))
    if mode == "select":
        found = sel.select(n)
    elif mode == "filter":
        found = sel.filter(n)
    elif mode == "one":
        found = [x for x in [sel.select_one(n)] if x is not None]
    elif mode == "closest":
        found = [x for x in [sel.closest(n)] if x is not None]
    else:
        found = [n] if sel.match(n) else []
    return places(nodes, found)


def ident_cases(r):
    alphabet = "aZ09-_ .#é\x7f\x01\x80\xb7\xd7日😀\0"
    return [("ident", "".join(r.choice(alphabet) for _ in range(r.randint(0, 6))), [])]


def css_or_ident_cases(r):
    return css_cases(r) if r.random() < 0.95 else ident_cases(r)


def css_or_ident_answer(op, markup, args):
    return soupsieve.escape(markup) if op == "ident" else css_answer(op, markup, args)


# Searching

AXES = ["descendants", "children", "parents", "next_siblings", "previous_siblings", "next_elements", "previous_elements"]


def find_rule(r, values):
    k = r.random()
    if k < 0.6:
        return "=" + r.choice(values)
    if k < 0.8:
        return "~" + r.choice(["^a", "b$", "a|p", "[a-c]+", "x", "t.*t", "^x", "i"])
    return "+" if k < 0.95 else "-"


def find_cases(r):
    m = document(r)
    return [("find", m, args) for args in find_args(r, BeautifulSoup(m, "html.parser"), TAGS, ["class", "id", "href", "rel", "title"])]


def find_args(r, soup, tags, attributes):
    size = len(list(soup.descendants)) + 1
    out = []
    for _ in range(5):
        names = [x for x in (find_rule(r, tags) for _ in range(r.choice([0, 1, 1, 2]))) if x != "-"]
        strings = [x for x in (find_rule(r, ["text", "one two", "x", " "]) for _ in range(r.choice([0, 0, 0, 1, 2]))) if x != "-"]
        attrs = []
        for a in r.sample(attributes, r.choice([0, 0, 1, 1, 2])):
            attrs += [a, find_rule(r, ["a", "b", "a b", "", "x&y"])]
        limit = str(r.choice([0, 0, 1, 2]))
        axis = r.choice(AXES)
        # In Python nothing comes after the document; here its first child does.
        start = r.randrange(axis == "next_elements" and size > 1, size)
        out.append([axis, str(start), limit, *names, "", *strings, "", *attrs])
    return out


def python_rule(text):
    # A `$` also matches before a last line break in Python, but not in Blood: a listed difference.
    return {"=": lambda: text[1:], "~": lambda: re.compile(text[1:].replace("$", r"\Z")), "+": lambda: True, "-": lambda: None}[text[0]]()


def find_answer(_op, markup, args):
    return ask_find(BeautifulSoup(markup, "html.parser"), args)


def search(args):
    """The name, the attributes and the string to search for."""
    rest = args[3:]
    i = rest.index("")
    names, rest = rest[:i], rest[i + 1:]
    i = rest.index("")
    strings, rest = rest[:i], rest[i + 1:]
    one = lambda rules: python_rule(rules[0]) if len(rules) == 1 else [python_rule(x) for x in rules]
    attrs = {a: python_rule(b) for a, b in zip(rest[::2], rest[1::2])}
    return one(names) if names else None, attrs, {"string": one(strings)} if strings else {}


def ask_find(soup, args):
    nodes = [soup, *soup.descendants]
    axis, start, limit = args[:3]
    name, attrs, kw = search(args)
    n = nodes[int(start)]
    limit = int(limit) or None
    if axis in ("descendants", "children") and not isinstance(n, Tag):
        return ""
    if axis in ("descendants", "children"):
        found = n.find_all(name, attrs, recursive=axis == "descendants", limit=limit, **kw)
    elif axis == "parents":
        if kw:
            found = n._find_all(name, attrs, kw["string"], limit, n.parents)
        else:
            found = n.find_parents(name, attrs, limit=limit)
    else:
        method = {"next_siblings": "find_next_siblings", "previous_siblings": "find_previous_siblings",
                  "next_elements": "find_all_next", "previous_elements": "find_all_previous"}[axis]
        found = getattr(n, method)(name, attrs, limit=limit, **kw)
    return places(nodes, found)


# Editing

EDITS = """extract decompose insert insert_held append append_text before after replace replace_held wrap unwrap clear string smooth copy
attr remove_attr name attr_odd name_odd look look look""".split()
# What "look" searches for, between edits. The names come first.
LOOKS = ["p", "b", "div", "renamed", "[class]", "[data-k]", "p:not(:empty)", "div > *", "a, br", ".a", "*"]


def edit_cases(r):
    return [("edit", document(r), edit_args(r))]


def edit_args(r):
    return [f"{r.choice(EDITS)} {r.randrange(1000)} {r.randrange(1000)} {r.randrange(len(LOOKS))}" for _ in range(r.randint(1, 8))]


class Refused(Exception):
    """An edit that Blood refuses and Beautiful Soup lets break the tree, or raises for."""


def check_fits(parent, *children):
    if not isinstance(parent, Tag):
        raise Refused
    for c in children:
        if c.decomposed or c is parent or any(p is c for p in parent.parents):
            raise Refused


def edit_answer(_op, markup, args):
    return ask_edit(BeautifulSoup(markup, "html.parser"), args)


def ask_edit(s, args):
    held = s.new_tag("held", id="h")
    log = ""
    for line in args:
        op, x, y, k = line.split()
        nodes = [s, *s.descendants]
        a, b, k = nodes[int(x) % len(nodes)], nodes[int(y) % len(nodes)], int(k)
        is_tag = isinstance(a, Tag)
        try:
            if op in ("before", "after", "replace", "replace_held", "wrap", "unwrap") and a.parent is None:
                raise Refused
            if op == "extract":
                a.extract()
                held = a
            elif op == "decompose":
                if a is s:
                    s.clear(decompose=True)
                    s.attrs = {}
                else:
                    a.decompose()
            elif op in ("insert", "insert_held", "append"):
                child = held if op == "insert_held" else b
                check_fits(a, child)
                a.append(child) if op == "append" else a.insert(k, child)
            elif op == "append_text":
                check_fits(a)
                a.append("new & text")
            elif op in ("before", "after"):
                check_fits(a.parent, b)
                if a is b:
                    raise Refused
                a.insert_before(b, "x") if op == "before" else a.insert_after(b, "x")
            elif op == "replace":
                check_fits(a.parent, b)
                a.replace_with(b)
            elif op == "replace_held":
                check_fits(a.parent, held)
                if isinstance(held, BeautifulSoup) or held.parent is a.parent:
                    return None  # Beautiful Soup miscounts here and puts the "y" somewhere else.
                a.replace_with(held, "y")
            elif op == "wrap":
                a.wrap(s.new_tag("wrap"))
            elif op == "unwrap":
                if is_tag:
                    a.unwrap()
                else:
                    a.extract()
            elif op == "clear" and is_tag:
                a.clear()
            elif op == "string":
                if not is_tag:
                    raise Refused
                a.string = "<set>"
            elif op == "smooth" and is_tag:
                if not isinstance(held, Tag):
                    return None  # Joined strings keep the first handle here, and make a new string in Python.
                a.smooth()
            elif op == "copy":
                held = copy.copy(a)
            elif op == "attr" and is_tag:
                a["data-k"] = str(k)
            elif op == "remove_attr" and is_tag:
                del a["class"]
            elif op == "name" and is_tag and a is not s:
                a.name = "renamed"
            elif op == "attr_odd" and is_tag:
                a["data-K"] = str(k)
            elif op == "name_odd" and is_tag and a is not s:
                a.name = "Renamed"
            elif op == "look":
                start = a if is_tag else s
                found = [soupsieve.select(LOOKS[k], start)]
                if k < 4:
                    found += [start.find_all(LOOKS[k]), *([a.find_all_next(LOOKS[k])] if a is not s else []), a.find_all_previous(LOOKS[k])]
                log += "".join(f"[{places(nodes, x)}]" for x in found)
        except Refused:
            log += "!"
    if held.decomposed:
        return None
    # A copied string can't print itself, so print it from inside a tag.
    dumped = dump(s)
    if isinstance(held, BeautifulSoup):
        return f"{log}\n{dumped}\n{held}"
    box = s.new_tag("box")
    box.append(held)
    return f"{log}\n{dumped}\n{box.decode_contents()}"


# Encodings

CHARSETS = """utf-8 UTF8 iso-8859-1 latin-1 windows-1252 cp1252 windows-1251 koi8-r ISO-8859-15 macintosh mac-roman cp437 utf-16 utf-16le
utf-16be utf-32 ascii us-ascii nosuch iso-8859-8 windows-1255 utf_8_sig tis-620 utf-7x iso-8859-2""".split()
# The multi-byte charsets of East Asia.
CJK = """shift_jis x-sjis cp932 windows-31j shift_jis_2004 shift_jisx0213 euc-jp euc_jis_2004 euc_jisx0213 iso-2022-jp iso2022_jp_1 iso2022_jp_2
iso2022_jp_2004 iso2022_jp_3 iso2022_jp_ext gb2312 gbk gb18030 hz big5 big5-hkscs cp950 euc-kr ks_c_5601-1987 cp949 johab iso-2022-kr""".split()
# What they are made of, and what makes them hard to read.
PIECES = [b"\x1b(B", b"\x1b(J", b"\x1b(I", b"\x1b$B", b"\x1b$@", b"\x1b$(D", b"\x1b$(C", b"\x1b$)C", b"\x1b$A", b"\x1b$(Q", b"\x1b$(O", b"\x1b$(P",
          b"\x1b.A", b"\x1b.F", b"\x1b.J", b"\x1bN", b"\x1b&@\x1b$B", b"\x1b", b"\x1b[1m", b"\x1b$xxxxxxxxxxxxxxxx", b"\x0e", b"\x0f", b"\n",
          b"~{", b"~}", b"~~", b"~\n", b"~", b"\x8f", b"\x8e", b"\xa4\xd4", b"\xa4\xd4\xa4\xa1\xa4\xbf\xa4\xd4", b"\x810\x810", b"\x900\x810"]
# Characters that go with the one before them in some.
MARKS = "\u0304\u030c\u309a\u0300\u0301\u02e5\u02e9"
SCRIPTS = [(0xa0, 0x460), (0x2000, 0x2700), (0x3000, 0x3400), (0x3400, 0xa000), (0x4e00, 0xa000), (0x4e00, 0xa000), (0xac00, 0xd7a4), (0xac00, 0xd7a4),
           (0xe000, 0xf900), (0xf900, 0xfb00), (0xfe30, 0xfff0), (0x20000, 0x2fa20)]


def is_cjk(codec):
    return codec.lower() in CJK


def cjk_text(r):
    """Characters that some of `CJK` have."""
    out = []
    for _ in range(r.randint(1, 12)):
        lo, hi = r.choice(SCRIPTS)
        out += [chr(r.randrange(lo, hi)) for _ in range(r.randint(1, 4))]
        if r.random() < 0.2:
            out.append(r.choice("\xca\xeaかきくけこカキクケコセツトㇷæɔʌəɚ˩˥") + r.choice(MARKS + "x"))
        if r.random() < 0.3:
            out.append(r.choice(["a", "~", "\\", "¥", "‾", "ｱ", " ", "\n", "é"]))
    return "".join(out)


def cjk_bytes(r):
    """Bytes that are often wrong in `CJK`, and sometimes right."""
    high = lambda: bytes([r.randrange(0x80, 0x100), r.randrange(0x30, 0x100)])
    low = lambda: bytes([r.randrange(0x21, 0x7f), r.randrange(0x21, 0x7f)])
    make = r.choice([high, high, low])
    return b"".join(r.choice(PIECES) if r.random() < 0.2 else make() for _ in range(r.randint(1, 20)))


def byte_cases(r):
    text = r.choice(["", "café", "Привет", "“quoted” – x", "日本 text", "€5", "plain", "שלום", "a\x85b", "😀 x", "é"]) * r.choice([1, 1, 3])
    if r.random() < 0.4:
        text = cjk_text(r)
    named = r.choice(CJK if r.random() < 0.5 else CHARSETS)
    head = r.choice(["", "", f'<meta charset="{named}">', f"<meta charset={named} >", f'<meta http-equiv="Content-Type" content="text/html; charset={named}">',
                     f'<?xml version="1.0" encoding="{named}"?>', f"\n<?xml version='1.0' encoding='{named}' standalone='yes'?>", f"< meta x='1' charset = '{named}'>",
                     f'<meta charset="{named}"><meta charset="koi8-r">', "<meta charset='>"])
    page = f"{head}<p title='é'>{text}</p>" if r.random() < 0.6 else f"{head}<p>{text}</p>"
    k = r.random()
    if k < 0.1:
        return [("detwingle", (page.encode() + "“a” é".encode("cp1252", "replace") + page.encode())[r.randint(0, 5):], [])]
    if k < 0.3:
        return [("encode", page, [r.choice(CJK if r.random() < 0.6 else CHARSETS)])]
    if r.random() < 0.02:
        page = ""
    codec = named if r.random() < 0.6 else r.choice(CHARSETS)
    try:
        raw = page.encode(codec, "replace")
    except LookupError:
        raw = page.encode("utf-8")
    if r.random() < 0.15:
        raw = r.choice([b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff", b"\xff\xfe\0\0", b"\0\0\xfe\xff"]) + raw
    if r.random() < 0.25:
        i = r.randrange(len(raw) + 1)
        raw = raw[:i] + bytes(r.choice([0x81, 0x92, 0xff, 0xe9, 0xc3, 0xd8, 0, 0xf0]) for _ in range(r.randint(1, 3))) + raw[i:]
    source, exclude = r.choice(["", "", "", *CHARSETS]), r.choice(["", "", "", "", "utf-8", "windows-1252"])
    if is_cjk(named) and r.random() < 0.5:
        source = named
        if r.random() < 0.5:
            i = r.randrange(len(raw) + 1)
            # Without Windows-1252 to turn to, the charset has to replace what is wrong.
            raw, exclude = raw[:i] + cjk_bytes(r) + raw[i:], "windows-1252"
    return [("bytes", raw, [source, exclude, r.choice([""] * 6 + ["ascii", "xml", "html"])])]


class Straightened(UnicodeDammit):
    """Beautiful Soup leaves `smart_quotes_to` to those who call `UnicodeDammit` themselves."""
    how = None

    def __init__(self, *args, **options):
        super().__init__(*args, smart_quotes_to=self.how, **options)


_htmlparser.UnicodeDammit = Straightened


def byte_answer(op, markup, args):
    if op == "detwingle":
        return UnicodeDammit.detwingle(markup).hex()
    if op == "encode":
        s = BeautifulSoup(markup, "html.parser")
        try:
            if args[0] == "hz":
                # Python drops half of a `~~` that its buffer has no room for, which one character at a time avoids.
                e = codecs.getincrementalencoder("hz")("xmlcharrefreplace")
                return (b"".join(map(e.encode, s.decode(eventual_encoding="hz"))) + e.encode("", True)).hex()
            return s.encode(args[0]).hex()
        except LookupError:
            return "!unsupported"
    Straightened.how = args[2] or None
    s = BeautifulSoup(markup, "html.parser", from_encoding=args[0] or None, exclude_encodings=[args[1]] if args[1] else None)
    return f"{s.original_encoding or '-'} {s.declared_html_encoding or '-'} {str(s.contains_replacement_characters).lower()} {s}"


# XML

XML_NAMES = "a b p div item title pubDate A x.y z-1 é _u script style pre br template rt meta link rss channel İ".split()
XML_PREFIXES = ["", "", "", "", "x", "y", "dc", "xml", "nosuch", "É"]
XML_ATTRS = "id class k K href rel charset é x:k y:k y:id dc:k xml:lang xml:space nosuch:k nosuch:id a:b:c xmlns:a:b".split()
XML_SPACES = ["u", "u", "v", "http://www.w3.org/2005/Atom", "u&amp;v", "", " w  w ", "é", "http://www.w3.org/XML/1998/namespace", "http://www.w3.org/2000/xmlns/"]
XML_VALUES = ["", "a", "a b", " a  b ", "x&amp;y", "&lt;&gt;&quot;&apos;", ">", "a\nb", "\t", "\r\n", "\r", "&#65;&#x42;", "&#10;&#13;&#9;", "é", "\xa0", "😀",
              "text/html; charset=latin-1", "v" * 300, "0123456789 0123456789 0123456789"]
XML_PIECES = ["text", " ", "\n", "\n  ", "  ", "\t", "\r\n", "\r", "one two", " x ", "a > b", "]]", "]", "&amp;", "&lt;", "&gt;", "&quot;", "&apos;", "&#65;", "&#x1F600;",
              "&#32;", "&#13;", "&#128;", "é", "日本", "\x85", "\u2028", "\x7f", "\ufdd0", "<![CDATA[]]>", "<![CDATA[ ]]>", "<![CDATA[<b>&amp;]]>", "<![CDATA[x]]]]>",
              "<!---->", "<!-- c -->", "<!-- <a> & - -->", "<!--\r\n-->", "<?p?>", "<?p  ?>", "<?p x y ?>", "<?p   x?>", "<?p\nx?>", "<?a:b x?y>?>", "w" * 40, "w" * 600]
XML_JUNK = ["<", ">", "&", "/", "=", "'", '"', "<!", "<?", "</", "<!--", "-->", "--", "?>", "]]>", "<![CDATA[", "<![x]>", "&nbsp;", "&amp", "&#", "&#0;", "&#xD800;", "&#xFFFE;", "&#X41;", "&#1;",
            "&#1114112;", "&#99999999999999999999;", "\x00", "\x01", "\x1f", "\ufffe", "\uffff", "<1>", "<a>", "</a>", "<a/>", "< a>", "<a", "</ a>", "<a b>", "<a b=c>", "<a b='<'/>", "<a b='1'c='2'/>",
            "<a b='1' b='2'/>", "<a/ >", "<?xml x?>", "<?XML x?>", "<!DOCTYPE a>", ":", "-", "·", " ", "x"]


def xml_attributes(r):
    out = {}
    for _ in range(r.choice([0, 0, 0, 1, 1, 2, 4])):
        if r.random() < 0.35:
            out[r.choice(["xmlns", "xmlns:x", "xmlns:y", "xmlns:dc", "xmlns:xml", "xmlns:xmlns", "xmlns:É"])] = r.choice(XML_SPACES)
        else:
            out[r.choice(XML_ATTRS)] = r.choice(XML_VALUES)
    if r.random() < 0.01:
        out |= {f"n{i}": str(i) for i in range(r.choice([254, 255, 256]))}
    parts = []
    for name, value in out.items():
        quote = r.choice("\"\"\"'")
        gap, eq = (r.choice(["  ", "\n", "\t", "\r\n"]), r.choice([" = ", "= ", "\n="])) if r.random() < 0.1 else (" ", "=")
        parts.append(f"{gap}{name}{eq}{quote}{value}{quote}")
    return "".join(parts)


def xml_document(r):
    out = []
    if r.random() < 0.4:
        out.append(r.choice(['<?xml version="1.0"?>', '\n <?xml version="1.0"  encoding="utf-8"?>', "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n", '\ufeff<?xml version="1.0" encoding="UTF-8"?>\r\n', "\ufeff"]))
    aside = lambda: [r.choice(["\n", " ", "<!-- c -->", "<!---->", "<?p x?>", '<?xml-stylesheet href="a"?>']) for _ in range(r.choice([0, 0, 1, 3]))]
    out += aside()
    if r.random() < 0.3:
        out.append(r.choice(["<!DOCTYPE a>", "<!DOCTYPE  a:b\n>", '<!DOCTYPE a SYSTEM "x.dtd">', "<!DOCTYPE a SYSTEM ''>", "<!DOCTYPE a PUBLIC '-//X//EN'  'x\"y&amp;' >",
                             *(f'<!DOCTYPE a SYSTEM "u" {x} >' for x in XML_SUBSETS), *(f"<!DOCTYPE a {x}>" for x in XML_SUBSETS)]))
        out += aside()
    prolog = "".join(out)
    out, open_tags = [], []
    for i in range(r.randint(1, r.choice([3, 12, 40]))):
        k = r.random()
        if i == 0 or k < 0.4:
            prefix = r.choice(XML_PREFIXES)
            name = (prefix + ":" if prefix else "") + r.choice(XML_NAMES) + (r.choice([":b", ":"]) if r.random() < 0.02 else "")
            closed = i > 0 and r.random() < 0.3
            out.append(f"<{name}{xml_attributes(r)}{r.choice(['', '', '', ' ', chr(10)])}{'/' if closed else ''}>")
            if not closed:
                open_tags.append(name)
        elif k < 0.6 and len(open_tags) > 1:
            out.append(f"</{open_tags.pop()}{r.choice(['', '', '', ' ', chr(10)])}>")
        else:
            out.append(r.choice(XML_PIECES))
    out += [f"</{name}>" for name in reversed(open_tags)]
    body = "".join(out + aside())
    if r.random() < 0.25:
        i = r.randrange(len(body) + 1)
        body = body[:i] + r.choice(["", *XML_JUNK]) + body[i + r.choice([0, 0, 1, 1, 3]):]
    # bsoup reads tags in a quicker way while there is enough after them.
    return prolog + body + r.choice(["", " " * 99])


def xml_cases(r):
    if r.random() < 0.4:
        return xml_css_cases(r) if r.random() < 0.7 else xml_byte_cases(r)
    m = xml_document(r)
    if not well_formed(m):
        return [("xml dump", m, []), *broken_cases(r, m)]
    if r.random() < 0.3:
        return broken_cases(r, m)
    names = [*XML_NAMES, "x:a", "x:b", "y:p", "dc:title", "dc:a", "xml:a", "nosuch:a", "É:a", "a:b"]
    attributes = ["id", "k", "x:k", "y:k", "xml:lang", "xmlns", "xmlns:x", "class"]
    finds = find_args(r, BeautifulSoup(m, "xml"), names, attributes)
    lines = lines_args(r)
    lines[2] = lines[2].replace("html5", "html")
    return ([(f"xml {op}", m, []) for op in ("dump", "str", "html", "raw", "pretty", "text", "stripped")]
            + [("xml lines", m, lines), ("xml edit", m, edit_args(r)), ("xml encode", m, [r.choice(["utf-8", "latin-1", "ascii", "utf-16", "koi8-r", "Shift_JIS"])]), ("xml part", m, finds[0])]
            + [("xml find", m, args) for args in finds])


def broken_cases(r, m):
    for _ in range(r.choice([0, 1, 1, 2, 5])):
        i = r.randrange(len(m) + 1)
        m = m[:i] + r.choice(["", *XML_JUNK]) + m[i + r.choice([0, 0, 1, 1, 3]):]
    # After the first mistake lxml leaves these out, and bsoup doesn't.
    m = re.sub("&(amp|lt|gt|quot|apos);", lambda x: f"&#{ord(html.unescape(x[0]))};", m)
    part = ["descendants", "0", "0", *("=" + x for x in r.sample(XML_NAMES, r.choice([1, 3, 8]))), "", ""]
    return [("repair dump", m, []), ("repair str", m, []), ("repair part", m, part)]


XML_SUBSETS = ["""[<!ELEMENT a ANY> <!-- c > --><?p x?>\n<!ATTLIST a zz CDATA #IMPLIED><!NOTATION n SYSTEM "]>">]""", "[ ]",
               # What a DOCTYPE says about attributes.
               """[<!ATTLIST a xmlns CDATA "d" id ID #REQUIRED k NMTOKENS "z"><!ATTLIST a k CDATA #IMPLIED xmlns CDATA "e" xmlns:x CDATA 'u'>]""",
               """[<!ATTLIST p xmlns:y NMTOKENS " s  t " k (a|b | c) 'a'>\n<!ATTLIST x:a x:k ID #IMPLIED xmlns:x CDATA #FIXED "v" y:k IDREFS #IMPLIED>]""",
               """[<!ATTLIST b class NOTATION (n|m) #IMPLIED K ENTITIES #IMPLIED rel NMTOKEN #IMPLIED é ID #IMPLIED id CDATA #IMPLIED>
<!ATTLIST b id ID #IMPLIED xmlns:dc CDATA "u&amp;v" xmlns:xml CDATA "q" xmlns:zz CDATA "" xmlns:n CDATA "http://www.w3.org/2000/xmlns/">]""",
               """[<!ATTLIST item xmlns NMTOKEN #IMPLIED xmlns:x ID #IMPLIED xmlns:y CDATA "v"\n>\n<!ATTLIST div xml:space (default|preserve) 'preserve' xmlns CDATA "">]"""]


def broken_doctype(markup):
    """Whether something is wrong inside the DOCTYPE. lxml mostly ends the document there, and bsoup doesn't: a
    listed difference."""
    whole = "|".join(re.escape(x) for x in XML_SUBSETS)
    return "<!DOCTYPE" in markup and "[" in markup and not re.search(rf"({whole})[ \t\r\n]*>", markup)


CSS_SPACES = [f'xmlns="{XHTML}"', f'xmlns="{XHTML}" xmlns:o="urn:other"', f'xmlns:h="{XHTML}" xmlns:o="urn:other"', 'xmlns="urn:other"', 'xmlns="http://www.w3.org/2000/svg"', ""]


def xml_css_document(r):
    """A page for selectors, as XML: closed as html.parser closes it, with namespaces and capitals."""
    page = BeautifulSoup(css_document(r).replace("<!DOCTYPE html>", ""), "html.parser")
    plain = r.random() < 0.5
    for tag in page.find_all(True):
        if not plain and r.random() < 0.15:
            tag.prefix = r.choice(["h", "h", "o", "s", "none"])
        if r.random() < 0.05:
            tag.name = tag.name.upper()
        if r.random() < 0.1:
            tag[r.choice(["xml:lang", "xml:lang", "h:lang", "o:id", "o:class", "s:href", "xml:id", "HREF", "Class", "l:href", "xmlns:o", "o:type"])] = r.choice(["en", "de-DE", "a b", "x", "#", "text"])
        if not plain and r.random() < 0.08:
            k, v = r.choice(["xmlns", "xmlns", "xmlns:h", "xmlns:o"]), r.choice([XHTML, XHTML, "urn:other", "http://www.w3.org/2000/svg", "urn:new"])
            tag[k] = v
    if r.random() < 0.3:
        # One tag alone, which may be the `<html>` of a real page.
        tags = [t for t in page.contents if isinstance(t, Tag)]
        if tags:
            tag = tags[0]
            tag["xmlns"] = r.choice([XHTML, XHTML, "urn:other"])
            tag["xmlns:o"] = "urn:other"
            return tag.decode()
    root = r.choice(["html", "r", "h:html", "h:r", "body"])
    return f'<{root} xmlns:s="http://www.w3.org/2000/svg" xmlns:l="http://www.w3.org/1999/xlink" {r.choice(CSS_SPACES)}>{page.decode_contents()}</{root}>'


def xml_css_cases(r):
    m = xml_css_document(r)
    if not well_formed(m):
        return []
    return css_cases_on(r, "xml css", m, BeautifulSoup(m, "xml"))


def xml_byte_cases(r):
    named = r.choice(["utf-8", "UTF-8", "iso-8859-1", "windows-1252", "windows-1251", "koi8-r", "iso-8859-15", "utf-16", "shift_jis", "euc-jp", "gbk", "big5", "euc-kr"])
    text = r.choice(["plain", "café", "Привет", "日本", "€5", "“q”"])
    body = f'<a k="{text}">{text}<meta charset="koi8-r"/></a>'
    declared = r.random() < 0.8
    raw = (f'<?xml version="1.0" encoding="{named}"?>\n' * declared + body).encode(named if declared else "utf-8", "xmlcharrefreplace")
    return [("xml bytes", raw, [named if r.random() < 0.3 and declared else "", "", ""])]


def same_names(markup):
    """Whether a tag may have three attributes with one name but for their prefixes. If the prefixes then go, bsoup
    can keep the value of another one: a listed difference."""
    for tag in re.findall("<[^>]*", markup) if ":" in markup else []:
        names = re.findall(r"(?:[\w.-]+:)?([\w.-]+)\s*=", tag)
        if any(names.count(x) > 2 for x in set(names)):
            return True
    return False


class RepairBuilder(LXMLTreeBuilderForXML):
    """Notices when a tag ends that has another one in it, whose start tag was broken, and when lxml drops the text
    before a `]]>`."""
    # What lxml does with a broken tag can depend on where one of these ends: a listed difference.
    CHUNK_SIZE = 1 << 30
    broken = lost = False

    def data(self, data):
        self.lost |= data.startswith("]>")
        super().data(data)

    def end(self, name):
        self.broken |= self.soup.currentTag.name.split(":")[-1] != name.split("}")[-1].split(":")[-1]
        super().end(name)

    def close(self):
        self.broken |= len(self.nsmaps) > 1
        super().close()


# libxml2 takes the `\r` for a part of a name that isn't two names with a colon in between.
JOINED_NAME = re.compile(r":[\w.·-]*\r")


def xml_answer(op, markup, args):
    if op.startswith("repair "):
        if loses_text(markup.replace("]]>", "")) or broken_doctype(markup) or JOINED_NAME.search(markup):
            return None
        try:
            builder = RepairBuilder()
            only = SoupStrainer(search(args)[0]) if op == "repair part" else None
            s = BeautifulSoup(markup, builder=builder, parse_only=only)
            if builder.lost or same_names(markup):
                return None
            spaces = [html.unescape(x[1]) for x in re.findall(r"""xmlns[:\w]*\s*=\s*(["'])(.*?)\1""", markup)]
            if builder.broken and len(set(spaces)) < len(spaces):
                return None  # Beautiful Soup may still use a prefix of a broken tag, and forget another one.
            return dump(s) if only else ask_tree(s, op[7:], args)
        except bs4.ParserRejectedMarkup:
            return None  # A number for half a character.
    op = op[4:]
    if op == "bytes":
        s = BeautifulSoup(markup, "xml", from_encoding=args[0] or None)
        # bsoup gives every name in lower case.
        return f"{s.original_encoding.lower()} {s.declared_html_encoding or '-'} {str(s.contains_replacement_characters).lower()} {s}"
    if not well_formed(markup):
        return "!rejected"
    if JOINED_NAME.search(markup):
        return None
    if loses_entities(markup) or same_names(markup):
        return None
    if op == "part":
        name, attrs, kw = search(args)
        return dump(BeautifulSoup(markup, "xml", parse_only=SoupStrainer(name, attrs, **kw)))
    s = BeautifulSoup(markup, "xml")
    if op == "encode":
        return s.encode(args[0]).hex()
    if op == "css":
        return ask_css(s, args)
    if op == "find":
        return ask_find(s, args)
    return ask_edit(s, args) if op == "edit" else ask_tree(s, op, args)


SUITES = {
    "tree": (tree_cases, tree_answer),
    "css": (css_or_ident_cases, css_or_ident_answer),
    "find": (find_cases, find_answer),
    "edit": (edit_cases, edit_answer),
    "bytes": (byte_cases, byte_answer),
    "xml": (xml_cases, xml_answer),
}


def run_shard(job):
    """Runs one seed's cases and returns how many there were and the disagreements."""
    binary, name, seed, count = job
    make, expect = SUITES[name]
    r = random.Random(seed)
    cases = []
    while len(cases) < count:
        cases += make(r)
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl") as f:
        for op, markup, args in cases:
            raw = markup if isinstance(markup, bytes) else markup.encode()
            f.write(json.dumps({"op": op, "markup": raw.hex(), "args": args}) + "\n")
        f.flush()
        run = subprocess.run([binary, f.name], capture_output=True)
    if run.returncode:
        return name, len(cases), f"seed {seed}: exit {run.returncode}: {run.stderr.decode()[-2000:]}", []
    got = [json.loads(x) for x in run.stdout.decode().split("\n")[:-1]]
    assert len(got) == len(cases), (len(got), len(cases))
    bad = []
    for (op, markup, args), have in zip(cases, got):
        want = expect(op, markup, args)
        if want is not None and have != want:
            bad.append((op, markup, args, want, have))
    return name, len(cases), None, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", type=int, default=100000, help="per suite")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--suite", nargs="+", choices=SUITES)
    ap.add_argument("--show", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    a = ap.parse_args()
    binary = build("conformance", lto="off")
    names = a.suite or list(SUITES)
    per = a.cases // a.jobs + 1
    jobs = [(binary, name, f"{a.seed}/{k}", per) for name in names for k in range(a.jobs)]
    counts, bad, failed = dict.fromkeys(names, 0), {n: {} for n in names}, False
    with multiprocessing.Pool(a.jobs) as pool:
        for name, count, error, items in pool.imap_unordered(run_shard, jobs):
            counts[name] += count
            if error:
                failed = True
                print(f"{name}: {error}")
            for op, *rest in items:
                bad[name].setdefault(op, []).append(rest)
    for name in names:
        total = sum(map(len, bad[name].values()))
        print(f"{name}: {counts[name] - total}/{counts[name]} agree")
        for op, items in bad[name].items():
            failed = True
            items.sort(key=lambda x: len(x[0]) + len(str(x[1])))
            for markup, args, want, have in items[:a.show]:
                print(f"  {op} {markup!r} {args or ''}\n    python {want!r}\n    blood  {have!r}")
    if not failed:
        print("ok: bsoup agrees with Beautiful Soup on every case")
    sys.exit(failed)


if __name__ == "__main__":
    main()
