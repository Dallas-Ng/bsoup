"""A pytest plugin that makes Beautiful Soup's and Soup Sieve's own tests check bsoup too.

The tests run unmodified, on the real libraries. This writes down every call that a test makes on a
document, with Python's answer. When the test ends, bsoup gets the same calls in the same order, and
the test fails unless every answer is the same. After a parse and after every edit, the answer is the
whole tree: each node's place, name, attributes and text, and what it links to.

A call that bsoup can't be asked, such as a search with a Python function, is left out and written
down with a reason. tools/upstream.py checks those against a list, so none goes unnoticed.
"""
import collections
import functools
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import warnings

if os.environ["UPSTREAM_SUITE"] == "bs4" and not os.environ.get("UPSTREAM_PARSERS"):
    # So that a test that doesn't name a parser gets html.parser.
    sys.modules["lxml"] = sys.modules["html5lib"] = None

import bs4
import pytest
import soupsieve
from bs4 import BeautifulSoup, Tag, dammit, element
from bs4.builder._htmlparser import BeautifulSoupHTMLParser, HTMLParserTreeBuilder
from bs4.dammit import EncodingDetector
from bs4.element import NavigableString, PageElement
from bs4.filter import ElementFilter, MatchRule, SoupStrainer, TagNameMatchRule
from bs4.formatter import Formatter, HTMLFormatter, XMLFormatter
from soupsieve import css_match

KINDS = {
    BeautifulSoup: "Document", Tag: "Tag", NavigableString: "Text", element.CData: "CData", element.Comment: "Comment",
    element.ProcessingInstruction: "ProcessingInstruction", element.XMLProcessingInstruction: "ProcessingInstruction", element.Declaration: "Declaration", element.Doctype: "Doctype",
    element.Stylesheet: "Stylesheet", element.Script: "Script", element.TemplateString: "Template",
    element.RubyTextString: "RubyText", element.RubyParenthesisString: "RubyParenthesis",
}
SUBSTITUTIONS = {
    None: "raw", dammit.EntitySubstitution.substitute_xml: "minimal", dammit.EntitySubstitution.substitute_html: "html",
    dammit.EntitySubstitution.substitute_html5: "html5",
}


# What `types=None` means: every kind of string.
STRINGS = [k for k in KINDS if issubclass(k, NavigableString)]
# Encodings that bsoup says it doesn't have: see "Left out" in docs/from-python.md.
MISSING = element.PYTHON_SPECIFIC_ENCODINGS


class LeftOut(Exception):
    """bsoup can't be asked this."""


def check(ok, reason):
    if not ok:
        raise LeftOut(reason)


def text_of(value):
    return str.__str__(value)


def kind_of(node):
    check(type(node) in KINDS, "a node class of the test's own")
    return KINDS[type(node)]


def check_encoding(name):
    check((name or "").lower() not in MISSING, "an encoding that bsoup doesn't have")


def attrs_of(tag):
    out = {}
    for k, v in (tag.attrs or {}).items():
        many = isinstance(v, list)
        if type(v) is int:
            v = str(v)
        check(isinstance(k, str) and all(isinstance(x, str) for x in (v if many else [v])), "an attribute value that isn't text")
        out[text_of(k)] = [text_of(x) for x in v] if many else text_of(v)
    return out


class Twin:
    """A document, and what has been done to it."""

    def __init__(self, soup, raw, first):
        self.nodes, self.at = [], {}
        self.raw, self.steps, self.want = raw, [first], []
        self.stopped = None
        self.positions = True
        self.again = None
        self.away, self.moved, self.pending = set(), set(), False
        self.add(soup)

    def add(self, node):
        if id(node) not in self.at:
            self.at[id(node)] = len(self.nodes)
            self.nodes.append(node)
            Run.owner[id(node)] = self

    def place(self, node):
        return "-" if node is None else str(self.at.get(id(node), "?"))

    def all(self, found):
        return " ".join(self.place(n) for n in found)

    def discover(self):
        for k, n in enumerate(self.nodes):  # Grows on the way.
            if k not in self.away and isinstance(n, Tag) and not n.decomposed:
                for c in n.contents:
                    self.add(c)

    def state(self):
        self.discover()
        out, tags = [], {}
        for k, n in enumerate(self.nodes):
            if k in self.away:
                out.append(f"{k} away\n")
                continue
            if n.decomposed:
                out.append(f"{k} dead\n")
                continue
            line = f"{k} {kind_of(n)} {self.place(n.parent)} {self.place(n.previous_sibling)} {self.place(n.next_sibling)}"
            # An edit gives the first node the document as its `previous_element`, and a parse gives it none.
            # In bsoup it never has one: a listed difference.
            first = k and n.parent is self.nodes[0] and n.previous_sibling is None
            line += f" {'-' if first else self.place(n.previous_element)} {'-' if isinstance(n, BeautifulSoup) else self.place(n.next_element)}"
            if isinstance(n, Tag):
                attrs = attrs_of(n)
                check(not n.hidden or isinstance(n, BeautifulSoup), "a tag made invisible by hand")
                tags[k] = n.name, attrs
                # A listed difference: bsoup forgets where a tag was in another document.
                if n.sourceline is not None and id(n) not in self.moved:
                    line += f" {n.sourceline}:{n.sourcepos}"
                line += f" {n.prefix + ":" if n.prefix else ""}{n.name}"
                line += f" {{{n.namespace or ''}}}" if self.nodes[0].is_xml else ""
                for name, v in attrs.items():
                    line += f" {name}{'*' if isinstance(v, list) else ''}=<{' '.join(v) if isinstance(v, list) else v}>"
            else:
                line += " " + text_of(n)
            out.append(line + "\n")
        self.seen, self.tags = "".join(out), tags
        return self.seen

    def ask(self, step, want):
        self.steps.append(step)
        self.want.append(want)

    def sync(self):
        """Turns what a test did to names and attributes, without calling anything, into steps."""
        if self.pending:
            # The edit that took a node away is over, so this is what it left.
            self.want[-1], self.pending = "\n" + self.state(), False
            return
        old, tags = self.seen, self.tags
        if self.state() == old:
            return
        steps = []
        for k, (name, attrs) in self.tags.items():
            check(k in tags, "a tree changed by hand")
            was_name, was = tags[k]
            if name != was_name:
                steps.append(["edit.name", str(k), name])
            if list(attrs.items()) != list(was.items()):
                keep = [x for x in was if x in attrs]
                if keep != list(attrs)[:len(keep)]:
                    keep = []
                steps += [["edit.remove_attr", str(k), x] for x in was if x not in keep]
                steps += [["edit.attrs", str(k), *written({x: v})] for x, v in attrs.items() if x not in keep or v != was[x]]
        check(steps, "a tree changed by hand")
        for step in steps:
            # Only the last of them leads to the tree as it is now.
            self.ask(step, None)
        self.want[-1] = "\n" + self.seen


