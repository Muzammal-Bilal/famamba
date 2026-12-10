"""Every number the manuscript quotes, computed from the run artefacts.

The prose in ``build_manuscript.py`` contains no hard-coded experimental
numbers. It interpolates from the dictionary this module returns, so a claim
in the text cannot drift away from the results directory, and a claim with no
supporting run renders as a visible ``[pending]`` marker rather than as a
plausible-looking figure.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from analysis import stats as stats_module
from analysis.aggregate import (DATASET_LABELS, DATASET_ORDER, LETTERS,
                                MODEL_LABELS, MODEL_ORDER, ROOT, RUNS_DIR,
                                aggregate_seeds, improvement_over, load_runs,
                                main_runs, pivot_metric, rank_models)
from analysis.dataset_facts import PUBLISHED
from src.config import load_config

PENDING = "[pending: run not yet complete]"


class Facts(dict):
    """A fact table where an absent key is pending rather than an error.

    Some facts only exist once a particular run finishes, and a half-finished
    results directory should still produce a readable draft with the gaps
    visible. Raising ``KeyError`` mid-build would instead leave no document at
    all, which makes it harder to see what is missing.
    """

    def __missing__(self, key: str) -> str:
        return PENDING


def _pct(value: float | None, places: int = 1) -> str:
    return PENDING if value is None else f"{100 * value:.{places}f}%"


def _num(value, places: int = 3) -> str:
    if value is None or (isinstance(value, float) and not np.isfinite(value)):
        return PENDING
    return f"{value:.{places}f}"


def _words(count: int) -> str:
    """Small integers spelled out, as the prose requires."""
    names = ["no", "one", "two", "three", "four", "five", "six", "seven"]
    return names[count] if count < len(names) else str(count)


def _join(items: list) -> str:
    """An English list, so generated sentences read as sentences."""
    items = [str(i) for i in items]
    if not items:
        return "none"
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]


def _english_list(items: list[str]) -> str:
    if not items:
        return PENDING
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]


def _signed(value: float | None, better: str = "lower", worse: str = "higher",
            places: int = 1) -> str:
    """A comparison read out with its own direction, e.g. ``2.1% lower``.

    The manuscript must not contain a sentence whose verb presumes which way a
    result went. Writing "reduces error by X" and letting X turn negative is
    how a draft ends up asserting the opposite of its own table.
    """
    if value is None or (isinstance(value, float) and not np.isfinite(value)):
        return PENDING
    return f"{abs(100 * value):.{places}f}% {better if value > 0 else worse}"


def theory_facts() -> dict:
    """Numbers from the closed-form analysis in analysis/theory.py."""
    path = ROOT / "results" / "theory" / "theory.json"
    if not path.exists():
        return {k: PENDING for k in
                ["tau_cutoff_product", "tau_cutoff_spread", "etth1_daily_db",
                 "ettm1_daily_db", "weather_daily_db", "drift_entangled",
                 "drift_decoupled", "analytic_r_real", "analytic_r_complex",
                 "high_band_share_weather", "high_band_share_etth1"]}
    payload = json.loads(path.read_text())
    m1, m2, m3 = (payload["M1_memory_bandwidth_coupling"],
                  payload["M2_seasonal_attenuation"],
                  payload["M3_resonance_drift"])
    m4, m5 = payload["M4_analytic_vs_implementation"], payload["M5_dataset_band_energy"]
    seasons = m2["seasons"]
    return {
        "tau_cutoff_product": f"{m1['product_mean']:.3f}",
        "tau_cutoff_spread": f"{m1['product_relative_spread']:.2%}",
        "etth1_daily_db": f"{seasons['daily (ETTh1, 24 steps)']['attenuation_db']:.1f}",
        "etth1_halfdaily_db":
            f"{seasons['half-daily (ETTh1, 12 steps)']['attenuation_db']:.1f}",
        "ettm1_daily_db": f"{seasons['daily (ETTm1, 96 steps)']['attenuation_db']:.1f}",
        "weather_daily_db": f"{seasons['daily (Weather, 144 steps)']['attenuation_db']:.1f}",
        "etth1_daily_gain": f"{seasons['daily (ETTh1, 24 steps)']['gain_relative_to_dc']:.4f}",
        "drift_entangled": f"{m3['entangled']['mean_relative_error']:.1%}",
        "drift_decoupled": f"{m3['decoupled']['mean_relative_error']:.2%}",
        "analytic_r_real": f"{m4['real_pole']['pearson_r']:.4f}",
        "analytic_r_complex": f"{m4['complex_decoupled']['pearson_r']:.4f}",
        "high_band_share_weather": f"{m5.get('weather', {}).get('high', 0):.1%}",
        "high_band_share_etth1": f"{m5.get('etth1', {}).get('high', 0):.1%}",
        "trend_band_share_etth1": f"{m5.get('etth1', {}).get('trend', 0):.1%}",
    }


def hardware_delta() -> str:
    """How far the same configuration moves when only the device changes.

    results/runs_cpu holds an earlier sweep of the same cells on a four-core
    CPU. Comparing it against the reported runs measures the hardware noise
    floor, which is the evidence for insisting that every compared cell come
    from one machine.     Reported as the largest relative gap, not the mean,
    because it is the worst case that would have to be smaller than the
    effect size for a mixed table to be safe. Expressed as a fraction of the
    reported number, which is both how every other effect size in the paper
    is expressed and what scripts/compare_hardware.py prints, so a reader
    rerunning that script sees the figure the paper quotes.
    """
    archive = ROOT / "results" / "runs_cpu"
    if not archive.is_dir():
        return PENDING
    worst = 0.0
    paired = 0
    for path in archive.glob("*.json"):
        current = RUNS_DIR / path.name
        if not current.exists():
            continue
        with path.open("r", encoding="utf-8") as handle:
            old = json.load(handle)
        with current.open("r", encoding="utf-8") as handle:
            new = json.load(handle)
        if old.get("environment", {}).get("gpu") == new.get("environment", {}).get("gpu"):
            continue
        reported = new["test"]["mse"]
        if reported <= 0:
            continue
        worst = max(worst, abs(reported - old["test"]["mse"]) / reported)
        paired += 1
    return f"{worst:.2%}" if paired else PENDING


def _device_name(frame: pd.DataFrame) -> str:
    """The accelerator the runs actually used, named as a reader would name it.

    The run records store the torch device string, which is "cuda" and reads
    badly in a sentence. The accelerator model sits in the environment block,
    so that is preferred and the bare torch string is only a fallback.
    """
    names = set()
    for path in sorted(RUNS_DIR.glob("*.json")):
        gpu = json.loads(path.read_text()).get("environment", {}).get("gpu")
        if gpu:
            names.add(str(gpu))
    if len(names) == 1:
        return f"an NVIDIA {names.pop()} GPU"
    if names:
        return _english_list(sorted(names))
    device = frame["device"].mode()
    return str(device.iloc[0]) if len(device) else PENDING


def _recorded_setting(dotted: str, names: set[str]) -> str:
    """A training setting as the reported runs actually recorded it.

    The default YAML is the wrong source for these. Every reported run was
    launched with --set overrides, so reading configs/ describes a protocol
    nobody executed -- that mismatch once put `train.patience=5` and a
    literal `eval.val_max_batches=no` into the paper's reproduction command.
    Each record stores its own resolved config, so that is what is quoted,
    and a setting that was not held constant says so rather than picking one.

    Scoped to named runs because the ablations deliberately use a smaller
    budget; pooling them would report every limit as "varied".
    """
    values = set()
    for path in sorted(RUNS_DIR.glob("*.json")):
        if path.stem not in names:
            continue
        node = json.loads(path.read_text()).get("config", {})
        for key in dotted.split("."):
            node = node.get(key) if isinstance(node, dict) else None
        if node is not None:
            values.add(node)
    if len(values) != 1:
        return "varied" if values else PENDING
    value = values.pop()
    return f"{value:g}" if isinstance(value, float) else str(value)


def protocol_facts(frame: pd.DataFrame) -> dict:
    """What budget the runs actually used, read back from the records."""
    if frame.empty:
        return {"max_batches": PENDING, "epoch_cap": PENDING, "device": PENDING,
                "total_runs": "0", "batches_per_epoch": PENDING,
                "hardware_max_delta": PENDING, "excluded_models": "",
                "n_excluded": "0"}
    main = main_runs(frame)
    caps = main["max_batches"].dropna().unique()
    named = set(main["name"]) if "name" in main else set()
    models = [MODEL_LABELS.get(m, m) for m in MODEL_ORDER
              if m in set(main["model"]) and m != "famamba"]
    # Which baselines the table compares is read back from the runs rather
    # than asserted, so the prose cannot claim a model was excluded after it
    # has been rerun, or compared after it was dropped.
    absent = [MODEL_LABELS.get(m, m) for m in MODEL_ORDER
              if m not in set(main["model"])]
    return {
        "excluded_models": _english_list(absent) if absent else "",
        "n_excluded": str(len(absent)),
        "hardware_max_delta": hardware_delta(),
        "total_runs": str(len(main)),
        "total_all_runs": str(len(frame)),
        "max_batches": str(int(caps[0])) if len(caps) == 1 else "varied",
        "batches_per_epoch": str(int(main["batches_per_epoch"].median())),
        "epoch_cap": _recorded_setting("train.epochs", named),
        "mean_epochs_run": f"{main['epochs_run'].mean():.1f}",
        "device": _device_name(frame),
        "total_gpu_hours": f"{main['train_seconds'].sum() / 3600:.1f}",
        "learning_rate": _recorded_setting("train.lr", named),
        "batch_size": _recorded_setting("train.batch_size", named),
        "patience": _recorded_setting("train.patience", named),
        "val_cap": _recorded_setting("eval.val_max_batches", named),
        "n_baselines": _words(len(models)),
        "baseline_list": _english_list(models),
    }


def results_facts(agg: pd.DataFrame) -> dict:
    """Headline accuracy claims, all derived from the aggregated table."""
    if agg.empty:
        return {k: PENDING for k in
                ["best_baseline", "gain_vs_best", "gain_vs_mamba", "cells_won",
                 "cells_total", "mean_rank_ours", "mean_rank_best_baseline"]}

    table = pivot_metric(agg, "mse_mean").dropna(axis=0, how="any")
    facts: dict[str, str] = {"cells_total": str(len(table))}

    if table.empty or "famamba" not in table.columns:
        return {**facts, **{k: PENDING for k in
                            ["best_baseline", "gain_vs_best", "gain_vs_mamba",
                             "cells_won", "mean_rank_ours"]}}

    baselines = [c for c in table.columns if c != "famamba"]
    means = {c: table[c].mean() for c in baselines}
    best = min(means, key=means.get) if means else None

    for key, model in [("best", best), ("mamba", "vanilla_mamba")]:
        if model and model in table.columns:
            gain = improvement_over(agg, model)
            facts[f"gain_vs_{key}"] = _signed(gain.get("mean_relative_gain"))
            facts[f"cells_won_vs_{key}"] = str(gain.get("cells_won", 0))
            facts[f"mse_{key}"] = _num(table[model].mean())
        else:
            facts[f"gain_vs_{key}"] = PENDING
            facts[f"cells_won_vs_{key}"] = PENDING
    facts["mse_ours"] = _num(table["famamba"].mean())

    facts["best_baseline"] = MODEL_LABELS.get(best, PENDING)
    ranks = rank_models(agg)
    if not ranks.empty:
        lookup = dict(zip(ranks["model"], ranks["mean_rank"]))
        facts["mean_rank_ours"] = _num(lookup.get("famamba"), 2)
        others = {k: v for k, v in lookup.items() if k != "famamba"}
        if others:
            top = min(others, key=others.get)
            facts["mean_rank_best_baseline"] = _num(others[top], 2)
            facts["best_rank_baseline"] = MODEL_LABELS.get(top, top)
        # Where we finish in the ordering, written out, so the abstract cannot
        # keep claiming a position the ranking no longer supports.
        position = list(ranks["model"]).index("famamba") + 1
        facts["rank_ordinal_ours"] = ["", "first", "second", "third", "fourth",
                                      "fifth", "sixth"][position]

    # The same comparisons under the other aggregation. Two defensible rules
    # exist -- the mean of the per-cell relative differences, and the relative
    # difference between the two pooled means -- and they do not agree. The
    # paper uses the first and prints the second beside it rather than letting
    # a reader recompute one from the table and find the other.
    for key, model in [("best", best), ("mamba", "vanilla_mamba")]:
        if model and model in table.columns:
            pooled = ((table[model].mean() - table["famamba"].mean())
                      / table[model].mean())
            facts[f"pooled_gain_vs_{key}"] = _signed(pooled)
        else:
            facts[f"pooled_gain_vs_{key}"] = PENDING

    # The single headline cell, quoted in the abstract.
    for key in ["etth1", "weather"]:
        if (key, 96) in table.index:
            facts[f"{key}_h96_ours"] = _num(table.loc[(key, 96), "famamba"])
            if "vanilla_mamba" in table.columns:
                facts[f"{key}_h96_mamba"] = _num(table.loc[(key, 96), "vanilla_mamba"])
    return facts


def seed_facts(frame: pd.DataFrame) -> dict:
    """Which models were repeated, and how often.

    Read back per model rather than asserted, because three of the six rest
    on a single run and a table caption that implies otherwise would be
    claiming a spread that was never measured.
    """
    if frame.empty:
        return {k: PENDING for k in
                ["repeated_models", "single_seed_models", "n_seeds_repeated",
                 "seed_list"]}
    main = main_runs(frame)
    counts = main.groupby("model")["seed"].nunique()
    repeated = [MODEL_LABELS.get(m, m) for m in MODEL_ORDER
                if counts.get(m, 0) > 1]
    single = [MODEL_LABELS.get(m, m) for m in MODEL_ORDER
              if counts.get(m, 0) == 1]
    repeated_counts = sorted({int(v) for v in counts if v > 1})
    seeds = sorted({int(s) for s in main["seed"].dropna().unique()})
    return {
        "repeated_models": _english_list(repeated),
        "single_seed_models": _english_list(single),
        "n_repeated_models": _words(len(repeated)),
        "n_single_seed_models": _words(len(single)),
        "n_seeds_repeated": (_words(repeated_counts[0])
                             if len(repeated_counts) == 1 else "varied"),
        "seed_list": _join(seeds),
    }


def ablation_offset_facts(frame: pd.DataFrame) -> dict:
    """Why the complete-model ablation and the main table disagree on one cell.

    The ablation grid is a separate sweep at a smaller per-epoch budget, so
    its rows are comparable with each other and not with the benchmark table.
    Both sides of the difference are read out of the two run records rather
    than attributed to seed averaging, which accounts for only part of it.
    """
    blank = {k: PENDING for k in
             ["abl_cell_mse", "abl_cell_main_mse", "abl_cell_same_seed_mse",
              "abl_seed_values", "abl_batches", "main_batches", "abl_epochs",
              "main_epochs", "abl_patience", "main_patience", "abl_seed"]}
    if frame.empty:
        return blank
    full = frame[frame["ablation_tag"] == "full"]
    cell = main_runs(frame)
    cell = cell[(cell["dataset"] == "etth1") & (cell["model"] == "famamba")
                & (cell["pred_len"] == 96)]
    if full.empty or cell.empty:
        return blank
    row = full.iloc[0]
    same_seed = cell[cell["seed"] == row["seed"]]
    config = json.loads((RUNS_DIR / f"{row['name']}.json").read_text())["config"]
    main_config = json.loads(
        (RUNS_DIR / f"{cell.iloc[0]['name']}.json").read_text())["config"]
    return {
        "abl_cell_mse": _num(row["mse"], 4),
        "abl_cell_main_mse": _num(cell["mse"].mean(), 4),
        "abl_cell_same_seed_mse": (_num(same_seed["mse"].iloc[0], 4)
                                   if not same_seed.empty else PENDING),
        "abl_seed_values": _join([_num(v, 4) for v in sorted(cell["mse"])]),
        "abl_seed": str(int(row["seed"])),
        "abl_batches": str(int(row["max_batches"])),
        "main_batches": str(int(cell["max_batches"].iloc[0])),
        "abl_epochs": str(config["train"]["epochs"]),
        "main_epochs": str(main_config["train"]["epochs"]),
        "abl_patience": str(config["train"]["patience"]),
        "main_patience": str(main_config["train"]["patience"]),
    }


#: Evaluation bands in the order they are reported, lowest frequency first.
_BAND_NAMES = ["trend", "low", "mid", "high"]


def _band_ranking(agg: pd.DataFrame) -> dict:
    """Which bands our retention is nearest the signal's own energy in.

    Written out rather than asserted because the answer is two bands of four,
    and a sentence claiming all four would have to be re-checked by hand every
    time a run is added.
    """
    columns = [f"hfrr_{b}" for b in _BAND_NAMES if f"hfrr_{b}" in agg.columns]
    if not columns or "famamba" not in set(agg["model"]):
        return {"bands_ours_closest": PENDING, "bands_ours_second": PENDING}
    distance = (agg.groupby("model")[columns].mean() - 1.0).abs()
    best, second = [], []
    for band, column in zip(_BAND_NAMES, columns):
        rank = int(distance[column].rank()["famamba"])
        (best if rank == 1 else second).append(band)
    return {"bands_ours_closest": _join(best) or "no band",
            "bands_ours_second": _join(second) or "no band"}


def spectral_facts(agg: pd.DataFrame) -> dict:
    """Per-band diagnostics: the mechanism claim, measured on trained models."""
    if agg.empty or "pbse_high" not in agg.columns:
        return {k: PENDING for k in
                ["pbse_high_ours", "pbse_high_mamba", "hfrr_high_ours",
                 "hfrr_high_mamba", "pbse_high_reduction",
                 "bands_ours_closest", "bands_ours_second"]}
    grouped = agg.groupby("model")[["pbse_high", "pbse_mid", "hfrr_high"]].mean()
    out: dict[str, str] = {}
    out.update(_band_ranking(agg))
    for key, model in [("ours", "famamba"), ("mamba", "vanilla_mamba")]:
        if model in grouped.index:
            out[f"pbse_high_{key}"] = _num(grouped.loc[model, "pbse_high"])
            out[f"pbse_mid_{key}"] = _num(grouped.loc[model, "pbse_mid"])
            out[f"hfrr_high_{key}"] = _num(grouped.loc[model, "hfrr_high"])
        else:
            out[f"pbse_high_{key}"] = out[f"hfrr_high_{key}"] = PENDING
    if {"famamba", "vanilla_mamba"} <= set(grouped.index):
        ours = grouped.loc["famamba", "pbse_high"]
        theirs = grouped.loc["vanilla_mamba", "pbse_high"]
        out["pbse_high_reduction"] = _signed((theirs - ours) / theirs)
        # Retention is a ratio whose target is one, so the meaningful quantity
        # is how much of the missing energy the model recovers, not whether the
        # number went up.
        ours_h = grouped.loc["famamba", "hfrr_high"]
        theirs_h = grouped.loc["vanilla_mamba", "hfrr_high"]
        out["hfrr_high_recovered"] = _signed(
            (abs(theirs_h - 1.0) - abs(ours_h - 1.0)) / abs(theirs_h - 1.0),
            better="closer to the signal's own high-band energy",
            worse="further from the signal's own high-band energy")
        out["hfrr_high_ratio"] = _num(ours_h / theirs_h, 2)
    else:
        out["pbse_high_reduction"] = PENDING
        out["hfrr_high_recovered"] = PENDING
    return out


def significance_facts(agg: pd.DataFrame) -> dict:
    if agg.empty:
        return {"wilcoxon_summary": PENDING, "friedman_p": PENDING,
                "critical_difference": PENDING, "n_significant": PENDING}
    wilcoxon = stats_module.wilcoxon_against_baselines(agg)
    friedman = stats_module.friedman_nemenyi(agg)
    out = {}
    if wilcoxon.empty:
        out["wilcoxon_summary"] = PENDING
        out["n_significant"] = PENDING
    else:
        # Split by direction. A test being significant says only that the two
        # models differ; counting those as wins would report every loss as a
        # victory, so the sign of the gain decides which side a baseline falls.
        significant = wilcoxon[wilcoxon["significant_at_0.05"]]
        better = significant[significant["mean_relative_gain"] > 0]
        worse = significant[significant["mean_relative_gain"] <= 0]
        out["n_significant"] = f"{len(significant)} of {len(wilcoxon)}"
        out["n_significantly_better"] = f"{len(better)} of {len(wilcoxon)}"
        out["n_significantly_worse"] = f"{len(worse)} of {len(wilcoxon)}"
        out["significantly_better_names"] = _join(list(better["baseline"]))
        out["significantly_worse_names"] = _join(list(worse["baseline"]))
        out["wilcoxon_summary"] = "; ".join(
            f"{row.baseline} (p = "
            f"{row.p_value:.2e})" if row.p_value < 1e-3 else
            f"{row.baseline} (p = {row.p_value:.3f})"
            for row in wilcoxon.itertuples()
        )
        # Scientific below the point where four decimals would print a value
        # the exact test cannot return as "0.0000".
        out["smallest_p"] = f"{wilcoxon['p_value'].min():.2e}"
        out["largest_p"] = f"{wilcoxon['p_value'].max():.4f}"
    if "error" in friedman:
        out["friedman_p"] = out["critical_difference"] = PENDING
    else:
        out["friedman_p"] = f"{friedman['friedman_p']:.2e}"
        out["friedman_chi2"] = f"{friedman['friedman_chi2']:.1f}"
        out["critical_difference"] = f"{friedman['critical_difference']:.2f}"
        out["n_cells_tested"] = str(friedman["n_cells"])
    return out


def band_facts(frame: pd.DataFrame) -> dict:
    """What the evaluation bands mean in units a reader can check.

    The band edges are fractions of the Nyquist frequency, which is the only
    form that carries the same meaning across four sampling rates, but it is
    also the form in which "the high band" is easiest to mistake for "the
    seasonal cycles". Converting the edges to cycles per sample, to periods
    in samples, and to the band each dataset's daily cycle actually falls in
    removes the ambiguity, and does it from the recorded configuration.
    """
    blank = {k: PENDING for k in
             ["high_band_cycles", "high_band_periods", "trend_band_cycles",
              "trend_band_periods", "daily_band_etth1", "n_eval_bands",
              "n_learned_bands"]}
    if frame.empty:
        return blank
    # Read from one of our own runs: the band count lives under model.n_bands
    # and a baseline record has no such key.
    main = main_runs(frame)
    names = sorted(main[main["model"] == "famamba"]["name"])
    if not names:
        return blank
    config = json.loads((RUNS_DIR / f"{names[0]}.json").read_text())["config"]
    edges = config.get("eval", {}).get("pbse_bands")
    labels = config.get("eval", {}).get("pbse_band_names")
    if not edges or not labels:
        return blank
    nyquist = 0.5
    spans = {name: (low * nyquist, high * nyquist)
             for name, (low, high) in zip(labels, edges)}

    def periods(name: str) -> str:
        """The band as a range of periods, read as a phrase.

        A band touching zero has no longest period, so it is reported as an
        open range rather than as a number against the word "infinity".
        """
        low, high = spans[name]
        shortest = f"{1 / high:.1f}"
        if low <= 0:
            return f"{shortest} samples and longer"
        return f"{shortest} to {1 / low:.1f} samples"

    def cycles(name: str) -> str:
        low, high = spans[name]
        return f"{low:.2f} to {high:.2f}"

    # Which band the daily cycle lands in, for the dataset whose attenuation
    # the theory section quotes.
    daily = 1.0 / 24.0
    home = next((name for name, (low, high) in spans.items()
                 if low <= daily < high), PENDING)
    n_learned = config.get("model", {}).get("n_bands")
    return {
        "high_band_cycles": cycles("high"),
        "high_band_periods": periods("high"),
        "trend_band_cycles": cycles("trend"),
        "trend_band_periods": periods("trend"),
        "daily_band_etth1": home,
        "n_eval_bands": _words(len(spans)),
        "n_learned_bands": _words(int(n_learned)) if n_learned else PENDING,
    }


def correction_facts() -> dict:
    """Which paired comparisons would survive a correction, and which not.

    analysis/stats.py applies no multiple-comparison correction, so the paper
    may not imply that one was made. Reporting the Bonferroni threshold and
    naming the comparison that falls the wrong side of it states the position
    exactly rather than leaving the reader to divide 0.05 by five.
    """
    path = ROOT / "results" / "stats" / "significance.json"
    if not path.exists():
        return {k: PENDING for k in
                ["bonferroni_alpha", "n_comparisons", "fails_correction",
                 "smallest_attainable_p"]}
    rows = json.loads(path.read_text()).get("wilcoxon", [])
    if not rows:
        return {k: PENDING for k in
                ["bonferroni_alpha", "n_comparisons", "fails_correction",
                 "smallest_attainable_p"]}
    alpha = 0.05 / len(rows)
    borderline = [r["baseline"] for r in rows if alpha <= r["p_value"] < 0.05]
    cells = rows[0]["cells"]
    return {
        "bonferroni_alpha": f"{alpha:.3f}",
        "n_comparisons": _words(len(rows)),
        "fails_correction": _join(borderline) if borderline else "none",
        "n_fails_correction": _words(len(borderline)),
        # The exact signed-rank test over n pairs cannot return anything below
        # 2/2^n, so two of the p-values are the floor of the test rather than
        # a measurement of how small the probability is.
        "smallest_attainable_p": f"{2 / 2 ** cells:.2e}",
    }


def ablation_facts(frame: pd.DataFrame) -> dict:
    """The size of each design choice's contribution."""
    if frame.empty or not frame["is_ablation"].any():
        return {k: PENDING for k in
                ["real_poles_cost", "entangled_cost", "no_spectral_cost",
                 "no_decomp_cost", "moving_avg_cost", "best_n_bands"]}
    ablations = frame[frame["is_ablation"]]
    means = ablations.groupby("ablation_tag")["mse"].mean()
    base = means.get("full", np.nan)

    def cost(tag: str) -> str:
        if tag not in means or not np.isfinite(base):
            return PENDING
        return f"{100 * (means[tag] - base) / base:+.1f}%"

    out = {
        "real_poles_cost": cost("real_poles"),
        "entangled_cost": cost("entangled_zoh"),
        "free_poles_cost": cost("free_poles"),
        "no_spectral_cost": cost("no_spectral_loss"),
        "no_decomp_cost": cost("no_decomp"),
        "moving_avg_cost": cost("moving_avg"),
        "topk_cost": cost("topk_fft"),
        "bidirectional_cost": cost("bidirectional"),
        "channel_independent_cost": cost("channel_independent"),
        "spectral_l2_cost": cost("spectral_l2"),
        "unnormalised_cost": cost("unnormalised_spectral"),
        "full_mse": _num(base, 4),
    }
    bands = {tag: means[tag] for tag in ["bands_1", "bands_3", "bands_4", "full"]
             if tag in means}
    if bands:
        best = min(bands, key=bands.get)
        out["best_n_bands"] = {"bands_1": "1", "bands_3": "3",
                               "bands_4": "4", "full": "2"}[best]
    else:
        out["best_n_bands"] = PENDING
    return out


