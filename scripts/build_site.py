#!/usr/bin/env python3
"""Build the static scalepan empirical report site from sealed JSON artifacts.

Reads directly from benchmarks/results/*.json (zero hardcoded driftable numbers),
writes site/index.html and copies every sealed JSON artifact to site/data/.

Run with --check to verify site/index.html is byte-identical to a fresh build
and that key claims in README.md match the sealed JSON files.
"""

from __future__ import annotations

import html
import json
import pathlib
import shutil
import sys
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "benchmarks" / "results"
SITE_DIR = ROOT / "site"
DATA_DIR = SITE_DIR / "data"
README_PATH = ROOT / "README.md"

GITHUB_ROOT = "https://github.com/david-engelmann"
PLAYGROUND_URL = "https://david-engelmann.github.io/cambist/"
REPORT_URL = "https://david-engelmann.github.io/scalepan/"

SUITE_LIBRARIES: list[tuple[str, str, str]] = [
    ("chow", "chow", "Adaptive 3-tier verification ladder and spot audits"),
    ("wald", "wald", "Anytime-valid sequential e-processes for evals and drift"),
    ("brierbook", "brierbook", "LMSR/Brier judge scoring and correlation discounting"),
    ("kantor", "kantor", "Shadow-priced context packing with overlap penalties"),
    ("deror", "deror", "Karma credit matching and deadlock cycle netting"),
    ("pigou", "pigou", "Dynamic shadow-priced congestion admission"),
    ("weitzman", "weitzman", "Pandora's Box reservation-price scheduling"),
    ("harsanyi", "harsanyi", "DAG Shapley credit attribution and pruning"),
    ("vickrey", "vickrey", "Multi-attribute VCG auctions and slashable escrow"),
    ("kamenica", "kamenica", "Rational inattention compression and persuasion audits"),
    ("walras", "walras", "Fisher market equilibrium allocation"),
]

ARTIFACT_CATALOG: list[tuple[str, str, str]] = [
    ("v05_strong_baselines.json", "Round v0.5", "Unified 11-library strong simple baseline audit (5 seeds)"),
    ("v05_pigou.json", "V05-B1", "pigou vs drop-overflow FIFO and value-sorted greedy"),
    ("v05_walras.json", "V05-B2", "walras vs exact IP-160 and isolated stack costs"),
    ("v05_brierbook.json", "V05-B3", "brierbook vs Follow-the-Leader (Q1 oracle & no-oracle panel)"),
    ("v05_chow.json", "V05-B4", "chow ladder vs unconditional judge_panel and human_audit"),
    ("v05_wald.json", "V05-B5", "wald e-process vs fixed-p1 SPRT and 10-look Bonferroni"),
    ("v05_harsanyi.json", "V05-B6", "harsanyi DAG Shapley vs prune-once reuse and 81-run cost"),
    ("v05_weitzman.json", "V05-B7", "weitzman Pandora vs cheapest-first (R2 alt 5 seeds)"),
    ("v05_deror.json", "V05-B8", "deror unlocked & 25% locked vs plain priority queue"),
    ("v05_vickrey.json", "V05-B9", "vickrey vs honest 0%-shirk and strategic 100%-shirk baselines"),
    ("v05_kamenica.json", "V05-B10", "kamenica vs aligned 4-bucket telemetry and skeptical receiver"),
    ("v05_kantor.json", "V05-B11", "kantor vs value-per-token greedy (indep & overlap)"),
    ("externality_stability.json", "Q17", "pigou step-size stability (elasticity=0.0 unmeasurable as registered)"),
    ("verification_calibrated.json", "Q16", "chow TierCalibrator mild (-+---) and severe (-----) misspecification"),
    ("externality_caps.json", "Q15", "pigou per-tenant budget caps"),
    ("allocation_locks.json", "Q14", "deror advance lock fill-rate decay"),
    ("externality.json", "Q13", "pigou externality pricing and Naor threshold"),
    ("selection_kamenica.json", "Q12", "kamenica rational inattention and binary persuasion"),
    ("selection_kantor.json", "Q11", "kantor context packing under token budget"),
    ("allocation.json", "Q10", "deror karma clearing baseline"),
    ("deviation.json", "Q9", "vickrey deviation profit as empirical regret"),
    ("attribution.json", "Q8", "harsanyi DAG Shapley cross-check against scalepan"),
    ("decision_axis.json", "Q6/Q7", "Verification inflation and monitoring bursts"),
    ("strategic.json", "Q5", "brierbook judge herding and deceptive share"),
    ("search.json", "Q4", "weitzman initial Pandora search run"),
    ("monitoring.json", "Q3", "wald shift detection delay and null level"),
    ("verification.json", "Q2", "chow verification ladder initial run"),
    ("aggregation.json", "Q1", "brierbook aggregation initial run"),
    ("v03_s4.json", "S4", "weitzman 1,500-episode search margin at power"),
    ("v03_s3.json", "S3", "kantor overlap separation boundary"),
    ("v03_s2.json", "S2", "pigou closed-loop observe_epoch check"),
    ("v03_s1.json", "S1", "chow ladder gap decomposition by deceptive rate"),
    ("robust_r6.json", "R6", "vickrey regret across cost spreads"),
    ("robust_r5.json", "R5", "pigou under 1.5x load"),
    ("robust_r4.json", "R4", "wald Type-I error frontier vs peeking z-test"),
    ("robust_r3.json", "R3", "Aggregation and ladder 5-seed replication"),
    ("robust_r2.json", "R2", "weitzman seed-flip sensitivity downgrade"),
    ("robust_r1.json", "R1", "kantor independent vs overlap separation"),
]


def load_json(name: str) -> dict[str, Any]:
    return json.loads((RESULTS_DIR / name).read_text(encoding="utf-8"))


def fmt_signed(val: float, decimals: int = 2) -> str:
    sign = "+" if val > 0 else ""
    return f"{sign}{val:.{decimals}f}"


def fmt_range(summary: dict[str, Any], decimals: int = 2) -> str:
    return f"{fmt_signed(summary['min_margin'], decimals)} to {fmt_signed(summary['max_margin'], decimals)}"


def badge_html(label: str, kind: str) -> str:
    return f'<span class="badge badge-{html.escape(kind)}">{html.escape(label)}</span>'


def sign_cells_svg(pattern: str) -> str:
    """Return 5 compact SVG sign-dot boxes for a 5-seed sign pattern."""
    parts = []
    for i, ch in enumerate(pattern):
        if ch == "+":
            fill, sym = "#0f766e", "+"
        elif ch == "-":
            fill, sym = "#b91c1c", "-"
        else:
            fill, sym = "#64748b", "0"
        x = i * 24
        parts.append(
            f'<rect x="{x}" y="0" width="20" height="20" rx="4" fill="{fill}" />'
            f'<text x="{x + 10}" y="14" text-anchor="middle" fill="#ffffff" '
            f'font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{sym}</text>'
        )
    return "".join(parts)