def written(attrs):
    out = []
    for k, v in attrs.items():
        out += [k, "many", json.dumps(v)] if isinstance(v, list) else [k, "one", v]
    return out


class Run:
    """What the test that is running has done."""
    depth = 0
    active = False
    owner, twins, single, left_out, kept, refused = {}, [], [], collections.Counter(), [], set()

    @classmethod
    def start(cls):
        cls.owner, cls.twins, cls.single, cls.left_out, cls.kept, cls.refused = {}, [], [], collections.Counter(), [], set()
        cls.active, cls.depth = True, 0


def leave_out(reason):
    if reason != "None":
        Run.left_out[reason] += 1


def twin_of(node, selecting=False):
    twin = Run.owner.get(id(node))
    check(selecting or twin is None or not twin.again, "another parser's tree, except for selectors")
    if twin is None:
        top = node
        while getattr(top, "parent", None) is not None:
            top = top.parent
        # The reason was written down when the document was made.
        check(id(top) not in Run.refused, None)
        check(not isinstance(top, BeautifulSoup), "a document loaded from a pickle")
        check(isinstance(node, PageElement) and not isinstance(node, BeautifulSoup) and node.parent is None and not getattr(node, "contents", None),
              "a piece of another parser's tree")
        # Made by itself, so it gets a document of its own.
        soup = BeautifulSoup("", "html.parser")
        twin = start_twin(soup, b"", ["text", ""], "None None False")
        plant(twin, node)
    check(twin.stopped is None, twin.stopped)
    return twin


def plant(twin, node):
    if isinstance(node, Tag):
        twin.add(node)
        twin.ask(["edit.new_tag", "0", node.prefix or "", node.name, "", *written(attrs_of(node))], "\n" + twin.state())
    else:
        twin.add(node)
        twin.ask(["edit.new_string", "0", f"{kind_of(node)}:{text_of(node)}"], "\n" + twin.state())


def start_twin(soup, raw, first, source):
    twin = Twin(soup, raw, first)
    Run.twins.append(twin)
    twin.want.append(source.replace("None", "-").replace("False", "false").replace("True", "true") + "\n" + twin.state())
    return twin


# Arguments

def rule(r):
    if r.exclude_everything:
        return "!"
    if r.present is not None:
        return "+" if r.present else "-"
    if r.string is not None:
        return "=" + r.string
    check(r.function is None, "a search with a Python function")
    check(isinstance(r.pattern, re.Pattern) and isinstance(r.pattern.pattern, str), "a pattern that isn't a str regular expression")
    check(not r.pattern.flags & ~(re.UNICODE | re.IGNORECASE), "regular expression flags")
    return "~" + ("(?i)" if r.pattern.flags & re.IGNORECASE else "") + r.pattern.pattern


def functions(f):
    """Whether a search has a Python function in it."""
    if type(f) is not SoupStrainer:
        return isinstance(f, ElementFilter)
    return any(r.function for rules in (f.name_rules, f.string_rules, *f.attribute_rules.values()) for r in rules)


def filter_args(f):
    check(type(f) is SoupStrainer, "a search with a Python function" if isinstance(f, ElementFilter) else "a strainer class of the test's own")
    out = []
    for rules in f.name_rules, f.string_rules:
        out += [str(len(rules)), *map(rule, rules)]
    for name, rules in f.attribute_rules.items():
        out += [name, str(len(rules)), *map(rule, rules)]
    return out


def formatter_args(node, formatter):
    if not isinstance(formatter, Formatter):
        formatter = node.formatter_for_name(formatter)
    check(type(formatter) in (Formatter, HTMLFormatter, XMLFormatter), "a formatter class of the test's own")
    substitution = formatter.entity_substitution
    check(substitution in SUBSTITUTIONS, "a formatter with a Python function")
    check(formatter.void_element_close_prefix in ("/", "", None), "another end for void tags")
    return [SUBSTITUTIONS[substitution], formatter.void_element_close_prefix or "",
            "bare" if formatter.empty_attributes_are_booleans else "", formatter.indent, " ".join(sorted(formatter.cdata_containing_tags))]


def level(indent):
    if indent is None or indent is False:
        return ""
    check(indent >= 0, "a negative indentation")
    return str(int(indent))


def move(source, twin, node):
    """Has bsoup take `node` out of one document and adopt it in another, as adding it does in Python."""
    if not source.pending:
        source.sync()
    k = source.at[id(node)]
    twin.ask(["edit.adopt", "0", source.raw.hex(), str(k), *map(json.dumps, source.steps)], None)
    source.ask(["edit.away", str(k)], None)
    source.pending = True
    for n in [node, *(node.descendants if isinstance(node, Tag) else [])]:
        source.away.add(source.at.pop(id(n)))
        twin.moved.add(id(n))
    twin.add(node)
    twin.discover()


def given(twin, args):
    out = []
    # Adding a document adds what is in it.
    args = [y for x in args for y in (list(x.contents) if isinstance(x, BeautifulSoup) else [x])]
    for x in args:
        if isinstance(x, PageElement):
            if id(x) not in Run.owner and x.parent is None and not getattr(x, "contents", None):
                plant(twin, x)
            if Run.owner.get(id(x)) is not twin:
                move(twin_of(x), twin, x)
            out.append(f"#{twin.at[id(x)]}")
        else:
            check(isinstance(x, str), "something put in a tree that isn't a node or text")
            out.append("Text:" + text_of(x))
    return out


