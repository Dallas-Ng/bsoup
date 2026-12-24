# Tutorial: build a scraper

Read every book of a small shop, page by page, from looking at the markup to a tested program. It takes
one file, and a second for its tests.

The shop is [books.toscrape.com](https://books.toscrape.com/), which was made for people to practise on.

## 1. Make a project and save a page

You need Blood 0.0.21. Make a project, add bsoup, and save the first page of the shop, so that you can work
without downloading it again:

```sh
blood new app && cd app
blood pkg add github:dallas-ng/bsoup@v0.2.0 --path pkg/bsoup
curl --fail --create-dirs --output testdata/books.html https://books.toscrape.com/
```

## 2. Find what to select

Open `testdata/books.html` in an editor, not in the browser's inspector. The inspector shows the page after
the browser has mended it and run its scripts, and bsoup reads the file as it is. Search for a title that you
can see on the page. This is one book, shortened:

```html
<article class="product_pod">
  <h3><a href="catalogue/a-light-in-the-attic_1000/index.html"
         title="A Light in the Attic">A Light in the ...</a></h3>
  <p class="price_color">£51.77</p>
</article>
```

The end of the page has the link to the next one:

```html
<li class="next"><a href="catalogue/page-2.html">next</a></li>
```

That settles four things:

| To get | Take |
| --- | --- |
| Each book | `article.product_pod` |
| Its title and address | `title` and `href` of the `h3 a[href]` inside it. The text is cut short |
| Its price | The text of the `.price_color` inside it |
| The next page | `href` of `li.next a[href]` |

## 3. Read one page

Start `main.blood` with what you want out of a page, and a function that gets it. Take out what `blood new`
put there.

```blood title="main.blood"
/// Reads the books of a shop, page by page.
namespace app

pub struct Book { title: str, price: Option<str>, url: str }

/// One page of the shop: its books, and the address of the next page if there is one.
pub struct Listing { books: Vec<Book>, next: Option<str> }

/// Reads a page. `address` is where it came from, since its links are relative to that.
pub fn read_listing(s: bsoup.Soup, address: str) -> Listing fails { bsoup.SelectorError, std.Malformed } {
    let books: Vec<Book> = []
    for card in s.query("article.product_pod")? {
        let .Some(link) = s.select_one(card, "h3 a[href]")? else { continue }
        let price: Option<str> = if s.select_one(card, ".price_color")? is .Some(p) { .Some(s.clean_text(p)) } else { .None }
        books.push(Book {
            title: (s.attr(link, "title") ?? "").to_owned()
            price
            url: std.url.resolve(address, s.attr(link, "href") ?? "")?.text.clone()
        })
    }
    let next: Option<str> = if s.query_one("li.next a[href]")? is .Some(a) {
        .Some(std.url.resolve(address, s.attr(a, "href") ?? "")?.text.clone())
    } else {
        .None
    }
    Listing { books, next }
}
```

- **It loops over the books, and selects inside each one.** Two lists, of all titles and of all prices, would
  slip out of step at the first book without a price.
- **It decides what may be missing.** A book without a link is no use, so `continue` skips it. One without a
  price is still a book, so `price` is an `Option`.
- **It doesn't download.** It takes a `Soup`, so you can test it on any markup.

`std.url.resolve` joins a link to the address of the page it was on. It fails with `std.Malformed` if the
result isn't an address.

## 4. Test it

Put the cases that matter in `main_tests.blood`: here an ordinary book, one without a price, and the last page.

```blood title="main_tests.blood"
namespace app

priv const FIRST: str = """
<article class=product_pod><h3><a href=attic.html title="A Light in the Attic">A Light ...</a></h3>
  <p class=price_color>£51.77</p></article>
<article class=product_pod><h3><a href=velvet.html title="Tipping the Velvet">Tipping ...</a></h3></article>
<ul><li class=next><a href=page-2.html>next</a></ul>
"""
priv const LAST: str = "<article class=product_pod><h3><a href=soumission.html title=Soumission>Soumission</a></h3></article>"

test "a page's books and its next page are read" {
    let page = read_listing(bsoup.Soup.parse(FIRST)?, "https://shop.example/all/")?
    assert page.books.len() == 2
    assert page.books[0].title == "A Light in the Attic"
    assert page.books[0].price == .Some("£51.77")
    assert page.books[0].url == "https://shop.example/all/attic.html"
    assert page.books[1].price == .None
    assert page.next == .Some("https://shop.example/all/page-2.html")
}

test "the last page has no next one" {
    assert read_listing(bsoup.Soup.parse(LAST)?, "https://shop.example/")?.next == .None
}
```

```sh
blood test
```

[Test your scraper](test-your-scraper.md) shows how to use the page you saved.

## 5. Download the pages

Downloading takes Blood's `http` package. [Allow the network](fetching.md#allow-the-network) in `package.blood`
first, then add this below the rest of `main.blood`:

```blood title="main.blood"
/// Downloads a page. It gives up after 15 seconds or 5 MB.
fn download(address: str) -> bsoup.Soup
    needs { http.Client }
    fails { http.ClientError, bsoup.ParseError, bsoup.UnsupportedEncoding }
{
    let request = http.ClientRequest.get(address)
        .with_timeout(http.ClientTimeout { total_ms: 15_000 })
        .with_max_response_bytes(5 * 1024 * 1024)
    let response = http.execute_with_redirects(request, http.RedirectConfig {})?.filter_status_ok()?
    bsoup.Soup.from_bytes(response.bytes(), bsoup.ByteOptions {})?
}

/// The books of up to `limit` pages, from `address` on. It waits a second between pages.
pub fn read_shop(address: str, limit: u64) -> Vec<Book>
    needs { http.Client, std.sys.Clock }
    fails { http.ClientError, bsoup.ParseError, bsoup.UnsupportedEncoding, bsoup.SelectorError, std.Malformed }
{
    let books: Vec<Book> = []
    let at = address.clone()
    for page in 0..limit {
        if page > 0 { std.time.sleep(std.time.seconds(1)) }
        let listing = read_listing(download(at)?, at)?
        for book in listing.books { books.push(book.clone()) }
        let .Some(next) = listing.next else { break }
        at = next.clone()
    }
    books
}
```

The limit matters. Without one, a page that names itself as the next would keep the program going for ever.

## 6. Test the way from page to page

`http.Client.Stub` answers in place of the network, and `std.sys.Clock.Fixed` makes the wait take no time. Add
this to `main_tests.blood`:

```blood title="main_tests.blood"
test "every page is read, once" {
    provide { http.Client.Stub(.empty()), std.sys.Clock.Fixed } {
        http.ClientStubCtrl.on_get("/", 200, FIRST)
        http.ClientStubCtrl.on_get("/page-2.html", 200, LAST)
        let books = read_shop("https://shop.example/", 10)?
        assert [b.title.clone() for b in books] == ["A Light in the Attic", "Tipping the Velvet", "Soumission"]
        assert http.ClientStubCtrl.request_count() == 2
    }
}

test "the limit is kept" {
    provide { http.Client.Stub(.empty()), std.sys.Clock.Fixed } {
        http.ClientStubCtrl.on_get("/", 200, FIRST)
        assert read_shop("https://shop.example/", 1)?.len() == 2
    }
}
```

## 7. Run it

Last, add `main`. It reads two pages of the shop's fifty.

```blood title="main.blood"
pub fn main() needs { std.sys.Stdio, std.sys.Clock } fails {
    std.sys.IoError, http.ClientError, bsoup.ParseError, bsoup.UnsupportedEncoding, bsoup.SelectorError, std.Malformed,
} {
    provide { http.Client.Host } {
        let books = read_shop("https://books.toscrape.com/", 2)?
        for book in books { std.sys.Stdio.write_out("${book.price ?? "no price"}  ${book.title}\n")? }
        std.sys.Stdio.write_out("${books.len()} books\n")?
    }
}
```

```sh
blood test && blood run app.main
```

It prints forty books, which start like this:

```text
£51.77  A Light in the Attic
£53.74  Tipping the Velvet
£50.10  Soumission
£47.82  Sharp Objects
```

## Where next

- [Test your scraper](test-your-scraper.md): saved pages, failed downloads, and a site that changes
- [Troubleshooting](troubleshooting.md): when a selector finds nothing on your own site
- [Be a good guest](fetching.md#be-a-good-guest): before you point it at someone else's
- [Recipes](recipes.md): tables, metadata, JSON-LD and more
