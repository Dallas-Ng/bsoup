"""The files that crashed Beautiful Soup or its parsers under a fuzzer, all through html.parser.

This one is bsoup's own. Beautiful Soup's test_fuzz.py gives most of these files to lxml and html5lib only.
"""
from pathlib import Path

import bs4.tests
import pytest
from bs4 import BeautifulSoup
from soupsieve import SelectorSyntaxError

FILES = sorted((Path(bs4.tests.__file__).parent / "fuzz").iterdir())


@pytest.mark.parametrize("file", FILES, ids=lambda f: f.stem[-16:])
def test_crash(file):
    data = file.read_bytes()
    # The whole file, and what is left after the parser and the selector that test_fuzz.py takes from the start.
    for markup in data, data[11:]:
        soup = BeautifulSoup(markup, "html.parser")
        soup.find_all(True)
        soup.get_text()
        soup.encode()
        soup.prettify()
        try:
            soup.select(data[1:10].decode("utf-8", "replace"))
        except SelectorSyntaxError:
            pass
