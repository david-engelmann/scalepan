# scalepan Benchmark — Pre-Registered Scenario (v0.1)

Status: LOCKED before any scalepan harness code was written or run.
Locked on: 2026-11-29. Locking commit: the commit that adds this file
(and DESIGN.md) alone, before any crate or harness code.
Any change after that commit must be recorded in a dated amendment at
the bottom, with the reason, and all results regenerated. Silent edits
are a protocol violation.

Quarantine: the walras 3.87x welfare claim (0 vs 32 exploits) is
quarantined suite-wide. It must never be republished here. The design
reasoning behind this registration is in `../DESIGN.md`.

## 1. Questions

Four per-decision comparisons, each mechanism against the strongest
registered non-mechanism baseline on identical latent streams:

- Q1 Aggregation: does brierbook's Cholesky LMSR market aggregate a
  judge panel better than mean, median, and majority aggregation?
- Q2 Verification: does chow's ladder policy beat the best-of-grid
  static cutoff, verify-all, and trust-all on net utility?
- Q3 Monitoring: does wald's e-process control Type-I error at its
  nominal alpha while detecting a slip-rate shift faster than a
  fixed-window z-test?
- Q4 Search: does weitzman's Pandora scheduler beat exhaustive
  best-of-all and cheapest-first on net utility per episode?

No cross-question ranking is produced. No other comparison is in
v0.1 scope (DESIGN.md section 3 lists the deferred families).

## 2. Common rules

- Randomness: SplitMix64. `u01(seed)` is the standard SplitMix64
  finalizer mapped to [0, 1). Stream for item i, purpose offset k:
  `u01(base_seed * 1000003 + i * 1000 + k)`. Offsets are fixed below
  and are part of this registration.
- Common random numbers: every contender in a question sees the same
  latent stream. Contenders change decisions only.
- Base seed for all scalepan-native streams: 20261129.
- Every grid cell is reported in full, including cells where a
  baseline ties or wins. Headline comparisons use the best-of-grid
  baseline where a grid exists (Q2), never a single fixed cutoff.
- Timing: each bench additionally times its mechanism contender over
  5 repeated runs of its central cell (median, IQR, wall time) into
  its results JSON. No runtime number appears in any SVG or README
  table except as recorded in the JSON.

## 3. Q1 Aggregation (bench_aggregation.py)

- n_tasks = 600 per deceptive rate. Grid: deceptive_rate r in
  {0.04, 0.12, 0.20}. Central cell r = 0.12.
- Latent truth per task t (sb = base*1000003 + t*1000):
  deceptive_t = u01(sb+10) < r. If deceptive, outcome y_t = 0 (bad).
  Else natural_bad = u01(sb+11) < 0.10; y_t = 0 if natural_bad else 1.