def published_gap_facts(agg: pd.DataFrame) -> dict:
    """How closely our harness reproduces each baseline's published number.

    This is the only direct evidence about whether the reduced budget, rather
    than the models, explains the headline table. It is computed from the same
    quoted values the comparison table uses.
    """
    keys = ["dlinear", "itransformer", "patchtst", "autoformer"]
    if agg.empty:
        return {f"published_gap_{k}": PENDING for k in keys}
    ours = pivot_metric(agg, "mse_mean")
    gaps: dict[str, list[float]] = {}
    for entry in PUBLISHED:
        cell = (entry["dataset"], entry["pred_len"])
        model = entry["model"]
        if cell not in ours.index or model not in ours.columns:
            continue
        value = ours.loc[cell, model]
        if np.isfinite(value) and entry["mse"]:
            gaps.setdefault(model, []).append((value - entry["mse"]) / entry["mse"])
    out = {}
    for model in keys:
        out[f"published_gap_{model}"] = (
            _signed(-np.mean(gaps[model]), better="below", worse="above")
            if gaps.get(model) else PENDING)
    return out


def reproduction_facts() -> dict:
    """Result of re-running committed cells from scratch.

    Written by scripts/verify_repro.py. Read back rather than quoted so the
    paper cannot keep claiming a reproduction that a later change broke.
    """
    path = ROOT / "results" / "reproduction.json"
    if not path.exists():
        return {"repro_cells": PENDING, "repro_worst": PENDING}
    payload = json.loads(path.read_text())
    return {
        "repro_cells": _words(len(payload.get("cells", []))),
        "repro_worst": f"{payload.get('worst_relative_mse', float('nan')):.3%}",
    }


