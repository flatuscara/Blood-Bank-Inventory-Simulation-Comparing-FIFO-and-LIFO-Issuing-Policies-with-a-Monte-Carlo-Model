"""
Simulation loop - connects Modules 1-4 and measures one simulated year.

Daily sequence (day t):
    1. remove expired units                       (Module 3)
    2. add today's donations                      (Modules 2 + 3)
    3. serve today's requests one by one          (Module 4)
    4. record wastage, shortages, ages, substitutions

Only the days after the warm-up period are counted in the results.

Output metrics of one run
-------------------------
wastage_rate  (%) = expired units / donated units                 * 100
shortage_rate (%) = unmet requests / all requests                 * 100
mean_age   (days) = average of (issue day - collection day) over issued units
substitution_rate (%) = units of another group / issued units     * 100
o_neg_patient_shortage (%) = unmet O- requests / all O- requests  * 100
"""

import numpy as np

from compatibility import BLOOD_GROUPS, DEFAULTS, build_parameter_table
from supply_demand import generate_scenario
from inventory import BloodInventory
from allocation import allocate_one


def run_simulation(policy="FIFO", seed=0, params=None, shelf_life_days=None,
                   o_neg_reserve=None, warmup_days=None, horizon_days=None,
                   initial_stock_days=None, return_daily=False):
    """Simulate one blood bank for warmup_days + horizon_days and return a dict of metrics."""
    shelf_life_days = DEFAULTS["shelf_life_days"] if shelf_life_days is None else shelf_life_days
    o_neg_reserve = DEFAULTS["o_neg_reserve"] if o_neg_reserve is None else o_neg_reserve
    warmup_days = DEFAULTS["warmup_days"] if warmup_days is None else warmup_days
    horizon_days = DEFAULTS["horizon_days"] if horizon_days is None else horizon_days
    initial_stock_days = (DEFAULTS["initial_stock_days"]
                          if initial_stock_days is None else initial_stock_days)
    if params is None:
        params = build_parameter_table()

    n_days = warmup_days + horizon_days
    donations, requests = generate_scenario(params, n_days, seed)

    # starting stock: initial_stock_days x expected daily requests of each group
    inv = BloodInventory(shelf_life_days)
    start_units = {g: round(initial_stock_days * m)
                   for g, m in zip(params["group"], params["mean_daily_requests"])}
    inv.fill_initial(start_units, np.random.default_rng(seed + 10_000_000))

    # counters (measured period only)
    donated = wasted = requested = issued = short = 0
    age_sum = 0
    substitutions = 0
    o_neg_requests = o_neg_short = 0
    o_neg_to_others = 0
    short_by_group = {g: 0 for g in BLOOD_GROUPS}
    requests_by_group = {g: 0 for g in BLOOD_GROUPS}
    daily = []

    for t in range(n_days):
        measured = t >= warmup_days

        expired = inv.remove_expired(t)
        inv.add_donations(t, donations[t])

        day_short = 0
        for recipient in requests[t]:
            donor, collection_day = allocate_one(inv, recipient, policy, o_neg_reserve)
            if not measured:
                continue
            requested += 1
            requests_by_group[recipient] += 1
            if recipient == "O-":
                o_neg_requests += 1
            if donor is None:
                short += 1
                day_short += 1
                short_by_group[recipient] += 1
                if recipient == "O-":
                    o_neg_short += 1
            else:
                issued += 1
                age_sum += t - collection_day
                if donor != recipient:
                    substitutions += 1
                if donor == "O-" and recipient != "O-":
                    o_neg_to_others += 1

        if measured:
            donated += int(donations[t].sum())
            wasted += sum(expired.values())
            if return_daily:
                daily.append({"day": t - warmup_days,
                              "stock": inv.total_units(),
                              "stock_O-": inv.available("O-"),
                              "expired": sum(expired.values()),
                              "shortages": day_short})

    result = {
        "policy": policy,
        "seed": seed,
        "shelf_life_days": shelf_life_days,
        "o_neg_reserve": o_neg_reserve,
        "donated": donated,
        "wasted": wasted,
        "requested": requested,
        "issued": issued,
        "shortages": short,
        "wastage_rate": 100 * wasted / donated if donated else np.nan,
        "shortage_rate": 100 * short / requested if requested else np.nan,
        "mean_age_days": age_sum / issued if issued else np.nan,
        "substitution_rate": 100 * substitutions / issued if issued else np.nan,
        "o_neg_patient_shortage": 100 * o_neg_short / o_neg_requests if o_neg_requests else 0.0,
        "o_neg_to_other_groups": o_neg_to_others,
    }
    for g in BLOOD_GROUPS:
        result[f"shortage_{g}"] = (100 * short_by_group[g] / requests_by_group[g]
                                   if requests_by_group[g] else 0.0)
    if return_daily:
        return result, daily
    return result


if __name__ == "__main__":
    for policy in ["FIFO", "LIFO"]:
        r = run_simulation(policy=policy, seed=1)
        print(policy, {k: round(v, 2) if isinstance(v, float) else v
                       for k, v in r.items() if not (k.startswith("shortage_") and k != "shortage_rate")})
