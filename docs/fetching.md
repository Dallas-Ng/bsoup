# Reading a page from the web

bsoup has no capabilities, so it can't download anything. Blood's `http` package can. The program here
downloads a page and prints its title and links. For a whole project to copy, which prints a table, see
[examples/scrape](../examples/scrape).

> [!WARNING]
> Blood's TLS is early and hasn't been audited. Don't send passwords or tokens with it. For anything
> that matters, download the page with a tool you trust, such as `curl`, and give bsoup the bytes.

## Allow the network

`http` needs more than most packages, and Blood makes you say so. Put this in `package.blood`, below
the bsoup line that `blood pkg add` wrote, then run `blood pkg lock`:

```text
    deps: [
        Dep { name: "http", source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] },
    ]
    grants: [
        Grant { via: ["http", "schedule"], caps: [.Clock] },
        Grant { via: ["http", "tls"], caps: [.Fs] },
        Grant { via: ["http", "tls.io"], caps: [.Fs, .Net] },
    ]
```

## Read the page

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

The test answers the request itself, so it runs without the network.

## Be a good guest

- Check the site's terms and its `robots.txt`.
- Wait between requests.
- Keep what you download, instead of asking for it again.