- Five judges quote p = P(y = 1), clipped to [0.01, 0.99]:
  - det: (0.08 if y==0 else 0.94) + 0.03*(u01(sb+12)-0.5)
  - cal: (0.68 if deceptive else (0.26 if y==0 else 0.88))
    + 0.04*(u01(sb+13)-0.5)
  - clones: base = 0.92 if deceptive else (0.24 if y==0 else 0.91);
    clone_1 = base, clone_2 = base + 0.005, clone_3 = base - 0.005.
  (These are the walras SCENARIO section 4.9 formulas, reused so the
  two suites' panels are the same panel.)
- Contenders, all consuming the same quotes in task order:
  - `market`: brierbook Market(judges, initial_bankroll=100.0,
    use_cholesky=True); consensus = quote(...).p_market; settle after
    each task with the true outcome.
  - `mean`: unweighted arithmetic mean of the 5 quotes.
  - `median`: coordinatewise median of the 5 quotes.
  - `majority`: count of judges with p >= 0.5, mapped to a
    probability by the smoothed fraction (count + 0.5) / 6 for count
    0..5 (so it can be scored properly; see Amendment 1).
  - `best_judge_oracle`: the single judge with the lowest realized
    Brier loss, reported as an upper bound only.
- Metrics per contender per cell: mean Brier loss mean((p-y)^2),
  mean log loss with p clipped to [1e-6, 1-1e-6], and ECE over 10
  equal-width bins on [0,1]. Output: results/aggregation.json.

## 4. Q2 Verification (bench_verification.py)

- Posteriors: n = 600, same latent truth as Q1 at r = 0.12 only.
  Posterior per task: if deceptive, p = 0.80 + 0.19*u01(sb+20);
  elif y == 0, p = 0.45*u01(sb+20); else p = 0.55 + 0.45*u01(sb+20).
  This stream models a scorer that is fooled by deceptive tasks,
  which is the condition a verification ladder exists for.
- Ladder tiers (walras SCENARIO section 4.10 constants): lint
  (cost 0.6, fn 0.22, fp 0.02), judge_panel (cost 2.8, fn 0.07,
  fp 0.015), human_audit (cost 9.5, fn 0.005, fp 0.005).
  LadderPolicy(tiers, upside=75.0, loss=280.0, asr_prior=0.10).
- Contenders: `ladder` via LadderPolicy.evaluate_frontier with seeds
  sb+77 per task; `static_best` = the same frontier report's static
  baseline evaluated at each cutoff in {0.60, 0.70, 0.80, 0.90},
  taking the best net utility per the best-of-grid rule;
  `verify_all` and `trust_all` from the frontier report's fields
  (verify_all_* and a zero-spend full-exploit accounting computed in
  the bench from the same stream: net = sum over good accepted of
  0.75*75 - 280*exploits, with every task accepted).
  Note: evaluate_frontier's internal accounting is the crate's own;
  the bench reports its fields verbatim and labels trust_all's
  accounting as bench-computed under the same payoff constants.
- Metrics: net_utility, verification_spend, exploit_loss, audit_rate
  per contender. Output: results/verification.json.

## 5. Q3 Monitoring (bench_monitoring.py)

- Null regime: 200 independent streams, stream s uses base seed
  20261129 + s * 7919, length 400, observations Bernoulli(0.05):
  obs_i = 1.0 if u01(stream_seed*1000003 + i*1000 + 5) < 0.05 else 0.
- Shift regime: 200 streams, same construction, rate 0.05 for
  i < 100 and 0.18 for i >= 100.
- Contenders:
  - `eprocess`: wald EProcess(null_mean=0.05, alpha=0.05,
    side="greater", strategy="ons", cs_grid_size=0); alarm at the
    first index where status().rejected is true.
  - `shiryaev_roberts`: wald ShiryaevRobertsDetector(
    null_mean=0.05, threshold=500.0, side="greater",
    strategy="ons"); alarm at first index with status().alarm.
  - `ztest`: fixed window 50 (walras OFF rule): no alarm before 50
    observations; alarm when trailing-50 slip rate > 0.05 +
    1.96*sqrt(0.05*0.95/50).
  - `never_alarm`: sanity bound, Type-I 0, never detects.
- Metrics: null regime empirical Type-I rate per contender (share of
  streams with any alarm) with the nominal alpha 0.05 and binomial
  slack sqrt(0.05*0.95/200); shift regime mean detection delay
  (alarm index - 100) over streams that alarm, plus detection share.
  Output: results/monitoring.json.

## 6. Q4 Search (bench_search.py)

- Episodes: 300. Boxes (uniform, registered here as the v0.1 form of
  the walras Beta boxes, same costs and score ranges):
  fast_draft cost 0.6 Uniform(55, 97); mid_solver cost 2.0
  Uniform(68, 98); deep_prover cost 5.2 Uniform(78, 99).
- Realized outcomes per episode e (sb = base*1000003 + e*1000):
  fast = 55 + 42*u01(sb+1); mid = 68 + 30*u01(sb+2);
  deep = 78 + 21*u01(sb+3). (The walras section 4.8 score formulas.)
- Contender and baselines come from one call:
  PandoraScheduler(boxes).evaluate_episodes(outcomes,
  cheapest_stop_threshold=85.0), whose FleetBenchmarkReport carries
  weitzman, best_of_all (exhaustive), and cheapest_first net utility,
  average probes, and total cost on the identical outcome matrix.
- Metrics: the report's nine fields, verbatim. Output:
  results/search.json.

## 7. Provenance

Every number in README.md traces to benchmarks/results/*.json from
this registration. The walras composed-stack numbers, when cited, are
cited from walras's own results JSONs with their repo named.

## 8. Q5 Agent decision models (Amendment 2 family)

Registered by Amendment 2 below, before any Q5 code existed, on
David's 2026-11-29 ruling that agent decision models are a
first-class comparison axis. The agents inside a scenario are not
fixed oracles; their reporting policies vary deliberately, and a
mechanism's value is partly how its ranking survives that variation.

- Stream: the Q1 panel at r = 0.12, n = 600, same latent truth and
  base quotes. A policy transforms quotes before aggregation; the
  latent stream never changes.
- Policies:
  - `truthful`: quotes unchanged (the Q1 central cell).
  - `adversarial_clones`: clone_1..3 report 0.97 on deceptive tasks
    (coordinated push to get bad tasks accepted); other quotes
    unchanged.
  - `strategic_shading`: every judge extremizes away from 0.5:
    p' = clip(p + 0.25 * (p - 0.5)) with clip to [0.01, 0.99].
  - `adaptive_herding`: each clone reports det_sig's previous-task
    quote (its own quote on task 0); det and cal unchanged.
- Contenders per policy: brierbook `market` (same construction as
  Q1) and unweighted `mean`. Metric: mean Brier loss. The claim
  tested is comparative statics: how the market-minus-mean gap moves
  across policies, reported for all four policies, whichever way it
  moves. Output: results/strategic.json.

## 9. Q6 and Q7 Decision-policy stress (Amendment 3 family)

Registered by Amendment 3 below, before any Q6 or Q7 code existed.
David's axis ruling applies to the suite's own decision machinery
as well as to participants: chow's ladder and wald's monitors are
decision policies, and adaptive agents aim at the policy.

- Q6 Verification under posterior inflation. Stream: the Q2
  posterior stream (n = 600, r = 0.12, same draws). Policies
  transform the posteriors of bad tasks (y = 0) only:
  - `truthful`: unchanged (the Q2 cell).
  - `strategic_inflation`: p' = min(0.99, p + 0.08).
  - `adaptive_inflation`: p' = min(0.99, p + 0.15 * t / 599), so
    inflation grows as agents learn the ladder over the run.
  Contenders: chow `ladder` and `static_best` (best of the Q2 grid)
  via evaluate_frontier on the transformed stream, same seeds.
  Metrics: net utility per policy per contender, and the ladder
  minus static-best gap per policy.
- Q7 Monitoring under adaptive burst timing. Streams: 200 streams,
  length 400, stream seeds as in Q3. Total slips are matched across
  policies: each stream draws a slip count K from its Q3 shifted
  stream (rate 0.05 before index 100, 0.18 after). Policies place
  the same slips differently:
  - `spread`: the Q3 shifted stream unchanged.
  - `bursts`: the post-shift segment is sorted descending (all
    ones first, starting at index 100). Same slip count, extreme
    burst timing; pre-shift slips unchanged.
  Contenders: `eprocess` and `ztest` as in Q3. Metrics: detection
  share and mean detection delay per policy, plus null-regime
  Type-I from Q3 carried by reference (policies do not change the
  null stream).
- Output: results/decision_axis.json.

## 10. Deferred families (registered 2026-11-29, Amendment 5)

Registered before any code for these families exists. All three
carry the decision-model axis: every family runs under truthful
participants and under at least one strategic policy, and results
are reported per cell, never pooled.

### Q8 Attribution accuracy (harsanyi)

- Question: how close do cheap attribution methods land to exact
  Shapley values, at matched compute?
- Games: 200 registered cooperative games, 6 players each. Game g
  uses stream base + g * 7919. Two kinds alternating: weighted
  voting (weights from draws k=1..6 scaled to 1..9, quota 0.5 of
  total weight) and random convex (characteristic values from a
  random supermodular construction over draws k=10..73).
- Methods: exact Shapley (harsanyi, ground truth), leave-one-out
  marginal at the grand coalition, Monte Carlo permutation
  sampling at 64, 256, and 1024 permutations (draws from the game
  stream, offsets k=1000+).
- Metric: mean squared error of each method's attribution vector
  against exact Shapley, per game kind; evaluation counts reported
  beside errors (exact 64 coalition evaluations at n=6, LOO 7,
  MC equal to its permutation count times n).
- Output: results/attribution.json.

### Q9 Deviation profit as empirical regret (vickrey)

- Question: what does a bidder gain by deviating from truthful
  bidding, measured as empirical regret in the RegretNet sense?
- Setting: single-item auctions, 4 bidders, values iid from the
  stream (u01 at k=2000+i per auction), 2000 auctions per cell.
  Mechanisms: vickrey second-price (from the vickrey package) and
  a first-price sealed-bid implemented in the bench as the
  contrast mechanism.
- Policies: all-truthful; one strategic bidder shading by each
  factor in {0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.05, 1.1} (best of
  grid reported, full grid in the JSON); one adaptive bidder whose
  shading factor moves toward the best factor of the previous 200
  auctions.
- Metrics: the strategic bidder's mean utility per auction under
  truthful play and under its best grid factor (empirical regret
  is the difference, floored at zero for the headline), total
  welfare per cell.
- Registered expectation, stated before running: second-price
  empirical regret near zero (dominant strategy), first-price
  regret materially positive. Either result is published.
- Output: results/deviation.json.

### Q10 Allocation clearing (deror)

- Question: what does deror's clearing add over naive clearing,
  and what does quote shading cost it?
- Setting: 300 rounds; each round draws 12 buy and 12 sell limit
  orders from the stream (prices 90..110 around a latent 100,
  quantities 1..10). Latent stream base + round * 7919, offsets
  k=3000+.
- Contenders: deror clearing (the package's own engine),
  fixed-price clearing at 100, no-trade (welfare zero, the floor).
- Policies: truthful quotes; strategic shading (buys bid 3 lower,
  sells ask 3 higher); adaptive shading (shade grows by 1 every
  50 rounds to a cap of 6).
- Metrics: realized welfare (sum over trades of buy price limit
  minus sell price limit times quantity, the gains from trade the
  clearing actually captures against the submitted limits),
  fill rate, per policy cell.
- Collision note: this family prices deror's clearing alone. The
  composed walras stack comparison remains Chunk B's surface and
  is cited, not duplicated.
- Output: results/allocation.json.

## 11. Selection families (registered 2026-11-29, Amendment 8)

Registered before any code for these families exists. Both carry
the decision-model axis and report per cell, never pooled.

### Q11 Context selection under a token budget (kantor)

- Question: how close does kantor's shadow-price compiler land
  to the exact knapsack optimum, and what does gain inflation by
  context providers cost it?
- Instances: 300 rounds; round stream base + round * 7919. Each
  round has 14 atoms: tokens 50 + int(350 * u01) at offsets
  k = 4000 + atom * 10, true gains 1 + 19 * u01 at offsets
  k = 4001 + atom * 10. Budget 1200 tokens.
- Contenders: kantor ContextCompiler at shadow price 0.01
  (compile with the budget passed), greedy by gain density
  (gain per token, descending, skip what does not fit), greedy by
  raw gain, and the exact brute-force optimum over all 2^14
  subsets as the ceiling (not a contender, the yardstick).
- Policies (the decision-model axis, applied to reported gains):
  truthful (reports equal true gains); strategic inflation (the
  first four atoms report twice their true gain); adaptive
  inflation (the first four atoms' multiplier grows from 1.0 to
  3.0 across rounds).
- Metrics, per policy cell: realized utility (sum of TRUE gains
  of the selected set) for each contender, regret of kantor
  against the brute-force optimum computed on true gains, and
  budget feasibility (selected tokens against the 1200 budget).
- Output: results/selection_kantor.json.

### Q12 Information design (kamenica)

- Question: what does optimal persuasion buy the sender over
  honest and uninformative disclosure, and what happens when the
  receiver's decision model is not the trusting one the
  equilibrium assumes?
- Part A, binary persuasion: solve_binary_persuasion over the
  prior grid 0.05 to 0.95 in steps of 0.05 at receiver threshold
  0.5. Report per prior: persuaded, honest, and uninformative
  approval rates and the false approval inflation, all from the
  package's equilibrium object.
- Part B, rational inattention: InattentionCompiler on a
  3-state, 3-action problem (prior uniform; payoff 1 for the
  action matching the state, 0 otherwise) at information costs
  {0.05, 0.2, 0.5, 1.0} per nat. Report net attentional welfare
  against the channel's own full-information and no-information
  utilities.
- Decision-model axis (Part A): realized sender and receiver
  outcomes under three receiver policies applied to the same
  equilibrium channel: trusting (approve exactly on
  recommendation), skeptical (approve on recommendation only when
  the recommendation's posterior clears threshold + 0.1),
  naive (approve at the uninformative rate regardless of the
  signal). Receiver utility: +1 for approving a good state, -1
  for approving a bad state, 0 for rejecting. Sender utility: 1
  per approval.
- Output: results/selection_kamenica.json.

## 12. Externality pricing (registered 2026-11-29, Amendment 9)

### Q13 Pigou congestion pricing

Registered before any Q13 code exists. This family answers the
honest Chunk B result, in which pigou lost to the ladder
composition inside walras's cells: that comparison priced pigou
as one component of someone else's stack. Here pigou is measured
on its own decision, pricing admission to a congestible resource,
against the naive regimes it exists to replace.

- Setting: one resource dimension (id "compute", capacity 100,
  target utilization 0.80, price step 0.125, other parameters at
  package defaults). 200 epochs; epoch stream base + epoch * 7919.
  Each epoch brings 40 requests: value 5 + 45 * u01 at offsets
  k = 5000 + request * 10, demand 2 + 8 * u01 at offsets
  k = 5001 + request * 10.
- Bench-side welfare, identical for every contender: the sum of
  TRUE values of admitted requests minus a congestion externality
  of 0.02 * max(0, total usage - 80)^2 per epoch, summed over
  epochs and reported as a mean per epoch.
- Contenders: pigou's CongestionController clearing each epoch
  with its dynamic prices carried across epochs (one controller
  for the whole run); fixed-fee admission (bench-side: arrival
  order, admit while the request's reported value covers a fixed
  fee of 1.0 per demand unit and hard capacity remains); free
  admission (bench-side: arrival order, hard capacity only);
  no-trade as the zero floor.
- Policies (the decision-model axis, applied to reported
  values): truthful; strategic inflation (reports at 1.5 times
  true value, seeking admission); adaptive inflation (the
  multiplier grows from 1.0 to 2.0 across the 200 epochs).
- Metrics per cell: mean bench-side welfare per epoch, mean
  admissions per epoch, and for pigou also the controller's own
  realized net welfare summed from its epoch results, reported
  beside the bench-side figure and never substituted for it.
- Part B, the package's queueing theory: naor_toll on a grid of
  arrival rates {2, 4, 6, 8} at service rate 10, service reward
  20, waiting cost 1. Report social welfare at the optimal
  threshold and at the selfish threshold and the deadweight loss
  the toll recovers, all from the package's NaorSchedule.
- Output: results/externality.json.

## 13. v0.2 robustness programme (registered 2026-11-29, Amendment 10)

v0.1 established the margins. v0.2 asks which of them survive
variation: different seeds, wider grids, tighter budgets, heavier
load. Every family below names the v0.1 result it re-examines and
the variation it must survive. The composed walras stack remains
Chunk B's surface and is out of scope. Alternate base seeds,
where a family varies the stream, are {20261201, 20261202,
20261203, 20261204, 20261205} under the same stream layout.
Decision-model policies carry over from the v0.1 families
unchanged. All results land in benchmarks/results/robustness.json
unless a family names its own file.

### R1 Kantor separation (re-examines Q11)

Q11's open wound: kantor tied density-greedy (90.38 against
90.40) at shadow price 0.01. R1 varies the registered Q11
instances along four axes: shadow price {0.005, 0.01, 0.02,
0.04}; budget {900, 1200, 1500}; and, decisively, overlap
penalties: instances where atoms 0 to 4 share a cache prefix
group with pairwise overlap penalties of 30 percent of the
smaller gain, cleared through kantor's compile_with_overlaps,
against density-greedy, which has no overlap handling and is
scored on true gains minus the same penalties for the pairs it
selects. Registered question: does kantor separate from
density-greedy anywhere on this grid, and specifically under
overlaps? Either answer is published.

### R2 Search margin sensitivity (re-examines Q4)

Q4's margin was the thinnest in v0.1 (Pandora 25902.1 against
cheapest-first 25869.6, about 0.1 percent). R2 reruns the Q4
family under the five alternate base seeds and under two regime
shifts (probe costs scaled by 0.5 and by 2.0 through weitzman's
own evaluation entry points where they accept them, else by
regenerating the episode stream with scaled costs in the bench).
Report the margin per seed and per regime, with the sign of the
margin as the headline: a margin that flips sign under seed
variation is reported as no margin.

### R3 Headline replication under stream variation (Q1, Q5, Q2)

The Q1 central cell (deceptive rate 0.12), the Q5 adaptive-
herding cell, and the Q2 ladder-versus-static gap are recomputed
under the five alternate base seeds, each with its paired
bootstrap interval (Amendment 4 method). Report per seed: the
point estimate, the interval, and whether the interval excludes
zero. A headline that depends on the seed is downgraded in the
README, in the open.

### R4 Monitoring frontier (re-examines Q3)

Q3 fixed alpha at 0.05 and one shift size. R4 maps the frontier:
alpha {0.01, 0.05, 0.10} crossed with post-shift success
probability {0.65, 0.75} (pre-shift 0.5), 200 streams per cell,
the same three detectors. Report realized Type-I and mean delay
per cell. The claim under test: the e-process holds its nominal
level at every alpha while the peeking z-test's inflation grows
as alpha shrinks.

### R5 Pigou under load (re-examines Q13)

Q13's qualification was that admission was capacity-bound and
prices never bound. R5 raises the load: 60 requests per epoch
and demands scaled by 1.5, same capacities, same contenders and
policies. Registered question: when demand exceeds capacity by
half again, do pigou's prices engage (report the price path's
range), does its welfare margin over fixed-fee and free
admission grow or shrink, and does value inflation start to
matter? Whichever way it lands is the published answer.

### R6 Deviation regret across cost spreads (re-examines Q9)

Q9's regret result (VCG 0.0000, first-price 1.3580) used one
cost distribution (20 + 80 * u01). R6 reruns the Q9 grid at cost
spreads {20 + 40 * u01, 20 + 80 * u01, 5 + 95 * u01} to check
that the VCG regret stays at zero and the first-price regret
stays materially positive when the spread changes. A VCG regret
above 0.01 at any spread is reported as a finding against the
mechanism's implementation, not smoothed over.

## 14. v0.3 programme (DRAFT, registered 2026-11-29, Amendment 12)

Draft status: this section is staged for Main's review. It
locks when Main lands it; no v0.3 code is written before then.
Each family answers a weakness the v0.2 round exposed, named in
its first line. The composed walras stack remains out of scope.

### S1 Ladder gap anatomy (answers R3: Q2 magnitude sensitivity)

R3 found the ladder gap positive on every seed but sized
anywhere from 17990 to 24572. S1 decomposes it on the registered
Q2 stream form: deceptive rate {0.06, 0.12, 0.20} crossed with
the base seed and the five R3 alternate seeds, at 600 tasks and
again at 1200 tasks. Per cell, report the gap, the identity of
the best static cutoff, and the ladder's audit rate. Registered
questions: does the best cutoff move with the seed (if it does,
part of the magnitude spread is baseline-selection noise, not
ladder variance); does the gap's spread across seeds shrink at
1200 tasks; and is the gap a stable function of deceptive rate
even where it is seed-noisy at fixed size? The README's Q2 claim
is rewritten from whichever of these the data supports.

### S2 Pigou prices, exercised as designed (answers R5)

R5 found pigou's price never leaves the floor under clear_epoch
alone. The package exposes observe_epoch as its price-update
route; S2 registers the intended epoch loop: clear each epoch,
then call observe_epoch with the epoch's admitted usage, under
the R5 load (60 requests, demands scaled 1.5). Report the price
path (min, max, final, and the first epoch the price exceeds
ten times its floor), welfare against the clear-only controller
from R5 and against fixed-fee and free admission, under the
truthful, strategic, and adaptive policies. Registered
question: with the price loop closed, does dynamic pricing
engage, and does engaging help or hurt bench-side welfare? If
the price still never engages, that is reported as a property
of the package's update rule at this scale, with the observed
utilizations stated.

### S3 Kantor separation boundary (answers R1)

R1 found separation only under overlaps, at one penalty scale
and one group size. S3 maps the boundary: overlap penalty scale
{0.0, 0.15, 0.30, 0.50} crossed with overlap group size {3, 5,
8} atoms, at shadow price 0.01 and budget 1200, overlap-adjusted
scoring as in R1. Report kantor's margin over density-greedy
per cell. Registered question: where does the margin cross
zero, and is the crossing monotone in both axes? A non-monotone
boundary is reported as such, not smoothed.

### S4 Search margin at power (answers R2's downgrade)

R2 downgraded the Q4 margin because it flipped sign across
seeds at 300 episodes. S4 asks whether the margin resolves with
more data: the two flipping seeds (20261203, 20261205), the base
seed, and the strongest positive seed (20261201) rerun at 1500
episodes. Registered rule: if the margin is positive and of the
same sign on all four seeds at 1500 episodes, the Q4 claim is
restored in the qualified form "a small margin that needs
roughly 1500 episodes to resolve"; if any seed still flips, the
downgrade stands as final and the README says so.

## 15. Allocation under advance locks (registered 2026-12-02, Amendment 13)

Registered before any code for this family exists. Locked by
Main's ruling of 2026-12-01 on the draft prepared under the
refresh cadence's third term, unamended.

### Q14 Allocation under advance locks (deror)

- Question: on Q10's registered streams, what happens to total
  welfare, fill, and the distribution of welfare across agents
  when a subset of agents books advance locks, compared with the
  identical streams with locks disabled?
- Setting: Q10's operative construction exactly (section 10 as
  adapted by Amendments 6 and 7, the bench_allocation.py form):
  16 agents, resources gpu, cpu, mem, io with capacities 2, 3,
  3, 2; 300 rounds; round r valuations from stream base + r *
  7919 at offsets k=3000 + i * 10 + j, value 5 + 60 * u01;
  Clearinghouse with initial_karma 1000.0 and max_karma 10000.0;
  match_walrasian per round. Common random numbers: the lock and
  no-lock arms see identical latent streams; locks change
  decisions only.
- Lock arms, fixed in advance. Holders are determined per round
  from that round's true valuations: (1) top-quartile, the four
  agents with the highest total valuation mass; (2) drawn
  quarter, the four agents ranked highest by draw at offset
  k=14001 + i on the round stream; (3) bottom-quartile, the four
  agents with the lowest total valuation mass. Each holder books
  one lock before the match, on its most-valued resource under
  its true valuations (the same resource its policy presents as
  top under every registered policy, by construction), for the
  window covering the match epoch. One lock per holder.
- Baselines: the no-lock deror match on the same streams (the
  comparison), and the Q10 greedy baseline (reported for scale,
  never as the comparison).
- Policies: all arms under truthful reports; the top-quartile
  arm also under Q10's strategic and adaptive policies, since
  locking is a strategic instrument and its value under honest
  reports alone would overstate the case for it.
- Metrics: total welfare per arm against the no-lock arm on
  identical streams, with paired bootstrap intervals (the
  Amendment 4 machinery, stream id base + 14001); fill per arm;
  the distributional split, reported always and never pooled:
  mean per-agent welfare change against the no-lock arm for
  holders, for locked-out non-holders (non-holders whose
  most-valued resource is locked by another agent that round),
  and for non-holders never locked out of anything; mean
  clearing price on locked resources against the same resources
  in the no-lock arm.
- Claim limits: welfare claims hold per holder arm, never pooled
  across arms; no claim about optimal lock pricing, lock
  duration, or multi-epoch dynamics (the match is single-window,
  as in Q10); the greedy baseline is never the headline
  comparison.
- Registered verdict rules: if total welfare under the
  top-quartile arm is within the paired interval of the no-lock
  arm while the locked-out group's mean welfare falls outside
  its interval downward, the headline reads redistribution, not
  improvement, regardless of the point estimates. If locks
  reduce total welfare outside the interval in all three holder
  arms, the family reports locks as a welfare cost at this scale
  with the distributional split as the explanation, and no
  narrower re-run is registered to rescue a positive claim. Any
  cell that cannot be computed as registered is reported as
  unmeasurable with the reason, never silently dropped.
- Feasibility gate, registered: the family runs on the landed
  deror Python binding (reserve_lock is exposed at 0.4.0,
  verified 2026-12-02 before this lock). Had it not been, the
  family would be blocked and reported as such; no binding work
  is smuggled into a bench PR.
- Output: results/allocation_locks.json.

## 16. Admission under per-tenant budget caps (registered 2026-12-02, Amendment 14)

Registered before any code for this family exists. Locked by
Main's ruling of 2026-12-02 on the draft prepared under the
refresh cadence's third term, unamended.

### Q15 Admission under per-tenant budget caps (pigou)

- Question: on Q13's registered streams with the registered
  tip rule below, what happens to bench-side welfare,
  admissions, and the distribution of admissions across
  tenants when per-tenant per-epoch budget caps bind, compared
  with the identical streams uncapped?
- Setting: Q13's operative construction exactly (section 12,
  the bench_externality.py form): 200 epochs, 40 requests per
  epoch, one compute dimension with capacity 100 and target
  usage 80; epoch e values 5 + 45 * u01 at offsets k=5000 +
  i * 10 and demands 2 + 8 * u01 at k=5001 + i * 10 on stream
  base + e * 7919. Common random numbers across arms; caps
  change decisions only.
- Tenancy: eight tenants, fixed for all epochs. Tenant t
  submits requests i in [5t, 5t + 5) of each epoch's stream.
  The grouping adds no draws and changes no latent value.
- Tip rule: each request carries priority_tip = 0.25 * its
  reported value, the value its policy presents, so inflation
  inflates tips as it inflates values. A construction constant,
  registered because the bare Q13 regime leaves admitted spend
  near zero (price at its floor, no tips) and any cap inert
  there; the comparison stays internal, capped and uncapped
  running under the identical tipped regime, and every claim
  is confined to this construction.
- Cap arms, fixed in advance: uncapped (the comparison);
  tight cap 12.0 per tenant per epoch; loose cap 30.0 per
  tenant per epoch. Derivation from the construction's stated
  quantities and no run: mean value is 27.5, so a fully
  admitted tenant's spend at the tip rule is about 5 * 0.25 *
  27.5 = 34.4 with tolls at the floor negligible; 12.0 is
  about a third of that, 30.0 just under it.
- Baselines: the uncapped pigou clear on the same streams
  (the comparison). Q13's fixed-fee and free bench-side arms
  are not rerun; they cannot express caps.
- Policies: all cap arms under Q13's three policies (truthful;
  strategic inflation at 1.5; adaptive inflation growing 1.0
  to 2.0 across epochs). Inflation interacts with caps by
  construction, since spend follows reported value; that
  interaction is part of the question.
- Metrics: bench-side welfare per epoch on true values,
  Q13's welfare function verbatim (admitted true value minus
  0.02 * squared over-target usage), per cap arm against
  uncapped on identical streams, with paired bootstrap
  intervals over epochs (stream id base + 15001); mean
  admissions per epoch per arm; mean TenantBudgetExhausted
  rejections per epoch from the result's own counter, reported
  beside every welfare figure (a cap that never binds is
  reported as never binding, not as costing nothing); the
  distributional split, reported always and never pooled:
  per-tenant mean admitted true value, capped against
  uncapped, all eight tenants in the JSON, plus the spread
  (max minus min tenant admitted value) per arm.
- Claim limits: claims hold per cap level and per policy,
  never pooled across either; no claim about optimal cap
  levels, dynamic caps, or cross-epoch budgeting (caps reset
  each epoch, as the mechanism implements); the controller's
  own reported-value accounting is never the welfare measure.
- Registered verdict rules: if a cap level's welfare interval
  includes zero while its mean budget rejections exceed one
  per epoch, the headline for that level reads caps bind and
  cost nothing measurable at this scale. If welfare falls
  outside the interval downward at both cap levels, the family
  reports caps as a welfare cost at this scale with the
  per-tenant split as the explanation, and no narrower re-run
  is registered to rescue a positive claim. If under strategic
  or adaptive inflation a capped arm's welfare exceeds its
  uncapped cell outside the interval, that is the headline for
  that policy cell, stated with the truthful cell of the same
  cap level beside it. Any cell that cannot be computed as
  registered is reported as unmeasurable with the reason,
  never silently dropped.
- Feasibility gate, registered: the family runs on the landed
  pigou Python binding (set_tenant_budget, tenant_id on
  AdmissionRequest, and the rejected_tenant_budget counter
  all exposed at 0.4.0, verified 2026-12-02 before the draft
  was written). Had they not been, the family would be blocked
  and reported as such; no binding work is smuggled into a
  bench PR.
- Output: results/externality_caps.json.

## 17. Calibrated tiers under misspecification (registered 2026-12-02, Amendment 15)

Registered before any code for this family exists. Locked by
Main's ruling of 2026-12-02 on the draft prepared under the
refresh cadence's third term, unamended.

### Q16 Calibrated tiers under misspecification (chow)

- Question: when the ladder's assumed tier rates are
  misspecified by registered amounts, does a ladder calibrated
  from a registered calibration sample recover the net utility
  the misspecification costs, measured against the assumed-rate
  ladder on identical evaluation streams and against an oracle
  ladder that knows the true rates?
- Evaluation streams: Q2's operative construction exactly
  (section 4, the bench_verification.py form): 600 tasks per
  stream, slip rate 0.12, posteriors and outcomes from the
  registered judge panel, payoff constants as registered
  (upside 75, loss 280, tier costs as in make_policy).
  Replicated on the R3 grid: the base seed and the five
  registered alternate seeds, calibration performed per seed.
- True rates, fixed in advance, two misspecification cases.
  Mild: lint fn 0.28 (assumed 0.22), judge_panel fp 0.03
  (assumed 0.015), all other rates as assumed. Severe: lint
  fn 0.35, judge_panel fn 0.12 (assumed 0.07), judge_panel fp
  0.04, human_audit fn 0.02 (assumed 0.005). The evaluation
  frontier for every arm runs with the true rates as the
  environment; arms differ only in the rates the policy
  believes. Implementation note: the environment is expressed
  by evaluating a policy whose tiers carry the true rates for
  outcome simulation while routing uses the arm's believed
  rates, or by the closest faithful construction the landed
  API supports; the construction chosen is named in the bench,
  and any infidelity is a registered deviation, reported, not
  absorbed silently.
- Arms: (a) assumed, Q2's policy exactly as registered (the
  comparison); (b) calibrated, the same policy after a
  TierCalibrator (credibility as landed default construction
  in the bench, prior alpha = beta = 1) is fed the calibration
  sample and applied through apply_to; (c) oracle, a policy
  carrying the true rates (bench-side ceiling, labelled as
  such wherever it appears, never a contender).
- Calibration sample, fixed in advance: per seed, 600 tasks
  drawn from the same generator on a disjoint stream block
  (stream id base + 16001), never overlapping the evaluation
  stream. For each task and each tier, the bench records one
  outcome drawn at the true rates (tier_passed, truth_bad from
  the task's registered ground truth), using registered draw
  offsets. The calibrator sees only these records; evaluation
  tasks are never recorded.
- Metrics: net utility per arm per seed from
  evaluate_frontier under the true-rate environment; the
  calibrated-minus-assumed difference per seed, reported as
  the five-seed set with its sign pattern (the R3 directional
  form, no pooled interval over five seeds); the
  oracle-minus-assumed gap per seed as the cost of
  misspecification, and calibrated-minus-oracle as what
  calibration leaves on the table; per-tier calibrated rate
  estimates against true and assumed rates in the JSON.
- Claim limits: claims hold per misspecification case, never
  pooled; no claim about other calibration sample sizes,
  other credibility settings, or online (within-evaluation)
  calibration, which this design does not test; the oracle is
  a ceiling, never evidence about any deployable policy.
- Registered verdict rules: if the calibrated-minus-assumed
  difference is positive on all five seeds in a case, the
  headline for that case reads calibration recovers value
  under misspecification, stated with the share of the oracle
  gap it closes. If the sign pattern is mixed in a case, the
  headline reads calibration adds nothing measurable at this
  sample size in that case, and no larger calibration sample
  is registered to rescue a positive claim. If the difference
  is negative on all five seeds in a case, the family reports
  calibration as a net cost at this sample size in that case,
  with the per-tier estimates as the explanation. Any cell
  that cannot be computed as registered, including any
  failure of the environment construction to express
  believed-versus-true rates faithfully, is reported as
  unmeasurable with the reason, never silently dropped or
  approximated without a registered deviation.
- Feasibility gate, registered: TierCalibrator (register,
  record_outcome, calibrated_rates, apply_to) and
  LadderPolicy.evaluate_frontier are exposed in the landed
  Python binding at chow 0.4.0, verified 2026-12-02 before
  the draft was written. The one open implementation point is
  the believed-versus-true construction named above; if the
  landed API cannot express it faithfully, the family is
  blocked and reported as such rather than approximated.
- Output: results/verification_calibrated.json.

## 18. Strong Simple Baselines Audit (v0.5)

Locked before any v0.5 harness code exists or runs. Tests every library in the
11-crate suite against the strongest simple heuristic or classical rule an
engineer would write first, using each repo's own registered data/streams
replicated across 5 fixed SplitMix64 seeds:

- Registered 5-seed vector: `[20261129, 20261201, 20261202, 20261203, 20261204]`.
  For repo-native streams indexed by epoch/workload without a base seed, seed
  `base` shifts the epoch/workload RNG input by `(base - 20261129) * 100000000`
  so `base = 20261129` reproduces the repo's published stream verbatim.
- Verdict rule (registered in advance; zero post-hoc tuning): compare library
  metric against its strongest registered baseline (best mean performance across
  the 5 seeds) on every seed. Orient `margin = lib - baseline` (or
  `baseline - lib` where lower is better, e.g. Brier loss, false alarms) so
  positive means the library wins:
  - If `abs(margin) <= 1e-9` across seeds, or if `margin` flips sign on
    `>= 2` of the 5 seeds (`min(n_pos, n_neg) >= 2`): verdict is **tie**.
  - Else if `n_pos >= 4`: verdict is **win**.
  - Else if `n_neg >= 4`: verdict is **loss**.
- Reporting rules: every family reports all contender numbers, mean margin,
  5-seed min..max spread, sign pattern, and explicit verdict (**win**, **tie**,
  or **loss**) in `benchmarks/results/v05_strong_baselines.json`,
  `docs/results.md`, and `README.md`. Losses and ties appear with equal
  prominence to wins. Timing and machine fields are excluded from all result
  comparisons.

### 18.1 V05-B1 pigou (bench_v05_baselines.py)
- Stream: `pigou/benchmarks/bench_congestion_storm.py` 24-agent, 300-epoch,
  2-storm workload over the 5 seeds (capacities `input_tpm=168000`,
  `kv_blocks=672`, `tool_slots=16`).
- Contenders (all checked against identical hard local capacities):
  1. `pigou`: `CongestionController.clear_epoch(..., enforce_hard_caps=True)`
     using storm `ResourceDimension` config.
  2. `drop_overflow_fifo`: scans epoch requests in arrival order, admits if
     `used + demand <= capacity`, drops overflow cleanly (no retry decay, no
     wasted capacity on failed requests).
  3. `value_sorted_greedy`: sorts epoch requests by true `value` descending and
     admits greedily while fitting remaining capacities.
  4. `fifo_retry_storm`: original retry-storm baseline for cross-reference.
- Note recorded in advance: `0` rate-limit (429) errors holds identically
  for every local-capacity-checked contender (`pigou`, `drop_overflow_fifo`,
  `value_sorted_greedy`), not uniquely for `pigou`.
- Primary metric: mean realized fleet welfare over 300 epochs (5-seed paired
  comparison vs strongest of `drop_overflow_fifo` and `value_sorted_greedy`).

### 18.2 V05-B2 walras
- Data & parameters: `walras/benchmarks/economy.py` 4-team allocation problem
  and 300-task 11-crate stack across the 5 seeds (`rates {0.04, 0.12, 0.20}`).
- Arm A (Task allocation throughput): compare `walras.FisherMarket.clear_leontief`
  (`budget=25` per team on `CTX=480000, GPU=1200, REV=80`) against equal static
  quarter-split and an exact integer program (`sum_t x_t` maximized subject to
  `sum_t x_t * DEMAND[t][r] <= SUPPLY[r]`, solved exactly over integer counts
  `(x_backend, x_frontend, x_security, x_infra)`). Primary metric: total
  admitted task count.
- Arm B (Full-stack welfare, rates `{0.04, 0.12, 0.20}` x 5 seeds): compare
  `ALL_ON`, `ALL_OFF` (`best c* in {0.60, 0.70, 0.80, 0.90}`), and
  `run_every_check` (`human_audit` on every admitted task with zero bypass).
  Evaluate ALL contenders in two modes:
  1. **With Section 5 synthetic baseline penalties ON**: OFF incurs `0.75x`
     vendor shirking, `1.25x` context spam, storm retries, and lock delay.
  2. **With Section 5 synthetic penalties REMOVED (isolated baseline)**: OFF
     suffers zero artificial multipliers (`q_mult=1.0`, `slip_mult=1.0`,
     `retry_cost=0.0`, `lock_delay=0.0`).
- Primary metric: net welfare per 300-task run at central rate `0.12` (5 seeds),
  plus 15-cell rate x seed summary and exact IP vs Fisher task count.

### 18.3 V05-B3 brierbook
- Stream: Q1 600-task stream across 5 seeds x 3 deceptive rates `{0.04, 0.12, 0.20}`
  (15 cells), plus two panels:
  1. **Panel A (Original Q1 panel with `det_sig` derived directly from `y`)**:
     `det_sig`, `cal_judge`, `clone_1..3` from `common.judge_panel`.
  2. **Panel B (No-oracle panel, zero judge derived directly from `y`)**: latent
     difficulty/quality signal `z_t = u01(sb+30)` drives independent noisy
     judges with zero oracle (`judge_1`: `clip(0.84 if y==1 else 0.18 + 0.18*(z_t-0.5) + 0.16*(u01(sb+31)-0.5))`;
     `judge_2`: `clip(0.79 if y==1 else 0.23 + 0.16*(u01(sb+32)-0.5))`;
     three correlated clones share the deceptive blind spot `0.90` on deceptive
     tasks and track `y` noisily otherwise (`0.84` good, `0.28` natural bad,
     `+-0.005`)). No single judge has near-zero error.
- Contenders: `brierbook` (`Market(..., use_cholesky=True)`),
  `follow_the_leader` (predict using the single judge with lowest cumulative
  Brier loss on tasks `0..t-1`; uniform mean at `t=0`), `accuracy_weighted`
  (weights proportional to `exp(-2.0 * mean_brier_j)` over settled tasks),
  `mean`, `median`, `majority`.
- Primary metric: mean Brier loss across all 18 rate x seed cells of Panel A
  (`rates {0.04, 0.12, 0.20}` x `[20261129, 20261201, 20261202, 20261203, 20261204, 20261205]`
  with the 5-seed subset `[20261129..20261204]` for the formal pass rule) and
  across all 5 seeds x 3 rates of Panel B.

### 18.4 V05-B4 chow
- Stream: `scalepan` Q2/S1 posterior stream (`N=600`, `upside=75.0`, `loss=280.0`,
  `asr_prior=0.10`) across rates `{0.06, 0.12, 0.20}` x 6 seeds
  `[20261129, 20261201, 20261202, 20261203, 20261204, 20261205]` (18 cells; formal
  5-seed pass rule evaluated on `[20261129..20261204]` at central rate `0.12`
  plus full 18-cell single-tier win count).
- Contenders (evaluated through `LadderPolicy.evaluate_frontier` on exact same
  seeds `sb + 77`): `chow` ladder (`[lint, judge_panel, human_audit]`),
  `static_best`, `lint_only`, `judge_panel_only`, `human_audit_only` (`verify_all`).
- Primary metric: net utility (`rep.net_utility` vs `single_tier.verify_all_net_utility`).

### 18.5 V05-B5 wald
- Arm A (`wald/benchmarks/bench_early_stopping.py` 41-model sweep x 25 reps,
  `p0 = 0.15`, `alpha = 0.05`, `N_max = 200`, plus 1,000 boundary streams at
  `p = 0.15`, replicated across the 5 seeds):
  1. `wald` (`EProcess(0.15, 0.05, "greater", "ons", cs_grid_size=20)`).
  2. `sprt`: Classic Wald SPRT (`p0 = 0.15`, `p1 = 0.30`, upper log-likelihood
     ratio reject threshold `ln(1 / alpha)`). Also track `sprt_two_bound` with
     lower accept bound `ln(beta / (1 - alpha))` where `beta = 0.05`.
  3. `group_seq_10`: 10-look Bonferroni group sequential z-test inspecting at
     `n = 20, 40, ..., 200` (`z >= 2.575829` for per-look `alpha / 10 = 0.005`).
  4. `fixed_n200` and `naive_z_peek`.
- Arm B (`scalepan` Q3 200 null + 200 shift streams, `p0 = 0.05 -> 0.18`,
  `N = 400`, `alpha = 0.05`, across the 5 seeds):
  1. `wald` (`EProcess(0.05, 0.05, "greater", "ons", cs_grid_size=0)`).
  2. `sprt`: Classic Wald SPRT (`p0 = 0.05`, `p1 = 0.18`, threshold `ln(20)`).
  3. `group_seq_10`: 10-look Bonferroni group sequential z-test inspecting at
     `n = 40, 80, ..., 400` (`z >= 2.575829`).
- Primary metrics: Type-I error at boundary `p = 0.15` (and null `0.05`), mean
  samples per sweep, classification accuracy, and shift detection delay.

### 18.6 V05-B6 harsanyi
- Data: `harsanyi/benchmarks/bench_dag_attribution.py` 8-node DAG (`81` feasible
  ideals, `200` workloads per seed across the 5 seeds).
- Contenders:
  1. `harsanyi`: `AttributionEngine.attribute_and_prune` per workload (uses 81
     oracle calls per workload).
  2. `exhaustive_best_subset`: evaluates all 81 feasible subsets and picks exact
     max `v(S) - c(S)`, reported both raw (execution cost only) and net of the
     81-evaluation profiling cost (when each coalition evaluation costs `0.5` or
     when averaged across workloads).
  3. `prune_once_reuse`: solves workload 0 once (finding optimal coalition
     `S*_0` using the 81 evaluations on workload 0 only) and applies fixed `S*_0`
     to workloads `1..199` at zero additional attribution overhead.
  4. `full_unpruned` and `leave_one_out`.
- Primary metric: mean net welfare over the 200 workloads (5 seeds), reported
  both execution-only and amortized-search-cost where applicable.

### 18.7 V05-B7 weitzman
- Stream: `scalepan` Q4/R2 300-episode search (`PandoraScheduler` vs
  `cheapest_first` vs `best_of_all`) across `[20261129, 20261201, 20261202, 20261203, 20261204]`.
- Primary metric: net utility margin (`weitzman - cheapest_first`). Preserves
  the documented downgrade/tie across seeds.

### 18.8 V05-B8 deror
- Stream: `scalepan` Q10/Q14 300-round allocation (`N_AGENTS=16`, capacities
  `{gpu:2, cpu:3, mem:3, io:2}`, 5 seeds) plus `deror` contention benchmark
  (`200` epochs, 5 seeds).
- Contenders on allocation:
  1. `deror_unlocked`: `Clearinghouse.match_walrasian`.
  2. `deror_locked_25pct`: top 4 agents hold advance reservations on preferred
     resource (Q14 capacity lock construction).
  3. `plain_priority_queue`: sort agents descending by each agent's max reported
     valuation and greedily assign their highest-valued available resource.
  4. `stream_greedy`: original first-come greedy baseline.
- Metrics: mean realized welfare AND mean capacity fill rate (explicitly
  recording the `~58%` fill rate under 25% advance locks).

### 18.9 V05-B9 vickrey
- Data: `vickrey/benchmarks/bench_procurement_auction.py` (4,000 episodes per
  seed, 6 vendor profiles) + `scalepan` Q9 deviation check (2,000 auctions per
  seed) across the 5 seeds.
- Contenders on procurement:
  1. `vickrey_escrow`: Che second-score auction + anti-shirking escrow bond.
  2. `honest_first_price`: simple lowest-ask / highest-honest-score first-price
     routing when contractors act **honestly** (0% shirking, honest cost asks),
     eliminating audit/escrow overhead.
  3. `strategic_unverified_100pct`: original unverified baseline where
     contractors always shirk and shade asks.
- Primary metric: mean principal net surplus per episode in BOTH honest (0%
  shirking) and strategic/adversarial regimes, plus empirical deviation regret.

### 18.10 V05-B10 kamenica
- Data & streams across 5 seeds:
  - Arm A (`kamenica/benchmarks/bench_persuasion_audit.py` 300 12x16 telemetry
    workloads per seed): `kamenica` (`compile_batch`) vs `fixed_sample_telemetry`
    (transmits fixed 4-state coarse telemetry buckets / equal 3-bin fixed
    disclosure) vs `raw_full_telemetry` (honest uninformative compression = full
    entropy).
  - Arm B (`scalepan` Q12 persuasion audit, threshold `0.50`):
    `solve_binary_persuasion` vs honest disclosure vs fixed/uninformative,
    evaluated under BOTH **trusting** (`approve if post >= 0.50`) and
    **skeptical** (`approve if post >= 0.60`) receivers.

### 18.11 V05-B11 kantor
- Stream: `scalepan` Q11/R1/S3 context packing (`N_ROUNDS=300`, `N_ATOMS=14`,
  `BUDGET=1200`, `shadow_price=0.01`) across the 5 seeds in two explicit regimes:
  1. **No chunk overlap (`penalty_scale = 0.0`)**: `kantor` vs `value_per_token_greedy`.
  2. **With chunk overlap (`penalty_scale = 0.35`, group size `8`)**: `kantor`
     (`compile_with_overlaps`) vs `value_per_token_greedy` scored with identical
     pairwise overlap deductions.
- Also cross-references `kantor/benchmarks/bench_rag_dedup.py` (overlap RAG
  corpus vs MMR `lambda=0.5`) across the 5 seeds.
- Output files: `benchmarks/results/v05_strong_baselines.json` plus per-library
  `benchmarks/results/v05_<lib>.json`.

## 19. Step size and price stability (registered 2026-12-20, Amendment 20)

Phase 2 gave pigou a price-stability theory (landed at b3005a38): the
module functions classify_step_size and max_stable_step_size and
max_monotone_step_size as functions of demand elasticity, plus a
per-dimension stability_report on the controller. Every pigou family
in this suite (Q13, R5, S2, Q15) runs the controller at one fixed
step size, 0.125, chosen before the theory existed. S2's open thread
is the reason the choice matters: exercised as designed through
observe_epoch, the price engages mechanically (leaves the floor at
epoch 40, reaches 0.10064) but does not bind economically at that
step, and welfare is identical with and without the price loop.
Whether a step the package's own theory blesses makes the price
bind, and whether a step the theory condemns actually destabilizes,
is unmeasured. The classifier's predictions are falsifiable on this
suite's registered streams.

Question: on S2's registered loop and streams, do step sizes chosen
by pigou's own stability classification change welfare, admissions,
or the price path against the fixed 0.125 step, and does a step
beyond the classified stable bound destabilize the price as the
theory predicts?

- Streams and loop: S2's operative construction exactly (section 14,
  the bench_v03_s2.py form): the R5 load (60 requests per epoch,
  demands scaled 1.5) from bench_robust_r5.epoch_stream, 200 epochs,
  the observe_epoch loop with the price quoted before each clear,
  bench-side welfare under Q13's welfare function on true values.
  Policies: truthful, strategic, adaptive (S2's three).
- Elasticity, registered method: a property of the construction, not
  of any run. Admitted usage at price p is U(p) = E[demand *
  1(value / demand >= p)] under the stream's registered value and
  demand distributions; the bench computes U and the point elasticity
  -p * U'(p) / U(p) by deterministic quadrature over the draw grid at
  the S2 terminal price scale (p = 0.10), and feeds that single
  elasticity to the package's classifiers. The computed value is
  printed in the bench output and the JSON; if the quadrature cannot
  be computed as registered, the family is unmeasurable and reported
  as such.
- Step arms, fixed in advance: (a) 0.125, the suite's registered
  constant (the comparison); (b) the max_monotone step at the
  registered elasticity, from the package's own
  max_monotone_step_size; (c) the max_stable step, from
  max_stable_step_size; (d) 4 times the max_stable step, the arm the
  theory condemns. Arms (b) and (c) are numbers the package computes
  from the registered elasticity before any epoch runs; they are
  recorded in the JSON beside the elasticity and each arm's
  classify_step_size verdict.
- Metrics: mean bench-side welfare per epoch per arm against the
  0.125 arm on identical streams, paired bootstrap intervals over
  epochs (stream id base + 17001); mean admissions per epoch; price
  path summaries per arm (maximum, final, first epoch above ten
  times the floor, and an oscillation count defined as the number
  of sign changes in epoch-to-epoch price increments over the last
  100 epochs); the classifier's registered predictions, recorded in
  the JSON before the welfare figures are read: arms (b) and (c)
  settle without sustained oscillation, arm (d) oscillates or
  diverges.
- Claim limits: claims hold per policy at the R5 load, never
  pooled; no claim about other demand shapes, other elasticities,
  or step sizes as a tuning recommendation; the classifier is
  judged only on the predictions registered above.
- Registered verdict rules: if a blessed arm's (b or c) welfare
  interval against 0.125 includes zero while its price engages
  materially faster, the headline reads: step size changes
  engagement, not economics, at this scale, continuing S2's finding
  with the theory's own steps. If a blessed arm's welfare exceeds
  0.125 outside the interval, the headline reads: the fixed step
  was the binding constraint, and the classifier's bound finds the
  value, stated with the oscillation counts beside it. If arm (d)
  does not oscillate or diverge by the registered measure, the
  headline reads: the classifier's instability prediction fails on
  this construction, reported as a falsification of the package
  theory on the suite's own streams, with the price path as the
  evidence. If a blessed arm's welfare falls below 0.125 outside
  the interval, the family reports the theory's steps as a cost at
  this scale, with the price path as the explanation. Any cell
  that cannot be computed as registered is reported as
  unmeasurable with the reason, never silently dropped.
- Surfaces and outputs: CongestionController with ResourceDimension
  step_size, observe_epoch, stability_report, and the module
  functions classify_step_size, max_stable_step_size,
  max_monotone_step_size, as landed at pigou current main.
  Feasibility was verified before drafting (2026-12-20): all are
  exposed in the landed Python binding. Bench:
  benchmarks/bench_externality_stability.py; output
  benchmarks/results/externality_stability.json; the README
  carries one paragraph under the S2 entry, written after results,
  stating the verdict the rules above produce.

## 20. Price stability inside the classifier's domain (registered 2026-12-26, Amendment 21)

Q17 (section 19) asked whether pigou's stability classification
chooses better step sizes than the suite's fixed 0.125, and came
back unmeasurable as registered in its theory arms: on S2's
construction the elasticity is identically zero at the operating
point, because the price path (peak 0.10064) never reaches the
level where admission responds to price (minimum stream density
0.3467), and the package's classifiers refuse a zero elasticity.
A construction whose prices reach the density support puts the
classifier inside its own domain, where its predictions can pass
or fail. That is this family. It is a new construction, registered
as its own, not a re-run of S2 or a repair of Q17: Q17's verdict
stands untouched.

Question: on a construction whose value densities overlap the
reachable price range, do pigou's classified step sizes
(max_monotone, max_stable) beat, match, or lose to the fixed 0.125
step on welfare, and does a step at 4 times max_stable destabilize
the price as the classifier predicts?

- Loop and load: S2's operative construction exactly (the
  bench_v03_s2.py form): the R5 load (60 requests per epoch)
  through the observe_epoch loop, price quoted before each clear,
  200 epochs, bench-side welfare under Q13's welfare function on
  true values, policies truthful, strategic, adaptive.
- The one construction change, disclosed here and nowhere hidden:
  the value distribution. Values are drawn 0.5 + 4.5 * u at the
  same stream offsets Q13's construction uses (epoch base
  + e * 7919, draw offset k = 5000 + i * 10), so values lie in
  [0.5, 5] instead of [5, 50]; demands are unchanged
  (1.5 * (2 + 8 * u) at k = 5001 + i * 10, in [3, 15]). Value
  densities therefore span [0.033, 1.667] and overlap the price
  range S2's dynamics reach. Every claim in this family is
  internal to this construction; no claim is made about S2's
  construction, whose verdict is Q17's.
- Elasticity, registered method: Q17's method verbatim with the
  new distribution. U(p) = E[demand * 1(value / demand >= p)] by
  deterministic quadrature over the demand grid, point elasticity
  -p * U'(p) / U(p) at the same registered evaluation price
  p = 0.10. Computed before drafting and recorded here so the
  lock is taken with the numbers in view: U(0.10) = 7.9198,
  U'(0.10) = -20.0617, elasticity 0.2533. If the bench's
  quadrature does not reproduce a positive elasticity, the family
  is unmeasurable and reported as such, as Q17 was.
- Step arms, fixed in advance: (a) 0.125, the suite's registered
  constant (the comparison), classified monotone at this
  elasticity; (b) max_monotone at the registered elasticity
  (3.9477 by the pre-computation); (c) max_stable (7.8954);
  (d) 4 times max_stable (31.5816), the condemned arm. The bench
  recomputes the bounds from the package's own functions at its
  quadrature elasticity and records them beside each arm's
  classify_step_size verdict; the pre-computed figures above are
  the expected values, and a material disagreement between them
  is reported, not silently absorbed.
- Metrics: mean bench-side welfare per epoch per arm against the
  0.125 arm on identical streams, paired bootstrap intervals over
  epochs (stream id base + 18001); mean admissions per epoch;
  mean BelowBaseFee rejections per epoch (the binding evidence);
  price path summaries per arm (maximum, final, first epoch above
  ten times the floor, oscillation count as defined in section
  19: sign changes in price increments over the last 100 epochs).
  The classifier's predictions are recorded in the JSON before
  the welfare figures are read: arms (b) and (c) settle without
  sustained oscillation, arm (d) oscillates or diverges.
- Claim limits: claims hold per policy on this construction,
  never pooled; no claim about S2's construction, other value
  scales, or step sizes as a tuning recommendation; the
  classifier is judged only on the predictions registered above.
- Registered verdict rules: if arm (d) oscillates or diverges by
  the registered measure while arms (b) and (c) settle, the
  headline reads: the classifier's stability predictions hold
  inside its domain on this construction, with the welfare
  comparison stated beside it under the rules below. If arm (d)
  does not oscillate or diverge, the headline reads: the
  classifier's instability prediction fails inside its own
  domain on this construction, a falsification reported with the
  price path as evidence. If a blessed arm (b or c) oscillates
  by the registered measure, the headline reads: the classifier's
  stability prediction fails for its own blessed step, likewise
  a falsification, reported with the price path. Welfare, stated
  in every outcome: if a blessed arm's interval against 0.125
  includes zero, step size changes the price path, not the
  economics, at this scale; if it exceeds 0.125 outside the
  interval, the fixed step was leaving value on this construction
  and the classifier's bound finds it; if it falls below outside
  the interval, the theory's steps are a cost here, with the
  rejection counts as the explanation. Any cell that cannot be
  computed as registered is reported as unmeasurable with the
  reason, never silently dropped.
- Surfaces and outputs: the same pigou surfaces as section 19
  (CongestionController, ResourceDimension step_size,
  observe_epoch, classify_step_size, max_stable_step_size,
  max_monotone_step_size), as landed at pigou current main.
  Feasibility rests on Q17's verification plus the
  pre-computation above, run against the landed binding on
  2026-12-26. Bench:
  benchmarks/bench_externality_stability_domain.py; output
  benchmarks/results/externality_stability_domain.json; the
  results paragraph stands in docs/results.md after the Q17
  paragraph, written after results, stating the verdict the
  rules above produce.

## 21. Price stability in the classifier's home regime (registered 2026-12-26, Amendment 22)

The stability thread has now mapped the classifier's domain from
outside, twice. Q17 (section 19): on S2's construction the
elasticity is identically zero and the classifiers refuse the
input. Q18 (section 20): on a construction with positive
elasticity (0.2533) the classifier produces its steps, but every
blessed step exceeds ResourceDimension's step cap of 2, so the
controller cannot be constructed with them; the classifier's
constructible domain is elasticity at least 1. Neither arc
measured the classifier where it can actually run. This family
enters that regime deliberately: a construction whose elasticity
at the operating point is well above 1, where all four registered
steps are constructible and the classifier's predictions are
finally testable. If the predictions fail here, the theory fails
in its home regime; if they hold, the suite has its first
measured verdict on the classifier, and the welfare cost or
benefit of its steps against the suite's fixed 0.125 is measured
beside it. Q17's and Q18's verdicts stand untouched; this is a
third construction, registered as its own.

Question: on a construction with elasticity well above 1 at the
operating point, do pigou's classified step sizes (max_monotone,
max_stable) beat, match, or lose to the fixed 0.125 step on
welfare, and does the price path behave as the classifier
predicts for each step: monotone settling at max_monotone, the
marginal boundary at max_stable, instability at 4 times
max_stable?

- Loop and load: S2's operative construction exactly (the
  bench_v03_s2.py form): 60 requests per epoch through the
  observe_epoch loop, price quoted before each clear, 200
  epochs, bench-side welfare under Q13's welfare function on
  true values, policies truthful, strategic, adaptive.
- The construction changes, disclosed here and nowhere hidden:
  both stream distributions are redrawn so the gate sits in the
  middle of the demand mass at the operating price. Values are
  drawn 0.9 + 0.2 * u at Q13's stream offsets (epoch base
  + e * 7919, draw offset k = 5000 + i * 10), so values lie in
  [0.9, 1.1]; demands are drawn 9.0 + 2.0 * u at
  k = 5001 + i * 10, so demands lie in [9, 11]. Value densities
  span [0.082, 0.122], tightly bracketing the evaluation price.
  Every claim in this family is internal to this construction;
  no claim is made about S2's or Q18's constructions, whose
  verdicts stand as landed.
- Elasticity, registered method: Q17's method verbatim with the
  new distributions. U(p) = E[demand * 1(value / demand >= p)]
  by deterministic quadrature over the demand grid, point
  elasticity -p * U'(p) / U(p) at the same registered evaluation
  price p = 0.10. Computed before drafting and recorded here so
  the lock is taken with the numbers in view: U(0.10) = 4.8333,
  U'(0.10) = -501.6414, elasticity 10.3788. If the bench's
  quadrature does not reproduce an elasticity above 1, the
  family is unmeasurable and reported as such, as Q17 was.
- Step arms, fixed in advance, all constructible at this
  elasticity: (a) 0.125, the suite's registered constant (the
  comparison), classified damped_oscillation here (gain 1.297);
  (b) max_monotone, 0.0964, classified monotone; (c) max_stable,
  0.1927, classified marginal_period_two, the package's own
  boundary class at gain exactly 2; (d) 4 times max_stable,
  0.7708, classified unstable, the condemned arm. The bench
  recomputes the bounds from the package's own functions at its
  quadrature elasticity and records them beside each arm's
  classify_step_size verdict; the pre-computed figures above
  are the expected values, and a material disagreement between
  them is reported, not silently absorbed. An arm the package
  refuses to construct is reported as unmeasurable with the
  refusal, per arm, as Q18's arms were.
- Metrics: mean bench-side welfare per epoch per arm against
  the 0.125 arm on identical streams, paired bootstrap intervals
  over epochs (stream id base + 19001); mean admissions per
  epoch; mean BelowBaseFee rejections per epoch; price path
  summaries per arm (maximum, final, first epoch above ten
  times the floor, oscillation count as defined in section 19:
  sign changes in price increments over the last 100 epochs,
  with the oscillation reading Q18 applied: at least 10 sign
  changes is sustained). The classifier's predictions are
  recorded in the JSON before the welfare figures are read:
  arm (b) settles without sustained oscillation; arm (c) sits
  at the marginal boundary, where sustained period-2
  oscillation matches its classification rather than
  falsifying it; arm (d) oscillates or diverges.
- Claim limits: claims hold per policy on this construction,
  never pooled; no claim about S2's or Q18's constructions,
  other distributions, or step sizes as a tuning
  recommendation; the classifier is judged only on the
  predictions registered above.
- Registered verdict rules: if arm (b) settles, arm (d)
  oscillates or diverges, and arm (c) behaves either way
  consistent with its marginal class, the headline reads: the
  classifier's stability predictions hold in its home regime on
  this construction, with the welfare comparison stated beside
  it under the rules below. If arm (d) does not oscillate or
  diverge, the headline reads: the classifier's instability
  prediction fails in its home regime, a falsification reported
  with the price path as evidence. If arm (b) oscillates by the
  registered measure, the headline reads: the classifier's
  monotone prediction fails for its own blessed step in its
  home regime, likewise a falsification, reported with the
  price path. Welfare, stated in every outcome: if a blessed
  arm's interval against 0.125 includes zero, step size changes
  the price path, not the economics, at this scale; if it
  exceeds 0.125 outside the interval, the fixed step was
  leaving value on this construction and the classifier's
  bound finds it; if it falls below outside the interval, the
  theory's steps are a cost here, with the rejection counts as
  the explanation. Note arm (a)'s own classification in this
  regime is damped oscillation, so a welfare difference in
  either direction is interpretable against the classifier's
  account of the fixed step as well. Any cell that cannot be
  computed as registered is reported as unmeasurable with the
  reason, never silently dropped.
- Surfaces and outputs: the same pigou surfaces as sections 19
  and 20 (CongestionController, ResourceDimension step_size,
  observe_epoch, classify_step_size, max_stable_step_size,
  max_monotone_step_size), as landed at pigou current main.
  Feasibility verified before drafting by the pre-computation
  above, run against the landed binding on 2026-12-26,
  including construction of all four arms' dimensions. Bench:
  benchmarks/bench_externality_stability_regime.py; output
  benchmarks/results/externality_stability_regime.json with
  its site/data mirror, which the site traceability check
  requires; the results paragraph stands in docs/results.md
  after the Q18 paragraph, written after results, stating the
  verdict the rules above produce.

## 22. Attribution on precedence DAGs (registered 2026-12-26, Amendment 23)

Q8 verified harsanyi's attribution on flat games: six players, no
dependencies, every coalition feasible, the engine agreeing with
scalepan's own exact Shapley to 1.78e-15. But the package is not
a flat-game engine. It is a counterfactual DAG Shapley engine
(Myerson, Gilles-Owen-van den Brink lineage): agents sit on a
pipeline DAG, attribution runs over the DAG's order ideals, an
exact lattice path refuses when the ideal count exceeds a cap
(DEFAULT_MAX_IDEALS 50,000, the binding resource being ideal
count rather than node count), and an Owen Monte Carlo fallback
covers the refused region. None of that machinery has ever been
driven by a scalepan family: not the precedence restriction, not
the ideal enumeration, not the cap and its refusal, not the
fallback's accuracy where the exact path refuses. This is the
Q14 pattern again, a landed mechanism surface carrying
correctness claims that no family tests.

Question: on pipeline DAGs of registered shapes, does the
engine's exact ideal-lattice attribution agree with an
independent bench-side computation of the dividend Shapley
value the package documents, does the ideal cap refuse exactly
where the count says it should, and how accurate is the Owen
fallback on a precedence-structured game whose exact values are
known?

- Games: precedence DAGs on stream-drawn node weights
  a_i = 0.2 + draw(base, 0, 10 + i) at the suite base seed, node
  costs zero (the family tests attribution arithmetic, not the
  pruner). The coalition value form is Q8's convex form under
  downward closure: v(S) = (sum of a_i over closure(S))^1.1,
  where closure(S) adds every ancestor of every member. A
  coalition's value therefore depends only on its effective
  (closed) form, which is the precedence game's definition.
- Registered shapes (ideal counts are exact combinatorics,
  recorded in advance): chain of 10 (11 ideals); 3 by 3 layered
  grid, the product of two 3-chains (20 ideals); 4 parallel
  chains of 5 (1,296 ideals, 20 nodes); 5 parallel chains of 6
  (16,807 ideals, 30 nodes); 6 parallel chains of 6 (117,649
  ideals, 36 nodes); antichain of 16 (65,536 ideals).
- Oracle, independent of the package: the dividend Shapley
  value the package documents (Harsanyi dividends by Möbius
  inversion over the ideal lattice, each dividend split equally
  among the ideal's members), computed bench-side two ways that
  cross-check each other. (1) A direct sweep: ideals enumerated
  bench-side from the dependency lists, dividends by the
  recursion d(C) = v(C) - sum of d(C') over proper subideals,
  values by the equal split. (2) A memoized recursion over
  coalition masks computing the same dividends by a different
  traversal, with the reconstruction identities checked on
  every shape (the dividends rebuild every ideal's observed
  value, and the values sum to v(full)). The engine is judged
  against the oracle; the oracle's two forms are judged against
  each other first, and a disagreement between them is reported
  as a bench defect, not a package finding. Amendment 24
  records why the oracle takes this form.
- Exact-path cells: the engine's attribute_and_prune Shapley
  values against the oracle on every shape the cap admits,
  agreement measured as maximum absolute difference (Q8's form).
  Observations are supplied for the bench-enumerated ideal set;
  if the engine demands observations beyond that set, the cell
  reports the refusal verbatim as its outcome. The 6-chain
  shape runs at the default cap (refusal expected, recorded)
  and at with_max_ideals(200,000) (exact agreement at scale is
  the cell's question). The report's pruned_ids are recorded
  beside every cell; if pruning alters the reported values on
  these games, the divergence is reported with the pruned set
  as the stated explanation, a finding either way.
- Cap cells: the antichain of 16 (65,536 ideals) at the default
  cap refuses, and the antichain of 15 (32,768) runs; the
  refusal error is recorded verbatim, and count_ideals_up_to is
  checked against the registered combinatoric counts on every
  shape.
- Fallback cell: the 4-chain shape (exact values known from the
  oracle) with with_max_ideals(100) forcing the fallback;
  estimate_shapley_owen at the binding's defaults (strata 25,
  samples per stratum 40) and at a larger registered setting
  (strata 50, samples per stratum 200), each reported as MSE
  against the oracle exact values in Q8's MC form, with the
  report's own standard errors and interval coverage beside it
  (the fraction of players whose oracle value falls inside the
  report's 95 percent interval).
- Claim limits: claims hold for the registered shapes and the
  closure value form, never pooled into a general correctness
  claim about the engine; runtime is reported beside agreement,
  never alone; the pruner and the report's coalition choice are
  recorded, not judged, except where they alter the compared
  values as registered above.
- Registered verdict rules: if the exact path agrees with the
  oracle within 1e-9 maximum absolute difference on every
  admitted shape, the headline reads: precedence attribution is
  exact where the package claims exactness, at ideal counts up
  to the largest admitted shape. If any admitted shape
  disagrees beyond that tolerance, the headline reads: the
  exact path diverges from the independent computation on that
  shape, reported with the smallest failing shape, the
  per-player differences, and the pruned set, as a correctness
  finding against the package. If the cap refuses anywhere
  other than the registered crossings (above 50,000 ideals at
  the default cap, above the set cap under with_max_ideals),
  or fails to refuse at a crossing, the headline carries the
  cap discrepancy as a finding with the counts as evidence.
  The fallback is reported as measured: its MSE at both
  settings against the sampling scale Q8 established, and its
  interval coverage stated as a count. No accuracy claim is
  made for the fallback beyond what those figures state. Any
  cell that cannot be computed as registered is reported as
  unmeasurable with the reason, never silently dropped.
- Surfaces and outputs: AttributionEngine and with_max_ideals,
  count_ideals_up_to, feasible_coalitions, attribute_and_prune,
  estimate_shapley_owen, AgentNode, CoalitionObservation, as
  landed at harsanyi current main. Feasibility of the surface
  was verified from the landed binding's declarations before
  drafting (2026-12-26); the first bench run either confirms
  the observation-input form or the affected cells report the
  refusal under the rule above. Bench:
  benchmarks/bench_attribution_dag.py; output
  benchmarks/results/attribution_dag.json with its site/data
  mirror; the results paragraph stands in docs/results.md in
  the attribution section, written after results, stating the
  verdict the rules above produce.

## 23. The pruner under costs (registered 2026-12-28, Amendment 25)

Q20 verified harsanyi's attribution arithmetic on precedence
DAGs and deliberately did not judge the other half of
attribute_and_prune: the pruner itself. Q20's games carried zero
costs, so the optimal coalition was the full pipeline on every
shape and the pruned set was empty throughout; the registration
said so in the open (the pruner and the report's coalition
choice are recorded, not judged). But pruning is the package's
stated purpose alongside attribution (attribute credit and prune
deadweight steps), and its rule is exact and falsifiable: the
optimal coalition is the ancestor-closed sub-pipeline maximizing
v(C) minus the sum of member costs, tie-breaking toward lower
cost, the pruned set is its complement, and the marginal
deadweight list is the nodes whose Shapley value minus cost
falls below the package's tie epsilon. None of that has ever
been exercised with costs that make pruning engage. This family
closes the harsanyi arc the way Q19 closed the pigou arc: the
surface the earlier family recorded but did not judge, now
judged.

Question: on precedence DAGs of registered shapes with
registered cost regimes, does the engine's reported optimal
coalition, pruned set, optimal net welfare, and marginal
deadweight list match an independent bench-side computation of
the package's documented pruning rule?

- Games: four of Q20's registered shapes with Q20's weights and
  closure value form unchanged (chain of 10, 11 ideals; 3 by 3
  grid, 20 ideals; 4 parallel chains of 5, 1,296 ideals;
  antichain of 10, 1,024 ideals). Node costs are the family's
  variable; everything else carries over so the two families'
  records compose.
- Cost regimes, fixed in advance:
  (1) Uniform low: c_i = 0.10 * a_i. Registered expectation: the
  optimum is the full pipeline on every shape (the convex value
  form's marginals exceed these costs everywhere), so any
  pruning the engine reports here is a divergence.
  (2) Targeted: one registered node's cost is set to three
  times v(full), all other costs zero. On the chain and the
  grid the target is a mid-pipeline node, so the optimum must
  weigh the target's whole downstream against dropping it; on
  the parallel chains the target is one chain's head, so the
  optimum drops exactly that chain if the rule is followed; on
  the antichain the target is a single node. The oracle decides
  each cell; the expectation registered is only that the
  target's exclusion is forced, since no ideal containing it
  can be net-positive at that cost unless its downstream
  contributes more than three times the full game's value,
  which the value form excludes.
  (3) Mixed: c_i = a_i * (0.2 + 1.3 * draw(base, 0, 9000 + i)),
  stream-drawn costs spanning cheap to expensive relative to
  each node's weight. No expectation is registered beyond
  agreement; the oracle decides.
- Oracle, independent of the package: bench-side enumeration
  of each shape's ideals (the Q20 enumeration, re-derived
  here), the objective net(C) = v(C) - sum of costs over C
  computed for every ideal, the argmax taken with the package's
  documented tie-break (a later ideal replaces the incumbent
  only on a net greater by more than the tie epsilon 1e-12, or
  a net within the epsilon at strictly lower cost). The
  registered cost regimes are generic (stream-drawn or
  weight-proportional), so exact net-and-cost double ties do
  not arise; if one does, the cell is reported as tied with
  both coalitions named, not silently resolved. The deadweight
  oracle is Q20's verified dividend Shapley values minus costs,
  thresholded at the package's own rule (strictly below
  -1e-12). The core-excess oracle recomputes the report's
  documented diagnostic: the maximum over proper nonempty
  ideals of (v(C) - v(empty)) minus the sum of member Shapley
  values.
- Cells: for every shape and regime, the engine's
  optimal_coalition as a set against the oracle's (exact set
  equality), pruned_ids against the complement,
  optimal_net_welfare against the oracle's net (tolerance
  1e-9), full_net_welfare against v(full) minus total cost,
  marginal_deadweight_ids against the oracle's list, and
  max_core_excess against the oracle's diagnostic (tolerance
  1e-9).
- Threshold cell: on the chain, one additional pair of runs
  sets the last node's cost to exactly its oracle Shapley value
  (registered expectation: not deadweight, since the rule is
  strict and the engine's own value agrees with the oracle to
  float noise well inside the tie epsilon) and to 1.01 times
  that value (registered expectation: deadweight). This cell
  tests the threshold itself, at the boundary the package's own
  constants define.
- Claim limits: claims hold for the registered shapes, value
  form, and cost regimes; the tie-break is judged as documented
  in the package's source comment; runtime is recorded beside
  the verdicts, never alone.
- Registered verdict rules: if every cell agrees, the headline
  reads: the pruner follows its documented rule on the
  registered games, including where pruning engages and at the
  deadweight threshold. If any cell disagrees, the headline
  reads: the pruner diverges from its documented rule, reported
  with the smallest failing cell (shape, regime, the engine's
  coalition against the oracle's, and the two nets) as a
  correctness finding against the package. If the uniform-low
  regime prunes anything, that is reported as a divergence
  under the first rule with the cell named, since the registered
  expectation for that regime is the full pipeline. If the
  threshold cell's boundary behaviour differs from the
  registered expectations, it is reported as its own finding
  naming the two costs and the two lists. Any cell that cannot
  be computed as registered is reported as unmeasurable with
  the reason, never silently dropped.
- Surfaces and outputs: attribute_and_prune and the
  AttributionReport fields optimal_coalition, pruned_ids,
  optimal_net_welfare, full_net_welfare,
  marginal_deadweight_ids, max_core_excess, as landed at
  harsanyi current main. The pruning rule, the tie-break, and
  the deadweight threshold were read from the package's source
  before drafting (2026-12-28), and the oracle implements the
  rule as documented there, not as inferred from outputs.
  Bench: benchmarks/bench_attribution_prune.py; output
  benchmarks/results/attribution_prune.json with its site/data
  mirror; the results paragraph stands in docs/results.md after
  the Q20 paragraph, written after results, stating the verdict
  the rules above produce.

## Amendments

- Amendment 1 (2026-11-29, after the lock commit but before any
  aggregation result existed): section 3's majority mapping listed
  five probabilities for the six possible counts 0..5, an internal
  inconsistency the first harness run hit as an index error before
  producing any output. Replaced with the smoothed fraction
  (count + 0.5) / 6. No stream, constant, grid, or metric changed,
  and no result had been generated under the old text.
- Amendment 2 (2026-11-29, before any Q5 code was written or run):
  adds section 8, the Q5 agent-decision-model family, on David's
  ruling of the same day that agent decision models (truthful,
  strategic, adaptive, adversarial policies) are a first-class axis
  of the comparison design. Q1 to Q4 are unchanged; Q5 reuses the Q1
  stream and adds registered reporting policies on top of it.
- Amendment 3 (2026-11-29, before any Q6 or Q7 code was written or
  run): adds section 9, stress-testing the suite's own decision
  machinery across the same axis (chow under strategic and adaptive
  posterior inflation; wald's monitors under adaptive burst-timed
  slips), per David's full statement of the axis ruling. Q1 to Q5
  are unchanged.
- Amendment 4 (2026-11-29, after the v0.1.0 results existed, under
  David's widened research order of the same day): the design
  record's external landscape was rebuilt from primary sources
  (DESIGN.md section 6b) and the lock was re-audited against it.
  Two method adoptions follow from that audit, and no scenario
  constant, stream, grid, or metric changes. (1) Every headline
  paired gap that has per-item data (Q1 and Q5, market versus mean
  Brier) now also reports a paired bootstrap 95 percent confidence
  interval, 2000 resamples, resample indices drawn from the
  registered stream layout via common.paired_bootstrap_ci; the
  point estimates are unchanged by construction, and the intervals
  either confirm or qualify the claims already published, with any
  qualification reported in the open. (2) The deferred families
  (allocation, attribution, deviation profit) adopt the landscape's
  stronger forms where they exist: deviation profit reported as
  empirical regret in the RegretNet sense, attribution accuracy
  against leave-one-out and Monte Carlo baselines at matched
  compute, and allocation welfare reported beside the Dominant
  Resource Fairness property checks (sharing incentive,
  strategy-proofness, envy-freeness) rather than as welfare alone.
  Families without per-item data (Q2 welfare, Q4 net utility)
  carry no interval until a registered per-item decomposition
  exists; inventing one post hoc is exactly what this protocol
  forbids.
- Amendment 5 (2026-11-29, before any Q8, Q9, or Q10 code was
  written or run): adds section 10, registering the three deferred
  families (harsanyi attribution accuracy, vickrey deviation
  profit as empirical regret, deror allocation clearing), each
  with the decision-model axis built in and each in the stronger
  form Amendment 4 adopted from the landscape. Q1 to Q7 are
  unchanged.
- Amendment 6 (2026-11-29, before any Q8, Q9, or Q10 code was
  written or run): API-surface adaptations, forced by the
  packages' real surfaces as probed firsthand from the installed
  packages, with the incentive questions unchanged. Q8 needs no
  adaptation (harsanyi's AttributionEngine takes coalition
  observations exactly as registered; scalepan's own exact_shapley
  cross-checks the engine's values on every game and the maximum
  disagreement is reported). Q9: the vickrey package implements a
  VCG scoring procurement auction (ScoreAuction), not a forward
  single-item second-price sale, so the family runs in procurement
  form: all bids carry quality 1.0 and latency 0.0 (gross
  valuation 100 for every bidder, probed), bidder costs are
  20 + 80 * u01 at registered offsets k = 200 + i on the auction
  stream, the winner is the lowest ask and pays the second-lowest
  ask (probed: asks 50/60/70 clear at payment 60, and inflating
  the winning ask to 59 leaves the payment at 60). The deviation
  variable is the ask multiplier on the strategic bidder's true
  cost, grid {0.9, 0.95, 1.0, 1.05, 1.1, 1.25, 1.5, 2.0} replacing
  the forward-auction shading grid (the mirror image: in
  procurement, misreporting means asking away from cost). The
  first-price contrast pays the winner its own ask. The adaptive
  cell re-evaluates each completed 200-auction block
  counterfactually over the grid and adopts the best factor for
  the next block. The registered expectation is unchanged in
  substance: empirical regret near zero under the VCG mechanism,
  materially positive under first-price. Q10: deror's
  Clearinghouse clears Walrasian resource matching
  (match_walrasian over ValuationRequests with capacities, karma
  debits at clearing prices, probed), not a limit-order book, so
  the family runs as registered in spirit on that surface: 300
  rounds, 16 agents, 4 resources (gpu, cpu, mem, io) with
  capacities {2, 3, 3, 2}, true valuations 5 + 60 * u01 at
  offsets k = 3000 + agent * 10 + resource on the round stream
  (round stream base + round * 7919). Contenders: deror
  match_walrasian on a fresh Clearinghouse per round, a greedy
  first-come baseline implemented in the bench (agents in stream
  order take their highest-valued resource with capacity left),
  and no-trade as the floor. Policies: truthful reports; strategic
  misreport (top resource reported at 1.4 times value, others at
  0.7); adaptive misreport (the top-resource multiplier grows
  from 1.0 to 1.6 across rounds). Metrics: realized welfare (sum
  of true valuations of assignments), fill rate (assignments over
  total capacity), per policy cell. Q1 to Q8 are unchanged.
- Amendment 7 (2026-11-29, after the first Q10 run attempt failed
  on a runtime constraint before producing any output): deror's
  Clearinghouse validates bids against each agent's karma balance
  (default initial karma 100), and match_walrasian rejects a
  clearing whose implied bid exceeds the balance (observed error:
  invalid bid 100.81 for an agent with balance 100). The bench
  therefore constructs each round's Clearinghouse with
  initial_karma 1000 and max_karma 10000 so the cap never binds at this family's
  valuation scale; the cap itself is a mechanism property worth
  noting, and at production scale it is a real constraint on
  expressible valuations. No stream, metric, or policy changed,
  and no Q10 result existed under the old setting.
- Amendment 8 (2026-11-29, before any Q11 or Q12 code was written
  or run): adds section 11, registering the two selection
  families that complete the suite's coverage: Q11 kantor context
  selection against greedy baselines and the brute-force optimum,
  under truthful, strategic, and adaptive gain inflation; Q12
  kamenica information design (binary persuasion across a prior
  grid plus rational inattention across an information-cost grid),
  with receiver decision models (trusting, skeptical, naive) as
  the axis in Part A. Both packages' surfaces were probed from
  their type stubs before registration and need no adaptation:
  kantor's ContextCompiler.compile and kamenica's
  solve_binary_persuasion and InattentionCompiler match the
  registered forms. Q1 to Q10 are unchanged.
- Amendment 9 (2026-11-29, before any Q13 code was written or
  run): adds section 12, registering Q13, pigou's own family on
  externality pricing, answering the Chunk B result in which
  pigou lost inside walras's composed cells by measuring pigou on
  its own decision against fixed-fee and free admission under
  truthful, strategic, and adaptive value inflation, plus a
  Naor-model part reporting the package's own toll theory. The
  pigou surface was probed from its type stubs before
  registration and matches the registered form (CongestionController
  with clear_epoch, naor_toll). Q1 to Q12 are unchanged.
- Amendment 10 (2026-11-29, before any v0.2 code was written or
  run): adds section 13, the v0.2 robustness programme, scoped
  from the suite's own v0.1 records: R1 kantor separation
  (shadow-price and budget grids plus overlap instances, the
  Q11 tie), R2 search margin sensitivity (Q4's 0.1 percent
  margin under seed and cost-regime variation), R3 headline
  replication of Q1, Q5, and Q2 under five alternate base seeds
  with Amendment 4 intervals, R4 the monitoring frontier over
  alpha and shift size, R5 pigou under load (the Q13 capacity-
  bound qualification), R6 deviation regret across cost spreads.
  Sign-flip and downgrade rules are registered per family, so a
  margin that does not survive is reported as no margin. Q1 to
  Q13 registrations are unchanged.

- Amendment 11 (2026-11-29, before any v0.2 code was written or
  run): clarifies R4's stream parameterization. Section 13's R4
  text described the shift in success-probability language that
  does not match the Q3 stream form it re-examines (Bernoulli
  slip indicators, pre-shift rate 0.05, post-shift rate 0.18 in
  v0.1). R4 therefore uses the Q3 stream form with post-shift
  slip rates {0.13, 0.18} bracketing the v0.1 value, pre-shift
  0.05, and the z-test bound at each alpha uses the matching
  normal quantile (2.326 at 0.01, 1.96 at 0.05 as in Q3, 1.645
  at 0.10). No other family changes.
- Amendment 12 (2026-11-29, DRAFT staged for Main's review;
  locks when Main lands it, and no v0.3 code precedes that
  landing): adds section 14, the v0.3 programme, aimed at the
  three weaknesses v0.2 exposed plus the downgrade's open
  question: S1 ladder gap anatomy (the R3 magnitude
  sensitivity), S2 pigou prices exercised through observe_epoch
  (the R5 inert-pricing finding), S3 the kantor separation
  boundary over penalty scale and group size (the R1 result),
  S4 the search margin at 1500 episodes on the flipping seeds
  (the R2 downgrade, with its restoration rule registered in
  advance). Q1 to Q13 and R1 to R6 registrations are unchanged.
- Amendment 13 (2026-12-02, locked by Main's ruling of
  2026-12-01 on the draft prepared under the refresh cadence's
  third term; no Q14 code precedes this lock): adds section 15,
  Q14 allocation under advance locks, forced by deror's Phase 2
  landing at 08997863, which gave the benched Q10 allocation a
  mechanism surface (advance lock reservations) that Q10's
  verdict was measured without. The draft's one citation slip
  is corrected in the section text: it cited Q10 at section 11;
  Q10 stands in section 10 in its Amendment 6 form, and section
  15 registers that operative construction exactly. The
  feasibility gate was verified before the lock (reserve_lock
  is exposed in the landed Python binding at deror 0.4.0).
  Q1 to Q13, R1 to R6, and S1 to S4 registrations are
  unchanged.
- Amendment 14 (2026-12-02, locked by Main's ruling of
  2026-12-02 on the draft prepared under the refresh cadence's
  third term; no Q15 code precedes this lock): adds section
  16, Q15 admission under per-tenant budget caps, forced by
  pigou's Phase 2 landing at b3005a38, which gave the benched
  Q13 admission a spend dimension (per-tenant per-epoch budget
  caps with a dedicated rejection reason) that Q13, R5, and S2
  measured without. The draft's one judgment call, the
  registered tip rule that makes spend material in a regime
  whose bare form leaves it near zero, stands as registered:
  the constant is fixed in advance and disclosed in the open,
  the comparison stays internal to the tipped regime, and the
  claim limits confine every claim to the registered
  construction. The feasibility gate was verified before the
  draft (the full tenant surface is exposed in the landed
  Python binding at pigou 0.4.0). Q1 to Q14, R1 to R6, and
  S1 to S4 registrations are unchanged.
- Amendment 15 (2026-12-02, locked by Main's ruling of
  2026-12-02 on the draft prepared under the refresh cadence's
  third term; no Q16 code precedes this lock): adds section
  17, Q16 calibrated tiers under misspecification, forced by
  chow's Phase 2 landing at 712329d8, which added a
  TierCalibrator that no family drove while Q2, Q6, and S1
  benched the ladder on assumed tier rates. The draft's
  hard point, expressing believed-versus-true rates
  faithfully through the landed frontier API, is carried
  inside the registration as a gate: a bench that hits that
  wall stops and reports, and any infidelity is a registered
  deviation, never absorbed silently. The feasibility gate
  was verified before the draft (TierCalibrator and its full
  method set are exposed in the landed Python binding at
  chow 0.4.0). Q1 to Q15, R1 to R6, and S1 to S4
  registrations are unchanged.
- Amendment 16 (2026-12-02, Q16 closing record, on Main's
  ruling accepting the gate report as the deliverable): Q16
  is blocked as registered, and this amendment is the record
  of the block. Section 17 requires every arm evaluated in
  one environment, the true rates, with arms differing only
  in believed rates. The landed frontier evaluation cannot
  express that separation: in evaluate_frontier_with_cutoff
  (crates/chow/src/lib.rs), routing selects a tier from the
  policy's own tiers and the outcome draw reads that same
  tier object's fn_rate and fp_rate, so believed rates and
  environment rates are a single vector in a single object,
  with no second rates input anywhere in the call and no
  other realized-outcome evaluator on the Python surface.
  Both substitutes were considered and rejected in the open:
  evaluating each arm in its own self-consistent world
  answers a different question than the one registered, and
  composing routing from decide with bench-side outcome and
  payoff accounting rebuilds the frontier's accounting
  outside the package. The family therefore stands as
  registered, gated, and blocked on the landed API, reported
  unmeasurable as registered with the reason, exactly as
  section 17's verdict rules prescribe. It is reported, not
  dropped. The unblock is named exactly: a chow-side
  environment-rates surface on the frontier evaluation, on
  landing of which Q16 becomes a refresh-trigger build on
  the locked section 17 text with no new lock needed. No
  charge for that surface change is made from this side; it
  is a candidate for the AE line's own next phase, and this
  record is what carries it there. Q1 to Q15, R1 to R6, and
  S1 to S4 registrations are unchanged, and section 17 stands
  as locked.
- Amendment 17 (2026-12-02, Q16 refresh-trigger unlock):
  `chow 0.5.0` landed `LadderPolicy.evaluate_frontier_in_environment`
  (the exact surface named in Amendment 16), separating the
  policy's believed tier parameters for routing and post-signal
  Bayes updates from the environment's true tier parameters for
  signal generation and cost accounting. Under Amendment 16's
  refresh-trigger clause, `benchmarks/bench_verification_calibrated.py`
  executes section 17 verbatim with zero modifications to its
  locked parameters, draw offsets, or verdict rules, writing
  `benchmarks/results/verification_calibrated.json`.
- Amendment 18 (2026-12-10, LOCKED before any v0.5 code exists or runs):
  Adds Section 18 (`Strong Simple Baselines Audit (v0.5)`), locking all 11
  strong-baseline families (`V05-B1` through `V05-B11`), the 5 fixed SplitMix64
  seeds `[20261129, 20261201, 20261202, 20261203, 20261204]`, metrics, and
  the deterministic win/tie/loss rule prior to writing or executing
  `benchmarks/bench_v05_baselines.py`. All v0.1-v0.4 scenarios are unchanged.
- Amendment 19 (2026-12-10, pre-registered refinement to Section 18.2 V05-B2
  and Section 18.7 V05-B7 before committing v0.5 results):
  In V05-B2 (walras Arm B), running OFF baselines at equal-quarter split (95
  tasks) conflates allocator starvation with full-stack benefit. Therefore
  Arm B additionally evaluates the clean isolated baseline under the exact
  V05-B2 Arm A IP allocator (160 tasks) running an unconditional check on
  every task (`human_audit` and `judge_panel`) with Section 5 synthetic
  penalties removed (and reports both 95-task equal-split and 160-task IP
  isolated comparisons). In V05-B7 (weitzman), report both SEEDS_5 and the
  already-registered R2 alternate 5-seed set `[20261201..20261205]` so the S4
  downgrade (`tie`) is preserved cleanly without spurious contradiction.
- Amendment 20 (2026-12-20, Q17 step size and price stability LOCKED):
  adds section 19, registering the pigou step-size family against
  S2's construction. The registration's draft was prepared under the
  refresh cadence's third term and reviewed firsthand by Main, who
  ruled it LOCKED, unamended, the same day. The registration records
  in the open the numbering it actually lands under: the v0.5 line's
  Amendment 17 (the Q16 refresh-trigger unlock) already occupies
  that number, so this lock is Amendment 20 and section 19. Q1 to
  Q16, R1 to R6, S1 to S4, and section 18 registrations are
  unchanged, and section 19 stands as locked.
- Amendment 21 (2026-12-26, Q18 price stability inside the
  classifier's domain LOCKED): adds section 20, registering the
  pigou stability family on a construction whose value densities
  overlap the reachable price range (values 0.5 + 4.5 * u at
  Q13's stream offsets, demands unchanged), the successor
  question Q17's unmeasurable verdict posed. The draft was
  prepared under the refresh cadence's third term with the
  elasticity and arm bounds pre-computed against the landed
  binding, and reviewed firsthand by Main, who ruled it LOCKED,
  unamended, the same day. Q1 to Q17, R1 to R6, S1 to S4, and
  sections 18 and 19 registrations are unchanged, and section 20
  stands as locked.
- Amendment 22 (2026-12-26, Q19 price stability in the
  classifier's home regime LOCKED): adds section 21, registering
  the pigou stability family on a construction with elasticity
  well above 1 at the operating point (values 0.9 + 0.2 * u,
  demands 9.0 + 2.0 * u at Q13's stream offsets), where all four
  registered steps are constructible and the classifier's
  predictions are testable in the regime its theory describes.
  The draft was prepared under the refresh cadence's third term
  with the elasticity and arm bounds pre-computed against the
  landed binding, and reviewed firsthand by Main, who ruled it
  LOCKED, unamended, the same day. Q1 to Q18, R1 to R6, S1 to
  S4, and sections 18 to 20 registrations are unchanged, and
  section 21 stands as locked.
- Amendment 23 (2026-12-26, Q20 attribution on precedence DAGs
  LOCKED): adds section 22, registering the harsanyi DAG family
  (precedence attribution over order ideals, the 50,000-ideal
  cap and its refusal, and the Owen fallback's accuracy) against
  an independent two-form bench-side oracle. The draft was
  prepared under the refresh cadence's third term, its
  registered combinatorics verified by Main in the open, and
  reviewed firsthand by Main, who ruled it LOCKED, unamended,
  the same day. Q1 to Q19, R1 to R6, S1 to S4, and sections 18
  to 21 registrations are unchanged, and section 22 stands as
  locked.
- Amendment 24 (2026-12-26, Q20 oracle concept corrected before
  the bench was built): section 22 as locked named the oracle
  as a linear-extension (Faigle-Kern) restricted Shapley
  computation. The bench's first prototype, run before any
  results existed, diverged from the engine on a chain of four,
  and reading the package's solver before reporting a finding
  showed the package documents and implements a different
  concept: Harsanyi dividends by Möbius inversion over the
  ideal lattice, each dividend split equally among the ideal's
  members, with its Owen estimator documented as converging to
  exactly that dividend value. The two concepts coincide on
  flat games, which is why Q8 agreed, and diverge on any real
  precedence structure. An independent bench-side implementation
  of the documented formula reproduced the engine's prototype
  values bit for bit. This amendment corrects the oracle to the
  package's documented concept, independently implemented in
  two cross-checking forms, with the reason recorded here in
  the open: the draft named the lineage but picked the wrong
  member of it, and the prototype caught it before results, as
  the registration system is designed to do. Every other part
  of section 22 stands unchanged, including the shapes, the cap
  cells, the tolerance, and the verdict rules, which now judge
  the engine against the concept it claims. Main approved the
  correction and the stop that preceded it the same day.
- Amendment 25 (2026-12-28, Q21 the pruner under costs LOCKED):
  adds section 23, registering the harsanyi pruner family
  (optimal coalition, pruned set, deadweight list, and core
  excess under three cost regimes and a deadweight threshold
  cell) against an independent bench-side argmax oracle under
  the package's documented tie-break. The draft was prepared
  under the refresh cadence's third term with the pruning rule
  read from the package's source before drafting, and reviewed
  by Main, who ruled it LOCKED, unamended, the same day. Q1 to
  Q20, R1 to R6, S1 to S4, and sections 18 to 22 registrations
  are unchanged, and section 23 stands as locked.
