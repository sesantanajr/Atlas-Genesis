//! Local inference over UTF-8. No model files, global state, callbacks or I/O.
//! Keep the portable reference and differential tests in sync with this ABI.
use std::{collections::HashMap, panic::catch_unwind, slice, str};

const MAX_BYTES: usize = 128 * 1024;
const PASSAGES: usize = 96;
const DRAFT: usize = 360;

// Distinct overlapping byte triples. A short query can still match literally.
fn grams(s: &str) -> Vec<u32> {
    let mut g: Vec<_> = s
        .as_bytes()
        .windows(3)
        .map(|b| u32::from_be_bytes([0, b[0], b[1], b[2]]))
        .collect();
    g.sort_unstable();
    g.dedup();
    g
}

fn shared(a: &[u32], b: &[u32]) -> usize {
    let (mut i, mut j, mut count) = (0, 0, 0);
    while i < a.len() && j < b.len() {
        match a[i].cmp(&b[j]) {
            std::cmp::Ordering::Equal => {
                count += 1;
                i += 1;
                j += 1;
            }
            std::cmp::Ordering::Less => i += 1,
            std::cmp::Ordering::Greater => j += 1,
        }
    }
    count
}

// First line is the optional question. Rank the remaining lines using query
// coverage, graph centrality (mean Dice), and maximal marginal relevance.
// Scores are integer permille, not confidence estimates.
fn rank(input: &str) -> Vec<u32> {
    let mut lines = input.split('\n');
    let query = lines.next().unwrap_or("");
    let rows: Vec<_> = lines.take(PASSAGES + 1).collect();
    let n = rows.len();
    if n == 0 || n > PASSAGES || rows.iter().any(|s| s.is_empty()) {
        return vec![];
    }
    let q = grams(query);
    let sets: Vec<_> = rows.iter().map(|s| grams(s)).collect();
    let mut edges = vec![vec![0usize; n]; n];
    let mut coverage = vec![0; n];
    for (i, a) in sets.iter().enumerate() {
        coverage[i] = if query.is_empty() {
            0
        } else if rows[i].contains(query) {
            1000
        } else {
            1000 * shared(a, &q) / q.len().max(1)
        };
        for j in 0..i {
            let b = &sets[j];
            let dice = if rows[i] == rows[j] {
                1000
            } else {
                2000 * shared(a, b) / (a.len() + b.len()).max(1)
            };
            edges[i][j] = dice;
            edges[j][i] = dice;
        }
    }
    let central: Vec<usize> = edges
        .iter()
        .map(|r| r.iter().sum::<usize>() / (n - 1).max(1))
        .collect();
    let mut redundancy = vec![0; n];
    let mut result = Vec::new();
    for _ in 0..n {
        let winner = (0..n)
            .filter(|&i| redundancy[i] < 900 && (query.is_empty() || coverage[i] >= 220))
            .max_by_key(|&i| {
                (
                    4 * coverage[i] + 2 * central[i] + 1000 - redundancy[i],
                    n - i,
                )
            });
        let Some(i) = winner else { break };
        result.extend([i as u32, coverage[i] as u32, central[i] as u32]);
        for (r, &edge) in redundancy.iter_mut().zip(&edges[i]) {
            *r = (*r).max(edge)
        }
        redundancy[i] = 1000;
    }
    result
}

// A page can mention every part of a question in unrelated paragraphs.
// Measure coverage in one sliding window as well as over the whole excerpt.
// Work on byte windows, never slice a UTF-8 string at a byte offset.
fn evidence(input: &str) -> Vec<u32> {
    let mut lines = input.split('\n');
    let query = lines.next().unwrap_or("");
    let mut out = Vec::new();
    if query.is_empty() || query.len() > 1024 {
        return out;
    }
    let wanted = grams(query);
    for (i, row) in lines.enumerate() {
        if row.is_empty() || i >= PASSAGES {
            return vec![];
        }
        if wanted.is_empty() {
            let score = u32::from(row.contains(query)) * 1000;
            out.extend([i as u32, score, score]);
            continue;
        }
        let mut seen = vec![false; wanted.len()];
        let mut active = vec![0u16; wanted.len()];
        let (mut count, mut peak) = (0usize, 0usize);
        let mut ring = [None; 110]; // 110 triples fit in 112 bytes
        for (offset, b) in row.as_bytes().windows(3).enumerate() {
            let slot = offset % ring.len();
            if let Some(p) = ring[slot] {
                active[p] -= 1;
                if active[p] == 0 {
                    count -= 1;
                }
            }
            let code = u32::from_be_bytes([0, b[0], b[1], b[2]]);
            ring[slot] = wanted.binary_search(&code).ok();
            if let Some(p) = ring[slot] {
                seen[p] = true;
                count += usize::from(active[p] == 0);
                active[p] += 1;
                peak = peak.max(count);
            }
        }
        let score = |hits: usize| (1000 * hits / wanted.len()) as u32;
        out.extend([
            i as u32,
            score(seen.iter().filter(|&&x| x).count()),
            score(peak),
        ]);
    }
    out
}

