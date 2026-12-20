//! Atlas native library. The original scoring ABI remains unchanged.
//! The Python reference implementation makes the same decisions on other CPUs.
#![deny(unsafe_op_in_unsafe_fn)]

mod studio;

/// Affinity is cosine similarity of binary, normalized topic terms.
#[no_mangle]
pub extern "C" fn atlas_affinity(shared: u32, left: u32, right: u32) -> f64 {
    if left == 0 || right == 0 {
        return 0.0;
    }
    shared.min(left).min(right) as f64 / ((left as f64) * (right as f64)).sqrt()
}

/// Signed evidence converges to zero. Neither successes nor failures are permanent.
#[no_mangle]
pub extern "C" fn atlas_decay(evidence: f64, days: f64) -> f64 {
    evidence.clamp(-6.0, 6.0) * (-days.max(0.0) / 30.0).exp2()
}

#[no_mangle]
pub extern "C" fn atlas_rank(evidence: f64, days: f64, similarity: f64) -> f64 {
    if similarity < 0.45 {
        return 0.0;
    }
    let weight = atlas_decay(evidence, days);
    2.5 * similarity.min(1.0) * weight / (1.0 + weight.abs())
}

/// Recheck recent failures sooner. Frequent successes get shorter intervals.
/// A transient network failure is backed off independently of the learned weight.
#[no_mangle]
pub extern "C" fn atlas_interval(uses: u32, weight: f64, failures: u32) -> f64 {
    if failures > 0 {
        return (2_u32.pow(failures.min(5)) as f64).min(30.0);
    }
    if weight < 0.0 {
        return 3.0;
    }
    (28.0 / (uses.max(1) as f64).sqrt()).clamp(3.0, 21.0)
}

/// Repetition separated by time counts more than several copies in one session.
/// Reading our own answer never increments either input.
#[no_mangle]
pub extern "C" fn atlas_retention(reports: u32, spaced: u32, affinity: f64) -> f64 {
    0.28 + 0.09 * reports.saturating_sub(1).min(2) as f64
        + 0.34 * spaced.min(1) as f64
        + 0.19 * affinity.clamp(0., 1.)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retention_needs_independent_evidence() {
        assert!(atlas_retention(1000, 0, 1.) < 0.7);
        assert!(atlas_retention(2, 1, 0.) >= 0.7);
        assert!(atlas_retention(100, 20, 10.) <= 1.);
    }
    #[test]
    fn decay_is_symmetric() {
        for sign in [-1.0, 1.0] {
            assert_eq!(atlas_decay(sign * 4.0, 60.0), sign);
            assert!(atlas_rank(sign * 4.0, 365.0, 1.0).abs() < 0.01);
        }
    }
    #[test]
    fn unrelated_queries_have_no_influence() {
        assert_eq!(atlas_affinity(0, 1, 0), 0.0);
        assert_eq!(atlas_rank(-6.0, 1.0, atlas_affinity(1, 4, 4)), 0.0);
        assert!(atlas_rank(4.0, 1.0, atlas_affinity(2, 2, 3)) > 0.0);
    }
    #[test]
    fn rate_is_bounded() {
        assert_eq!(atlas_interval(2000, 2.0, 0), 3.0);
        assert_eq!(atlas_interval(2, -1.0, 0), 3.0);
        assert_eq!(atlas_interval(2, 1.0, 80), 30.0);
    }
}