# Calls that ask

def answer(step):
    """Makes a hook for a method that doesn't change anything. `step` says what to ask bsoup, and how to
    write down what Python said."""
    def hook(original, node, args, kwargs):
        try:
            twin = twin_of(node)
            check(is_xml_builder(twin.nodes[0].builder) == twin.nodes[0].is_xml, "HTML that a test calls XML")
            twin.sync()
            with warnings.catch_warnings(action="ignore"):
                ask, show = step(twin, node, *args, **kwargs)
        except LeftOut as why:
            leave_out(str(why))
            return original(node, *args, **kwargs)
        try:
            result = original(node, *args, **kwargs)
        except LookupError:
            twin.ask(ask, "!unsupported")
            raise
        if hasattr(result, "__next__"):
            twin.ask(ask, show(list(result)))
            # Another, because a test may change the tree on the way.
            return original(node, *args, **kwargs)
        twin.ask(ask, show(result))
        return result
    return hook


def ask_find(axis, names, one=False):
    """`names` are the arguments that come after `name` and `attrs`."""
    def step(twin, node, name=None, attrs=None, *rest, **kw):
        kw = dict(zip(names, rest)) | kw
        way = axis if kw.pop("recursive", True) else "children"
        string, text = kw.pop("string", None), kw.pop("text", None)
        limit = kw.pop("limit", None) or 0
        check(isinstance(node, Tag) or way not in ("descendants", "children"), "a search inside a string")
        f = name if isinstance(name, ElementFilter) else SoupStrainer(name, attrs, text if string is None else string, **kw)
        show = (lambda r: "" if r is None else twin.place(r)) if one else twin.all
        if functions(f):
            # bsoup's closure can't run Python, so it accepts what the function does.
            Run.depth += 1
            try:
                keep = [str(twin.at[id(n)]) for n in list(getattr(node, way)) if f.match(n)]
            finally:
                Run.depth -= 1
            return ["where", str(twin.at[id(node)]), way, str(1 if one else limit or 0), *keep], show
        return ["find", str(twin.at[id(node)]), way, str(1 if one else limit), *filter_args(f)], show
    return answer(step)


def ask_walk(axis):
    return answer(lambda twin, node: (["walk", str(twin.at[id(node)]), axis], twin.all))


def ask_decode(op):
    def step(twin, node, indent_level=None, eventual_encoding="utf-8", formatter="minimal", iterator=None):
        check(iterator is None, "printing with an iterator")
        return [op, str(twin.at[id(node)]), level(indent_level), eventual_encoding or "", *formatter_args(node, formatter)], text_of
    return answer(step)


def step_encode(twin, node, encoding="utf-8", indent_level=None, formatter="minimal", errors="xmlcharrefreplace"):
    check(errors == "xmlcharrefreplace", "another way to handle encoding errors")
    check_encoding(encoding)
    return ["encode", str(twin.at[id(node)]), level(indent_level), encoding, *formatter_args(node, formatter)], bytes.hex


def step_encode_contents(twin, node, indent_level=None, encoding="utf-8", formatter="minimal"):
    # bsoup leaves encoding the contents to its caller.
    return (["decode_contents", str(twin.at[id(node)]), level(indent_level), encoding, *formatter_args(node, formatter)],
            lambda r: r.decode(encoding))


def step_prettify(twin, node, encoding=None, formatter="minimal"):
    if encoding is not None:
        return step_encode(twin, node, encoding, 0, formatter)
    return ["decode", str(twin.at[id(node)]), "0", "utf-8", *formatter_args(node, formatter)], text_of


def step_str(twin, node):
    return ["decode", str(twin.at[id(node)]), "", "utf-8", *formatter_args(node, "minimal")], text_of


def step_output_ready(twin, node, formatter="minimal"):
    return ["decode", str(twin.at[id(node)]), "", "utf-8", *formatter_args(node, formatter)], text_of


def step_text(twin, node, separator="", strip=False, types=PageElement.default):
    at = str(twin.at[id(node)])
    if types is PageElement.default:
        return ["text", at, separator, "strip" if strip else ""], text_of
    check(not separator and not strip, "the text of chosen kinds, joined or stripped")
    types = STRINGS if types is None else [types] if isinstance(types, type) else list(types)
    check(all(x in KINDS for x in types), "a node class of the test's own")
    return ["text_of", at, " ".join(KINDS[x] for x in types)], text_of


def ask_list(op):
    return answer(lambda twin, node: ([op, str(twin.at[id(node)])], lambda r: json.dumps([text_of(x) for x in r])))


def step_string(twin, node):
    return ["string", str(twin.at[id(node)])], twin.place


def step_index(twin, node, child):
    check(Run.owner.get(id(child)) is twin, "a node of another document")
    return ["index", str(twin.at[id(node)]), str(twin.at[id(child)])], str


def step_has_attr(twin, node, key):
    return ["has_attr", str(twin.at[id(node)]), key], lambda r: str(r).lower()


def step_attr_list(twin, node, key, default=None):
    check(default is None, "a default for a missing attribute")
    return ["attr_list", str(twin.at[id(node)]), key], lambda r: json.dumps([text_of(x) for x in r])


def step_same(twin, node, other):
    check(isinstance(other, Tag), "a tag compared with something else")
    if id(other) not in Run.owner:
        twin_of(other)
    check(Run.owner.get(id(other)) is twin, "a tag compared with one of another document")
    return ["same", str(twin.at[id(node)]), str(twin.at[id(other)])], lambda r: str(r).lower()


# Calls that change something

