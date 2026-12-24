# Reading a page from the web

bsoup has no capabilities, so it can't download anything. Something else gets the page, and bsoup reads
it.

## Pick a way to fetch

| If you | Use |
| --- | --- |
| Want one Blood program that does it all | [Blood's `http` package](#fetch-with-http). It has time and size limits, and you can test without the network |
| Send a password or token, or have a script already | [`curl`](#fetch-with-another-program), and give bsoup the file |
| Need what JavaScript adds to the page | [A browser](#fetch-with-another-program), which runs the page and saves the result |

[burl](https://github.com/maria-rcks/burl) is a `curl` for everyday downloads, written in Blood. It calls
itself early work, so try it beside `curl` before you rely on it.

## Fetch with another program

Save the page with `curl`. If JavaScript builds the page, let Chrome run it first. Its command may have
another name on your machine, such as `chromium`:

```sh title="curl"
curl --fail --location --max-time 15 --output page.html https://example.com/
```

```sh title="Chrome"
google-chrome --headless --dump-dom https://example.com/ > page.html
```

Then give bsoup the bytes of the file, since a page may be in any encoding:
`bsoup.Soup.from_bytes(std.sys.Fs.read("page.html")?, bsoup.ByteOptions {})?`.
[examples/select.blood](../examples/select.blood) is a whole program that does this. It needs no network
capability.

## Fetch with `http`

The program here downloads a page and prints its title and links. For a whole project to copy, which
prints a table, see [examples/scrape](../examples/scrape).

> [!WARNING]
> Blood's TLS is early and hasn't been audited. Don't send passwords or tokens with it. For anything
> that matters, use `curl`.

### Allow the network

`http` needs more than most packages, and Blood makes you say so. Put this in `package.blood`, below
the bsoup line that `blood pkg add` wrote, then run `blood pkg lock`:

```blood title="package.blood"
    deps: [
        Dep { name: "http", source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] },
    ]
    grants: [
        Grant { via: ["http", "schedule"], caps: [.Clock] },
        Grant { via: ["http", "tls"], caps: [.Fs] },
        Grant { via: ["http", "tls.io"], caps: [.Fs, .Net] },
    ]
```

### Read the page

```blood
namespace app

struct Page { title: str, links: Vec<str> }

fn read_page(url: str) -> Page needs { http.Client } fails { http.ClientError, bsoup.ParseError, bsoup.SelectorError, bsoup.UnsupportedEncoding } {
    let request = http.ClientRequest.get(url)
        .with_timeout(http.ClientTimeout { total_ms: 15_000 })
        .with_max_response_bytes(5 * 1024 * 1024)
    let response = http.execute_with_redirects(request, http.RedirectConfig {})?.filter_status_ok()?

    // Pass the bytes on, not text: the page may be in any encoding.
    let s = bsoup.Soup.from_bytes(response.bytes(), bsoup.ByteOptions {})?
    let title = if s.query_one("title")? is .Some(t) { s.clean_text(t) } else { "" }
    Page { title, links: s.query_attr("a", "href")? }
}

pub fn main() fails { std.sys.IoError, http.ClientError, bsoup.ParseError, bsoup.SelectorError, bsoup.UnsupportedEncoding } {
    provide { http.Client.Host } {
        let page = read_page("https://example.com/")?
        std.sys.Stdio.write_out("${page.title}\n")?
        for link in page.links { std.sys.Stdio.write_out("  $link\n")? }
    }
}

test "a page's title and links are read" {
    provide { http.Client.Stub(.empty()) } {
        http.ClientStubCtrl.on_get("/", 200, "<title>Caf&eacute;</title><a href=/menu>Menu</a><a>none</a>")
        let page = read_page("https://cafe.example/")?
        assert page.title == "Caf\u{e9}"
        assert page.links == ["/menu"]
    }
}
```

The test answers the request itself, so it runs without the network. The [tutorial](tutorial.md) builds a
program that goes from page to page.

## Be a good guest

- Check the site's terms and its `robots.txt`.
- Wait between requests.
- Keep what you download, instead of asking for it again.