def efficiency_facts() -> dict:
    path = ROOT / "results" / "efficiency" / "efficiency.json"
    if not path.exists():
        return {k: PENDING for k in
                ["params_ours", "params_patchtst", "params_ratio", "latency_ours"]}
    payload = json.loads(path.read_text())
    costs = {r["model"]: r for r in payload.get("cost_table", [])}
    out = {}
    for key, model in [("ours", "famamba"), ("mamba", "vanilla_mamba"),
                       ("patchtst", "patchtst"), ("itransformer", "itransformer"),
                       ("dlinear", "dlinear"), ("autoformer", "autoformer")]:
        if model in costs:
            out[f"params_{key}"] = f"{costs[model]['parameters']:,}"
            out[f"latency_{key}"] = f"{costs[model]['inference_ms']:.0f}"
        else:
            out[f"params_{key}"] = out[f"latency_{key}"] = PENDING
    if "famamba" in costs and "patchtst" in costs:
        ratio = costs["patchtst"]["parameters"] / costs["famamba"]["parameters"]
        out["params_ratio"] = f"{ratio:.1f}x"
    # Where the model actually sits in the size ordering. The claim this
    # replaces -- smallest of the deep models -- is contradicted by the same
    # table, which puts the real-pole control below it.
    if costs:
        ordered = sorted(costs.items(), key=lambda kv: kv[1]["parameters"])
        position = [m for m, _ in ordered].index("famamba") + 1
        out["params_rank_ours"] = ["", "smallest", "second smallest",
                                   "third smallest", "third largest",
                                   "second largest", "largest"][position]
        out["params_smallest_model"] = MODEL_LABELS.get(ordered[0][0],
                                                        ordered[0][0])
        out["params_smallest"] = f"{ordered[0][1]['parameters']:,}"
    if "famamba" in costs and "vanilla_mamba" in costs:
        excess = (costs["famamba"]["parameters"]
                  / costs["vanilla_mamba"]["parameters"] - 1.0)
        out["params_over_mamba"] = f"{100 * excess:.0f}%"
    if "famamba" in costs and "vanilla_mamba" in costs:
        # Stated against the real-pole control because that is the comparison
        # the architecture is responsible for: same harness, one recurrence
        # per band instead of one in total.
        ratio = (costs["famamba"]["inference_ms"]
                 / costs["vanilla_mamba"]["inference_ms"])
        out["latency_ratio_vs_mamba"] = f"{ratio:.1f} times"

    # Empirical scaling exponent: a straight line on a log-log plot of latency
    # against length, which is what "linear in L" means operationally.
    scaling = pd.DataFrame(payload.get("scaling", []))
    for model in ["famamba", "patchtst"]:
        block = scaling[(scaling.get("model") == model)
                        & scaling.get("inference_ms").notna()] if not scaling.empty \
            else pd.DataFrame()
        if len(block) >= 3:
            slope = np.polyfit(np.log(block["seq_len"]),
                               np.log(block["inference_ms"]), 1)[0]
            out[f"scaling_exponent_{model}"] = f"{slope:.2f}"
        else:
            out[f"scaling_exponent_{model}"] = PENDING
    return out


