"""Python's own tests of its East Asian encodings, with bsoup in place of Python's codecs.

What they check is unmodified: sample texts, what to do with damaged ones, and the published tables that say
which bytes each character is. tools/upstream.py downloads all of it. Python's tests of its streams, its
incremental codecs and error handlers written in Python are left out, since bsoup has nothing like them.
"""
import html
import importlib
import json
import os
import re
import subprocess
import tempfile
from html.entities import codepoint2name
from pathlib import Path
from types import SimpleNamespace

from test import multibytecodec_support as support

TABLES = Path(os.environ["UPSTREAM_TABLES"])
# A page with this many characters of a table, so that there are few pages.
PAGE = 200


def ask(cases):
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl") as f:
        for op, data, args in cases:
            f.write(json.dumps({"op": op, "markup": data.hex(), "args": args}) + "\n")
        f.flush()
        run = subprocess.run([os.environ["UPSTREAM_BINARY"], f.name], capture_output=True, check=True)
    return [json.loads(line) for line in run.stdout.decode().split("\n")[:-1]]


def decoded(encoding, pages):
    """The text of each page, and whether some of it was replaced."""
    # Without these to turn to, what is wrong gets replaced.
    answers = ask([("dammit", page, [encoding, "utf-8 windows-1252", "", ""]) for page in pages])
    for answer in answers:
        used, _, replaced, text = answer.split(" ", 3)
        assert used.replace("-", "_") == encoding
        yield text, replaced == "true"


def encoded(encoding, texts):
    """The bytes of each text, with a reference for what the encoding doesn't have."""
    for answer in ask([("encode", html.escape(text, quote=False).encode(), [encoding]) for text in texts]):
        yield re.sub(b"&(amp|lt|gt);", lambda m: {b"amp": b"&", b"lt": b"<", b"gt": b">"}[m[1]], bytes.fromhex(answer))


def codec(encoding):
    """bsoup as one of Python's codecs."""
    def decode(data, errors="strict"):
        [(text, replaced)] = decoded(encoding, [data])
        if replaced and errors == "strict":
            raise UnicodeError(data)
        return text.replace("\ufffd", "") if errors == "ignore" else text, len(data)

    def encode(text, errors="strict"):
        [data] = encoded(encoding, [text])
        reference = rb"&#(\d+);"
        if errors == "strict" and re.search(reference, data):
            raise UnicodeError(text)
        if errors == "replace":
            data = re.sub(reference, b"?", data)
        if errors == "test.xmlcharnamereplace":
            data = re.sub(reference, lambda m: b"&%s;" % codepoint2name[int(m[1])].encode() if int(m[1]) in codepoint2name else m[0], data)
        return data, len(text)
    return SimpleNamespace(encode=encode, decode=decode, streamreader=None, streamwriter=None, incrementalencoder=None, incrementaldecoder=None)


class Table:
    """Gathers what a table says and checks it all at once."""
    def open_mapping_file(self):
        return open(TABLES / self.mapfileurl.rsplit("/", 1)[1], encoding="utf-8")

    def _testpoint(self, data, char):
        self.points.append((data, char))

    def check(self, gather):
        self.points = []
        gather()
        # A letter first, because a page of nothing but white space loses some of it.
        writes = [(b"x" + data, "x" + char) for data, char in self.points if (data, char) not in self.pass_enctest]
        reads = [(b"x" + data, "x" + char) for data, char in self.points if (data, char) not in self.pass_dectest]
        for rows, convert, given, wanted in (writes, encoded, 1, 0), (reads, lambda *a: (text for text, _ in decoded(*a)), 0, 1):
            pages = [rows[i:i + PAGE] for i in range(0, len(rows), PAGE)]
            whole = [[type(page[0][k])().join(row[k] for row in page) for page in pages] for k in (given, wanted)]
            for page, have, want in zip(pages, convert(self.encoding, whole[0]), whole[1], strict=True):
                if have != want:
                    alone = convert(self.encoding, [row[given] for row in page])
                    wrong = [(row[given][1:], got[1:], row[wanted][1:]) for row, got in zip(page, alone) if got != row[wanted]]
                    self.fail(f"{self.encoding}: given, got and wanted: {wrong[:5] or (have, want)}")

    def test_mapping_file(self):
        self.check(super().test_mapping_file)
        assert len(self.points) > 1000

    def test_mapping_supplemental(self):
        self.check(super().test_mapping_supplemental)

    def test_errorhandle(self):
        ours = codec(self.encoding)
        self.encode, self.decode = ours.encode, ours.decode
        support.TestBase.test_errorhandle(self)


KEPT = {"test_chunkcoding", "test_errorhandle", "test_xmlcharrefreplace", "test_customreplace_encode"}
for country in "cn", "hk", "iso2022", "jp", "kr", "tw":
    for name, case in vars(importlib.import_module(f"test.test_codecencodings_{country}")).items():
        if isinstance(case, type) and issubclass(case, support.TestBase):
            others = dict.fromkeys((t for t in dir(case) if t.startswith("test_") and t not in KEPT), None)
            globals()[name] = type(name, (case,), others | {"codec": codec(case.encoding)})
    if country != "iso2022":
        for name, case in vars(importlib.import_module(f"test.test_codecmaps_{country}")).items():
            if isinstance(case, type) and issubclass(case, support.TestBase_Mapping):
                globals()[name] = type(name, (Table, case), {})
del name, case
