# The site

The landing page and the documentation, as published at [bsoup.dallasng.me](https://bsoup.dallasng.me/).

## Run it

You need Blood 0.0.21. From the root of the repository:

| Command | What it does |
| --- | --- |
| `blood run site.preview.main` | Serves the site at <http://localhost:8000/>, with the documentation at `/docs/` |
| `blood run site.preview.main -- 8001` | The same, on another port |
| `blood run site.main` | Builds the site into `build/site` |
| `blood run site.main -- --docs` | The same without the landing page's playground, which is enough to check the links |

The preview reloads open pages when you save, and says on the page if a link is broken. It picks up changes to
its own code in `tools/site/` too.

The playground is bsoup as WebAssembly, which needs `wasm-ld`. The one that comes with Rust is found by itself.
Without Rust, run `brew install lld`, or name one in `BLOOD_WASM_LD`. The preview works without it, but the playground
doesn't.

## Where things are

| Folder | What it has |
| --- | --- |
| `site/www/` | The landing, privacy and terms pages, and what they load |
| `site/live/` | bsoup as the playground and the landing page's search call it |
| `site/www/playground.js` | The playground. `program.js` writes its programs, `live.js` runs bsoup in a worker |
| `site/docs/` | The look of the documentation |
| `docs/` | The documentation itself, in Markdown |
| `tools/site/` | The builder and the preview |

The reference pages come from the `///` comments in `pkg/bsoup/src/`. The builder also writes the 404 page,
`sitemap.xml` and the `llms.txt` files, and makes links to other sites open a new tab.

## Write documentation

- **Add a page:** write `docs/NAME.md` and name it in [docs/site.toml](../docs/site.toml).
- **Link or explain a word** wherever a page first uses it: add it to [docs/terms.toml](../docs/terms.toml).
- **Show several ways to do one thing** as tabs: write their code blocks one after the other, and give each a
  title: ```` ```sh title="Terminal" ````. GitHub shows them one below the other, without titles.
- **Samples are tested.** The ```` ```blood ```` blocks of a page run together as one test. One that can't run,
  such as a part of `package.blood`, needs a title, which keeps it out. In the tutorial and in Test your scraper,
  a title names a file: the blocks for each file are joined in order, and tested as a project.

[How bsoup is tested](../docs/testing.md#the-documentation) has the checks.

## Publish it

The `site` workflow publishes to GitHub Pages when a change to the site or the library is merged into `main`. You
can also run it yourself.

If the site or its playground starts to store or send something, or to load it from elsewhere, change
`site/www/privacy.html` and its date in the same pull request.