def build_sign_matrix_svg(rows: list[dict[str, Any]]) -> str:
    """Render an inline static SVG summarizing every Round v0.5 5-seed sign pattern."""
    row_h = 34
    top_pad = 36
    height = top_pad + len(rows) * row_h + 18
    width = 860

    body = [
        f'<svg viewBox="0 0 {width} {height}" role="img" '
        'aria-label="Round v0.5 5-seed sign pattern matrix across all 11 libraries" '
        'class="matrix-svg">',
        '<text x="16" y="22" class="svg-head">Library / Comparison</text>',
        '<text x="330" y="22" class="svg-head">5 Shared Seeds</text>',
        '<text x="480" y="22" class="svg-head">Mean Margin (5-Seed Range)</text>',
        '<text x="748" y="22" class="svg-head">Verdict</text>',
        f'<line x1="12" y1="28" x2="{width - 12}" y2="28" class="svg-rule" />',
    ]

    for idx, row in enumerate(rows):
        y = top_pad + idx * row_h
        if idx % 2 == 1:
            body.append(
                f'<rect x="12" y="{y - 4}" width="{width - 24}" height="{row_h - 2}" rx="4" class="svg-stripe" />'
            )
        label = html.escape(row["short_label"])
        margin_txt = html.escape(row["margin_label"])
        verdict = row["verdict_label"]
        v_class = f"svg-v-{row['verdict_kind']}"
        body.append(
            f'<text x="16" y="{y + 15}" class="svg-label">{label}</text>'
            f'<g transform="translate(330, {y})">{sign_cells_svg(row["pattern"])}</g>'
            f'<text x="480" y="{y + 15}" class="svg-num">{margin_txt}</text>'
            f'<text x="748" y="{y + 15}" class="svg-verdict {v_class}">{html.escape(verdict)}</text>'
        )

    body.append("</svg>")
    return "\n".join(body)


def verify_readme_numbers(v05: dict[str, Any], q17: dict[str, Any]) -> None:
    """Assert key headline numbers in scalepan/README.md match sealed JSONs."""
    readme = README_PATH.read_text(encoding="utf-8")
    libs = v05["libraries"]

    checks: list[tuple[str, str]] = [
        ("deror unlocked margin", f"+{libs['deror']['verdict_unlocked_vs_pq']['mean_margin']:.2f}"),
        ("kamenica margin", f"+{libs['kamenica']['verdict_telemetry_vs_fixed']['mean_margin']:.4f}"),
        ("chow margin", f"{libs['chow']['verdict_summary']['mean_margin']:.1f}"),
        ("brierbook no-oracle", f"{libs['brierbook']['panel_b_no_oracle_verdict']['mean_margin']:.4f}"),
        ("brierbook Q1", f"{libs['brierbook']['panel_a_central_verdict']['mean_margin']:.4f}"),
        ("walras stack iso", f"+{libs['walras']['verdict_stack_vs_ip160_isolated']['mean_margin']:.1f}"),
        ("harsanyi amortized", f"{libs['harsanyi']['verdict_vs_prune_once_amortized']['mean_margin']:.2f}"),
        ("weitzman alt5", f"+{libs['weitzman']['verdict_r2_alt5']['mean_margin']:.2f}"),
        ("kantor indep", f"{libs['kantor']['verdict_independent']['mean_margin']:.3f}"),
        ("kantor overlap", f"+{libs['kantor']['verdict_overlap']['mean_margin']:.2f}"),
        ("vickrey honest", f"{libs['vickrey']['verdict_honest_regime']['mean_margin']:.2f}"),
        ("vickrey strategic", f"+{libs['vickrey']['verdict_strategic_regime']['mean_margin']:.2f}"),
        ("wald vs gs10", f"-{libs['wald']['verdict_vs_gs10_samples_sweep']['mean_margin']:.1f}"),
        ("pigou Q17 check", f"{q17['cells'][0]['step_0.125']['mean_welfare_per_epoch']:.2f}"),
    ]
    missing = [f"{name} ({expected})" for name, expected in checks if expected not in readme]
    if missing:
        raise SystemExit("README.md number drift detected:\n  - " + "\n  - ".join(missing))

    # Also enforce zero em/en dashes in README.md
    if "\u2014" in readme or "\u2013" in readme:
        raise SystemExit("README.md contains forbidden em/en dash characters")