def edit(step):
    """Makes a hook for a method that changes the tree. Afterwards the whole of it has to be the same."""
    def hook(original, node, args, kwargs):
        twin = None
        args = [list(x) if hasattr(x, "__next__") else x for x in args]
        try:
            twin = twin_of(node)
            twin.sync()
            ask = step(twin, node, *args, **kwargs)
            # Some calls take bsoup several. Only the last has the tree that Python ends up with.
            for one in (ask[:-1] if isinstance(ask[0], list) else []):
                twin.ask(one, None)
        except LeftOut as why:
            leave_out(str(why))
            result = original(node, *args, **kwargs)
            if twin:
                twin.stopped = twin.stopped or "a tree after an edit that was left out"
            return result
        try:
            result = original(node, *args, **kwargs)
        except Exception:
            finish(twin, ask[-1] if isinstance(ask[0], list) else ask, "!")
            raise
        if (ask[0][0] if isinstance(ask[0], list) else ask[0]) in ("edit.new_tag", "edit.new_string", "edit.copy"):
            twin.add(result)
        finish(twin, ask[-1] if isinstance(ask[0], list) else ask, "")
        return result
    return hook


def finish(twin, ask, mark):
    try:
        twin.ask(ask, f"{mark}\n{twin.state()}")
    except LeftOut as why:
        twin.steps.pop() if len(twin.steps) > len(twin.want) else None
        twin.stopped = str(why)
        leave_out(str(why))


def edit_nodes(op):
    return edit(lambda twin, node, *args: [op, str(twin.at[id(node)]), *given(twin, args)])


def smooth(original, node, args, kwargs):
    """`smooth` keeps the first string of each run in bsoup and replaces it in Python: a listed difference."""
    twin = Run.owner.get(id(node))
    before = [(t, list(t.contents)) for t in [node, *node.descendants] if isinstance(t, Tag)]
    result = original(node, *args, **kwargs)
    for tag, old in before if twin else []:
        i = 0
        for c in tag.contents:
            if c is not old[i]:
                k = twin.at.pop(id(old[i]))
                twin.nodes[k], twin.at[id(c)], Run.owner[id(c)] = c, k, twin
                size = len(c)
                while size:
                    size -= len(old[i])
                    i += 1
                continue
            i += 1
    return result


def edit_plain(op):
    return edit(lambda twin, node, *_: [op, str(twin.at[id(node)])])


def step_append(twin, node, tag):
    if isinstance(tag, (list, tuple)):
        return step_extend(twin, node, tag)
    return ["edit.append", str(twin.at[id(node)]), *given(twin, [tag])]


def step_extend(twin, node, tags):
    if isinstance(tags, (str, PageElement)):
        tags = list(tags.contents) if isinstance(tags, Tag) else [tags]
    check(isinstance(tags, (list, tuple)), "an iterator of nodes to add")
    # Python makes them one at a time, and so can add some before it fails.
    return ["edit.extend", str(twin.at[id(node)]), *given(twin, tags)]


def step_insert(twin, node, position, *children):
    check(position >= 0, "a negative position")
    return ["edit.insert", str(twin.at[id(node)]), str(position), *given(twin, children)]


def step_wrap(twin, node, wrapper):
    return ["edit.wrap", str(twin.at[id(node)]), given(twin, [wrapper])[0][1:]]


def step_clear(twin, node, decompose=False):
    return ["edit.clear_dead" if decompose else "edit.clear", str(twin.at[id(node)])]


def step_new_tag(twin, node, name, namespace=None, nsprefix=None, attrs=None, sourceline=None, sourcepos=None, string=None, **kw):
    check(sourceline is None and sourcepos is None, "a new tag with a line number")
    both = {**kw, **(attrs or {})}
    made = ["edit.new_tag", str(twin.at[id(node)]), nsprefix or "", name, (namespace or "") if node.is_xml else "", *written(attrs_of(Tag(name="x", attrs=both, builder=type(node.builder)())))]
    return made if string is None else [made, ["edit.string", str(len(twin.nodes)), text_of(string)]]


def step_new_string(twin, node, s, subclass=None):
    check(subclass is None or subclass in KINDS, "a node class of the test's own")
    return ["edit.new_string", str(twin.at[id(node)]), f"{KINDS[subclass or NavigableString]}:{s}"]


def step_set_string(twin, node, string):
    if type(string) not in (str, NavigableString):
        at = str(twin.at[id(node)])
        return [["edit.clear", at], ["edit.append", at, f"{kind_of(string)}:{text_of(string)}"]]
    return ["edit.string", str(twin.at[id(node)]), text_of(string)]


# Documents

BUILDER_OPTIONS = {"on_duplicate_attribute"}


def is_xml_builder(builder):
    return type(builder).__name__ == "LXMLTreeBuilderForXML"


def check_xml(soup, markup):
    """How bsoup has to read this XML."""
    from well_formed import loses_entities, loses_text, well_formed
    try:
        text = markup if isinstance(markup, str) else EncodingDetector.strip_byte_order_mark(markup)[0].decode(soup.original_encoding)
    except UnicodeDecodeError:
        raise LeftOut("XML with bytes that aren't in its encoding")
    check("<!ENTITY" not in text, "a DOCTYPE that declares an entity, which is a listed difference")
    whole = well_formed(text)
    check(not (loses_entities if whole else loses_text)(text), "text that lxml loses, which is a listed difference")
    return "xml" if whole else "repair"


