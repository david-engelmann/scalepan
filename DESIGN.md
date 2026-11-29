# scalepan — Design Record

The comparison and benchmarking suite for the Agent Economics repos.
This record is the deep dive that precedes the harness. It decides what
may honestly be compared, on what scenarios, with what metrics, and
what no result from this repo may ever claim. The locked scenario set
lives in `benchmarks/SCENARIO.md`; this record is its reasoning.

Authored 2026-11-29, before any scalepan harness code existed.

## 1. The question, stated carefully

The eleven Agent Economics repos (current names: `chow`, `wald`,
`brierbook`, `kantor`, `deror`, `pigou`, `weitzman`, `harsanyi`,
`vickrey`, `kamenica`, `walras`) each implement a mechanism for one
decision an autonomous agent system must make repeatedly: verify an
output, monitor a stream, aggregate judges, compile context, match
locks, price congestion, search tools, attribute credit, procure a
vendor, design a signal, clear a market.

"Compare the repos to each other" is therefore not one question. A
verification ladder and a congestion pricer never compete for the same
decision, so a single league table across all eleven would be a
category error dressed as a ranking. What can honestly be compared:

1. **Each mechanism against the strongest non-mechanism baseline for
   its own decision**, on identical inputs, with common random numbers.
   This is the primary comparison, and it is the one the suite's own
   history teaches: the quarantined walras 3.87x claim came from a
   tuned baseline and a tuned scenario. Every baseline here is either
   the best of a pre-registered grid or a standard method from the
   literature, never a strawman.
2. **Mechanisms that solve the same abstract problem by different
   means**, head to head, where such pairs genuinely exist (section 3).
3. **The composed stack against the composed heuristic stack**, which
   is exactly the walras Chunk B flagship (locked in
   `walras/benchmarks/SCENARIO.md`, results in
   `walras/benchmarks/results/economy_sweep.json` and
   `crate_ablation.json`). scalepan does not duplicate it; it cites it
   as the suite-level result and adds the per-decision resolution it
   cannot provide. Chunk B's Shapley ablation already answers "what is
   each crate worth inside this one composed economy" for that
   scenario, including its honest negative (pigou at -293.9). scalepan
   answers the prior question: "for this decision, is the mechanism
   better than the best simple alternative, and by how much, under
   what conditions does that reverse."

## 2. Taxonomy: four problem classes, one singleton

Grouping by the decision being made, not by the mathematics:

| Class | Decision | Members |
| :--- | :--- | :--- |
| Evaluation and trust | Is this output good, and is the stream still safe? | `brierbook` (aggregate forecasts), `chow` (verify at a cost), `wald` (monitor sequentially) |
| Selection under a budget | What do we acquire, inspect, or include, at what cost? | `weitzman` (sequential search), `kantor` (context compilation), `kamenica` (information channel design) |
| Allocation and exchange | Who gets the scarce resource, at what price or priority? | `walras` (market clearing), `vickrey` (procurement auction), `deror` (matching and lock netting), `pigou` (congestion pricing) |
| Attribution | Who caused the outcome? | `harsanyi` (alone) |

Consequences:

- **Within-class head-to-heads are meaningful only where the input and
  the loss are shared.** brierbook, chow, and wald chain together
  (aggregate, then verify, then monitor) more often than they compete;
  the honest comparisons are the chained ones in section 3 plus each
  against its own baseline.
- **harsanyi has no peer.** It is benchmarked against attribution
  baselines (leave-one-out, permutation Monte Carlo, random credit) on
  exactness, axiom violations, and runtime, which is a comparison
  against methods, not against a sibling repo. Any cross-repo ranking
  that includes harsanyi on a welfare axis is invalid, and scalepan
  will not produce one.
