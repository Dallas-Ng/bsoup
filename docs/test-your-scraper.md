# Test your scraper

Check your own program on saved pages, without the network, and find out when the site changes. For how
bsoup itself is tested, see [How bsoup is tested](testing.md).

## Keep reading apart from downloading

Give the reading a function of its own that takes a `Soup`. Then a test can hand it any page.

```blood title="main.blood"
/// Reads the dishes of a menu.
namespace app

pub struct Dish { name: str, price: str }

/// The page has no dishes on it, so it has probably changed.
pub struct NoDishes {}

pub fn read_menu(s: bsoup.Soup) -> Vec<Dish> fails { bsoup.SelectorError, NoDishes } {
    let dishes: Vec<Dish> = []
    for item in s.query("li.dish")? {
        let .Some(name) = s.select_one(item, ".name")? else { continue }
        let .Some(price) = s.select_one(item, ".price")? else { continue }
        dishes.push(Dish { name: s.clean_text(name), price: s.clean_text(price) })
    }
    if dishes.is_empty() { fail NoDishes {} }
    dishes
}
```

A search that finds nothing isn't an error to bsoup, so it is up to you to make it one. `NoDishes` turns a
page that has changed into a failure that you notice, in place of an empty result that you don't.

## Test on a saved page

Save the page as it comes, and keep it with your code:

```sh
curl --fail --create-dirs --output testdata/menu.html https://example.com/menu
```

Don't copy it from the browser's inspector, which shows the page after its scripts have run. You can cut the file down to the parts you read. Take out names, addresses and anything
else that isn't yours to keep.

```html title="testdata/menu.html"
<!DOCTYPE html>
<title>Menu</title>
<ul>
  <li class=dish><b class=name>Leek soup</b> <span class=price>£4</span>
  <li class=dish><b class=name>Pea soup</b> <span class=price>£3.50</span>
  <li class="dish sold-out"><b class=name>Onion soup</b>
</ul>
```

A test can't read files unless it says so, which is what `provide { std.sys.Host }` is for. The path starts at
the root of the project:

```blood title="main_tests.blood"
namespace app

test "the saved menu is read" {
    provide { std.sys.Host } {
        let s = bsoup.Soup.from_bytes(std.sys.Fs.read("testdata/menu.html")?, bsoup.ByteOptions {})?
        let dishes = read_menu(s)?
        assert dishes.len() == 2
        assert dishes[0].name == "Leek soup"
        assert dishes[0].price == "£4"
        assert dishes[1].name == "Pea soup"
    }
}
```

- **Check the number of results.** A test that only loops over them passes when there are none.
- **Check values that you can see on the page,** not ones copied from what the program printed.
- **Include the odd ones,** such as the dish that is sold out and has no price.

This page never closes a `<li>`, so each dish is inside the one before. The first `.name` in each is still the
right one, but a sold-out dish higher up would take the price of the dish after it. Only real markup shows you
that.

## Test what goes wrong

Write small pages in the test itself for the cases that the saved one doesn't have.

```blood title="main_tests.blood"
test "a page without dishes is an error" {
    let s = bsoup.Soup.parse("<h1>We have moved</h1>")?
    let found = try {
        let _ = read_menu(s)?
        "dishes"
    } catch {
        NoDishes {} => "none"
        bsoup.SelectorError { .. } => "bad selector"
    }
    assert found == "none"
}
```

## Test the download

`http.Client.Stub` answers requests inside a test. Say what each path gives, and any other request fails.
With this function in `main.blood`:

```blood title="main.blood"
fn download(address: str) -> bsoup.Soup
    needs { http.Client }
    fails { http.ClientError, bsoup.ParseError, bsoup.UnsupportedEncoding }
{
    let request = http.ClientRequest.get(address).with_timeout(http.ClientTimeout { total_ms: 15_000 })
    let response = http.execute_with_redirects(request, http.RedirectConfig {})?.filter_status_ok()?
    bsoup.Soup.from_bytes(response.bytes(), bsoup.ByteOptions {})?
}
```

the test covers a page that arrives and one that doesn't:

```blood title="main_tests.blood"
test "a menu is downloaded, and a missing page is an error" {
    provide { http.Client.Stub(.empty()) } {
        http.ClientStubCtrl.on_get("/menu", 200, "<li class=dish><b class=name>Leek</b><i class=price>£4</i>")
        http.ClientStubCtrl.on_get("/old", 404, "<h1>Not here</h1>")
        assert read_menu(download("https://cafe.example/menu")?)?.len() == 1

        let status = try {
            let _ = download("https://cafe.example/old")?
            200u16
        } catch {
            http.ClientError.Response { status, .. } => status
            _ => ?
        }
        assert status == 404
    }
}
```

[Allow the network](fetching.md#allow-the-network) lists what `package.blood` needs for `http`. To test a
program that waits between pages, see [the tutorial](tutorial.md#6-test-the-way-from-page-to-page).

## Notice when the site changes

A saved page never changes, so these tests keep passing after the site is redesigned. Only a real run can
tell you:

- Run the program on a schedule, and have a failure reach you. An error that `main` passes on ends the program
  with a failure, which `cron` and GitHub Actions can both report.
- Fail when there is too little, not only when there is nothing. If a menu always has about twenty dishes,
  treat five as an error.
- When it does fail, save the new page beside the old one and add a test for it before you change a selector.
