"""
Module 2 - Supply and Demand Generation (numpy)

Generates random daily blood donations and transfusion requests for the
eight ABO/Rh groups.

Mathematical model
------------------
The number of donations (and of requests) of group g on day t is a Poisson
random variable:

    D[t, g] ~ Poisson(lambda_D[g]),   lambda_D[g] = demand * supply_ratio * p(g)
    R[t, g] ~ Poisson(lambda_R[g]),   lambda_R[g] = demand * p(g)

    P(X = k) = lambda^k * exp(-lambda) / k!

The Poisson distribution describes the number of independent random events
(donors arriving, patients needing a transfusion) in a fixed time interval.
"""

import numpy as np

from compatibility import BLOOD_GROUPS


def generate_scenario(params, n_days, seed):
    """Generate all random input of one simulation run.

    Parameters
    ----------
    params : DataFrame from compatibility.build_parameter_table()
    n_days : total number of simulated days (warm-up + measured period)
    seed   : integer; the same seed always gives the same days

    Returns
    -------
    donations : int array, shape (n_days, 8)  - units donated per day and group
    requests  : list of length n_days; element t is a list of the blood groups
                of the patients who need one unit on day t, in random arrival order
    """
    rng = np.random.default_rng(seed)
    lam_d = params["mean_daily_donations"].to_numpy()
    lam_r = params["mean_daily_requests"].to_numpy()

    # numpy draws the whole (days x groups) table at once
    donations = rng.poisson(lam_d, size=(n_days, len(BLOOD_GROUPS)))
    request_counts = rng.poisson(lam_r, size=(n_days, len(BLOOD_GROUPS)))

    requests = []
    for t in range(n_days):
        day_list = []
        for g, group in enumerate(BLOOD_GROUPS):
            day_list.extend([group] * int(request_counts[t, g]))
        order = rng.permutation(len(day_list))  # patients arrive in random order
        requests.append([day_list[i] for i in order])
    return donations, requests


if __name__ == "__main__":
    from compatibility import build_parameter_table

    d, r = generate_scenario(build_parameter_table(), n_days=5, seed=1)
    print("donations per day and group:\n", d)
    print("requests on day 0:", r[0])
