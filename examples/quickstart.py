"""Quickstart: score two forecasters and attribute a tiny game."""

from scalepan import brier_loss, exact_shapley, u01

assert 0.0 <= u01(20261129) < 1.0

outcomes = [1.0, 0.0, 1.0, 1.0]
a = [0.9, 0.2, 0.8, 0.7]
b = [0.6, 0.4, 0.6, 0.6]
la = brier_loss(a, outcomes)
lb = brier_loss(b, outcomes)
assert la < lb
print(f"brier A={la:.4f} B={lb:.4f}")

phi = exact_shapley([0.0, 3.0, 3.0, 10.0], 2)
print(f"shapley = {phi}")
assert abs(sum(phi) - 10.0) < 1e-12
