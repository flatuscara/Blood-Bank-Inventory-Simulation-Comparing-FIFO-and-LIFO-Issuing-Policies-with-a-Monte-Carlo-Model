"""
Simple checks of the model (run with:  python tests/test_model.py).
No extra testing package is needed; every check is a plain `assert`.
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from compatibility import (BLOOD_GROUPS, COMPATIBLE_DONORS, can_receive,  # noqa: E402
                           check_rules, build_parameter_table)
from inventory import BloodInventory  # noqa: E402
from allocation import allocate_one  # noqa: E402
from simulation import run_simulation  # noqa: E402


def test_compatibility_rules():
    assert check_rules()
    assert COMPATIBLE_DONORS["O-"] == {"O-"}          # O- patients: only O-
    assert len(COMPATIBLE_DONORS["AB+"]) == 8          # universal recipient
    assert can_receive("A+", "O-") and not can_receive("A+", "B+")
    for g in BLOOD_GROUPS:                              # O- is a universal donor
        assert can_receive(g, "O-")
    for r in ["O-", "A-", "B-", "AB-"]:                # Rh- patients never get Rh+
        assert all(d.endswith("-") for d in COMPATIBLE_DONORS[r])


def test_parameter_table():
    p = build_parameter_table(mean_daily_demand=30, supply_ratio=1.05)
    assert abs(p["proportion"].sum() - 1) < 1e-12
    assert abs(p["mean_daily_requests"].sum() - 30) < 1e-9
    assert abs(p["mean_daily_donations"].sum() - 31.5) < 1e-9


def test_fifo_and_lifo_order():
    inv = BloodInventory(shelf_life_days=42)
    donations = np.zeros(8, dtype=int)
    donations[BLOOD_GROUPS.index("A+")] = 1
    for day in [3, 5, 9]:
        inv.add_donations(day, donations)
    assert inv.issue("A+", "FIFO") == 3   # oldest
    assert inv.issue("A+", "LIFO") == 9   # freshest


def test_expiry():
    inv = BloodInventory(shelf_life_days=42)
    donations = np.zeros(8, dtype=int)
    donations[0] = 2
    inv.add_donations(0, donations)        # two O- units collected on day 0
    assert inv.remove_expired(41)["O-"] == 0   # age 41 -> still usable
    assert inv.remove_expired(42)["O-"] == 2   # age 42 -> expired


def test_o_neg_reserve():
    inv = BloodInventory(shelf_life_days=42)
    donations = np.zeros(8, dtype=int)
    donations[0] = 3                        # 3 O- units, nothing else
    inv.add_donations(0, donations)
    donor, _ = allocate_one(inv, "A+", "FIFO", o_neg_reserve=3)
    assert donor is None                    # reserve protects the last 3 O- units
    donor, _ = allocate_one(inv, "O-", "FIFO", o_neg_reserve=3)
    assert donor == "O-"                    # an O- patient still gets one


def test_unit_balance_and_reproducibility():
    r1 = run_simulation("FIFO", seed=7)
    r2 = run_simulation("FIFO", seed=7)
    assert r1 == r2                                    # same seed -> same result
    assert r1["issued"] + r1["shortages"] == r1["requested"]
    assert 0 <= r1["wastage_rate"] <= 100 and 0 <= r1["shortage_rate"] <= 100


if __name__ == "__main__":
    tests = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for t in tests:
        t()
        print("passed:", t.__name__)
    print(f"all {len(tests)} tests passed")
