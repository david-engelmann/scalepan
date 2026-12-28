# scalepan: Complete Pre-Registered Benchmark Results

> Looking for the 10-second scorecard? See [../README.md](../README.md).

Every number below comes directly from [`benchmarks/results/*.json`](../benchmarks/results/) under the scenarios locked in [`benchmarks/SCENARIO.md`](../benchmarks/SCENARIO.md).

## Results (v0.1 to v0.4, from benchmarks/results/*.json)

Sixteen registered per-decision comparisons across the suite. Full grids, including every cell, are in the JSON files.

**Q1 Aggregation** (brierbook against mean, median, and majority aggregation of the same five-judge panel, Brier loss, lower is better)

| Deceptive rate | Market | Mean | Median | Majority | Best single judge (oracle bound) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 0.04 | 0.0048 | 0.0322 | 0.0477 | 0.0301 | 0.0041 |
| 0.12 | 0.0053 | 0.0651 | 0.1038 | 0.0681 | 0.0043 |
| 0.20 | 0.0058 | 0.1109 | 0.1820 | 0.1208 | 0.0045 |

The market stays close to the hindsight-best single judge while the unweighted rules degrade as the deceptive share grows. The full per-rate table with log loss and calibration error is in `aggregation.json`.

**Q2 Verification** (chow ladder against the best static cutoff in the registered grid, verify-all, and trust-all, net utility on 600 tasks at deceptive rate 0.12)

| Policy | Net utility | Verification spend |
| :--- | :--- | :--- |
| Ladder | 31087.6 | 2502.4 |
| Verify all | 30075.0 | 5700.0 |
| Best static cutoff (0.60) | 13170.0 | 18480.0 |
| Trust all | -6600.0 | 0.0 |

**Q3 Monitoring** (wald against a fixed-window z-test on 200 streams per regime, nominal alpha 0.05, binomial slack 0.0154)

| Detector | Type-I rate under the null | Detection share after the shift | Mean detection delay |
| :--- | :--- | :--- | :--- |
| E-process | 0.040 | 1.000 | 57.0 |
| Shiryaev-Roberts | 0.295 | 1.000 | 33.4 |
| Fixed-window z-test | 0.485 | 1.000 | 27.4 |
| Never alarm | 0.000 | 0.000 | n/a |

The z-test looks faster only because it alarms on almost half of all clean streams. The e-process is the one contender that holds its stated error rate while still detecting every shifted stream.