def new_soup(original, soup, args, kwargs):
    names = ["markup", "features", "builder", "parse_only", "from_encoding", "exclude_encodings", "element_classes"]
    a = dict(zip(names, args)) | kwargs
    given_as = dict(a)
    # What two of the arguments were called before.
    for old, new in ("parseOnlyThese", "parse_only"), ("fromEncoding", "from_encoding"):
        if old in a:
            a[new] = a.pop(old)
    markup = a.get("markup", "")
    if hasattr(markup, "read"):
        markup = markup.read()
        given_as["markup"] = markup
    failed = None
    try:
        original(soup, **given_as)
    except bs4.ParserRejectedMarkup as e:
        failed = e
    try:
        check(type(soup) is BeautifulSoup, "a document class of the test's own")
        builder = a.get("builder")
        own = builder is not None and not isinstance(builder, type)
        extra = set(a) - set(names)
        check(not failed or builder is None, "a parser made by the test")
        xml = not failed and is_xml_builder(soup.builder)
        if not failed and not xml and type(soup.builder) is not HTMLParserTreeBuilder:
            again(soup)
            return
        usual = type(soup.builder)() if xml else HTMLParserTreeBuilder()
        check(not own or type(builder) is type(usual) and vars(builder).keys() == vars(usual).keys()
              and builder.string_containers == usual.string_containers
              and builder.cdata_list_attributes == usual.cdata_list_attributes, "a parser made by the test")
        check(all(getattr(soup.builder, x, None) is getattr(usual, x, None) for x in ("attribute_dict_class", "attribute_value_list_class")) if not failed else True,
              "a dictionary class of the test's own")
        check(not a.get("element_classes"), "node classes of the test's own")
        check(extra <= BUILDER_OPTIONS, "a parser option: " + ", ".join(sorted(extra - BUILDER_OPTIONS)))
        repeated = a.get("on_duplicate_attribute")
        check(repeated in (None, BeautifulSoupHTMLParser.REPLACE, BeautifulSoupHTMLParser.IGNORE), "a parser option with a Python function")
        first = ["xml" if xml else "first" if repeated == BeautifulSoupHTMLParser.IGNORE else ""]
        if isinstance(markup, bytes):
            raw = markup
            first = ["bytes", *first, a.get("from_encoding") or "", " ".join(a.get("exclude_encodings") or [])]
        else:
            check(isinstance(markup, str), "markup that isn't text or bytes")
            check(not re.search("[\ud800-\udfff]", markup), "markup with half a surrogate pair")
            raw = markup.encode()
            first = ["text", *first]
        if xml:
            first[first.index("xml")] = check_xml(soup, markup)
        check_encoding(a.get("from_encoding"))
        if a.get("parse_only") is not None:
            first += filter_args(a["parse_only"])
        if failed:
            Run.single.append(({"op": "trace", "markup": raw.hex(), "args": [json.dumps(first)]}, json.dumps(["!rejected"]), "parse"))
        else:
            start_twin(soup, raw, first, f"{soup.original_encoding} {soup.declared_html_encoding} {bool(soup.contains_replacement_characters)}")
    except LeftOut as why:
        leave_out(str(why))
        Run.refused.add(id(soup))
        Run.kept.append(soup)
    if failed:
        raise failed


def shape(soup):
    return [(kind_of(n), len(list(n.parents)), n.name if isinstance(n, Tag) else text_of(n), attrs_of(n) if isinstance(n, Tag) else 0)
            for n in soup.descendants]


def again(soup):
    """html5lib and lxml build trees that bsoup wouldn't. Where printing one and parsing that gives the
    same tree again, bsoup can still be asked about it. Only searches by selector are, and only the ones
    where Python itself gives html.parser's tree the same answer."""
    check(os.environ["UPSTREAM_SUITE"] == "soupsieve", "another parser")
    raw = str(soup)
    copy = BeautifulSoup(raw, "html.parser")
    check(shape(copy) == shape(soup), "a tree that html.parser can't build")
    twin = start_twin(copy, raw.encode(), ["text", ""], "None None False")
    twin.source, twin.shape = soup, shape(soup)
    twin.again = dict(zip([id(soup), *map(id, soup.descendants)], [copy, *copy.descendants]))
    Run.kept.append(soup)
    for n in [soup, *soup.descendants]:
        Run.owner[id(n)] = twin


# Selectors

def select_hook(mode):
    def hook(original, sel, args, kwargs):
        result = original(sel, *args, **kwargs)
        if hasattr(result, "__next__"):
            result = list(result)
        try:
            node = args[0] if args else kwargs.get("tag", kwargs.get("iterable"))
            if mode == "filter" and not isinstance(node, Tag):
                check(isinstance(node, (list, tuple)), "a selector on a list of nodes that isn't a list")
                names = selector_args(sel.pattern, sel.namespaces, source_of(sel), sel.flags)
                for n in node:
                    if isinstance(n, Tag):
                        twin = twin_of(n)
                        twin.sync()
                        twin.ask(["css", str(twin.at[id(n)]), "match", "0", *names],
                                 twin.place(n) if any(n is m for m in result) else "")
                return result
            check(isinstance(node, Tag), "a selector on a list of nodes")
            limit = (args[1] if len(args) > 1 else kwargs.get("limit", 0)) if mode == "select" else 0
            names = selector_args(sel.pattern, sel.namespaces, source_of(sel), sel.flags)
            twin = twin_of(node, selecting=True)
            found = [node] if result is True else [] if result is False or result is None else [result] if isinstance(result, Tag) else list(result)
            if twin.again:
                there = twin.again
                check(shape(twin.source) == twin.shape and id(node) in there, "another parser's tree after an edit")
                node, found = there[id(node)], [there[id(n)] for n in found]
                same = original(sel, node, *args[1:], **kwargs)
                same = [node] if same is True else [] if same is False or same is None else [same] if isinstance(same, Tag) else list(same)
                check([id(n) for n in same] == [id(n) for n in found], "an answer that depends on the parser")
            twin.sync()
            twin.ask(["css", str(twin.at[id(node)]), mode, str(limit), *names], twin.all(found))
        except LeftOut as why:
            leave_out(str(why))
        # Another, because a test may change the tree on the way.
        return original(sel, *args, **kwargs) if original.__name__ == "iselect" else result
    return hook


# What a compiled selector's custom ones were written as, which it doesn't keep: its id, itself, and those.
SOURCES = {}
COMPILED = "custom selectors that Python has compiled already"


def source_of(sel):
    check(not sel.custom or id(sel) in SOURCES, COMPILED)
    return SOURCES[id(sel)][1] if sel.custom else None


def selector_args(pattern, namespaces, custom, flags):
    """A selector and what it goes with, as the last part of a "css" step."""
    check(isinstance(custom or {}, dict) and all(isinstance(x, str) for pair in (custom or {}).items() for x in pair), COMPILED)
    check(not (flags or 0) & ~(soupsieve.DEBUG | soupsieve.NOCACHE), "a Soup Sieve option")
    check("\\*" not in pattern, "an escaped star, which is a listed difference")
    namespaces = namespaces or {}
    return [pattern, str(len(namespaces)), *(x for pairs in (namespaces, custom or {}) for pair in pairs.items() for x in pair)]