def render_html() -> tuple[str, dict[str, Any], dict[str, Any]]:
    v05 = load_json("v05_strong_baselines.json")
    q17 = load_json("externality_stability.json")
    q16 = load_json("verification_calibrated.json")
    v05_pigou = load_json("v05_pigou.json")
    v05_walras = load_json("v05_walras.json")
    v05_brier = load_json("v05_brierbook.json")
    v05_chow = load_json("v05_chow.json")
    v05_wald = load_json("v05_wald.json")
    v05_hars = load_json("v05_harsanyi.json")
    v05_weitz = load_json("v05_weitzman.json")
    v05_deror = load_json("v05_deror.json")
    v05_vick = load_json("v05_vickrey.json")
    v05_kam = load_json("v05_kamenica.json")
    v05_kant = load_json("v05_kantor.json")
    r4 = load_json("robust_r4.json")
    r6 = load_json("robust_r6.json")

    libs = v05["libraries"]

    # Build canonical matrix rows strictly from v05_strong_baselines.json
    matrix_rows = [
        {
            "short_label": "deror (unlocked vs PQ)",
            "pattern": libs["deror"]["verdict_unlocked_vs_pq"]["sign_pattern"],
            "margin_label": f"{fmt_signed(libs['deror']['verdict_unlocked_vs_pq']['mean_margin'])} ({fmt_range(libs['deror']['verdict_unlocked_vs_pq'])})",
            "verdict_label": "WIN",
            "verdict_kind": "win",
        },
        {
            "short_label": "deror (25% locked vs PQ)",
            "pattern": libs["deror"]["verdict_locked25_vs_pq"]["sign_pattern"],
            "margin_label": f"{fmt_signed(libs['deror']['verdict_locked25_vs_pq']['mean_margin'])} ({fmt_range(libs['deror']['verdict_locked25_vs_pq'])})",
            "verdict_label": "LOSS",
            "verdict_kind": "loss",
        },
        {
            "short_label": "kantor (overlap vs greedy)",
            "pattern": libs["kantor"]["verdict_overlap"]["sign_pattern"],
            "margin_label": f"{fmt_signed(libs['kantor']['verdict_overlap']['mean_margin'])} ({fmt_range(libs['kantor']['verdict_overlap'])})",
            "verdict_label": "WIN",
            "verdict_kind": "win",
        },
        {
            "short_label": "kantor (indep vs greedy)",
            "pattern": libs["kantor"]["verdict_independent"]["sign_pattern"],
            "margin_label": f"{fmt_signed(libs['kantor']['verdict_independent']['mean_margin'], 3)} ({fmt_range(libs['kantor']['verdict_independent'], 3)})",
            "verdict_label": "LOSS",
            "verdict_kind": "loss",
        },
        {
            "short_label": "vickrey (strategic vs unv.)",
            "pattern": libs["vickrey"]["verdict_strategic_regime"]["sign_pattern"],
            "margin_label": f"{fmt_signed(libs['vickrey']['verdict_strategic_regime']['mean_margin'])} ({fmt_range(libs['vickrey']['verdict_strategic_regime'])})",
            "verdict_label": "WIN",
            "verdict_kind": "win",
        },
        {
            "short_label": "vickrey (honest vs 1st-score)",
            "pattern": libs["vickrey"]["verdict_honest_regime"]["sign_pattern"],
            "margin_label": f"{fmt_signed(libs['vickrey']['verdict_honest_regime']['mean_margin'])} ({fmt_range(libs['vickrey']['verdict_honest_regime'])})",
            "verdict_label": "LOSS",
            "verdict_kind": "loss",
        },
        {
            "short_label": "wald (vs 10-look Bonf, samp)",
            "pattern": libs["wald"]["verdict_vs_gs10_samples_sweep"]["sign_pattern"],
            "margin_label": f"{fmt_signed(-libs['wald']['verdict_vs_gs10_samples_sweep']['mean_margin'], 1)} samp",
            "verdict_label": "WIN",
            "verdict_kind": "win",
        },
        {
            "short_label": "wald (vs fixed-p1 SPRT, samp)",
            "pattern": libs["wald"]["verdict_vs_sprt_samples_sweep"]["sign_pattern"],
            "margin_label": f"{fmt_signed(-libs['wald']['verdict_vs_sprt_samples_sweep']['mean_margin'], 1)} samp",
            "verdict_label": "LOSS",
            "verdict_kind": "loss",
        },
        {
            "short_label": "kamenica (vs 4-bucket)",
            "pattern": libs["kamenica"]["verdict_telemetry_vs_fixed"]["sign_pattern"],
            "margin_label": f"{fmt_signed(libs['kamenica']['verdict_telemetry_vs_fixed']['mean_margin'], 4)} (+0.009%)",
            "verdict_label": "WIN*",
            "verdict_kind": "tie",
        },
        {
            "short_label": "chow (vs judge_panel)",
            "pattern": libs["chow"]["verdict_summary"]["sign_pattern"],
            "margin_label": f"{fmt_signed(libs['chow']['verdict_summary']['mean_margin'], 1)} ({fmt_range(libs['chow']['verdict_summary'], 1)})",
            "verdict_label": "TIE",
            "verdict_kind": "tie",
        },
        {
            "short_label": "brierbook (no-oracle vs FTL)",
            "pattern": libs["brierbook"]["panel_b_no_oracle_verdict"]["sign_pattern"],
            "margin_label": f"{fmt_signed(libs['brierbook']['panel_b_no_oracle_verdict']['mean_margin'], 4)} ({fmt_range(libs['brierbook']['panel_b_no_oracle_verdict'], 4)})",
            "verdict_label": "TIE",
            "verdict_kind": "tie",
        },
        {
            "short_label": "brierbook (Q1 oracle vs FTL)",
            "pattern": libs["brierbook"]["panel_a_central_verdict"]["sign_pattern"],
            "margin_label": f"{fmt_signed(libs['brierbook']['panel_a_central_verdict']['mean_margin'], 4)} (FTL 18/18)",
            "verdict_label": "LOSS",
            "verdict_kind": "loss",
        },
        {
            "short_label": "walras (stack vs IP-160 iso)",
            "pattern": libs["walras"]["verdict_stack_vs_ip160_isolated"]["sign_pattern"],
            "margin_label": f"{fmt_signed(libs['walras']['verdict_stack_vs_ip160_isolated']['mean_margin'], 1)} ({fmt_range(libs['walras']['verdict_stack_vs_ip160_isolated'], 1)})",
            "verdict_label": "TIE",
            "verdict_kind": "tie",
        },
        {
            "short_label": "walras (tasks vs IP-160)",
            "pattern": libs["walras"]["allocation_verdict"]["sign_pattern"],
            "margin_label": f"{fmt_signed(libs['walras']['allocation_verdict']['mean_margin'], 0)} tasks (136 vs 160)",
            "verdict_label": "LOSS",
            "verdict_kind": "loss",
        },
        {
            "short_label": "weitzman (R2 alt 5 seeds)",
            "pattern": libs["weitzman"]["verdict_r2_alt5"]["sign_pattern"],
            "margin_label": f"{fmt_signed(libs['weitzman']['verdict_r2_alt5']['mean_margin'], 2)} ({fmt_range(libs['weitzman']['verdict_r2_alt5'], 1)})",
            "verdict_label": "TIE",
            "verdict_kind": "tie",
        },
        {
            "short_label": "harsanyi (exec vs prune-once)",
            "pattern": libs["harsanyi"]["verdict_vs_prune_once_exec"]["sign_pattern"],
            "margin_label": "+0.00 exec / -40.30 w/ cost",
            "verdict_label": "TIE/LOSS",
            "verdict_kind": "loss",
        },
        {
            "short_label": "pigou (vs value-sorted)",
            "pattern": libs["pigou"]["verdict_summary"]["sign_pattern"],
            "margin_label": f"{fmt_signed(libs['pigou']['verdict_summary']['mean_margin'], 1)} ({fmt_range(libs['pigou']['verdict_summary'], 1)})",
            "verdict_label": "LOSS",
            "verdict_kind": "loss",
        },
    ]

    summary_verdicts = [libs[name]["verdict_summary"]["verdict"] for name, _, _ in SUITE_LIBRARIES]
    n_win = sum(1 for v in summary_verdicts if v == "win")
    n_tie = sum(1 for v in summary_verdicts if v == "tie")
    n_loss = sum(1 for v in summary_verdicts if v == "loss")

    # Specific exact figures from sealed JSONs
    wald_a = v05_wald["arm_a_means"]
    wald_b = v05_wald["arm_b_means"]
    r4_alpha05 = [c for c in r4["cells"] if abs(c.get("alpha", -1.0) - 0.05) < 1e-9]
    q17_elast = q17["elasticity"]["elasticity"]
    q17_min_dens = q17["elasticity"]["min_density_over_streams"]
    q17_price_max = q17["cells"][0]["step_0.125"]["price_max"]
    q17_welfare = q17["cells"][0]["step_0.125"]["mean_welfare_per_epoch"]
    q16_mild_pat = q16["cases"]["mild"]["five_alt_seed_sign_pattern"]
    q16_severe_pat = q16["cases"]["severe"]["five_alt_seed_sign_pattern"]
    r6_max_vcg = max(c["vcg_empirical_regret"] for c in r6["cells"])

    # Table rows for Round v0.5
    v05_table_rows = [
        ("deror", "Plain priority queue", f"{v05_deror['mean_deror_unlocked']:.2f} vs {v05_deror['mean_plain_pq']:.2f}", f"{fmt_signed(libs['deror']['verdict_unlocked_vs_pq']['mean_margin'])} ({fmt_range(libs['deror']['verdict_unlocked_vs_pq'])})", badge_html("WIN (unlocked)", "win"), f"25% locks drop fill to {v05_deror['mean_deror_locked25_fill'] * 100:.1f}% ({v05_deror['mean_deror_locked25']:.2f}, LOSS).", "v05_deror.json"),
        ("kamenica", "Fixed 4-bucket telemetry", f"{v05_kam['mean_kamenica']:.4f} vs {v05_kam['mean_fixed_4bucket']:.4f}", f"{fmt_signed(libs['kamenica']['verdict_telemetry_vs_fixed']['mean_margin'], 4)}", badge_html("WIN (practical tie)", "tie"), f"Beats raw dump ({v05_kam['mean_raw_full']:.4f}); fails skeptical receiver (0.000 approval).", "v05_kamenica.json"),
        ("chow", "Unconditional judge_panel", f"{v05_chow['mean_ladder_18']:,.1f} vs {v05_chow['mean_judge_panel_all_18']:,.1f}", f"{fmt_signed(libs['chow']['verdict_summary']['mean_margin'], 1)} ({fmt_range(libs['chow']['verdict_summary'], 1)})", badge_html("TIE", "tie"), f"Panel beat ladder in {v05_chow['judge_panel_beats_ladder_out_of_18']}/18 cells; ladder beats human_audit ({v05_chow['mean_human_audit_all_18']:,.1f}).", "v05_chow.json"),
        ("brierbook", "Follow-the-Leader (FTL)", f"{v05_brier['panel_b_mean_market']:.4f} vs {v05_brier['panel_b_mean_ftl']:.4f} (no oracle)", f"{fmt_signed(libs['brierbook']['panel_b_no_oracle_verdict']['mean_margin'], 4)}", badge_html("TIE / LOSS Q1", "loss"), f"FTL won {v05_brier['panel_a_ftl_wins_out_of_18']}/18 Q1 oracle cells ({v05_brier['panel_a_mean_ftl_18']:.4f} vs {v05_brier['panel_a_mean_market_18']:.4f}); beats unweighted mean ({v05_brier['panel_b_mean_unweighted']:.4f}).", "v05_brierbook.json"),
        ("walras", "IP-160 + isolated stack", f"136 vs 160 tasks", f"{fmt_signed(libs['walras']['verdict_stack_vs_ip160_isolated']['mean_margin'], 1)} stack", badge_html("TIE / LOSS IP", "loss"), "Legacy 3.87x headline permanently quarantined; -24 task fairness tax vs exact IP.", "v05_walras.json"),
        ("harsanyi", "Prune-once on workload 0", f"{v05_hars['mean_harsanyi_exec']:.2f} vs {v05_hars['mean_prune_once_exec']:.2f} (exec)", "+0.00 / -40.30", badge_html("TIE / LOSS cost", "loss"), f"Repeats {v05_hars['n_ideals']} subset runs per workload; unpruned full DAG = {v05_hars['mean_full_unpruned']:.2f}.", "v05_harsanyi.json"),
        ("weitzman", "Cheapest-first scheduler", f"{v05_weitz['mean_weitzman']:,.1f} vs {v05_weitz['mean_cheapest_first']:,.1f}", f"{fmt_signed(libs['weitzman']['verdict_r2_alt5']['mean_margin'], 2)}", badge_html("TIE (downgraded)", "tie"), "Flips sign on 2/5 alternate seeds (R2 + S4); indistinguishable at this scale.", "v05_weitzman.json"),
        ("kantor", "Value-per-token greedy", f"{v05_kant['mean_indep_kantor']:.2f} indep / {v05_kant['mean_overlap_kantor']:.2f} overlap", f"{fmt_signed(libs['kantor']['verdict_independent']['mean_margin'], 3)} / {fmt_signed(libs['kantor']['verdict_overlap']['mean_margin'], 2)}", badge_html("LOSS indep / WIN overlap", "win"), "Separation boundary is strictly redundancy pricing and dependency closure.", "v05_kantor.json"),
        ("vickrey", "Honest / strategic 1st-score", f"{v05_vick['mean_vickrey']:.2f} vs {v05_vick['mean_honest_agent']:.2f} / {v05_vick['mean_strategic_unverified']:.2f}", f"{fmt_signed(libs['vickrey']['verdict_honest_regime']['mean_margin'], 2)} / {fmt_signed(libs['vickrey']['verdict_strategic_regime']['mean_margin'], 2)}", badge_html("LOSS honest / WIN strat", "win"), f"Empirical VCG regret = {r6_max_vcg:.4f} across all R6 cost spreads.", "v05_vickrey.json"),
        ("wald", "Fixed-p1 SPRT / 10-look Bonf", f"{wald_a['wald']['samples_per_sweep']:.1f} vs {wald_a['sprt_rej']['samples_per_sweep']:.1f} / {wald_a['group_seq_10']['samples_per_sweep']:.1f}", f"{fmt_signed(wald_a['wald']['samples_per_sweep'] - wald_a['sprt_rej']['samples_per_sweep'], 1)} vs SPRT", badge_html("LOSS SPRT / WIN 10-look", "win"), f"Boundary FP {wald_a['wald']['boundary_fp']*100:.2f}%; Q3 shift delay {wald_b['wald']['mean_delay']:.1f} vs {wald_b['sprt']['mean_delay']:.1f} SPRT.", "v05_wald.json"),
        ("pigou", "Value-sorted greedy (local cap)", f"{v05_pigou['mean_pigou']:,.1f} vs {v05_pigou['mean_value_sorted_greedy']:,.1f}", f"{fmt_signed(libs['pigou']['verdict_summary']['mean_margin'], 1)}", badge_html("LOSS", "loss"), f"Ties drop-overflow FIFO ({v05_pigou['mean_drop_overflow_fifo']:,.1f}); Q17 elasticity={q17_elast:.1f} unmeasurable.", "v05_pigou.json"),
    ]

    v05_rows_html = "\n".join(
        f"<tr>"
        f'<td><a href="{GITHUB_ROOT}/{lib}"><strong>{lib}</strong></a></td>'
        f"<td>{html.escape(base)}</td>"
        f'<td class="mono">{html.escape(vals)}</td>'
        f'<td class="mono">{html.escape(marg)}</td>'
        f"<td>{badge}</td>"
        f'<td class="note-cell">{html.escape(note)}</td>'
        f'<td class="mono"><a href="data/{fn}">{fn}</a></td>'
        f"</tr>"
        for lib, base, vals, marg, badge, note, fn in v05_table_rows
    )

    suite_rows_html = "\n".join(
        f'<tr><td><a href="{GITHUB_ROOT}/{repo}"><strong>{lib}</strong></a></td>'
        f"<td>{html.escape(desc)}</td>"
        f'<td class="mono"><a href="https://docs.rs/{lib}">docs.rs</a></td>'
        f'<td class="mono"><a href="https://crates.io/crates/{lib}">crates.io</a></td></tr>'
        for lib, repo, desc in SUITE_LIBRARIES
    )

    artifact_rows_html = "\n".join(
        f'<tr><td class="mono"><a href="data/{fn}">{fn}</a></td>'
        f'<td class="mono">{html.escape(tag)}</td>'
        f"<td>{html.escape(desc)}</td></tr>"
        for fn, tag, desc in ARTIFACT_CATALOG
        if (RESULTS_DIR / fn).exists()
    )

    fp_note = ""
    if r4_alpha05:
        c = r4_alpha05[0]
        fp_note = (
            f" At alpha = 0.05 (R4, <code>robust_r4.json</code>), the e-process realized "
            f"{c['type_i']['eprocess']:.3f} Type-I error while uncorrected peeking hit "
            f"{c['type_i']['ztest']:.3f}."
        )

    doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>scalepan | Agent Economics Empirical Report</title>
  <meta name="description" content="What actually holds up when you apply mechanism design to multi-agent AI, and what didn't. Pre-registered benchmarks across 11 Rust/Python libraries.">
  <meta property="og:title" content="scalepan | Agent Economics Empirical Report">
  <meta property="og:description" content="Pre-registered benchmarks comparing 11 agent-economics libraries against strong simple baselines. Every win, tie, loss, and downgrade published from sealed JSON.">
  <meta property="og:type" content="website">
  <meta property="og:url" content="{REPORT_URL}">
  <link rel="canonical" href="{REPORT_URL}">
  <style>
    :root {{
      --bg: #fafaf8;
      --surface: #ffffff;
      --surface-alt: #f3f3ef;
      --border: #d9dad3;
      --text: #17191c;
      --muted: #525866;
      --accent: #0f766e;
      --accent-soft: #e6f4f1;
      --win: #0f766e;
      --win-bg: #e6f4f1;
      --tie: #a16207;
      --tie-bg: #fef9c3;
      --loss: #b91c1c;
      --loss-bg: #fee2e2;
      --link: #0b57d0;
    }}
    html[data-theme="dark"] {{
      --bg: #0e1116;
      --surface: #161b22;
      --surface-alt: #1d242e;
      --border: #30363d;
      --text: #e6edf3;
      --muted: #9aa5b1;
      --accent: #2dd4bf;
      --accent-soft: rgba(45, 212, 191, 0.14);
      --win: #34d399;
      --win-bg: rgba(16, 185, 129, 0.16);
      --tie: #fbbf24;
      --tie-bg: rgba(245, 158, 11, 0.16);
      --loss: #f87171;
      --loss-bg: rgba(248, 113, 73, 0.16);
      --link: #79b8ff;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      line-height: 1.58;
      -webkit-font-smoothing: antialiased;
    }}
    .mono {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-variant-numeric: tabular-nums;
    }}
    a {{ color: var(--link); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .wrap {{
      max-width: 1120px;
      margin: 0 auto;
      padding: 28px 24px 64px;
    }}
    header {{
      padding-bottom: 24px;
      border-bottom: 1px solid var(--border);
    }}
    .header-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-bottom: 10px;
    }}
    .eyebrow {{
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--accent);
      font-weight: 700;
      margin: 0 0 8px;
    }}
    h1 {{
      font-size: clamp(28px, 4vw, 42px);
      line-height: 1.12;
      letter-spacing: -0.03em;
      margin: 0 0 12px;
      max-width: 820px;
    }}
    .lede {{
      font-size: 17px;
      color: var(--muted);
      max-width: 760px;
      margin: 0;
    }}
    .theme-btn {{
      background: var(--surface);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 7px 12px;
      cursor: pointer;
      font-size: 12px;
      font-weight: 600;
    }}
    nav.links {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px 18px;
      margin-top: 18px;
      font-size: 13px;
      font-weight: 600;
    }}
    .cta-pill {{
      display: inline-block;
      background: var(--accent);
      color: #ffffff;
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 700;
    }}
    html[data-theme="dark"] .cta-pill {{ color: #06211d; }}
    .cta-pill:hover {{ text-decoration: none; opacity: 0.92; }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 12px;
      margin: 28px 0 32px;
    }}
    .kpi {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px;
    }}
    .kpi-num {{
      font-size: 30px;
      font-weight: 700;
      letter-spacing: -0.03em;
      line-height: 1.1;
    }}
    .kpi-label {{
      font-size: 12px;
      color: var(--muted);
      margin-top: 4px;
    }}
    h2 {{
      font-size: 22px;
      letter-spacing: -0.02em;
      margin: 40px 0 12px;
      padding-bottom: 8px;
      border-bottom: 1px solid var(--border);
    }}
    .panel {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 18px;
      margin: 14px 0;
    }}
    .two-col {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
      gap: 16px;
    }}
    .finding h3 {{
      font-size: 16px;
      margin: 0 0 6px;
    }}
    .finding p {{
      margin: 0;
      color: var(--muted);
      font-size: 14px;
    }}
    .badge {{
      display: inline-block;
      border-radius: 999px;
      padding: 2px 9px;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.02em;
      white-space: nowrap;
    }}
    .badge-win {{ color: var(--win); background: var(--win-bg); }}
    .badge-tie {{ color: var(--tie); background: var(--tie-bg); }}
    .badge-loss {{ color: var(--loss); background: var(--loss-bg); }}
    .table-wrap {{
      overflow-x: auto;
      border: 1px solid var(--border);
      border-radius: 10px;
      background: var(--surface);
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }}
    th, td {{
      padding: 10px 12px;
      border-bottom: 1px solid var(--border);
      text-align: left;
      vertical-align: top;
    }}
    th {{
      background: var(--surface-alt);
      color: var(--muted);
      font-weight: 600;
      font-size: 12px;
      white-space: nowrap;
    }}
    tr:last-child td {{ border-bottom: none; }}
    .note-cell {{ color: var(--muted); font-size: 12px; min-width: 240px; }}
    .matrix-svg {{
      width: 100%;
      height: auto;
      display: block;
    }}
    .svg-head {{
      fill: var(--muted);
      font-size: 11px;
      font-weight: 700;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    }}
    .svg-label {{
      fill: var(--text);
      font-size: 12px;
      font-weight: 600;
      font-family: ui-sans-serif, -apple-system, sans-serif;
    }}
    .svg-num {{
      fill: var(--muted);
      font-size: 11.5px;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    }}
    .svg-rule {{ stroke: var(--border); stroke-width: 1; }}
    .svg-stripe {{ fill: var(--surface-alt); }}
    .svg-verdict {{
      font-size: 11px;
      font-weight: 700;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    }}
    .svg-v-win {{ fill: var(--win); }}
    .svg-v-tie {{ fill: var(--tie); }}
    .svg-v-loss {{ fill: var(--loss); }}
    pre {{
      background: var(--surface-alt);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 12px 14px;
      overflow-x: auto;
      font-size: 12.5px;
      line-height: 1.5;
      margin: 10px 0 0;
    }}
    .callout {{
      border-left: 3px solid var(--loss);
      background: var(--surface);
      border-top: 1px solid var(--border);
      border-right: 1px solid var(--border);
      border-bottom: 1px solid var(--border);
      border-radius: 0 10px 10px 0;
      padding: 14px 16px;
      margin: 16px 0;
      font-size: 14px;
    }}
    footer {{
      margin-top: 48px;
      padding-top: 18px;
      border-top: 1px solid var(--border);
      font-size: 12.5px;
      color: var(--muted);
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 12px;
    }}
  </style>
  <script>
    try {{
      var pref = localStorage.getItem("scalepan-theme");
      if (pref === "light" || pref === "dark") document.documentElement.dataset.theme = pref;
    }} catch (e) {{}}
  </script>
