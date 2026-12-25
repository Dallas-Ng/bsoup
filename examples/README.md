# Examples

One project to copy, and short programs that each show one thing.

## A scraper to copy

[scrape](scrape) is a whole project. It downloads a page and prints the first table on it:

```sh
cd examples/scrape
blood pkg lock
blood run scrape.main
```

```text
Blood type distribution by country - Wikipedia

Country/Dependency    Population     O+      A+      B+      AB+     O−     A−     B−     AB−
Albania               3,107,100      34.1%   31.2%   14.5%   5.2%    6.0%   5.5%   2.6%   0.9%
Algeria               47,022,473     40.0%   30.0%   15.0%   4.25%   6.6%   2.3%   1.1%   0.75%
Argentina             46,994,384     50.34%  31.09%  8.20%   2.16%   4.29%  2.98%  0.74%  0.20%
```

Give it another page, and a CSS selector for the table you want:

```sh
blood run scrape.main -- https://example.com/shop 'table.prices'
```

It uses the network. [Reading a page from the web](../docs/fetching.md) says what that asks for.

## Short programs

Run these from the top of the repository:

```sh
blood run examples.links.main
```

| Program | What it shows |
| --- | --- |
| [quickstart](quickstart.blood) | Parsing, looking around, finding and printing |
| [select](select.blood) | A command that prints what matches a selector in a file |
| [links](links.blood) | Collecting links |
| [table](table.blood) | Reading a table into rows |
| [search](search.blood) | Filters, regular expressions, and going sideways or up |
| [clean](clean.blood) | Removing, rewriting and adding tags |
| [feed](feed.blood) | Reading an RSS feed, which is XML |
| [bytes](bytes.blood) | Pages that aren't in UTF-8 |
