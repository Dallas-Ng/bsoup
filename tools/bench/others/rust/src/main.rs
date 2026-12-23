// usage: bench PAGE [WARM_UP_PAGE]     (what it prints: ../../../main.blood)
use scraper::{Html, Selector};
use std::hint::black_box;
use std::time::{Duration, Instant};

#[derive(Default)]
struct Answer {
    count: usize,
    texts: Vec<String>,
}

fn count(d: &Html, css: &str) -> Answer {
    Answer { count: d.select(&Selector::parse(css).unwrap()).collect::<Vec<_>>().len(), texts: vec![] }
}

fn links(d: &Html) -> Answer {
    let mut texts = vec![];
    for a in d.select(&Selector::parse("a[href]").unwrap()) {
        texts.push(a.attr("href").unwrap_or("").to_string());
        texts.push(a.text().collect::<String>());
    }
    Answer { count: 0, texts }
}

const STEPS: [(&str, fn(&Html) -> Answer); 6] = [
    ("find_all", |d| count(d, "a")),
    ("select", |d| count(d, "div p > a[href]:not(.external)")),
    ("select_hard", |d| count(d, "section:has(> h2[id]) p:nth-of-type(2n+1):not(.note, :empty)")),
    ("links", links),
    ("text", |d| Answer { count: 0, texts: vec![d.root_element().text().collect()] }),
    ("print", |d| Answer { count: 0, texts: vec![d.html()] }),
];

/// Runs `job` until it has taken half a second, or 25 times.
fn repeat<T>(job: impl Fn() -> T) -> (T, Vec<u128>) {
    let (mut kept, mut times, mut spent) = (None, vec![], 0);
    while times.is_empty() || spent < 500_000_000 && times.len() < 25 {
        drop(kept.take());
        let start = Instant::now();
        kept = Some(black_box(job()));
        let took = start.elapsed().as_nanos();
        times.push(took);
        spent += took;
    }
    (kept.unwrap(), times)
}

fn show(name: &str, answer: usize, times: &[u128]) {
    let times: Vec<String> = times.iter().map(u128::to_string).collect();
    println!("{name} {answer} {}", times.join(" "));
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let page = std::fs::read_to_string(&args[1]).unwrap();
    if args.len() == 2 {
        black_box(Html::parse_document(&page));
        return;
    }
    let small = std::fs::read_to_string(&args[2]).unwrap();
    let begun = Instant::now();
    while begun.elapsed() < Duration::from_secs(2) {
        let d = Html::parse_document(&small);
        for (_, step) in STEPS {
            black_box(step(&d));
        }
    }
    let (d, times) = repeat(|| Html::parse_document(&page));
    show("parse", d.tree.root().descendants().count() - 1, &times);
    for (name, step) in STEPS {
        let (answer, times) = repeat(|| step(&d));
        show(name, answer.count + answer.texts.iter().map(String::len).sum::<usize>(), &times);
    }
}
