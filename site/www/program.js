// Writes what the playground does as a program: in Blood with bsoup, and in Python with Beautiful Soup.
// tools/check_docs.py runs both on a page, and compares what they print.

const hex = c => c.codePointAt(0).toString(16)
const blood = text => `"${text.replace(/["\\]/g, '\\$&').replace(/[$\x00-\x1f\x7f]/g, c => `\\u{${hex(c)}}`)}"`
const python = text => `"${text.replace(/["\\]/g, '\\$&').replace(/[\x00-\x1f\x7f]/g, c => `\\x${hex(c).padStart(2, '0')}`)}"`

/** `css` is a selector, and `give` is what to print of each match: 'text' or 'html'. */
export const program = ({ css, give }) => ({
  blood: `namespace app

pub fn main() needs { std.sys.Stdio } fails {
    std.sys.IoError, bsoup.ParseError, bsoup.SelectorError, bsoup.UnsupportedEncoding,
} {
    let page = std.sys.Stdio.read_all_bytes(100_000_000)?
    let s = bsoup.Soup.from_bytes(page, bsoup.ByteOptions {})?

    for n in s.query(${blood(css)})? {
        std.sys.Stdio.write_out("\${${give === 'html' ? 's.to_html(n)' : 's.clean_text(n)'}}\\n")?
    }
}
`,
  python: `import sys
from bs4 import BeautifulSoup

soup = BeautifulSoup(sys.stdin.buffer.read(), "html.parser")

for tag in soup.select(${python(css)}):
    print(${give === 'html' ? 'tag.decode()' : 'tag.get_text(" ", strip=True)'})
`,
})