// Predict one Unicode scalar at a time from the caller's examples. Index
// only four-character suffixes, then extend the context at sampling time.
// Preserve repeated observations, so frequent continuations are more likely.
fn remix(input: &str, mut seed: u32) -> String {
    let chars: Vec<char> = input.chars().collect();
    let mut starts = vec![0];
    let mut index: HashMap<&[char], Vec<usize>> = HashMap::new();
    for i in 1..chars.len() {
        if i >= 4 {
            index.entry(&chars[i - 4..i]).or_default().push(i);
        }
        if chars[i - 1] == '\n' {
            starts.push(i);
        }
    }
    let mut draw = |n: usize| {
        seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
        seed as usize % n
    };
    for _ in 0..12 {
        let start = starts[draw(starts.len())];
        let mut out: Vec<_> = chars[start..]
            .iter()
            .take(6)
            .take_while(|&&c| c != '\n')
            .copied()
            .collect();
        if out.len() < 6 {
            continue;
        }
        while out.len() < DRAFT {
            let n = out.len();
            let Some(options) = index.get(&out[n - 4..]) else {
                break;
            };
            // Cap work on highly repetitive input. Back off at phrase
            // boundaries, favour long contexts inside a word.
            let max = if out[n - 1] == ' ' { 6 } else { 12 };
            let mut best = 4;
            let mut choices = Vec::new();
            for &i in options.iter().take(128) {
                let mut k = 4;
                while k < max && k < n && k < i && out[n - 1 - k] == chars[i - 1 - k] {
                    k += 1
                }
                if k > best {
                    best = k;
                    choices.clear();
                }
                if k == best {
                    choices.push(chars[i]);
                }
            }
            let next = choices[draw(choices.len())];
            if next == '\n' {
                break;
            }
            out.push(next);
        }
        let draft: String = out.into_iter().collect();
        if draft.chars().count() < DRAFT && draft.len() >= 24 && !input.contains(&draft) {
            return draft;
        }
    }
    String::new()
}

// Row 0 holds positive weights. Each subsequent row holds one alternative's
// scores. Emit full totals, then totals after omitting each criterion in turn.
fn scenarios(input: &str) -> Option<Vec<u32>> {
    let rows: Vec<Vec<u32>> = input
        .lines()
        .take(22)
        .map(|row| {
            row.split(',')
                .take(13)
                .map(|x| x.parse::<u32>().ok().filter(|&v| v <= 100))
                .collect()
        })
        .collect::<Option<_>>()?;
    let w = rows.first()?;
    if !(3..=21).contains(&rows.len())
        || !(2..=12).contains(&w.len())
        || w.contains(&0)
        || rows.iter().any(|r| r.len() != w.len())
    {
        return None;
    }
    let mut out = Vec::new();
    for r in &rows[1..] {
        let sum = r.iter().zip(w).map(|(a, b)| a * b).sum::<u32>();
        out.push(sum);
        out.extend(r.iter().zip(w).map(|(a, b)| sum - a * b));
    }
    Some(out)
}

// Each row is (installment amount in cents, number of installments, freight
// in cents). Rank only explicit amounts, preserving input order for ties.
fn delivered_prices(input: &str) -> Option<Vec<u32>> {
    let mut rows = Vec::new();
    for (index, line) in input.lines().enumerate() {
        if index >= 60 {
            return None;
        }
        let mut fields = line.split(',');
        let mut read = || {
            let value = fields.next()?;
            if !value.bytes().all(|c| c.is_ascii_digit()) {
                return None;
            }
            value.parse::<u32>().ok()
        };
        let (price, count, freight) = (read()?, read()?, read()?);
        if fields.next().is_some() || price == 0 || !(1..=120).contains(&count) {
            return None;
        }
        let total = price.checked_mul(count)?.checked_add(freight)?;
        rows.push((total, index as u32));
    }
    if rows.is_empty() {
        return None;
    }
    rows.sort_unstable();
    let best = rows[0].0;
    Some(
        rows.into_iter()
            .flat_map(|(total, id)| [id, total, total - best])
            .collect(),
    )
}