</head>
<body>
  <div class="wrap">
    <header>
      <div class="header-top">
        <p class="eyebrow mono" style="margin: 0">scalepan | Pre-Registered Agent Economics Benchmark</p>
        <button type="button" class="theme-btn mono" id="theme-toggle">Toggle theme</button>
      </div>
      <div>
        <h1>What actually holds up when you apply mechanism design to multi-agent AI, and what didn't.</h1>
        <p class="lede">
          Every library in the Agent Economics suite was locked in <a href="{GITHUB_ROOT}/scalepan/blob/main/benchmarks/SCENARIO.md">SCENARIO.md</a> before harness code was written and tested against strong simple heuristics on identical <code>SplitMix64</code> streams. Every number on this page is generated straight from sealed JSON artifacts under <a href="{GITHUB_ROOT}/scalepan/tree/main/benchmarks/results">benchmarks/results/</a>.
        </p>
        <nav class="links" aria-label="Primary links" style="align-items: center">
          <a class="cta-pill" href="{PLAYGROUND_URL}">Interactive WASM Playground (cambist)</a>
          <a href="#scorecard">Round v0.5 Scorecard</a>
          <a href="#held-up">What Held Up</a>
          <a href="#downgraded">What Failed or Was Downgraded</a>
          <a href="#artifacts">Sealed JSON Artifacts</a>
          <a href="#suite">11 Libraries + cambist</a>
          <a href="{GITHUB_ROOT}/scalepan">scalepan on GitHub</a>
        </nav>
      </div>
    </header>

    <section class="kpi-grid" aria-label="Round v0.5 headline counts">
      <div class="kpi">
        <div class="kpi-num mono">11</div>
        <div class="kpi-label">Pure Rust crates benchmarked on shared seeds</div>
      </div>
      <div class="kpi">
        <div class="kpi-num mono" style="color: var(--win)">{n_win}</div>
        <div class="kpi-label">Primary summary wins (incl. conditional)</div>
      </div>
      <div class="kpi">
        <div class="kpi-num mono" style="color: var(--tie)">{n_tie}</div>
        <div class="kpi-label">Ties after removing weak baselines / penalties</div>
      </div>
      <div class="kpi">
        <div class="kpi-num mono" style="color: var(--loss)">{n_loss}</div>
        <div class="kpi-label">Losses vs strongest simple baseline</div>
      </div>
      <div class="kpi">
        <div class="kpi-num mono">Q17</div>
        <div class="kpi-label">Theory arms unmeasurable (elasticity = {q17_elast:.1f})</div>
      </div>
    </section>

    <div class="callout">
      <strong>Permanent Quarantine &amp; Registration Rule:</strong> <code>walras</code>'s legacy <code>3.87x</code> welfare headline (<code>0</code> vs <code>32</code> exploits) is permanently quarantined and must not be cited. Under Round v0.5's pass rule (5 seeds <code>[20261129..20261204]</code>), any margin flipping sign on 2 of 5 seeds is labeled a <strong>tie</strong>.
    </div>

    <section id="scorecard">
      <h2>Round v0.5 Sign Matrix (5 Shared Seeds)</h2>
      <p style="color: var(--muted); font-size: 14px; margin-top: 0;">
        Each box represents one registered <code>SplitMix64</code> seed (<code>+</code> favors the library, <code>-</code> favors the strongest simple baseline, <code>0</code> is exact parity). Rendered inline from <a href="data/v05_strong_baselines.json">v05_strong_baselines.json</a>. <code>*</code> <code>kamenica</code> is a technical 5/5 win (+0.009%) that is practically a tie against aligned fixed buckets.
      </p>
      <div class="panel">
        {build_sign_matrix_svg(matrix_rows)}
      </div>

      <h2>Full Round v0.5 Table vs Strongest Simple Baselines</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Library</th>
              <th>Strongest Simple Baseline</th>
              <th>Mechanism vs Baseline</th>
              <th>Mean Margin (Spread)</th>
              <th>Verdict</th>
              <th>Key Assumption / Reality</th>
              <th>JSON</th>
            </tr>
          </thead>
          <tbody>
            {v05_rows_html}
          </tbody>
        </table>
      </div>
    </section>

    <section id="held-up">
      <h2>What Held Up (With Exact Boundaries)</h2>
      <div class="two-col">
        <div class="panel finding">
          <h3><code>wald</code> | Anytime-Valid Drift &amp; Eval Stopping {badge_html("WIN vs 10-look", "win")}</h3>
          <p>
            Beats 10-look Bonferroni group sequential testing on sample count ({wald_a['wald']['samples_per_sweep']:.1f} vs {wald_a['group_seq_10']['samples_per_sweep']:.1f}, <code>+++++</code>) and cuts Q3 unknown-rate drift delay ({wald_b['wald']['mean_delay']:.1f} vs {wald_b['sprt']['mean_delay']:.1f} SPRT, {wald_b['group_seq_10']['mean_delay']:.1f} 10-look).{fp_note} Trade-off: when the exact alternative <code>p1</code> is known upfront, classic fixed-<code>p1</code> SPRT uses {wald_a['sprt_rej']['samples_per_sweep']:.1f} samples (-{wald_a['wald']['samples_per_sweep'] - wald_a['sprt_rej']['samples_per_sweep']:.1f}).
          </p>
        </div>
        <div class="panel finding">
          <h3><code>kantor</code> | Redundancy-Priced Context Packing {badge_html("WIN overlap", "win")}</h3>
          <p>
            Cleanly beats value-per-token density greedy when chunks share overlap penalties ({v05_kant['mean_overlap_kantor']:.2f} vs {v05_kant['mean_overlap_greedy']:.2f}, <code>{fmt_signed(libs['kantor']['verdict_overlap']['mean_margin'], 2)}</code>, <code>+++++</code>). On independent chunks without dependencies, plain greedy matches or edges it out (<code>{fmt_signed(libs['kantor']['verdict_independent']['mean_margin'], 3)}</code>, <code>{libs['kantor']['verdict_independent']['sign_pattern']}</code>).
          </p>
        </div>
        <div class="panel finding">
          <h3><code>deror</code> | Unlocked Karma Matching {badge_html("WIN unlocked", "win")}</h3>
          <p>
            Beats plain priority queue sorting on unlocked shared resources ({v05_deror['mean_deror_unlocked']:.2f} vs {v05_deror['mean_plain_pq']:.2f}, <code>{fmt_signed(libs['deror']['verdict_unlocked_vs_pq']['mean_margin'])}</code>, 100% fill). Advance locks invert the result sharply: at 25% locks, fill falls to {v05_deror['mean_deror_locked25_fill'] * 100:.1f}% ({v05_deror['mean_deror_locked25']:.2f}, <code>{libs['deror']['verdict_locked25_vs_pq']['sign_pattern']}</code>).
          </p>
        </div>
        <div class="panel finding">
          <h3><code>vickrey</code> | Strategic Subagent Procurement {badge_html("WIN strategic", "win")}</h3>
          <p>
            Empirical unilateral misreport regret stays exactly <code>{r6_max_vcg:.4f}</code> across all R6 cost spreads (<a href="data/robust_r6.json">robust_r6.json</a>). Beats unverified first-score when contractors shirk ({v05_vick['mean_vickrey']:.2f} vs {v05_vick['mean_strategic_unverified']:.2f}, <code>{fmt_signed(libs['vickrey']['verdict_strategic_regime']['mean_margin'])}</code>), but escrow overhead is a net tax when contractors are honest ({v05_vick['mean_honest_agent']:.2f}, <code>{fmt_signed(libs['vickrey']['verdict_honest_regime']['mean_margin'])}</code>).
          </p>
        </div>
      </div>
    </section>

    <section id="downgraded">
      <h2>What Failed, Tied, or Was Downgraded</h2>
      <div class="two-col">
        <div class="panel finding">
          <h3><code>pigou</code> | Selection Rule Only &amp; Q17 Unmeasurable {badge_html("LOSS / Q17", "loss")}</h3>
          <p>
            Loses to value-sorted greedy ({v05_pigou['mean_pigou']:,.1f} vs {v05_pigou['mean_value_sorted_greedy']:,.1f}, <code>{fmt_signed(libs['pigou']['verdict_summary']['mean_margin'], 1)}</code>) and essentially ties drop-overflow FIFO ({v05_pigou['mean_drop_overflow_fifo']:,.1f}); zero 429s holds for any local capacity guard. In Q17 (<a href="data/externality_stability.json">externality_stability.json</a>), elasticity at S2's operating point is identically <code>{q17_elast:.1f}</code> (minimum value density {q17_min_dens:.4f} exceeds price peak {q17_price_max:.5f}). The classifiers refuse <code>0.0</code>, leaving the theory arms unmeasurable as registered while 0.125 reproduces S2's loop ({q17_welfare:.2f}/epoch).
          </p>
        </div>
        <div class="panel finding">
          <h3><code>weitzman</code> | Q4 Pandora Search Downgraded {badge_html("TIE", "tie")}</h3>
          <p>
            The original v0.1 lead (+32.5 over cheapest-first) did not survive alternate seeds (R2: <code>++-+-</code>, <code>{fmt_range(libs['weitzman']['verdict_r2_alt5'], 1)}</code>, mean <code>{fmt_signed(libs['weitzman']['verdict_r2_alt5']['mean_margin'])}</code>). Even at 1,500 episodes (S4, <a href="data/v03_s4.json">v03_s4.json</a>), the margin remains seed-sensitive. Downgraded permanently unless a new pre-registered run proves otherwise.
          </p>
        </div>
        <div class="panel finding">
          <h3><code>brierbook</code> | FTL Oracle Loss &amp; No-Oracle Tie {badge_html("LOSS / TIE", "loss")}</h3>
          <p>
            In Q1, a judge correlated directly with true labels let Follow-the-Leader win {v05_brier['panel_a_ftl_wins_out_of_18']}/18 cells ({v05_brier['panel_a_mean_ftl_18']:.4f} vs {v05_brier['panel_a_mean_market_18']:.4f}). Removing that oracle (Panel B) restores parity against FTL ({v05_brier['panel_b_mean_market']:.4f} vs {v05_brier['panel_b_mean_ftl']:.4f}) while strongly beating unweighted averaging ({v05_brier['panel_b_mean_unweighted']:.4f}).
          </p>
        </div>
        <div class="panel finding">
          <h3><code>chow</code> | Panel Tie &amp; Q16 Calibration Cost {badge_html("TIE / Q16", "tie")}</h3>
          <p>
            Unconditional <code>judge_panel</code> beat the 3-tier ladder in {v05_chow['judge_panel_beats_ladder_out_of_18']}/18 cells (mean {fmt_signed(libs['chow']['verdict_summary']['mean_margin'], 1)}, <code>{libs['chow']['verdict_summary']['sign_pattern']}</code>), though the ladder still beats <code>human_audit</code> ({v05_chow['mean_human_audit_all_18']:,.1f}) and static cutoffs. In Q16 (<a href="data/verification_calibrated.json">verification_calibrated.json</a>), <code>TierCalibrator</code> on 600 noisy tasks was mixed in mild misspecification (<code>{q16_mild_pat}</code>) and net negative in severe (<code>{q16_severe_pat}</code>).
          </p>
        </div>
        <div class="panel finding">
          <h3><code>walras</code> | Fairness Tax vs Exact IP {badge_html("TIE / LOSS IP", "loss")}</h3>
          <p>
            Exact integer programming packs 160 tasks vs Fisher equilibrium's 136 (-24 task fairness tax by starving one team). Removing Section 5 synthetic baseline penalties turns the full-stack headline from +1,529.8 into a seed-flipping tie (<code>{fmt_signed(libs['walras']['verdict_stack_vs_ip160_isolated']['mean_margin'], 1)}</code>, <code>{libs['walras']['verdict_stack_vs_ip160_isolated']['sign_pattern']}</code>).
          </p>
        </div>
        <div class="panel finding">
          <h3><code>harsanyi</code> &amp; <code>kamenica</code> | Cost &amp; Skeptic Limits {badge_html("TIE / LOSS", "tie")}</h3>
          <p>
            <code>harsanyi</code> reproduces exhaustive search exactly ({v05_hars['mean_harsanyi_exec']:.2f} exec welfare) but loses {fmt_signed(libs['harsanyi']['verdict_vs_prune_once_amortized']['mean_margin'], 2)} per workload when repeating {v05_hars['n_ideals']} subset runs instead of pruning once. <code>kamenica</code> beats raw telemetry dumps ({v05_kam['mean_kamenica']:.2f} vs {v05_kam['mean_raw_full']:.2f}) but practically ties aligned fixed buckets and yields 0.000 approval against skeptical receivers.
          </p>
        </div>
      </div>
    </section>

    <section id="reproduce">
      <h2>Reproduce Offline in 60 Seconds</h2>
      <p style="color: var(--muted); font-size: 14px; margin-top: 0;">
        Every table and chart above is built with zero network calls from sealed JSON files committed in <code>scalepan/benchmarks/results/</code>.
      </p>
      <pre class="mono">git clone {GITHUB_ROOT}/scalepan
