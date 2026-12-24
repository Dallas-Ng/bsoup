"""Colours the code samples of the site. build_site.py and build_docs.py use it."""
import html
import re

# What to colour in each language's samples: keywords, strings, comments, and types and numbers.
KEYWORDS = {
    "blood": "namespace pub fn let for in if else match is needs fails assert return while loop test "
             "struct enum mut move priv use try catch provide const view derive",
    "python": "for in if else def return import from while with as",
    "sh": "blood cd python python3 git pip",
}
STRING = r'''b?"""[\s\S]*?"""|b?"(?:\\.|[^"\\])*"'''
# Single quotes and comments differ between the languages.
SINGLE = {"blood": r"'(?:\\.|[^'\\\n])'", "python": r"'(?:\\.|[^'\\\n])*'", "sh": r"'[^'\n]*'"}
COMMENT = {"blood": r"//[^\n]*", "python": r"#[^\n]*", "sh": r"(?<!\S)#[^\n]*"}
TOKENS = {
    language: re.compile(rf"(?P<c>{COMMENT[language]})|(?P<s>{STRING}|{SINGLE[language]})|"
                         r"(?P<w>[A-Za-z_]\w*)(?P<call>\()?|(?P<n>\d[\d.]*)|"
                         + (r'(?P<p>[^\w\s"\'#]+|[\'#])' if language == "sh" else r'(?P<p>(?:(?!//)[^\w\s"\'#])+|[\'#/])'))
    for language in KEYWORDS
}


def colour(language, code):
    """The code as HTML, with its words in spans."""
    words = KEYWORDS[language].split()

    def span(m):
        text = html.escape(m[0], quote=False)
        if m["w"]:
            word = m["w"]
            kind = "k" if word in words else "t" if word[0].isupper() and language != "sh" else "f" if m["call"] else ""
            word = f'<span class="{kind}">{word}</span>' if kind else word
            return word + ('<span class="p">(</span>' if m["call"] else "")
        kind = "c" if m["c"] else "s" if m["s"] else "t" if m["n"] else "p"
        return text if language == "sh" and kind not in "sc" else f'<span class="{kind}">{text}</span>'

    out, end = [], 0
    for m in TOKENS[language].finditer(code):
        out += [html.escape(code[end:m.start()], quote=False), span(m)]
        end = m.end()
    return "".join(out) + html.escape(code[end:], quote=False)


def coloured(match):
    """A `<code class="language">` of the landing page, coloured."""
    return f'<code class="{match[1]}">{colour(match[1], html.unescape(match[2]))}</code>'
