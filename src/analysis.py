"""
Module 5 - Analysis and Reporting (pandas)

Runs the Monte Carlo experiments, stores every run in a DataFrame and
summarises the results.

Monte Carlo idea: one simulated year is random, so each scenario is
simulated N times (default N = 1000) with different random seeds and the
results are averaged. The same seeds are used for FIFO and LIFO, so both
policies face exactly the same donations and requests (paired comparison).

Summary statistics for a metric x over N runs:
    mean            x_bar = (1/N) * sum(x_i)
    std             s     = sqrt( sum((x_i - x_bar)^2) / (N - 1) )
    95% CI half-width     = 1.96 * s / sqrt(N)
"""

import numpy as np
import pandas as pd

from compatibility import DEFAULTS, build_parameter_table
from simulation import run_simulation

POLICIES = ["FIFO", "LIFO"]
METRICS = ["wastage_rate", "shortage_rate", "mean_age_days",
           "substitution_rate", "o_neg_patient_shortage"]


def run_scenario(n_runs, policy, mean_daily_demand=None, supply_ratio=None,
                 shelf_life_days=None, o_neg_reserve=None, base_seed=0):
    """Run one scenario n_runs times and return a DataFrame (one row per run)."""
    mean_daily_demand = DEFAULTS["mean_daily_demand"] if mean_daily_demand is None else mean_daily_demand
    supply_ratio = DEFAULTS["supply_ratio"] if supply_ratio is None else supply_ratio
    params = build_parameter_table(mean_daily_demand, supply_ratio)
    rows = []
    for i in range(n_runs):
        r = run_simulation(policy=policy, seed=base_seed + i, params=params,
                           shelf_life_days=shelf_life_days, o_neg_reserve=o_neg_reserve)
        r["mean_daily_demand"] = mean_daily_demand
        r["supply_ratio"] = supply_ratio
        rows.append(r)
    return pd.DataFrame(rows)


def run_experiment(name, n_runs, variable, values, **fixed):
    """Run both policies for every value of one parameter (all others at default)."""
    frames = []
    for value in values:
        for policy in POLICIES:
            kwargs = dict(fixed)
            kwargs[variable] = value
            df = run_scenario(n_runs, policy, **kwargs)
            df["experiment"] = name
            frames.append(df)
            print(f"  {name}: {variable}={value} {policy} done")
    return pd.concat(frames, ignore_index=True)


def summarize(df, by):
    """Mean, standard deviation and 95% confidence half-width of each metric per group."""
    grouped = df.groupby(by)[METRICS]
    mean = grouped.mean().add_suffix("_mean")
    std = grouped.std().add_suffix("_std")
    n = grouped.size()
    ci = (1.96 * grouped.std().div(np.sqrt(n), axis=0)).add_suffix("_ci95")
    out = pd.concat([mean, std, ci], axis=1).reset_index()
    out["n_runs"] = n.values
    return out


def paired_comparison(df):
    """Share of runs (same seed) in which FIFO was better than LIFO for each metric."""
    fifo = df[df["policy"] == "FIFO"].set_index("seed")
    lifo = df[df["policy"] == "LIFO"].set_index("seed")
    rows = []
    for metric, better in [("wastage_rate", "lower"), ("shortage_rate", "lower"),
                           ("mean_age_days", "lower")]:
        diff = fifo[metric] - lifo[metric]
        rows.append({
            "metric": metric,
            "mean_difference_FIFO_minus_LIFO": diff.mean(),
            "share_runs_FIFO_lower_%": 100 * (diff < 0).mean(),
            "share_runs_equal_%": 100 * (diff == 0).mean(),
        })
    return pd.DataFrame(rows)


def find_acceptable_settings(summary, max_shortage=1.0, max_o_neg_shortage=None):
    """Boolean mask: settings whose mean shortage is below the target.

    Sorted by wastage, then by O-negative patient shortage (lower is better).
    """
    mask = summary["shortage_rate_mean"] < max_shortage
    if max_o_neg_shortage is not None:
        mask = mask & (summary["o_neg_patient_shortage_mean"] < max_o_neg_shortage)
    return summary[mask].sort_values(["wastage_rate_mean", "o_neg_patient_shortage_mean"])
