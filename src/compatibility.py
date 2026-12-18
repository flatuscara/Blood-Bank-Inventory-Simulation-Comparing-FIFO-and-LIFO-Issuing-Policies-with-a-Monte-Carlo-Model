"""
Module 1 - Compatibility Rules and Parameters (dict, set, pandas)

Defines which donor blood groups each recipient can safely receive
(red blood cell transfusion rules) and loads the simulation parameters.
"""

from pathlib import Path

import pandas as pd

# The eight ABO/Rh blood groups, in a fixed order that is used everywhere
# (array columns, tables, figures).
BLOOD_GROUPS = ["O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"]

# Red blood cell compatibility: recipient group -> set of donor groups it can receive.
# Rules: (1) ABO - the donor must not carry an A or B antigen the recipient lacks;
#        (2) Rh  - Rh-negative recipients receive only Rh-negative units.
COMPATIBLE_DONORS = {
    "O-":  {"O-"},
    "O+":  {"O-", "O+"},
    "A-":  {"O-", "A-"},
    "A+":  {"O-", "O+", "A-", "A+"},
    "B-":  {"O-", "B-"},
    "B+":  {"O-", "O+", "B-", "B+"},
    "AB-": {"O-", "A-", "B-", "AB-"},
    "AB+": set(BLOOD_GROUPS),  # universal recipient
}

# Order in which compatible groups are tried for each recipient (Module 4 uses it).
# 1) the patient's own group, 2) the same ABO group with Rh-negative,
# 3) other groups, keeping the scarce O-negative units for last.
SUBSTITUTION_PRIORITY = {
    "O-":  ["O-"],
    "O+":  ["O+", "O-"],
    "A-":  ["A-", "O-"],
    "A+":  ["A+", "A-", "O+", "O-"],
    "B-":  ["B-", "O-"],
    "B+":  ["B+", "B-", "O+", "O-"],
    "AB-": ["AB-", "A-", "B-", "O-"],
    "AB+": ["AB+", "AB-", "A+", "A-", "B+", "B-", "O+", "O-"],
}

# Default values of the simulation parameters.
DEFAULTS = {
    "shelf_life_days": 42,        # RBC units in SAGM additive solution
    "mean_daily_demand": 30,      # medium-size hospital (units per day)
    "supply_ratio": 1.05,         # mean daily donations / mean daily demand
    "initial_stock_days": 7,      # starting inventory = 7 days of expected demand
    "warmup_days": 60,            # first 60 days are not counted
    "horizon_days": 365,          # measured period (one year)
    "o_neg_reserve": 0,           # O-negative reserve level (units)
}

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_blood_group_frequencies(path=None):
    """Read the donor blood group counts and return a DataFrame with a 'proportion' column.

    The rows are re-ordered to match BLOOD_GROUPS.
    """
    if path is None:
        path = DATA_DIR / "blood_group_distribution.csv"
    df = pd.read_csv(path)
    df = df.set_index("group").loc[BLOOD_GROUPS].reset_index()
    df["proportion"] = df["donor_count"] / df["donor_count"].sum()
    return df


def build_parameter_table(mean_daily_demand=None, supply_ratio=None, path=None):
    """Return a DataFrame with the mean daily donations and requests of each blood group.

    mean daily requests  of group g = total demand * p(g)
    mean daily donations of group g = total demand * supply_ratio * p(g)
    """
    if mean_daily_demand is None:
        mean_daily_demand = DEFAULTS["mean_daily_demand"]
    if supply_ratio is None:
        supply_ratio = DEFAULTS["supply_ratio"]
    freq = load_blood_group_frequencies(path)
    params = pd.DataFrame({
        "group": freq["group"],
        "proportion": freq["proportion"],
        "mean_daily_requests": mean_daily_demand * freq["proportion"],
        "mean_daily_donations": mean_daily_demand * supply_ratio * freq["proportion"],
    })
    return params


def can_receive(recipient, donor):
    """True if a patient of group `recipient` can receive a unit of group `donor`."""
    return donor in COMPATIBLE_DONORS[recipient]


def check_rules():
    """Consistency checks between the compatibility sets and the priority lists."""
    for recipient, priority in SUBSTITUTION_PRIORITY.items():
        # every group in the priority list must be compatible, and all compatible groups listed
        assert set(priority) == COMPATIBLE_DONORS[recipient], recipient
        # the patient's own group is always tried first
        assert priority[0] == recipient, recipient
        # O-negative is always the last resort
        assert priority[-1] == "O-", recipient
    return True


if __name__ == "__main__":
    check_rules()
    print(build_parameter_table().round(3).to_string(index=False))