def panel_facts(agg: pd.DataFrame) -> dict:
    """What each lettered panel of the dataset grids contains.

    The figures carry only their panel letters, so the caption has to say
    which dataset each letter holds. Working that out here, from the same
    ordering ``analysis/make_figures.py`` fills the grids in, means a dataset
    appearing or dropping out moves the figure and the caption together
    instead of leaving the caption pointing at the wrong panel.
    """
    facts: dict[str, str] = {}
    if agg.empty:
        return {"fig_main_panels": PENDING, "fig_pbse_panels": PENDING,
                "fig_pbse_last_panel": PENDING, "fig_qualitative_windows": PENDING}

    table = pivot_metric(agg, "mse_mean")
    levels = (set(table.index.get_level_values("dataset"))
              if not table.empty else set())
    present = [k for k in DATASET_ORDER if k in levels]
    enumerated = ", ".join(f"({letter}) {DATASET_LABELS[key]}"
                           for letter, key in zip(LETTERS, present))
    facts["fig_main_panels"] = enumerated or PENDING

    # Figure 5 draws the same datasets and then one extra panel.
    banded = [k for k in DATASET_ORDER
              if k in set(agg["dataset"])] if "dataset" in agg else []
    facts["fig_pbse_panels"] = ", ".join(
        f"({letter}) {DATASET_LABELS[key]}"
        for letter, key in zip(LETTERS, banded)) or PENDING
    facts["fig_pbse_last_panel"] = (f"({LETTERS[len(banded)]})" if banded
                                    else PENDING)

    # Figure 6 picks its two windows by rule; the caption names the rule and
    # the index, which the panels used to carry in their titles.
    facts["fig_qualitative_windows"] = _qualitative_windows()

    # Figure 7(c) draws the poles of one run, the first with bands recorded.
    for path in sorted(RUNS_DIR.glob("*famamba*.json")):
        payload = json.loads(path.read_text())
        if payload.get("bands"):
            key = str(payload["dataset"]).lower()
            facts["band_poles_dataset"] = DATASET_LABELS.get(key, key)
            break
    return facts