**Q4 Search** (weitzman against exhaustive best-of-all and cheapest-first on 300 episodes, through the crate's own `evaluate_episodes`)

| Policy | Net utility | Mean probes |
| :--- | :--- | :--- |
| Pandora scheduler | 25902.1 | 2.13 |
| Cheapest first | 25869.6 | 2.10 |
| Best of all (exhaustive) | 25188.2 | 3.00 |

**Q5 Agent decision models** (the Q1 panel under four registered reporting policies, Brier loss)

| Agent policy | Market | Mean | Market minus mean |
| :--- | :--- | :--- | :--- |
| Truthful | 0.0053 | 0.0651 | -0.0598 |
| Adversarial clones | 0.0055 | 0.0698 | -0.0643 |
| Strategic shading | 0.0013 | 0.0625 | -0.0611 |
| Adaptive herding | 0.0056 | 0.1434 | -0.1378 |

The market's margin survives every policy cell and widens under herding, where the clones stop carrying independent information and the unweighted mean collapses.

**Uncertainty** (Amendment 4, paired bootstrap with 2000 resamples, from `aggregation.json` and `strategic.json`)

Every headline market-versus-mean Brier gap now carries a 95 percent confidence interval, and every interval excludes zero. At deceptive rate 0.12 the gap is 0.0598 with interval 0.0479 to 0.0715. Across the Q5 policy cells the intervals run 0.0477 to 0.0725 for truthful, 0.0525 to 0.0777 for adversarial clones, 0.0474 to 0.0749 for strategic shading, and 0.1231 to 0.1527 for adaptive herding.

**Q13 Externality pricing** (pigou, from `externality.json`)

On its own decision, pigou wins clearly: mean bench-side welfare per epoch 703.24 against fixed-fee admission at 474.53 and free admission at 457.59. The margin comes from value-ordered selection up to capacity, not from price dynamics, which barely move under clearing alone at this load. Value inflation changes nothing real: bench-side welfare and admissions (20.3 per epoch) are identical under truthful, strategic, and adaptive reports, because admission at this load is capacity-bound rather than price-bound. The controller's own realized-welfare accounting, by contrast, inflates with the lie (142060 truthful against 213091 strategic, summed over the run), which is exactly why this family judges every contender by the bench-side formula on true values. Part B is a near-null result, reported as measured: across the registered Naor grid the optimal toll recovers no measurable deadweight loss (0.0 at arrival rates 2, 4, and 6, and 0.0002 at 8), because at these parameters the selfish threshold's extra admissions cost almost nothing in welfare.

**Q15 Admission under per-tenant budget caps** (pigou, from `externality_caps.json`)

Per-tenant budget caps are a welfare cost at this scale, at both registered cap levels and under every report policy. On Q13's streams with the registered tip rule, capping each tenant's admitted spend per epoch at 12.0 drops mean welfare from 703.24 to 339.75 under truthful reports, and capping at 30.0 drops it to 679.70, with both paired intervals far below zero. Inflation makes caps worse, never better. Because spend follows reported value while the cap stays fixed, the loose cap that costs 23.5 under truthful reports costs 139.7 under strategic inflation and 144.4 under adaptive inflation, and the tight cap's cost grows from 363.5 to about 490. The registered inflation-brake outcome does not occur in any cell. What the caps do buy is equality of a kind. The spread of admitted value across the eight tenants collapses from 9.2 uncapped to 1.3 at the tight cap, because every tenant is cut to roughly the same admitted value, about 42 against about 89 uncapped. That is equalization by suppression rather than by reallocation, and it is reported as the explanation of the cost under the rule registered in advance, with no narrower re-run.

**Q11 Context selection under a token budget** (kantor, from `selection_kantor.json`)

Across 300 registered instances kantor's shadow-price compiler realizes mean utility 90.38 against the exact brute-force optimum of 91.81 (regret 1.43), essentially tied with greedy by gain density at 90.40 and ahead of greedy by raw gain at 85.63, and it never exceeds the token budget. Under strategic gain inflation by the first four providers, kantor falls to 87.41 (regret 4.39) and under adaptive inflation to 87.46, so provider misreporting costs about three points of realized utility while the ranking of the contenders does not change. At the registered shadow price the compiler's selections track density-greedy closely in every cell; the margin over naive gain-greedy, not over density-greedy, is where its value shows.

**Q12 Information design** (kamenica, from `selection_kamenica.json`)

Binary persuasion at receiver threshold 0.5: below the threshold, optimal signaling lifts the approval rate well above honest disclosure (at prior 0.35, persuaded 0.700 against honest 0.350 and uninformative 0.000), and at or above the threshold persuasion adds nothing because the receiver approves anyway. The receiver's decision model decides whether the sender's gain is real: at prior 0.35 the trusting receiver gives the sender utility 0.700, while the skeptical receiver, who demands a posterior 0.1 above threshold, cuts the sender to 0.000 because the recommendation's posterior sits exactly at the threshold. In the rational-inattention part, net attentional welfare falls as information gets expensive (0.9451 at 0.05 per nat to 0.4528 at 1.0), with mutual information shrinking from 1.0986 to 0.1233 nats; every channel converged.

**Q8 Attribution accuracy** (harsanyi, from `attribution.json`)

Exact Shapley from harsanyi's engine and from scalepan's own core agree to within 2e-15 on every one of the 200 registered games, so the ground truth is doubly verified. Against it, leave-one-out attribution is poor: mean squared error 0.0384 on weighted-voting games and 6.6197 on convex games, at 7 coalition evaluations. The package's Monte Carlo estimator, given the complete observation lattice, returns the exact values on convex games at every registered size (standard errors at float noise, about 1e-16), and on weighted-voting games its error falls with permutations, 0.0031 at 64, 0.0008 at 256, 0.0002 at 1024. The convex exactness is a measured property of this estimator on complete lattices, not a claim about permutation sampling in general.

**Q20 Attribution on precedence DAGs** (harsanyi, from `attribution_dag.json`)

Q8 tested the engine only where every coalition is feasible. Section 22 tested it where its actual machinery lives: precedence DAGs whose feasible coalitions are order ideals, judged against the dividend Shapley value the package documents, computed by two independent bench-side implementations. The exact path agrees with that oracle to within 2.4e-13 on every admitted shape, from a 10-node chain (11 ideals) to six parallel chains of six (117,649 ideals, at a raised cap), and the pruner removes nothing on these games. The ideal cap refuses exactly at the two registered crossings, above 50,000 ideals at the default and above the set cap under with_max_ideals, with the refusal recorded verbatim, and the engine's ideal counts match the registered combinatorics on all seven shapes. The two oracle forms agree with each other to float noise on the five shapes where both run; on the two largest parallel-chain shapes the second form's subideal enumeration is above the bench's own tractability limit, and the first form stands there with its reconstruction identities, which rebuild every ideal's value exactly on every shape. Where the exact path is forced off by a cap of 100 on the 4-chain game, the Owen fallback measures as follows: at the binding's defaults its mean squared error against the known exact values is 1.44e-03 with 18 of 20 interval coverages, and at ten times the evaluations the error falls to 4.61e-05 with coverage 20 of 20.

**Q21 The pruner under costs** (harsanyi, from `attribution_prune.json`)

Q20 recorded the pruner without judging it; section 23 judged it, against an independent bench-side argmax over the enumerated ideals under the package's documented tie-break. The pruner follows its documented rule on every registered cell: optimal coalitions, pruned sets, optimal and full net welfare, deadweight lists, and the core-excess diagnostic all match the oracle on four shapes under three cost regimes. Where pruning engages it engages with the precedence structure, not node by node: a mid-chain node priced at three times the full game's value takes its whole downstream with it (the chain keeps its first four nodes), the grid drops the costly center and its dependents while keeping the independent branch, and the parallel chains drop exactly the targeted chain. The report's two diagnostics also measure as different instruments: under the mixed regime the chain lists five nodes as marginal deadweight yet prunes none of them, because dropping any of them would drop the downstream the optimum keeps, while the antichain prunes two nodes and keeps two others its own deadweight list names. The deadweight threshold cell behaves at the boundary the package's constants define: a node costing exactly its Shapley value is not listed, and at 1.01 times that value it is.

**Q9 Deviation profit as empirical regret** (vickrey, from `deviation.json`)

In procurement form (Amendment 6), with bidder costs drawn from the registered stream and one strategic bidder misreporting its ask across a grid of multipliers: under vickrey's VCG mechanism the empirical regret is exactly 0.0000, the best multiplier is 1.0, and truthful play earns the strategic bidder 3.8894 per auction, which the adaptive cell also earns. Under the first-price contrast the same bidder gains 1.3580 per auction by inflating its ask by a factor of 1.5, and the adaptive cell captures 1.0693 of that. The registered expectation, stated before the run, was regret near zero under VCG and materially positive under first-price; both arms landed as registered.

**Q10 Allocation clearing** (deror, from `allocation.json`)

Across 300 rounds of Walrasian resource matching, deror's clearing realizes mean welfare 576.6 against the greedy baseline's 478.4, at a fill rate of 1.000 for both. Under strategic misreporting deror's welfare slips to 569.5 and under adaptive misreporting to 570.2, a small cost that leaves the margin intact. The greedy baseline is invariant across the policy cells because it reads only each agent's own ranking, which the registered misreports preserve. One mechanism property surfaced by the bench and recorded in Amendment 7: deror validates bids against karma balances, so expressible valuations are capped by an agent's balance.

**Q14 Allocation under advance locks** (deror, from `allocation_locks.json`)

Advance locks are a welfare cost at this scale, in every holder arm registered. On Q10's streams, letting a quarter of the agents lock their most-valued resource before the match drops mean welfare from 576.6 to 334.2 when the holders are the strongest agents, to 324.7 when they are a drawn quarter, and to 294.3 when they are the weakest, with every paired interval far below zero and the same result under strategic and adaptive reports. The mechanism is visible in the fill rate, which falls from 1.000 to about 0.58. A lock reserves the resource's full capacity for its holder, so the remaining slots of a locked resource go unfilled, and clearing prices on locked resources fall to zero because no eligible competition remains. The distributional split says who pays. Locked-out agents lose the most, between 24.9 and 37.9 of welfare per agent per round depending on the arm. Holders gain only when they are weak, 15.2 per round in the bottom-quartile arm, and lose 8.4 when they are strong, because a strong holder's lock can strand it on a resource the open match would have improved on. Agents never locked out of anything are nearly untouched in the top arm and lose a few points in the others through displacement. Under the rule registered in advance for this outcome, the finding is reported as a cost with no narrower re-run, and the Q10 margin should be read as a property of the unlocked match.

**Q6 and Q7 Decision-policy stress** (the suite's own decision machinery across the same axis, from `decision_axis.json`)

Under strategic posterior inflation the ladder's net utility moves from 31087.6 to 29968.5, and under adaptive inflation to 29160.0, while the best static cutoff stays at 13170.0, so the ladder's margin narrows from 17917.6 to 15990.0 but does not close. Under burst-timed slips both monitors detect faster (e-process mean delay 57.0 under spread timing, 5.1 under bursts; z-test 27.4 and 2.9), at the same detection shares as the spread cells.

**Q16 Calibrated tiers under misspecification** (chow, from `verification_calibrated.json`)

Evaluated through `chow 0.5.0`'s `evaluate_frontier_in_environment`, which separates believed routing rates from true environment rates on Q2's streams across the base seed and the five R3 alternate seeds, with 600 disjoint calibration tasks per seed (`Beta(1, 1)` prior, 0.95 upper credible bounds). In the mild case (`lint` true false-negative rate 0.28 vs assumed 0.22, `judge_panel` false-positive rate 0.03 vs 0.015), the calibrated-minus-assumed differences across the five alternate seeds read −1370.6, +67.8, −667.0, −2422.8, and −583.9 (mixed sign pattern `−+−−−`, base seed −727.4): under the registered rule, calibration adds nothing measurable at this sample size in the mild case. In the severe case (`lint` fn 0.35, `judge_panel` fn 0.12 and fp 0.04, `human_audit` fn 0.02), the five alternate-seed differences are all negative (−1290.5, −367.4, −2461.6, −1627.6, and −365.0, pattern `−−−−−`, base seed +67.4), reported under the registered rule as a net cost at this sample size. The per-tier estimates explain why: 600 calibration tasks contain only about 109 bad items, so a 95 percent upper credible bound inflates even untouched rare-error tiers (for example `human_audit` fn bound ~0.027 at zero observed misses vs 0.005 true) while raising `lint` and `judge_panel` bounds; against Q2's uncalibrated `[0.80, 0.99]` deceptive posteriors, believing cheap verification is noisier lowers the top `Verify(lint) -> Trust` cutoff (audit rate ~0.91 vs ~0.94 assumed) and lets extra deceptive tasks through unverified, which also explains why the true-rate oracle ceiling itself sits slightly below the optimistic assumed ladder on these miscalibrated posteriors.

## Robustness (v0.2, from benchmarks/results/robust_r*.json)

The v0.2 round re-examined the v0.1 margins under seed, grid, and load variation, under rules registered in advance (SCENARIO section 13). Most headlines survived. One did not, and it is downgraded here in the open, as the registration required.

**Downgraded: the Q4 search margin.** On the v0.1 seed the Pandora scheduler led cheapest-first by 32.5. Across five alternate seeds the margin reads +20.6, +5.5, −14.6, +21.5, and −32.1: it flips sign on two of five seeds (R2, `robust_r2.json`). Under the registered rule that is no margin, and the Q4 table above should be read as the two policies being indistinguishable at this scale. The margin does grow under cost-regime shifts (+96.5 at half probe costs, +137.6 at double), but a headline that depends on the seed is not a headline.

**Confirmed: the aggregation headlines.** The Q1 market gap replicates on all five alternate seeds (0.064 to 0.079, every bootstrap interval excluding zero), as does the Q5 herding gap (0.131 to 0.157, all intervals excluding zero). The Q2 ladder gap stays positive on every seed, though its size is seed-sensitive (17990 to 24572 against the v0.1 figure of 17917.6), so the ladder claim is directional, not a stable magnitude (R3, `robust_r3.json`).

**Confirmed and sharpened: monitoring.** The e-process holds its nominal level at every alpha (realized Type-I 0.005 at alpha 0.01, 0.040 at 0.05, 0.050 at 0.10), while the peeking z-test is inflated at every alpha (0.225, 0.485, 0.485); worst in relative terms at the strictest alpha, 22 times nominal. Its speed is bought with false alarms at every setting, not just the v0.1 one (R4, `robust_r4.json`).

**Refined: kantor.** On independent atoms kantor never separates from density-greedy at any registered shadow price or budget, and trails at high shadow prices. Under overlap penalties it separates cleanly (85.70 against 83.19), so its edge is specifically redundancy pricing, not selection in general (R1, `robust_r1.json`).

**Refined: pigou.** Under 1.5 times load the welfare margin grows (624.04 against fixed-fee 341.69), yet the controller's quoted price still never leaves the floor (range 0.0000 to 0.0003) under clearing alone, and value inflation still changes nothing for pigou while now costing the fixed-fee regime (341.69 down to 321.04). The v0.2 verdict: pigou's measured value is its selection rule; its dynamic pricing did not engage in either regime tested (R5, `robust_r5.json`).

**Confirmed: deviation regret.** VCG empirical regret is exactly 0.0000 at all three cost spreads, while first-price regret stays materially positive (0.7046, 1.3580, 1.3678). The middle spread reproduces the Q9 figure exactly, as it should (R6, `robust_r6.json`).

## Anatomy (v0.3, from benchmarks/results/v03_s*.json)

The v0.3 round took the three weaknesses v0.2 exposed plus the downgrade's open question, on terms registered in SCENARIO section 14.

**The ladder gap, decomposed (S1, `v03_s1.json`).** The gap's seed spread is not baseline-selection noise: the best static cutoff is 0.60 in 34 of 36 cells (the two exceptions are both at deceptive rate 0.20 on seed 20261201, at 600 and at 1200 tasks, where 0.90 wins). It is not sampling noise either: doubling the stream to 1200 tasks leaves the per-task spread where it was (at deceptive rate 0.12, 29.9 to 41.0 per task at 600 tasks and 30.6 to 39.1 at 1200). What the gap is, stably, is a function of the deceptive rate: roughly 15 to 22 per task at rate 0.06, 30 to 41 at 0.12, and 49 to 62 at 0.20, with the seed moving the figure by about a fifth around its rate level. The Q2 claim therefore reads: the ladder beats the best static cutoff at every rate and seed tested, by a per-task margin that grows with the deceptive rate; no single point magnitude is claimed.

**Pigou's price, exercised as designed (S2, `v03_s2.json`).** Closing the epoch loop through observe_epoch makes the price engage: it leaves the floor at epoch 40 and rises to 0.10064. It changes nothing economically. Welfare is 624.04 per epoch with the loop closed, exactly the clear-only figure, in every policy cell, because a price of 0.10 per unit against values of 5 to 50 still does not bind admission. The v0.2 verdict stands in sharper form: the pricing machinery works as designed and, at these scales, the selection rule remains the whole of pigou's measured value.

**Step size and price stability (Q17, `externality_stability.json`).** Section 19 asked whether step sizes chosen by pigou's own stability classification change S2's outcome against the fixed 0.125 step. The family is unmeasurable as registered, and the reason is itself the finding. The elasticity the registration computes from the construction's own distributions is exactly zero at the evaluation price: the minimum value density across the streams is 0.3467, so the fee gate binds only above a price of 0.3467, while S2's price path stays below 0.101 and admitted usage does not respond to price at the operating point. The package's classifiers validate elasticity above zero and refuse the input, so no blessed or condemned step exists to run, and the registered predictions stand untestable on this construction. The bench reports the refusal verbatim and does not rescue the family by moving the evaluation point. The 0.125 arm reproduces S2's observed loop exactly (welfare 624.04, price peak 0.10064) as the construction check. The stability theory's domain does not cover the operating point this suite's construction actually reaches.

**Price stability inside the classifier's domain (Q18, `externality_stability_domain.json`).** Section 20 moved the construction inside the classifier's stated domain, with values rescaled so densities overlap the reachable price range, and the elasticity now reproduces positive at 0.2533. The classifier produces its steps and classifies them (max_monotone 3.9477, monotone; max_stable 7.8954, marginal at the gain-2 boundary; the condemned 31.5816, unstable). The family is still unmeasurable in its theory arms, for a sharper reason: ResourceDimension validates step_size to at most 2, so the controller cannot be constructed with any of the steps its own classifier blesses at this elasticity. The classifier's constructible domain is elasticity at least 1, not the elasticity above 0 its own validation states, because below 1 its stable bound exceeds the controller's step cap. The bench records the construction refusal per arm and does not rescue the family by capping the steps at 2. The 0.125 arm runs and binds on this construction (BelowBaseFee rejections in every policy cell, welfare 56.21 per epoch), which is what separates the family from Q17: the price now reaches the gate, and the theory still cannot be exercised, this time at the constructor rather than the classifier.

**Price stability in the classifier's home regime (Q19, `externality_stability_regime.json`).** Section 21 put the construction where the classifier can finally run, with elasticity 10.3788 at the operating point and all four steps constructible, and the classifier's predictions hold. The max_monotone step (0.0964) settles without a single oscillation in every policy, exactly as its class promises. The max_stable step (0.1927) sits at its marginal boundary and behaves like it, with oscillation counts of 12, 8, and 9 hovering at the sustained threshold. The condemned step (0.7708, classified unstable) oscillates heavily in every policy (31 to 36 sign changes) and pays for it: welfare falls by 0.69 per epoch against the fixed step, every interval excluding zero, with ten to eleven BelowBaseFee rejections per epoch against none at the settled steps. On welfare the blessed steps match the fixed 0.125 step rather than beating it: max_monotone is identical to it (difference 0.000, because both settle at the same low fixed point where the elastic gate trims usage to target before the price needs to rise), and max_stable's differences include zero in every policy. The three-arc verdict on pigou's stability theory is now complete in both directions: outside its domain it cannot be exercised at all (Q17, Q18), and inside its domain its classifications describe the price path correctly, including the cost of ignoring them, while its step choices buy no welfare over the suite's constant on any construction measured.

**The kantor boundary (S3, `v03_s3.json`).** The separation boundary is clean and monotone in both axes. At penalty scale zero the margin is −0.02 at every group size (the Q11 tie). It crosses zero before scale 0.15 everywhere and grows with both scale and group size, reaching +15.93 at scale 0.5 with eight overlapping atoms. Kantor's edge turns on exactly where redundancy exists, and the dose-response is orderly.

**The search downgrade is final (S4, `v03_s4.json`).** At 1500 episodes the margins read +44.2 (base seed), +14.8, −4.0, and +23.2: seed 20261203 still flips. Under the rule registered in advance, the Q4 downgrade stands as final. The Pandora scheduler and cheapest-first are indistinguishable at every scale tested, and the README claims nothing more for weitzman on this family.

## Strong Simple Baselines (v0.5, from benchmarks/results/v05_*.json)

Locked in [`benchmarks/SCENARIO.md`](../benchmarks/SCENARIO.md) Section 18 and Amendment 19 across 5 fixed SplitMix64 seeds `[20261129, 20261201, 20261202, 20261203, 20261204]`. Losses and ties are reported with equal prominence to wins. No timing or machine fields appear below.

### Summary Scorecard

| Library | Strongest Simple Baseline | Library Mean | Baseline Mean | Margin (5-seed spread) | Sign Pattern | Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `pigou` | Value-sorted greedy (local cap) | 64,170.3 | 65,846.2 | -1,675.9 (-1,727.8 to -1,591.6) | `-----` | **Loss** |
| `walras` (alloc) | Exact Integer Program (task count) | 136 tasks | 160 tasks | -24 tasks (-24 to -24) | `-----` | **Loss** |
| `walras` (stack) | IP-160 + every check (no synth penalties) | +3,030.6 | +2,903.0 | +127.6 (-190.9 to +760.9) | `-+-+-` | **Tie** |
| `brierbook` (Q1) | Follow-the-Leader (`det_sig` oracle panel) | 0.0059 | 0.0045 | -0.0015 (-0.0022 to -0.0010) | `-----` | **Loss** (18/18 cells) |
| `brierbook` (no-oracle) | Follow-the-Leader (`r=0.12`, no oracle) | 0.0659 | 0.0654 | -0.0005 (-0.0016 to +0.0006) | `++---` | **Tie** |
| `chow` | Unconditional `judge_panel` on every task | 29,724.4 | 29,914.7 | -277.5 (-903.0 to +477.6) | `-+-+-` | **Tie** (panel won 10/18) |
| `wald` (fixed-p1 sweep) | Classic Wald SPRT (`p0=0.15, p1=0.30`) | 3,013.1 samp | 2,827.8 samp | -185.3 samp (-215.3 to -169.2) | `-----` | **Loss** vs SPRT; **Win** vs 10-look |
| `harsanyi` | Prune-once on workload 0 then reuse | 87.67 (exec) | 87.67 (exec) | +0.00 exec / -40.30 w/ 81-run cost | `00000` / `-----` | **Tie** (exec) / **Loss** (cost) |
| `weitzman` | Cheapest-first (R2 alt 5 seeds) | 25,823.4 | 25,823.2 | +0.2 (-32.1 to +21.5) | `++-+-` | **Tie** |
| `deror` (unlocked) | Plain priority queue (max valuation sort) | 575.93 | 536.48 | +39.45 (+38.16 to +41.38) | `+++++` | **Win** (unlocked); **Loss** w/ 25% locks |
| `vickrey` | Honest first-score (0% shirking) | 94.20 | 96.34 | -2.15 (-2.18 to -2.09) | `-----` | **Loss** (honest); **Win** (strategic) |
| `kamenica` (telemetry) | Fixed 4-bucket partition / raw dump | 19.9032 | 19.9014 | +0.0018 (+0.0015 to +0.0019) | `+++++` | **Win** (+0.009% practical tie vs 4-bin; fails if skeptical) |
| `kantor` (indep) | Value-per-token density greedy | 91.88 | 91.89 | -0.015 (-0.023 to +0.000) | `-0---` | **Loss** (indep); **Win** (+9.40 overlap) |

### Key Family Notes (`v05_*.json`)
- **`pigou`:** On seed 0 (`20261129`), `pigou` realized `65,220.1`, drop-overflow FIFO realized `65,182.3` (`+37.9`), and value-sorted greedy realized `66,811.7` (`-1,591.6`). Zero 429 rate-limit errors holds for all three local-capacity-checked contenders.
- **`walras`:** Exact IP fits `160` tasks (`frontend=104, infra=48, security=8, backend=0`) vs `walras` Fisher `136` (`33+56+27+20`) by dropping fairness across teams. On the 11-crate stack, keeping Section 5 artificial OFF penalties + `95`-task starvation gives `+1,529.8` (`+++++`), whereas giving the simple baseline IP-`160` + clean isolated costs flips the margin on 2/5 seeds (`-190.9` to `+760.9`, signs `-+-+-`, **Tie**).
- **`brierbook`:** In original Q1 (`det_sig` generated from `y`), Follow-the-Leader locks onto `det_sig` and wins all `18/18` cells (`0.0045` vs `0.0059`). Removing the `y`-derived oracle (`Panel B`) yields `0.0646` mean Brier loss across all 15 cells vs `0.0657` FTL and `0.0927` unweighted mean (**Tie** at central rate `0.12`, signs `++---`).
- **`chow`:** Unconditional `judge_panel` (`29,914.7`) beats the ladder (`29,724.4`) in `10/18` cells because fooled high-confidence deceptive items (`[0.80, 0.99]`) skip `judge_panel` under the ladder; `chow` still beats `human_audit`-every-time (`28,620.6`) and static confidence cutoffs (`9,311.7` at `0.12`).
- **`wald`:** Classic reject-only SPRT (`p0=0.15, p1=0.30`) uses `2,827.8` samples at `87.69%` accuracy and `3.54%` boundary FP vs `wald` (`3,013.1` samples, `87.34%` accuracy, `2.56%` FP). `wald` beats 10-look Bonferroni group sequential (`3,137.8` samples, `3.04%` FP) and beats both on Q3 unknown-rate drift (`0.05 -> 0.18` delay `54.9` vs `80.4`/`97.8`).
- **`harsanyi`:** Both `harsanyi` and exhaustive subset search evaluate all `81` DAG ideals per workload; `prune_once_reuse` profiles workload 0 once and reuses the same optimal subset for `87.67` net welfare (`+0.00` exec diff, `-40.30` amortized penalty when counting 81 evaluations/workload at `0.5/eval`).
- **`vickrey`:** Honest non-shirking contractors earn buyers `96.34` surplus under first-score routing vs `94.20` with `vickrey` escrow costs (`-2.15`), whereas strategic shirking reverses this cleanly (`94.20` vs `46.34`, `+47.86`).