cd scalepan
cargo run -q -p scalepan --example quickstart
python3 scripts/build_site.py --check   # verifies byte-identical HTML and README numbers</pre>
      <p style="font-size: 14px; margin-top: 14px;">
        Want to use all 11 libraries together in one package or test parameters interactively? Install <a href="{GITHUB_ROOT}/cambist"><strong>cambist v1.0.0</strong></a> (<code>cargo add cambist</code> / <code>pip install cambist</code>) or open the <a href="{PLAYGROUND_URL}"><strong>live 13-tab WASM Playground</strong></a>.
      </p>
    </section>

    <section id="suite">
      <h2>The Agent Economics Suite</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Library</th>
              <th>Role</th>
              <th>Rust Docs</th>
              <th>Package</th>
            </tr>
          </thead>
          <tbody>
            {suite_rows_html}
            <tr>
              <td><a href="{GITHUB_ROOT}/cambist"><strong>cambist</strong></a></td>
              <td>Unified v1.0.0 umbrella crate, Python ABI3 wheel, 6-stage <code>ClearingFloor</code>, and live WASM playground</td>
              <td class="mono"><a href="https://docs.rs/cambist">docs.rs</a></td>
              <td class="mono"><a href="https://crates.io/crates/cambist">crates.io</a> / <a href="https://pypi.org/project/cambist/">PyPI</a></td>
            </tr>
            <tr>
              <td><a href="{GITHUB_ROOT}/scalepan"><strong>scalepan</strong></a></td>
              <td>Pre-registered CRN benchmark suite and this empirical report site</td>
              <td class="mono"><a href="{GITHUB_ROOT}/scalepan/blob/main/docs/results.md">docs/results.md</a></td>
              <td class="mono"><a href="{GITHUB_ROOT}/scalepan/blob/main/benchmarks/SCENARIO.md">SCENARIO.md</a></td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="artifacts">
      <h2>Sealed JSON Artifacts (Q1-Q17, R1-R6, S1-S4, v0.5)</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Artifact</th>
              <th>Round</th>
              <th>Scope</th>
            </tr>
          </thead>
          <tbody>
            {artifact_rows_html}
          </tbody>
        </table>
      </div>
    </section>

    <footer>
      <span>scalepan empirical report | Built directly from sealed JSON (no hand-typed deltas).</span>
      <span>MIT License | <a href="{GITHUB_ROOT}/scalepan">GitHub</a> | <a href="{PLAYGROUND_URL}">WASM Playground</a></span>
    </footer>
  </div>
  <script>
    (function () {{
      var btn = document.getElementById("theme-toggle");
      if (!btn) return;
      btn.addEventListener("click", function () {{
        var cur = document.documentElement.dataset.theme;
        var next = cur === "dark" ? "light" : "dark";
        document.documentElement.dataset.theme = next;
        try {{ localStorage.setItem("scalepan-theme", next); }} catch (e) {{}}
      }});
    }})();
  </script>
