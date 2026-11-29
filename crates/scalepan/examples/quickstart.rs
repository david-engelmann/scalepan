//! Quickstart: score two forecasters and attribute a tiny game.

use scalepan::{brier_loss, exact_shapley, paired_summary, u01};

fn main() {
    // Deterministic stream check.
    assert!((0.0..1.0).contains(&u01(20261129)));

    // Proper scoring: forecaster A beats B on this stream.
    let outcomes = [1.0, 0.0, 1.0, 1.0];
    let a = [0.9, 0.2, 0.8, 0.7];
    let b = [0.6, 0.4, 0.6, 0.6];
    let la = brier_loss(&a, &outcomes).expect("valid probabilities");
    let lb = brier_loss(&b, &outcomes).expect("valid probabilities");
    assert!(la < lb);
    println!("brier A={la:.4} B={lb:.4}");

    // Paired summary of per-item losses (negated: higher is better).
    let neg_a: Vec<f64> = a
        .iter()
        .zip(outcomes.iter())
        .map(|(p, y)| -((p - y) * (p - y)))
        .collect();
    let neg_b: Vec<f64> = b
        .iter()
        .zip(outcomes.iter())
        .map(|(p, y)| -((p - y) * (p - y)))
        .collect();
    let s = paired_summary(&neg_a, &neg_b).expect("aligned slices");
    println!("paired mean delta {:.4} over {} items", s.mean_delta, s.n);

    // Exact Shapley on a 2-player game.
    let phi = exact_shapley(&[0.0, 3.0, 3.0, 10.0], 2).expect("2^2 table");
    println!("shapley = {phi:?}");
    assert!((phi.iter().sum::<f64>() - 10.0).abs() < 1e-12);
}
