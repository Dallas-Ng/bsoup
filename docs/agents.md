# Use bsoup with a coding agent

How to give Claude Code, Codex, Cursor and other agents what they need to write bsoup code, what to ask
them for, and how to check the result.

## One line to start

Paste this into your agent:

```text
Add bsoup from https://github.com/dallas-ng/bsoup and read its skill.
```

## Install the skill

The skill is one page: the API, what to write and what not, and the surprises. Take the latest from GitHub
with the [skills](https://github.com/vercel-labs/skills) tool, which needs Node.js, or copy the one that
matches the version your project uses out of the package:

```sh title="Latest"
npx skills add dallas-ng/bsoup
```

```sh title="Your version"
mkdir -p .claude/skills/bsoup
cp "$(blood pkg info bsoup | sed -n 's/^ *cached: *//p')/skills/bsoup/SKILL.md" .claude/skills/bsoup/
```

`blood pkg add` keeps the package under `.blood/pkgs`, and `blood pkg info bsoup` prints where, on its
`cached` line. The copy goes where Claude Code looks. Other agents look in other folders, such as
`.agents/skills/bsoup/`: see your agent's documentation. Copy it again after you update bsoup.

## What an agent can read

| What | Where |
| --- | --- |
| An index of the documentation | <https://bsoup.dallasng.me/llms.txt> |
| All of it in one file | <https://bsoup.dallasng.me/llms-full.txt> |
| One page as Markdown | Add `.md` to its address: <https://bsoup.dallasng.me/docs/parsing.md> |
| One page, pasted by you | "Copy for agent" at the top of each page, which copies its Markdown |

In a project that has bsoup, the agent can also ask Blood, which answers for the installed version:

| Command | What it prints |
| --- | --- |
| `blood map bsoup --sig` | Every public signature, grouped by source file |
| `blood map bsoup --docs` | The same, with the first sentence of each one's documentation |
| `blood show bsoup.Soup.query` | The source of one name, with its comment |

`blood map` prints about two hundred lines for bsoup, so an agent can read all of it.

## Rules for your AGENTS.md or CLAUDE.md

```text
## HTML with bsoup

- The Soup owns the tree: write `s.text(n)`, not `n.text()`.
- `s.query(css)?` searches the document, `s.select(n, css)?` inside a node.
- `find`, `find_tag`, `query_one` and `attr` give an `Option`. `find_all`, `query` and `select` give
  a `Vec`: never index one that may be empty.
- `name`, `attr`, `data` and `string` give views: `.to_owned()` to keep one past an edit.
- Parse downloads with `bsoup.Soup.from_bytes`, not as a `str`.
- Escape outside text with `bsoup.Selector.escape` before putting it in a selector.
- It parses like Python's `html.parser`: no implied `<body>`, and `<li>` doesn't close `<li>`.
- Read feeds, sitemaps and other XML with `bsoup.Soup.parse_xml`, not `parse`. A selector for `<dc:creator>` is
  `dc|creator`.
- Don't guess a call: `blood map bsoup --docs` lists them all.
- Test against saved HTML, without the network. Then run `blood check` and `blood test`.
```

## Prompts to copy

Each asks for a test on saved HTML, so that you can see it work without the network.

### Write a scraper

```text
Save the page at URL to testdata/page.html with curl. Write a function that takes the HTML and
returns the name, price and link of each product, using bsoup. Add a test that runs it on the saved
page and checks the first three products and the count. Keep fetching apart from parsing.
```

### Port a bs4 script

```text
Port scraper.py from Beautiful Soup to Blood with bsoup. Read bsoup's skill and
https://bsoup.dallasng.me/docs/from-python.md first. Run the Python on a saved page, and write a
test that expects exactly the same output from the Blood version.
```

### Fix a selector that finds nothing

```text
`s.query("SELECTOR")` finds nothing on testdata/page.html. Print the relevant part of the tree with
`s.prettify` and check how it was parsed before changing anything. Check whether the content is in
the HTML at all, or added by JavaScript. Then fix the selector and add a test.
```

### Review bsoup code

```text
Review the bsoup code in this branch. Look for indexing of results that may be empty, attributes
treated as strings, bytes turned into str, selectors built from unescaped text, and `clean_text`
where words must not be split. Add a test on saved HTML for each fault you find.
```

## Check the work

```sh
blood check
blood test
```

- **Ask for a test on a saved page.** It should assert on values you can see in the page, and on the
  number of results. A scraper that returns nothing passes a test that only loops.
- **Stub the network.** `http.Client.Stub` answers requests inside a test. The
  [Test your scraper](test-your-scraper.md) shows how.
- **Read what changed in `package.blood`.** Each capability granted there is something a dependency may
  now do.

## Common mistakes

| Mistake | What it looks like |
| --- | --- |
| Writing Python | `n.text`, `soup.find_all("a", class_="x")`, `n["href"]` |
| Treating an `Option` as a value | `s.text(s.find_tag(root, "h1"))` |
| Expecting a browser's tree | `tbody > tr` on a table that never wrote `<tbody>` |
| Scraping what JavaScript adds | A selector that works in the browser's inspector and nowhere else |

The [skill](../pkg/bsoup/skills/bsoup/SKILL.md) has the longer list of what to write instead.

## Why it matters that bsoup has no capabilities

An agent adds dependencies on your behalf, and you may not read them. In Blood, a package from outside
your project gets no capabilities unless your `package.blood` grants them, and the compiler refuses to
build code that needs one it wasn't given.

bsoup declares `caps: []` and `blood pkg add` grants it
nothing, so it can't read files or use the network. A new version that tried would not build until
someone granted it.

That doesn't make its output safe to trust: the pages it reads are still written by strangers. See
[Security](../SECURITY.md).
