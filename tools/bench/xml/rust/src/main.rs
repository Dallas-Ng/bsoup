// usage: bench-xml PAGE [WARM_UP_PAGE TAG]     (what it prints: ../../../xml.blood)
use roxmltree::{Document, Node, ParsingOptions};
use std::hint::black_box;
use std::time::{Duration, Instant};

#[derive(Default)]
struct Answer {
    count: usize,
    texts: Vec<String>,
}

fn parse(page: &str) -> Document<'_> {
    Document::parse_with_options(page, ParsingOptions { allow_dtd: true, ..Default::default() }).unwrap()
}

fn child_text(n: Node, name: &str) -> String {
    n.children().find(|c| c.tag_name().name() == name).and_then(|c| c.text()).unwrap_or("").to_string()
}

fn items(d: &Document) -> Answer {
    let mut texts = vec![];
    for n in d.descendants().filter(|n| n.has_tag_name("item")) {
        for name in ["title", "link", "pubDate", "creator"] {
            texts.push(child_text(n, name));
        }
    }
    Answer { count: 0, texts }
}

fn step(d: &Document, name: &str, tag: &str) -> Answer {
    match name {
        "find_all" => Answer { count: d.descendants().filter(|n| n.tag_name().name() == tag).collect::<Vec<_>>().len(), texts: vec![] },
        "items" => items(d),
        _ => Answer { count: 0, texts: vec![d.descendants().filter(|n| n.is_text()).filter_map(|n| n.text()).collect()] },
    }
}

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
        black_box(parse(&page));
        return;
    }
    let small = std::fs::read_to_string(&args[2]).unwrap();
    let steps = ["find_all", "items", "text"];
    let begun = Instant::now();
    while begun.elapsed() < Duration::from_secs(2) {
        let d = parse(&small);
        for name in steps {
            black_box(step(&d, name, &args[3]));
        }
    }
    let (d, times) = repeat(|| parse(&page));
    show("parse", d.descendants().count() - 1, &times);
    for name in steps {
        let (answer, times) = repeat(|| step(&d, name, &args[3]));
        show(name, answer.count + answer.texts.iter().map(String::len).sum::<usize>(), &times);
    }
}
