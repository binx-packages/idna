// What Rust answers for each name of tests/data/names.txt, one line per name,
// its answers between tabs; `!` for a name it refuses.
//
//   cargo run --release -- ../../../tests/data/names.txt ../../data/public_suffix_list.dat > ../../../tests/data/rust.txt
use idna::uts46::{AsciiDenyList, DnsLength, Hyphens, Uts46};
use publicsuffix::{List, Psl};
use std::io::Write;
use unicode_security::{confusable_detection::skeleton, RestrictionLevelDetection};

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let names = std::fs::read_to_string(&args[1]).unwrap();
    let list: List = std::fs::read_to_string(&args[2]).unwrap().parse().unwrap();
    let u = Uts46::new();
    let mut out = std::io::BufWriter::new(std::io::stdout());
    let ascii = |name: &str, deny, hyphens, length| match u.to_ascii(name.as_bytes(), deny, hyphens, length) {
        Ok(text) => text.to_string(),
        Err(_) => "!".to_string(),
    };
    for name in names.split('\n').filter(|n| !n.is_empty()) {
        let browser = ascii(name, AsciiDenyList::URL, Hyphens::Allow, DnsLength::Ignore);
        let (text, result) = u.to_unicode(name.as_bytes(), AsciiDenyList::URL, Hyphens::Allow);
        let shown = if result.is_ok() { text.to_string() } else { "!".to_string() };
        let plain: String = if result.is_ok() { text.to_string() } else { name.to_string() };
        let domain = list.domain(browser.as_bytes()).map(|d| String::from_utf8_lossy(d.as_bytes()).to_string());
        let cells = [
            ascii(name, AsciiDenyList::STD3, Hyphens::Check, DnsLength::Verify),
            ascii(name, AsciiDenyList::STD3, Hyphens::Check, DnsLength::VerifyAllowRootDot),
            ascii(name, AsciiDenyList::STD3, Hyphens::CheckFirstLast, DnsLength::Ignore),
            browser,
            shown,
            idna::punycode::encode_str(name).unwrap_or("!".into()),
            idna::punycode::decode_to_string(name.trim_start_matches("xn--")).unwrap_or("!".into()),
            domain.unwrap_or("!".into()),
            skeleton(&plain).collect(),
            format!("{:?}", plain.detect_restriction_level()),
        ];
        writeln!(out, "{}", cells.join("\t")).unwrap();
    }
}