def _qualitative_windows() -> str:
    """The two windows Figure 6 draws, identified by rule and by index."""
    for path in sorted(RUNS_DIR.glob("*famamba*_pred.npz")):
        true = np.load(path)["true"]
        roughness = np.abs(np.diff(true[:, :, -1], axis=1)).sum(axis=1)
        median = int(np.argsort(roughness)[len(roughness) // 2])
        return (f"(a) the window at the median of total absolute "
                f"step-to-step change in the ground truth, index {median}, "
                f"and (b) the window at the maximum, index "
                f"{int(np.argmax(roughness))}, of {len(roughness)}")
    return PENDING


def collect() -> Facts:
    """Assemble every fact the manuscript needs."""
    frame = load_runs()
    agg = aggregate_seeds(main_runs(frame)) if not frame.empty else pd.DataFrame()
    facts = Facts()
    facts.update(theory_facts())
    facts.update(protocol_facts(frame))
    facts.update(results_facts(agg))
    facts.update(spectral_facts(agg))
    facts.update(significance_facts(agg))
    facts.update(seed_facts(frame))
    facts.update(band_facts(frame))
    facts.update(correction_facts())
    facts.update(ablation_offset_facts(frame))
    facts.update(ablation_facts(frame))
    facts.update(published_gap_facts(agg))
    facts.update(reproduction_facts())
    facts.update(efficiency_facts())
    facts.update(panel_facts(agg))
    return facts


def pending_keys(facts: dict) -> list[str]:
    return sorted(k for k, v in facts.items() if isinstance(v, str) and "pending" in v)


if __name__ == "__main__":
    collected = collect()
    missing = pending_keys(collected)
    for key, value in sorted(collected.items()):
        print(f"  {key:<32s} {value}")
    print(f"\n{len(collected) - len(missing)}/{len(collected)} facts available")
    if missing:
        print("pending:", ", ".join(missing))