def compile_hook(original):
    @functools.wraps(original)
    def compile(pattern, namespaces=None, flags=0, *, custom=None, **kw):
        def compiled():
            sel = original(pattern, namespaces, flags, custom=custom, **kw)
            if isinstance(custom, dict):
                SOURCES[id(sel)] = sel, dict(custom)
            return sel
        if not Run.active or Run.depth or not isinstance(pattern, str):
            return compiled()
        want, options = "[]", kw
        try:
            return compiled()
        except (soupsieve.SelectorSyntaxError, NotImplementedError):
            want = "!syntax"
            raise
        except KeyError:
            # Two custom selectors with one name, which bsoup has the same error for.
            want = "!syntax" if custom else None
            raise
        except Exception:
            want = None
            raise
        finally:
            try:
                check(want, "an error that isn't about syntax")
                check(all(v is None for v in options.values()), "a Soup Sieve option")
                step = json.dumps(["css", "0", "compile", "0", *selector_args(pattern, namespaces, custom, flags)])
                Run.single.append(({"op": "trace", "markup": "", "args": [json.dumps(["text", ""]), step]}, want, "compile " + pattern[:200]))
            except LeftOut as why:
                leave_out(str(why))
    return compile


# Everything without a document

def hook_numeric(original):
    def hook(numeric):
        result = original(numeric)
        if Run.active and not Run.depth and numeric >= 0:
            char, replaced = result
            Run.single.append((trace(f"<p>.&#{numeric};</p>", ["text", "2", "", ""]), [str(replaced).lower(), "." + char], f"&#{numeric};",
                               lambda have: [have[0].split("\n")[0].split(" ")[2], have[1]]))
        return result
    return staticmethod(hook)


def trace(markup, *steps, first=("text", "")):
    return {"op": "trace", "markup": markup.encode().hex(), "args": [json.dumps(list(first)), *map(json.dumps, steps)]}


def hook_rules(rules_of):
    """For a method that tests one string, or none, with some rules: bsoup tests an attribute that has it."""
    def hook(original, self, args, kwargs):
        result = original(self, *args, **kwargs)
        try:
            [value] = args
            rules = [rule(r) for r in rules_of(self)]
            check(rules and (value is None or isinstance(value, str)), "a search rule given something that isn't text")
            made = ["edit.new_tag", "0", "", "a", "", *([] if value is None else ["x", "one", text_of(value)])]
            Run.single.append((trace("", made, ["matches", "1", "0", "0", "x", str(len(rules)), *rules]), str(bool(result)).lower(),
                               f"{rules} on {value!r}", lambda have: have[2]))
        except LeftOut as why:
            leave_out(str(why))
        return result
    return hook


def step_name_rule(twin, node, r):
    return ["matches", str(twin.at[id(node)]), "1", rule(r), "0"], lambda x: str(bool(x)).lower()


def hook_name_rule(original, r, args, kwargs):
    return answer(step_name_rule)(lambda node, r: original(r, node), args[0], [r], kwargs)


def hook_creation(original, strainer, args, kwargs):
    """Whether a strainer lets something into a new document: bsoup parses it with that strainer."""
    result = original(strainer, *args, **kwargs)
    try:
        if len(args) == 1:
            markup = html.escape(args[0])
        else:
            prefix, name, attrs = args
            check(all(isinstance(v, str) for v in (attrs or {}).values()), "an attribute value that isn't text")
            tag, declared = (f"{prefix}:{name}", f' xmlns:{prefix}="urn:x"') if prefix else (name, "")
            markup = f"<{tag}{declared}{''.join(f' {k}="{html.escape(v)}"' for k, v in (attrs or {}).items())}></{tag}>"
        # Only XML has prefixes.
        how = "xml" if len(args) > 1 and prefix else ""
        Run.single.append((trace(markup, first=["text", how, *filter_args(strainer)]), bool(result), f"parse only: {markup}",
                           lambda have: "\n1 " in have[0]))
    except LeftOut as why:
        leave_out(str(why))
    return result


def hook_declared(original):
    def hook(markup, is_html=False, search_entire_document=False):
        result = original(markup, is_html, search_entire_document)
        if Run.active and not Run.depth:
            if is_html and not search_entire_document and (result or "") not in MISSING:
                Run.single.append(({"op": "dammit", "markup": (markup if isinstance(markup, bytes) else markup.encode()).hex(), "args": ["", "", "declared", ""]}, result or "-", "declared encoding",
                                   lambda have: have.split(" ")[1]))
            else:
                leave_out("looking for a declared encoding with other options")
        return result
    return staticmethod(hook)


def hook_substitute(original, formatter, args, kwargs):
    result = original(formatter, *args, **kwargs)
    if type(args[0]) is str and formatter.entity_substitution in SUBSTITUTIONS:
        Run.single.append(({"op": "escape", "markup": args[0].encode().hex(), "args": [SUBSTITUTIONS[formatter.entity_substitution]]}, result, "substitute"))
    return result


def hook_escape(name, entities):
    original = getattr(dammit.EntitySubstitution, name)

    def hook(value, *args, **kwargs):
        result = original(value, *args, **kwargs)
        if Run.active and not Run.depth:
            if (args or tuple(kwargs.values())) == (True,):
                # bsoup only does this when it prints an attribute.
                made = ["edit.new_tag", "0", "", "a", "", "x", "one", value]
                Run.single.append((trace("", made, ["decode", "1", "", "", entities, "/", "", " ", ""]), f"<a x={result}></a>", name, lambda have: have[2]))
            else:
                Run.single.append(({"op": "escape", "markup": value.encode().hex(), "args": [entities]}, result, name))
        return result
    SUBSTITUTIONS[hook] = entities
    return staticmethod(hook)