- **pigou and kantor are coupled by design** (pigou's shadow price is
  kantor's input in Chunk B). Comparing them against each other is
  meaningless; comparing the coupled pair against unpriced greedy
  compilation is the Chunk B ablation's job, already done.

## 3. The comparable subset for v0.1

Four comparisons satisfy all of: same inputs, same loss, a strong
baseline, a falsifiable margin. These are the v0.1 harness.

1. **Aggregation (brierbook).** One judge panel, one outcome stream.
   Contenders: brierbook `Market` (Cholesky LMSR, skill-weighted),
   unweighted arithmetic mean, coordinatewise median, majority vote on
   binarized forecasts, and the single best judge in hindsight
   (an oracle upper bound, reported as a bound, never as a contender).
   Metrics: mean Brier loss, mean log loss, calibration error. The
   panel includes correlated clones and one deceptive judge, because
   decorrelation is brierbook's stated reason to exist; a panel of
   independent judges would be a scenario tuned against the baseline.
2. **Verification (chow).** One posterior stream, one tier ladder.
   Contenders: chow `LadderPolicy` via its own `evaluate_frontier`,
   the best-of-grid static cutoff over a pre-registered grid, verify
   everything at the top tier, and trust everything. Metrics: net
   utility, verification spend, exploit loss, audit rate. Chow's
   frontier report already computes the static and verify-all
   baselines internally; scalepan drives it rather than reimplementing
   it, so the comparison inherits the crate's own accounting.
3. **Monitoring (wald).** One Bernoulli slip stream per regime.
   Contenders: wald `EProcess` (ONS, alpha 0.05), wald
   `ShiryaevRobertsDetector`, a fixed-window z-test (the Chunk B OFF
   rule), and a naive always-alarm / never-alarm pair as sanity
   bounds. Metrics: empirical Type-I rate under the null across many
   seeds (with binomial slack), mean detection delay under a shifted
   rate, and false-alarm count. An anytime-valid method's claim is a
   guarantee, so the null regime is the primary one; a detector that
   wins on delay by alarming constantly must lose on Type-I, in the
   same table.
4. **Search (weitzman).** One set of candidate boxes per episode.
   Contenders: weitzman `PandoraScheduler` via its own
   `evaluate_episodes`, which already reports best-of-all (exhaustive)
   and cheapest-first baselines on identical outcome matrices.
   Metrics: net utility, mean probes, total probe cost. scalepan
   generates the outcome matrices deterministically and reports the
   crate's own three-way comparison without re-deriving it.

Deferred to a later pre-registration, with reasons: allocation
head-to-heads (walras vs deror vs vickrey solve different allocation
problems; a shared scenario would need the Chunk B economy, which is
the AE seat's live surface), kantor vs MMR (already charged to kantor
in the AE brief's Phase 2), kamenica rate-utility frontier (charged to
kamenica Phase 2), harsanyi attribution accuracy (needs a ground-truth
coalitional game corpus, designed in the next registration).

## 3b. The agent decision-model axis (David's ruling, 2026-11-29)

The agents inside a scenario are themselves a variable, not a fixed
backdrop. Every scenario family declares the decision models its
agents run, chosen from a standing menu, and varies them deliberately:

- **Truthful**: agents report and act on their real signals.
- **Strategic**: agents shade, extremize, or misreport where the
  mechanism makes it profitable; the deviation profit is measured,
  not assumed away.
- **Adaptive**: agents herd, copy, learn, or reallocate across rounds
  in response to the mechanism's past outputs.
- **Adversarial**: agents coordinate against the mechanism (colluding
  clones, deceptive tasks crafted to fool the scorer).

A mechanism that wins only under truthful agents has a weaker claim
than one whose margin survives the strategic and adversarial cells,
and scalepan reports the margin per policy cell so the degradation,
where it exists, is the headline rather than a footnote. v0.1
implements this axis as Q5 (SCENARIO section 8): the aggregation
panel under truthful, adversarial-clone, strategic-shading, and
adaptive-herding policies, and as Q6 and Q7 (SCENARIO section 9):
the verification ladder under strategic and adaptive posterior
inflation, and the monitors under adaptive burst-timed slips.
Later families extend the same axis to procurement (shirking and
bid shading in vickrey's class).

Two refinements of the axis matter. First, several suite members
are themselves decision machinery, not neutral referees: chow
decides when verification is worth its cost, wald decides when an
evaluation has seen enough evidence, weitzman prices the decision
to keep searching. Those decision policies are also stress-tested
across the axis, because an adaptive participant aims at the
decision rule, not at the payoff table (Q6 inflates exactly the
posteriors chow's ladder reads). Second, this axis is where the
suite meets peira's discipline: peira measures the adversarial
robustness of decision models, and a mechanism whose participants
adapt and game it is a decision model under adversarial pressure.
scalepan's policy cells are the mechanism-design counterpart of
peira's attack cases, and the reporting rule is the same one peira
uses: a result counts per cell, under the named policy, never
pooled into a single reassuring average.

## 4. Scenario corpus design

- **Common random numbers everywhere.** One SplitMix64 stream per
  scenario family, explicit `u64` seeds, latent draws identical across
  contenders. A contender may change decisions, never the latent
  stream. This is the Chunk B rule, adopted unchanged.
- **Seeds are part of the registration.** v0.1 uses seed 20261129 for
  scalepan-native streams and reuses Chunk B's judge forecast formulas
  where the families overlap, so results can be cross-read.
- **Adversarial cells are pre-registered, not discovered.** Deceptive
  fraction, clone correlation, and slip-rate shift are grid parameters
  fixed in SCENARIO.md. Every grid cell is reported, including cells
  where a baseline ties or wins.
- **No scenario is tuned after a result exists.** Changes require a
  dated amendment in SCENARIO.md and a full regeneration, exactly as
  in Chunk B.

## 5. Metrics, and what each may claim

- **Welfare / net utility** (verification, search): sum of payoffs
  minus every cost the scenario charges. Claims are relative to the
  named baseline on the named scenario, nothing more. Welfare numbers
  from different scenario families are never added or ranked together.
- **Proper scores** (aggregation): Brier and log loss are proper, so a
  lower score is evidence about forecast quality on this stream. They
  say nothing about downstream welfare unless a decision rule consumes
  the forecast; scalepan does not claim otherwise.
- **Type-I rate and detection delay** (monitoring): Type-I is checked
  against the nominal alpha with binomial slack over the registered
  seed count. Delay is conditional on detection. Neither alone ranks a
  detector; both are always reported together.
- **Incentive and deviation measures**: where a contender is a
  mechanism (vickrey in later rounds), the metric is maximum
  profitable unilateral deviation over a registered instance set. v0.1
  contains no mechanism-design contender beyond the baselines above,
  so v0.1 reports no incentive claims.
- **Runtime**: library-only execution time per contender, measured by
  the harness over repeated runs (median and IQR), reported in the
  results JSON and never in any SVG, per the suite's provenance rule.
  Runtime compares implementations of the same decision only; a faster
  wrong answer is not a win, so runtime is always printed beside the
  quality metric, never alone.

## 6. Prior art this design follows

- Pre-registration and best-of-grid adversaries: the suite's own
  Chunk B protocol (walras SCENARIO.md), itself a response to the
  quarantined 3.87x claim.
- Proper scoring and forecast aggregation: Brier (1950); LMSR
  (Hanson); correlated-judge discounting is the design point of
  brierbook's Cholesky market.
- Costly state verification: Townsend (1979); Chow's theorem on
  optimal audit ladders is chow's namesake result.
- Anytime-valid inference: Ville's inequality; e-processes and
  confidence sequences (Howard et al.); Shiryaev-Roberts for
  changepoint detection. The fixed-window z-test baseline is the
  standard uncalibrated peeking procedure these methods replace.
- Pandora's Box: Weitzman (1979); the exhaustive and cheapest-first
  baselines are the crate's own registered comparators.
- Mechanism benchmarking generally: report the full grid, use common
  random numbers, and treat a tuned baseline as a protocol violation.
  There is no established cross-mechanism league table in the
  literature, which is itself evidence for section 1's position.

## 6b. External landscape (primary sources; rebuilt 2026-11-29 under David's big-decision research rule)

This section was rebuilt from primary sources after David's
widening order: the design record must be informed by the current
state of the art, not only by the eleven repos' internal logic.
Each entry names the primary source, the method scalepan adopts or
beats, and where the suite's ground is unoccupied. An earlier,
shorter version of this section shipped in v0.1.0; this rebuild
supersedes it, and SCENARIO Amendment 4 records the two method
adoptions that follow from it.

### Agent markets and mechanism design for agent economies

- Tomasev et al., "Virtual Agent Economies" (arXiv:2509.10147,
  2025, Google DeepMind). The framing paper for the field: agent
  economies classified by origin (emergent or intentional) and
  separateness (permeable or impermeable), with auction mechanisms
  for resource allocation and preference resolution, reputation
  management, and auditability named as the steerability levers.
  scalepan's suite is a parts kit for exactly those levers; the
  paper proposes the architecture but benchmarks no mechanism.
- Gemp et al., "Decentralized LLM Workflows via Sequential
  Auctions" (arXiv, Google DeepMind). The strongest empirical
  agent-market study: LLM agents buy and sell task state through
  sequential auctions under three protocols (first-price,
  second-price, Credit-Conserving Vickrey), four bidding
  algorithms, and imperfect competition with strategic bid
  shading. Its evaluation varies the bidder population and the
  protocol jointly, which is the decision-model axis applied to
  allocation; scalepan adopts that joint variation for its
  deferred allocation family and cites this as the bar.
- Dutting, Mirrokni, Paes Leme, Xu, Zuo, "Mechanism Design for
  Large Language Models" (WWW 2024; IJCAI 2025 extended abstract).
  Auctions where agents' preferences are themselves LLMs, with
  token-by-token aggregation and incentive properties reduced to a
  monotonicity condition. Establishes that mechanism design for
  LLM participants is a live research field with its own
  solution concepts, not an application of textbook auctions.
- Yang et al., "Agent Exchange: Shaping the Future of AI Agent
  Economics" (arXiv:2507.03904, 2025). AEX, a real-time-bidding
  style exchange architecture for agent marketplaces (user-side
  platform, agent-side platform, agent hubs, data platform).
  Infrastructure proposal, no comparative evaluation; scalepan
  supplies the missing evaluation layer for mechanisms of this
  kind.
- Alazraki et al., "Scaling Small Agents Through Strategy
  Auctions" (SALE). Agents bid strategic plans scored by a
  cost-value mechanism; per-task routing by auction beats static
  routers on cost and quality. Direct evidence that
  kantor/weitzman-style selection mechanisms are the field's
  current frontier for agent routing, and that the comparison
  form is mechanism versus strongest router baseline, as
  registered here.
- The commerce protocols are primary sources too: Google's Agent
  Payments Protocol (AP2, September 2025) with cryptographically
  signed intent and cart mandates, and OpenAI/Stripe's Agentic
  Commerce Protocol (ACP, September 2025) with delegated payment
  tokens. Both define how agent transactions will actually be
  authorized and settled; neither evaluates the mechanisms that
  decide among agents. AP2's mandate is, in mechanism terms, a
  registered commitment device, and scalepan's pre-registration
  discipline is its research analogue.

### Compute and tool allocation by auction and pricing

- Harris, Prasad, Trockman, Haghtalab, Jordan, "Inference
  Auctions" (arXiv:2609.40070, 2026). The first auction for LLM
  inference priority: users bid for queue position, VCG payments
  computed efficiently over cache-aware (DFS) schedules, welfare
  up with latency and cache utilization preserved on SGLang. The
  evaluation standard it sets, welfare reported jointly with the
  systems quantities the mechanism must not degrade, is the form
  scalepan's Q4 and deferred allocation families follow: never
  welfare alone.
- Ghodsi et al., "Dominant Resource Fairness" (NSDI 2011). The
  canonical multi-resource allocation mechanism, defined by four
  properties: sharing incentive, strategy-proofness,
  envy-freeness, Pareto efficiency. scalepan adopts the property
  checklist as reporting requirements for any allocation
  comparison (Amendment 4): a welfare win that fails
  strategy-proofness checks is reported as such.
- The classical foundations the suite implements and is judged
  against: Myerson (1981) optimal auctions, Vickrey (1961),
  Clarke (1971) and Groves (1973) for VCG, Eisenberg and Gale
  (1959) for Fisher-market equilibrium (walras), Weitzman (1979)
  for optimal sequential search (weitzman), Townsend (1979) for
  costly state verification (chow), Gale and Shapley (1962) for
  stable matching.

### Reputation and credit systems

- Kamvar, Schlosser, Garcia-Molina, "The EigenTrust Algorithm
  for Reputation Management in P2P Networks" (WWW 2003). Global
  trust as the principal eigenvector of normalized local trust,
  evaluated under colluding malicious peers. The evaluation
  lesson scalepan inherits: a reputation mechanism is only
  evaluated under adversarial coalitions, never on honest traffic
  alone, which Q5's adversarial-clone cell applies to brierbook.
- Vishnumurthy, Chandrakumar, Sirer, "KARMA: A Secure Economic
  Framework for Peer-to-Peer Resource Sharing" (2003). Credit
  with bank-set accountability: every participant's balance is
  maintained by a quorum of peers, making credit itself an
  auditable mechanism. brierbook's stake-and-settle design sits
  in this lineage; the deferred reputation work compares
  score-based trust against credit-based trust under the same
  adversarial cells.
- Josang's beta reputation system (2001) and Prelec's Bayesian
  Truth Serum (Science, 2004) bound the design space: subjective
  probability aggregation of ratings on one side, incentive-
  compatible elicitation without verification on the other.
  Chen and Pennock's market scoring rules and Hanson's LMSR
  (2003) are the forecasting-market machinery brierbook builds
  on, and the standard its aggregation numbers are read against.

### Forecasting and scoring harnesses

- Karger et al., "ForecastBench: A Dynamic Benchmark of AI
  Forecasting Capabilities" (arXiv:2409.19839, ICLR 2025). The
  current standard for forecast evaluation: questions about
  future events only, so no leakage; expert, public, and model
  forecasters on identical questions; bootstrapped confidence
  intervals on headline claims. Two adoptions: uncertainty beside
  every headline number (Amendment 4), and the principle that a
  forecasting claim is only as good as its anti-leakage
  discipline, which in scalepan's synthetic setting translates to
  pre-registered streams the mechanism cannot have been tuned on.
- Gneiting and Raftery, "Strictly Proper Scoring Rules,
  Prediction, and Estimation" (JASA, 2007). The foundation:
  proper scores are the unique honest way to grade probabilistic
  forecasts, and Murphy's decomposition separates calibration
  from refinement. scalepan's core implements exactly this
  scoring family, and Q1 reports ECE beside Brier for the same
  reason.
- Howard, Ramdas, McAuliffe, Sekhon, "Time-Uniform,
  Nonparametric, Nonasymptotic Confidence Sequences" (Annals of
  Statistics, 2021), building on Ville (1939). The anytime-valid
  standard behind wald: a monitor's Type-I claim is a claim about
  optional continuation, and Q3's design (null regime primary,
  delay never reported without the realized Type-I rate) is this
  literature applied as evaluation discipline.

### Multi-agent evaluation and benchmark methodology

- Lanctot et al., "OpenSpiel" (2019). The reference framework
  for game-theoretic evaluation; its central lesson is that raw
  win rates are meaningless without the opponent pool, so the
  field uses pool-independent measures (exploitability,
  NashConv). scalepan's counterpart is the maximum profitable
  deviation under a best-of-grid adversary: never a score against
  one fixed opponent.
- Leibo et al., "Scalable Evaluation of Multi-Agent
  Reinforcement Learning with Melting Pot" (ICML 2021).
  Evaluation as generalization to novel co-players, with the
  substrate/scenario separation: fixed simulation substrates,
  registered scenario variations on top. This is the direct
  ancestor of the decision-model axis in section 3b, and
  scalepan's scenario files follow its separation.
- Eckman et al., SimOpt (ACM TOMACS and Winter Simulation
  Conference). The mature testbed for comparing stochastic
  solvers: shared problem library, automated common random
  numbers with stream control, bootstrapped error estimates by
  default. scalepan adopts all three defaults. Recent paired-seed
  work in multi-agent economic simulation confirms the size of
  the prize: pairing recovers most of the power independent runs
  discard.
- Dutting et al., "Optimal Auctions through Deep Learning"
  (ICML 2019; CACM 2021). RegretNet evaluates mechanisms by
  empirical regret, the measured gain from optimal misreporting,
  rather than assumed truthfulness. Amendment 4 adopts this form
  for the deferred vickrey family: deviation profit reported as
  empirical regret against a searched best response, the
  strongest incentive evidence simulation can give.
- The agent-eval mainstream: HELM (Liang et al., 2022,
  multi-metric reporting as an institutional norm), AgentBench
  (Liu et al., 2023, one agent across eight environments),
  SWE-bench (Jimenez et al., 2024, functionally verified
  outcomes), Inspect (UK AISI, evals as versioned reproducible
  code), METR's task-suite practice. scalepan inherits their
  shared norms: versioned task sets, published harness code,
  functional rather than judged outcomes wherever the domain
  allows, and results that name the exact policy the agent ran.

### The frontier claim

No source above benchmarks a heterogeneous mechanism library per
decision, across decision-model variation, under a pre-registered
integrity protocol. The MARL suites benchmark policies inside
shared games; the mechanism literature benchmarks one family at a
time; the agent-market papers propose architectures and evaluate
single mechanisms against routers or fixed opponents; the
commerce protocols specify transactions and evaluate nothing.
The unoccupied ground, and scalepan's claim, is the cross-product:
eleven mechanisms, four decision classes, four decision-model
policies, every comparison pre-registered with its strongest
baseline and its uncertainty attached. The proof design is the
protocol itself: if the margins in section 8 of the README
survive the registered adversarial cells with intervals that
exclude zero, the claim stands on evidence no single-mechanism
paper produces; where a margin fails or an interval crosses zero,
that is published too, because the full-grid honesty rule is what
makes the surviving claims worth believing.

## 7. Architecture

House pattern, unchanged: a pure Rust core crate (`crates/scalepan`,
only `serde` and `thiserror`, `forbid(unsafe_code)`) holding the
deterministic benchmark primitives every comparison shares —
SplitMix64, paired-difference statistics, proper scores, exact Shapley
for small coalition games, and the results schema — plus a thin PyO3
wrapper (`crates/scalepan-py`). The Python harness under `benchmarks/`
imports the eleven suite packages and drives them; it holds no
mechanism logic of its own beyond scenario generation and baseline
implementations simple enough to audit at a glance. Every number in
the README traces to `benchmarks/results/*.json`.

## 8. Integrity rules (standing)

1. SCENARIO.md locks before harness code; amendments are dated and
   regenerate everything.
2. The quarantined 3.87x claim never appears except as a warning.
3. No cross-class league table. No single "best repo" claim.
4. Every grid cell reported, including losses.
5. No publishing to any registry without David's Phase 4 word.
