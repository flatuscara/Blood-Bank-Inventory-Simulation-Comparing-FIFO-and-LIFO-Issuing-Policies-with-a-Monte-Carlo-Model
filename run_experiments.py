"""
Runs all experiments of the project and saves the results to results/.

Usage:
    python run_experiments.py              # 1000 runs per scenario (about 10 minutes)
    python run_experiments.py --runs 100   # quick test

Experiments (all other parameters at their default values):
    E1 baseline     : FIFO vs LIFO, medium hospital, supply ratio 1.05, shelf life 42 d
    E2 reserve      : O-negative reserve level 0, 2, 4, 6, 8, 10 units
    E3 supply_ratio : 0.95, 1.00, 1.05, 1.10, 1.20
    E4 shelf_life   : 21, 35, 42 days
    E5 hospital     : small (10), medium (30), large (60) units/day
"""

import argparse
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from compatibility import check_rules, build_parameter_table  # noqa: E402
from analysis import (run_experiment, summarize, paired_comparison,  # noqa: E402
                      find_acceptable_settings)
from simulation import run_simulation  # noqa: E402

RESULTS = ROOT / "results"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=1000, help="Monte Carlo runs per scenario")
    args = parser.parse_args()
    n = args.runs
    RESULTS.mkdir(exist_ok=True)
    check_rules()
    start = time.time()

    build_parameter_table().to_csv(RESULTS / "parameter_table.csv", index=False)

    print("E1 baseline")
    e1 = run_experiment("baseline", n, "o_neg_reserve", [0])
    print("E2 O-negative reserve")
    e2 = run_experiment("reserve", n, "o_neg_reserve", [0, 2, 4, 6, 8, 10])
    print("E3 supply ratio")
    e3 = run_experiment("supply_ratio", n, "supply_ratio", [0.95, 1.0, 1.05, 1.1, 1.2])
    print("E4 shelf life")
    e4 = run_experiment("shelf_life", n, "shelf_life_days", [21, 35, 42])
    print("E5 hospital size")
    sizes = pd.read_csv(ROOT / "data" / "hospital_scenarios.csv")["mean_daily_demand_units"].tolist()
    e5 = run_experiment("hospital", n, "mean_daily_demand", sizes)

    all_runs = pd.concat([e1, e2, e3, e4, e5], ignore_index=True)
    all_runs.to_csv(RESULTS / "all_runs.csv.gz", index=False)

    summarize(e1, ["policy"]).to_csv(RESULTS / "summary_baseline.csv", index=False)
    summarize(e2, ["o_neg_reserve", "policy"]).to_csv(RESULTS / "summary_reserve.csv", index=False)
    summarize(e3, ["supply_ratio", "policy"]).to_csv(RESULTS / "summary_supply_ratio.csv", index=False)
    summarize(e4, ["shelf_life_days", "policy"]).to_csv(RESULTS / "summary_shelf_life.csv", index=False)
    summarize(e5, ["mean_daily_demand", "policy"]).to_csv(RESULTS / "summary_hospital.csv", index=False)
    paired_comparison(e1).to_csv(RESULTS / "paired_comparison_baseline.csv", index=False)

    # shortage rate of every blood group in the baseline scenario
    group_cols = [c for c in e1.columns if c.startswith("shortage_") and c != "shortage_rate"]
    e1.groupby("policy")[group_cols].mean().to_csv(RESULTS / "shortage_by_group_baseline.csv")

    # boolean mask: reserve settings that keep the overall shortage below 1 %
    rsum = summarize(e2, ["o_neg_reserve", "policy"])
    find_acceptable_settings(rsum, max_shortage=1.0).to_csv(
        RESULTS / "acceptable_reserve_settings.csv", index=False)

    # one example year (seed 1) with daily values, for the time-series figure
    daily_frames = []
    for policy in ["FIFO", "LIFO"]:
        _, daily = run_simulation(policy=policy, seed=1, return_daily=True)
        d = pd.DataFrame(daily)
        d["policy"] = policy
        daily_frames.append(d)
    pd.concat(daily_frames).to_csv(RESULTS / "example_year_daily.csv", index=False)

    print(f"finished in {time.time() - start:.0f} s, results in {RESULTS}")


if __name__ == "__main__":
    main()