def hook_dammit(original, self, args, kwargs):
    original(self, *args, **kwargs)
    names = ["markup", "known_definite_encodings", "smart_quotes_to", "is_html", "exclude_encodings", "user_encodings", "override_encodings"]
    a = dict(zip(names, args)) | kwargs
    try:
        check(isinstance(a["markup"], bytes), "text given to UnicodeDammit")
        check(not a.get("user_encodings") and not a.get("override_encodings"), "a second list of encodings to try")
        first = list(a.get("known_definite_encodings") or [])
        check(len(first) < 2, "several encodings to try first")
        check(self.unicode_markup is not None, "no encoding left to try, which is a listed difference")
        check_encoding(self.original_encoding)
        find = self.detector.find_declared_encoding
        check(a.get("is_html") or find(a["markup"], True) == find(a["markup"], False), "markup that isn't HTML and names its encoding")
        want = f"{self.original_encoding or '-'} {self.declared_html_encoding or '-'} {str(self.contains_replacement_characters).lower()} {self.unicode_markup}"
        Run.single.append(({"op": "dammit", "markup": a["markup"].hex(), "args": [first[0] if first else "", " ".join(a.get("exclude_encodings") or []),
                                     "declared" if a.get("is_html") else "", a.get("smart_quotes_to") or ""]},
                           want, "UnicodeDammit"))
    except LeftOut as why:
        leave_out(str(why))


def hook_plain(original, op, encode, decode):
    @functools.wraps(original)
    def hook(*args, **kwargs):
        result = original(*args, **kwargs)
        if Run.active and not Run.depth and len(args) == 1 and not kwargs:
            Run.single.append(({"op": op, "markup": encode(args[0]).hex(), "args": []}, decode(result), op))
        return result
    return hook


def step_matches(twin, node, f):
    return ["matches", str(twin.at[id(node)]), *filter_args(f)], lambda r: str(bool(r)).lower()


def hook_matches(original, strainer, args, kwargs):
    # What a test can pass by name is only for searches, which are recorded as such.
    if kwargs:
        return original(strainer, *args, **kwargs)
    return answer(step_matches)(lambda node, f: original(f, node), args[0], [strainer], kwargs)


# Warnings say which line of the test they are about, by counting calls. These leave ours out.

def ours(frame):
    return frame.f_code.co_filename == __file__


def warn(message, category=None, stacklevel=1, source=None, **kw):
    frame, level = sys._getframe(1), 1
    while frame and (stacklevel > 1 or ours(frame)):
        stacklevel -= not ours(frame)
        frame, level = frame.f_back, level + 1
    plain_warn(message, category, level + 1, source, **kw)


plain_warn, warnings.warn = warnings.warn, warn


@property
def warning_stack_level(self):
    frame, level = sys._getframe(1), 0
    while frame and (ours(frame) or frame.f_globals.get("__name__") == "bs4.element"):
        level += not ours(frame)
        frame = frame.f_back
    # Python counts from the property itself, which is in bs4.element too.
    return level + 1


PageElement._warning_stack_level = warning_stack_level


# Putting the hooks in

def install(classes, name, hook):
    for cls in classes:
        original = cls.__dict__.get(name)
        if original is None:
            continue
        get = original.fget if isinstance(original, property) else original

        def wrapper(self, *args, _original=get, _hook=hook, **kwargs):
            if not Run.active or Run.depth:
                return _original(self, *args, **kwargs)
            Run.depth += 1
            try:
                return _hook(_original, self, args, kwargs)
            finally:
                Run.depth -= 1
        functools.update_wrapper(wrapper, get)
        setattr(cls, name, property(wrapper, original.fset) if isinstance(original, property) else wrapper)


NODES = [PageElement, Tag, NavigableString, element.PreformattedString, BeautifulSoup]
install(NODES, "find", ask_find("descendants", ["recursive", "string"], one=True))
install(NODES, "find_all", ask_find("descendants", ["recursive", "string", "limit"]))
install(NODES, "find_parent", ask_find("parents", [], one=True))
install(NODES, "find_parents", ask_find("parents", ["limit"]))
for one, many, axis in [("find_next", "find_all_next", "next_elements"), ("find_previous", "find_all_previous", "previous_elements"),
                        ("find_next_sibling", "find_next_siblings", "next_siblings"),
                        ("find_previous_sibling", "find_previous_siblings", "previous_siblings")]:
    install(NODES, one, ask_find(axis, ["string"], one=True))
    install(NODES, many, ask_find(axis, ["string", "limit"]))
for axis in ["descendants", "children", "parents", "next_siblings", "previous_siblings", "next_elements", "previous_elements"]:
    install(NODES, axis, ask_walk(axis))
install(NODES, "decode", ask_decode("decode"))
install(NODES, "decode_contents", ask_decode("decode_contents"))
install([Tag], "string", answer(step_string))
for name, step in [("encode", step_encode), ("encode_contents", step_encode_contents), ("prettify", step_prettify), ("index", step_index),
                   ("has_attr", step_has_attr), ("get_attribute_list", step_attr_list), ("__eq__", step_same),
                   ("__str__", step_str), ("__repr__", step_str), ("__unicode__", step_str)]:
    install([Tag, BeautifulSoup], name, answer(step))
install([NavigableString, element.PreformattedString], "output_ready", answer(step_output_ready))
install(NODES, "get_text", answer(step_text))
install(NODES, "text", answer(step_text))
install([Tag], "strings", ask_list("strings"))
install(NODES, "stripped_strings", ask_list("stripped_strings"))
for name in ["insert_before", "insert_after", "replace_with"]:
    install(NODES, name, edit_nodes("edit." + name))
for name in ["unwrap", "extract", "decompose"]:
    install(NODES, name, edit_plain("edit." + name))
install([Tag], "smooth", lambda original, *a: edit_plain("edit.smooth")(lambda node, *args, **kw: smooth(original, node, args, kw), *a))
for name in ["__copy__", "__deepcopy__"]:
    install(NODES, name, edit_plain("edit.copy"))
for name, step in [("append", step_append), ("extend", step_extend), ("insert", step_insert), ("wrap", step_wrap), ("clear", step_clear),
                   ("new_tag", step_new_tag), ("new_string", step_new_string)]:
    install(NODES, name, edit(step))
