use scalepan::{
    brier_loss, exact_shapley, expected_calibration_error, log_loss, paired_summary, u01,
    ScalepanError, SplitMix64,
};

#[test]
fn u01_and_splitmix64_determinism_and_range() {
    let mut s = SplitMix64::new(42);
    assert_eq!(u01(42), s.next_f64());

    let n = 10_000;
    let mut sum = 0.0;
    let mut sq_sum = 0.0;
    for _ in 0..n {
        let v = s.next_f64();
        assert!((0.0..1.0).contains(&v));
        sum += v;
        sq_sum += v * v;
    }
    let mean = sum / n as f64;
    let var = sq_sum / n as f64 - mean * mean;
    assert!((mean - 0.5).abs() < 0.02, "mean={mean}");
    assert!((var - 1.0 / 12.0).abs() < 0.01, "var={var}");
}

#[test]
fn exact_shapley_axioms_random_games() {
    assert_eq!(exact_shapley(&[3.5], 0).unwrap(), Vec::<f64>::new());

    let mut rng = SplitMix64::new(2026_1206);
    for n in 1..=6usize {
        let size = 1usize << n;
        let v: Vec<f64> = (0..size).map(|_| rng.next_f64() * 20.0 - 5.0).collect();
        let w: Vec<f64> = (0..size).map(|_| rng.next_f64() * 20.0 - 5.0).collect();
        let vw: Vec<f64> = v.iter().zip(&w).map(|(a, b)| a + b).collect();

        let phi_v = exact_shapley(&v, n).unwrap();
        let phi_w = exact_shapley(&w, n).unwrap();
        let phi_vw = exact_shapley(&vw, n).unwrap();

        // Efficiency: sum(phi) == v(N) - v(empty)
        let eff_v: f64 = phi_v.iter().sum();
        assert!((eff_v - (v[size - 1] - v[0])).abs() < 1e-11);

        // Additivity: phi(v + w) == phi(v) + phi(w)
        for i in 0..n {
            assert!((phi_vw[i] - (phi_v[i] + phi_w[i])).abs() < 1e-11);
        }

        // Symmetry: clone player 0 and player 1 in a symmetrized game where both contribute identically
        if n >= 2 {
            let mut sym = v.clone();
            for mask in 0..size {
                let b0 = mask & 1;
                let b1 = (mask >> 1) & 1;
                if b0 != b1 {
                    let partner = mask ^ 3;
                    let avg = 0.5 * (v[mask] + v[partner]);
                    sym[mask] = avg;
                    sym[partner] = avg;
                }
            }
            let phi_sym = exact_shapley(&sym, n).unwrap();
            assert!((phi_sym[0] - phi_sym[1]).abs() < 1e-11);
        }

        // Dummy player: replicate coalitions ignoring last player
        let mut dummy = vec![0.0; size];
        let half = size >> 1;
        for mask in 0..size {
            dummy[mask] = v[mask & (half - 1)];
        }
        let phi_dummy = exact_shapley(&dummy, n).unwrap();
        assert!(phi_dummy[n - 1].abs() < 1e-12);
    }
}

#[test]
fn exact_shapley_rejects_excessive_n_without_panic() {
    for n in [21usize, 64, 128] {
        let err = exact_shapley(&[], n).unwrap_err();
        assert!(matches!(err, ScalepanError::BadCoalitionTable { .. }));
    }
}

#[test]
fn log_loss_rejects_invalid_eps_without_panic() {
    for eps in [0.0, -0.1, 0.5, 0.8, f64::NAN, f64::INFINITY] {
        let err = log_loss(&[0.5], &[1.0], eps).unwrap_err();
        assert!(
            matches!(err, ScalepanError::InvalidProbability(_)),
            "expected InvalidProbability for eps={eps}, got {err:?}"
        );
    }
    assert!(brier_loss(&[0.5], &[1.0]).is_ok());
}

#[test]
fn ece_rejects_non_binary_and_nan_outcomes() {
    for bad_y in [0.5, 2.0, -1.0, f64::NAN, f64::INFINITY] {
        let err = expected_calibration_error(&[0.5], &[bad_y], 10).unwrap_err();
        assert!(
            matches!(err, ScalepanError::InvalidProbability(_)),
            "expected InvalidProbability for y={bad_y}, got {err:?}"
        );
    }
}

#[test]
fn paired_summary_exact_stats_and_errors() {
    let summary = paired_summary(&[10.0, 12.0, 9.0, 15.0], &[8.0, 10.0, 11.0, 11.0]).unwrap();
    // deltas = [2.0, 2.0, -2.0, 4.0] -> sorted [-2.0, 2.0, 2.0, 4.0]
    assert_eq!(summary.n, 4);
    assert!((summary.mean_delta - 1.5).abs() < 1e-12);
    assert!((summary.median_delta - 2.0).abs() < 1e-12);
    assert!((summary.worst_delta - (-2.0)).abs() < 1e-12);
    assert!((summary.win_share - 0.75).abs() < 1e-12);

    assert!(matches!(
        paired_summary(&[1.0], &[1.0, 2.0]),
        Err(ScalepanError::LengthMismatch { left: 1, right: 2 })
    ));
    assert!(matches!(
        paired_summary(&[], &[]),
        Err(ScalepanError::EmptyInput("paired_summary"))
    ));
}
