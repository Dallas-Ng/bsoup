"""Says whether XML is well-formed, for conformance.py and upstream/recorder.py."""
import re

from lxml import etree


def loses_entities(markup):
    """Whether lxml leaves out `&amp;` and the like, as it does after blank lines before the declaration.
    bsoup keeps them: a listed difference."""
    return bool(re.match(r"\ufeff?[ \t\r\n]+<\?xml[ \t\r\n]", markup) and re.search("&[a-z]+;", markup))


def loses_text(markup):
    """The same for what lxml leaves out only when it repairs something: also the text before a `]]>` in ASCII
    text, and what comes after a comment that ends in `--->`."""
    rest = re.sub(r"<!\[CDATA\[[^<\0-\x08\x0b\x1f\ufffe\uffff]*?\]\]>|<!---->", "", markup)
    return "]]>" in rest or "--->" in rest or bool(re.search("&(amp|lt|gt|quot|apos);", markup))


def well_formed(markup):
    """Whether lxml has nothing to repair in this text, but for what bsoup takes as well: a prefix that isn't
    declared, and blank lines before the declaration."""
    # An encoding in the declaration would be about bytes, and an empty document is what a new one starts as.
    markup = re.sub(r"^\ufeff?[ \t\r\n]*(<\?xml[ \t\r\n].*?\?>)?", "", markup, flags=re.S)
    if not markup.strip(" \t\r\n"):
        return True
    # After an error in a namespace lxml no longer looks for all the others, so there are none here.
    parser = etree.XMLParser()
    try:
        etree.fromstring(markup.replace("xmlns", "ns").replace(":", "Ω").encode(), parser)
    except etree.XMLSyntaxError:
        pass
    # An entity may be declared in a file that lxml doesn't load, and then it leaves out what stands for it.
    return not any(e.level == etree.ErrorLevels.FATAL or e.type_name == "WAR_UNDECLARED_ENTITY" for e in parser.error_log)
