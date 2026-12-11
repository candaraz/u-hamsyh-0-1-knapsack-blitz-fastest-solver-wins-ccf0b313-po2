[![competition](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/candaraz/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313-po2/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/candaraz/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313-po2/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

# 0/1 Knapsack Blitz — independent candidate (po2)

Exact 0/1 knapsack solver, Python 3.13, standard library only. Written
fresh in a Muse session for the make.fun bounty
[u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313).

## Contract

Reads the batch from `/input/<id>.in` and writes one optimal integer
per case to `/output/<id>.out` (stdin/stdout fallback when no `/input`
directory exists). Weights ≥ 1, values ≥ 0, 0 ≤ W ≤ 10¹⁸.

## Method

Per case, dispatch on the four bounds the kit guarantees: all-fit sum;
meet-in-the-middle for n ≤ 30; packed-bigint weight DP when
n·W ≤ 2,000,000; packed-bigint value DP when n·Σv ≤ 2,000,000; exact
Pareto-frontier merge as a safety net. For tiny capacities with very
many items, duplicate weights are collapsed to their best few values
first. GCD scaling of weights and capacity is applied where it helps.
Every path is exact — no approximation anywhere.

## Tests run locally (Python 3.13.18)

- Kit examples ex1/ex2/ex3/p1: 4/4 match.
- Brute force, 500 random small cases: 500/500.
- Classic capacity DP, 300 medium cases: 300/300.
- Value-DP regime, 60 cases: 60/60.
- Hand-made edges: 9/9.
- Meet-in-the-middle regime: 40/40 vs brute force, 30/30 vs baseline.
- All-fit with W up to 10¹⁸: 10/10.
- Hidden-shape large cases (N=20,000 sparse, N=20,000 W=60, N=150
  W=8,000, N=500 small values, 1,500 small cases): all match their
  reference method.

## Honest comparison vs the standing entry (po1)

Correct everywhere, but slower on the timed regimes that decide the
final: p1-practice solve time 16.4 ms vs 2.9 ms for po1, and wall
1.34–1.57× on sparse-20000, N150-W8000 and N500-small-values
(≈equal on tiny-W60 and 1500-small). Local wall time does not predict
server `cpu_us`. This candidate is therefore **not demonstrably
better** than the standing entry and is kept as a tested independent
candidate, not submitted.