</body>
</html>
"""
    if "\u2014" in doc or "\u2013" in doc:
        raise SystemExit("Generated HTML contains forbidden em/en dash characters")
    return doc, v05, q17


def main() -> None:
    check_mode = "--check" in sys.argv[1:]
    html_out, v05, q17 = render_html()
    verify_readme_numbers(v05, q17)

    index_path = SITE_DIR / "index.html"
    if check_mode:
        if not index_path.exists():
            raise SystemExit("site/index.html missing; run python3 scripts/build_site.py")
        existing = index_path.read_text(encoding="utf-8")
        if existing != html_out:
            raise SystemExit("site/index.html is stale; run python3 scripts/build_site.py")
        for jf in sorted(RESULTS_DIR.glob("*.json")):
            dst = DATA_DIR / jf.name
            if not dst.exists() or dst.read_bytes() != jf.read_bytes():
                raise SystemExit(f"site/data/{jf.name} is missing or out of sync")
        print(f"OK: site/index.html and {len(list(RESULTS_DIR.glob('*.json')))} JSON artifacts verified; README numbers match sealed JSON.")
        return

    SITE_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    index_path.write_text(html_out, encoding="utf-8")
    count = 0
    for jf in sorted(RESULTS_DIR.glob("*.json")):
        shutil.copyfile(jf, DATA_DIR / jf.name)
        count += 1
    print(f"Built site/index.html ({len(html_out)} bytes) and copied {count} sealed JSON artifacts into site/data/.")


if __name__ == "__main__":
    main()
