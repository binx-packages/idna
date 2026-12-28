// The same as bench/speed.bx, with Rust's crates: cargo run --release
use idna::uts46::{AsciiDenyList, DnsLength, Hyphens, Uts46};
use std::hint::black_box;
use std::time::Instant;

const PLAIN: &[&str] = &["www.example.com", "orders.cafe.qc.ca", "api.montreal.example", "boutique-514.example.org"];
const CAPITALS: &[&str] = &["WWW.Example.com", "Orders.Cafe.QC.ca", "API.Montreal.example", "Boutique-514.Example.org"];
const LATIN: &[&str] = &["café.example", "www.forêt-boréale.qc.ca", "crème-brûlée.example", "Île-Perrot.example"];
const OTHERS: &[&str] = &["пример.испытание", "東京のカフェ.example", "카페.한국", "παράδειγμα.δοκιμή", "مقهى.مثال", "उदाहरण.परीक्षा"];

fn show<S: AsRef<str>>(what: &str, names: &[S], work: impl Fn(&str) -> usize) {
    let calls = 40000;
    let mut least = u128::MAX;
    for _ in 0..12 {
        let start = Instant::now();
        for i in 0..calls {
            black_box(work(black_box(names[i % names.len()].as_ref())));
        }
        least = least.min(start.elapsed().as_nanos());
    }
    println!("{what:22} {} ns", least / calls as u128);
}

fn ascii(name: &str) -> String {
    Uts46::new().to_ascii(name.as_bytes(), AsciiDenyList::STD3, Hyphens::Check, DnsLength::VerifyAllowRootDot).unwrap().into_owned()
}

fn letters(name: &str) -> String {
    let (text, result) = Uts46::new().to_unicode(name.as_bytes(), AsciiDenyList::STD3, Hyphens::Check);
    result.unwrap();
    text.into_owned()
}

fn main() {
    let all = |names: &[&str]| names.iter().map(|n| ascii(n)).collect::<Vec<_>>();
    show("ascii/plain", PLAIN, |n| ascii(n).len());
    show("ascii/capitals", CAPITALS, |n| ascii(n).len());
    show("ascii/latin", LATIN, |n| ascii(n).len());
    show("ascii/others", OTHERS, |n| ascii(n).len());
    show("letters/latin", &all(LATIN), |n| letters(n).len());
    show("letters/others", &all(OTHERS), |n| letters(n).len());
    show("registrable", PLAIN, |n| psl::domain_str(n).unwrap().len());
    show("skeleton", LATIN, |n| unicode_security::skeleton(n).collect::<String>().len());
}