/// # Safety
/// The host must pass a readable byte slice and a separate writable, aligned
/// u32 array of the declared sizes. Neither pointer is retained after return.
/// Operation 1 returns triples (index, coverage, centrality). Operation 2
/// returns Unicode scalar values. Operation 3 returns weighted scenarios.
/// Operation 4 returns (row, total cents, difference from the minimum).
/// Operation 5 returns (row, whole coverage, densest 112-byte coverage).
/// Zero means no result. Negative means error.
#[no_mangle]
pub unsafe extern "C" fn atlas_studio_v1(
    op: u32,
    seed: u32,
    src: *const u8,
    len: usize,
    dst: *mut u32,
    capacity: usize,
) -> i32 {
    if len == 0 || len > MAX_BYTES || src.is_null() || dst.is_null() || capacity > DRAFT {
        return -1;
    }
    catch_unwind(|| {
        // SAFETY: both allocations are owned and sized by the calling adapter.
        let Ok(input) = str::from_utf8(unsafe { slice::from_raw_parts(src, len) }) else {
            return -1;
        };
        let result = match op {
            1 => rank(input),
            2 => remix(input, seed).chars().map(u32::from).collect(),
            3 => match scenarios(input) {
                Some(values) => values,
                None => return -1,
            },
            4 => match delivered_prices(input) {
                Some(values) => values,
                None => return -1,
            },
            5 => evidence(input),
            _ => return -1,
        };
        if result.len() > capacity {
            return -1;
        }
        // SAFETY: result length was checked against the output allocation.
        unsafe { std::ptr::copy_nonoverlapping(result.as_ptr(), dst, result.len()) };
        result.len() as i32
    })
    .unwrap_or(-1)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn distinguish_nearby_evidence_from_scattered_mentions() {
        let q = format!("luz solar\nluz solar\nluz {}solar\nágua", "x".repeat(140));
        let v = evidence(&q);
        assert_eq!(v[..3], [0, 1000, 1000]);
        assert!(v[4] > v[5]);
        assert_eq!(v[6..], [2, 0, 0]);
        assert_eq!(evidence("é\ncafé"), [0, 1000, 1000]);
        assert!(evidence(&("x\n".repeat(98) + "s")).is_empty());
    }

    #[test]
    fn compare_delivered_costs_without_rounding() {
        assert_eq!(
            delivered_prices("999,10,22\n10000,1,0\n1000,10,0"),
            Some(vec![1, 10000, 0, 2, 10000, 0, 0, 10012, 12])
        );
    }

    #[test]
    fn reject_invalid_installments_and_overflow() {
        for input in [
            "",
            "0,1,0",
            "350,0,0",
            "99,121,0",
            "3,1",
            "-5,1,0",
            "1,1,0,2",
            "4294967295,1,1",
            "4294967295,2,0",
        ] {
            assert!(delivered_prices(input).is_none());
        }
        assert!(delivered_prices(&"20,1,1\n".repeat(61)).is_none());
    }
    #[test]
    fn removing_an_assumption_can_change_the_winner() {
        assert_eq!(
            scenarios("3,2\n100,0\n10,90").unwrap(),
            [300, 0, 300, 210, 180, 30]
        );
        assert!(scenarios("1,0\n0,2\n0,0").is_none());
        assert!(scenarios("1,1\n3\n0,0").is_none());
    }
    #[test]
    fn rank_filters_duplicate_and_unrelated() {
        assert_eq!(
            rank("rust\npython\nrust sem nuvem\nrust sem nuvem")[..2],
            [1, 1000]
        );
        assert_eq!(
            rank("rust\npython\nrust sem nuvem\nrust sem nuvem").len(),
            3
        );
        assert_eq!(rank("ia\nia local"), [0, 1000, 0]);
        assert!(rank("lua\nmarte").is_empty());
        assert_eq!(rank("\num texto"), [0, 0, 0]);
    }
    #[test]
    fn bounded_output() {
        let mut buf = [99; 3];
        let raw = b"\na";
        unsafe {
            assert_eq!(
                atlas_studio_v1(1, 0, raw.as_ptr(), 2, buf.as_mut_ptr(), 2),
                -1
            );
            assert_eq!(
                atlas_studio_v1(1, 0, [255].as_ptr(), 1, buf.as_mut_ptr(), 3),
                -1
            );
            assert_eq!(buf, [99; 3]);
        }
    }
    #[test]
    fn local_generation() {
        let corpus = "À noite a lua ilumina a praça.\nDe dia o sol ilumina a cidade.\n";
        let draft = remix(corpus, 17);
        assert!(!draft.is_empty());
        assert!(!corpus.contains(&draft));
        assert_eq!(draft, remix(corpus, 17));
        assert_eq!(remix("uma frase sem alternativas", 4), "");
    }
}