install([BeautifulSoup], "__init__", new_soup)
install([dammit.UnicodeDammit], "__init__", hook_dammit)
for name in ["matches_tag", "match"]:
    install([SoupStrainer], name, hook_matches)
install([MatchRule], "matches_string", hook_rules(lambda r: [r]))
install([SoupStrainer], "matches_any_string_rule", hook_rules(lambda f: f.string_rules))
install([TagNameMatchRule], "matches_tag", hook_name_rule)
for name in ["allow_tag_creation", "allow_string_creation"]:
    install([SoupStrainer], name, hook_creation)
install([Formatter], "substitute", hook_substitute)
dammit.UnicodeDammit.numeric_character_reference = hook_numeric(dammit.UnicodeDammit.numeric_character_reference)
dammit.EncodingDetector.find_declared_encoding = hook_declared(dammit.EncodingDetector.find_declared_encoding)
dammit.UnicodeDammit.detwingle = staticmethod(hook_plain(dammit.UnicodeDammit.detwingle, "detwingle", bytes, bytes.hex))
soupsieve.escape = hook_plain(soupsieve.escape, "ident", str.encode, str)
for name, mode in [("select", "select"), ("iselect", "select"), ("select_one", "one"), ("closest", "closest"), ("filter", "filter"), ("match", "match")]:
    install([css_match.SoupSieve], name, select_hook(mode))
soupsieve.compile = compile_hook(soupsieve.compile)
for name, entities in [("substitute_xml", "minimal"), ("substitute_html", "html"), ("substitute_html5", "html5")]:
    setattr(dammit.EntitySubstitution, name, hook_escape(name, entities))


def set_string(original):
    def hook(self, value):
        if not Run.active or Run.depth:
            return original(self, value)
        Run.depth += 1
        try:
            edit(step_set_string)(original, self, [value], {})
        finally:
            Run.depth -= 1
    return hook


Tag.string = property(Tag.string.fget, set_string(Tag.string.fset))


# Pytest

def replay():
    """Asks bsoup, and returns how many answers were compared and the first that differs."""
    cases = []
    for twin in Run.twins:
        if twin.stopped is None:
            try:
                twin.sync()
            except LeftOut as why:
                leave_out(str(why))
        lines = [json.dumps(s) for s in twin.steps[:len(twin.want)]]
        cases.append(({"op": "trace", "markup": twin.raw.hex(), "args": lines}, twin.want, None))
    cases += Run.single
    if not cases:
        return 0, None
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl") as f:
        for case, *_ in cases:
            f.write(json.dumps(case) + "\n")
        f.flush()
        run = subprocess.run([os.environ["UPSTREAM_BINARY"], f.name], capture_output=True, timeout=60)
    if run.returncode:
        return 0, f"bsoup stopped: {run.stderr.decode()[-2000:]}"
    got = [json.loads(x) for x in run.stdout.decode().split("\n")[:-1]]
    assert len(got) == len(cases)
    count = 0
    for (case, want, what, *pick), have in zip(cases, got):
        if what is not None:
            count += 1
            if pick:
                have = pick[0](json.loads(have) if case["op"] == "trace" else have)
            if what.startswith("compile "):
                have = "!syntax" if json.loads(have)[1] == "!syntax" else "[]"
            if have != want:
                return count, f"{what}\npython {want!r}\nbsoup  {have!r}"
            continue
        have = json.loads(have)
        for k, (w, step) in enumerate(zip(want, case["args"])):
            if w is None:
                continue
            count += 1
            if k >= len(have) or not alike(step, w, have[k]):
                h = have[k] if k < len(have) else "(nothing)"
                return count, (f"step {k} of {bytes.fromhex(case['markup'])[:500]!r}: {step[:500]}\n" + difference(w, h))
    return count, None


def alike(step, want, have):
    if '"strings"' in step[:12] or '"stripped_strings"' in step[:20] or '"attr_list"' in step[:13]:
        return json.loads(want) == json.loads(have)
    return want == have


def difference(want, have):
    w, h = want.split("\n"), have.split("\n")
    for a, b in zip(w, h):
        if a != b:
            return f"python {a[:600]!r}\nbsoup  {b[:600]!r}"
    return f"python {len(w)} lines\nbsoup  {len(h)} lines"


# These measure the memory that Python uses, and the recorder keeps every document until a test ends.
MEMORY = {"test_lowercase_names_not_copied", "test_long_values_not_copied", "test_document_strings_not_retained"}
results = {}


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_setup(item):
    # A test class may make its document here.
    Run.start()
    Run.active = item.name not in MEMORY
    yield


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    outcome = yield
    Run.active = False
    if outcome.excinfo is not None:
        skipped = outcome.excinfo[0] is pytest.skip.Exception
        results[item.nodeid] = {"status": "skipped" if skipped else "failed in Python", "why": [str(outcome.excinfo[1])[:200]]}
        return
    if item.name in MEMORY:
        leave_out("a test of Python's memory")
    Run.depth = 1
    count, wrong = replay()
    results[item.nodeid] = {"status": "differs" if wrong else "same", "answers": count, "why": sorted(Run.left_out), "wrong": wrong}
    if wrong:
        outcome.force_exception(AssertionError("bsoup differs from Python\n" + wrong))


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    # A unittest.TestCase keeps its failures and skips to itself until here.
    unseen = results.get(item.nodeid, {"status": "same"})["status"] == "same"
    if report.failed and unseen:
        results[item.nodeid] = {"status": "failed in Python", "why": [str(call.excinfo.value)[:200]]}
    if report.skipped and unseen:
        results[item.nodeid] = {"status": "skipped", "why": [report.longrepr[2] if isinstance(report.longrepr, tuple) else str(report.longrepr)]}


def pytest_sessionfinish():
    with open(os.path.join(os.environ["UPSTREAM_RESULTS"], f"{os.getpid()}.json"), "w") as f:
        json.dump(results, f, indent=1, sort_keys=True)
