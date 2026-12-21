# Blood Bank Inventory Simulation: FIFO vs. LIFO Issuing Policies

**INF112 – Programming II, Term Project · Group 7**
Gebze Technical University, Department of Bioengineering

A Monte Carlo simulation of a hospital blood bank. It models random daily blood
donations and transfusion requests for the eight ABO/Rh blood groups, tracks the
expiry of red blood cell (RBC) units, and compares two issuing policies:

- **FIFO** (first in, first out): the oldest compatible unit is issued first – the deque works as a **queue**.
- **LIFO** (last in, first out): the freshest compatible unit is issued first – the deque works as a **stack**.

The policies are compared by **wastage** (expired units), **shortage** (unmet
requests) and the **age of the blood** given to patients. The project also tests an
**O-negative reserve rule** and the sensitivity of the results to the supply level,
the shelf life and the hospital size.

---

## 1. Research question and objectives

> How does the choice between FIFO and LIFO issuing change the wastage, shortage
> and age of transfused red blood cells, and can an O-negative reserve rule protect
> O-negative patients?

1. Model ABO/Rh compatibility with Python dictionaries and sets.
2. Generate random daily supply and demand with Poisson distributions (NumPy).
3. Store each blood group in a `collections.deque` and issue from either end (queue vs. stack).
4. Allocate units with a substitution priority order and an O-negative reserve rule.
5. Run 1000 Monte Carlo replications per scenario and summarise them with pandas.

## 2. Repository structure

```
blood-bank-simulation/
├── README.md                     this file
├── requirements.txt              Python packages
├── run_experiments.py            runs all experiments  -> results/
├── make_figures.py               draws all figures     -> figures/
├── data/
│   ├── blood_group_distribution.csv   donor ABO/Rh counts (Eren 2019, n = 123,900)
│   ├── hospital_scenarios.csv         daily demand of small/medium/large hospital
│   └── SOURCES.md                     origin of every data value and parameter
├── src/
│   ├── compatibility.py          Module 1 – compatibility rules and parameters (dict, set, pandas)
│   ├── supply_demand.py          Module 2 – Poisson supply and demand (numpy)
│   ├── inventory.py              Module 3 – deque inventory, expiry, FIFO/LIFO (collections.deque)
│   ├── allocation.py             Module 4 – allocation logic and O- reserve rule
│   ├── simulation.py             daily simulation loop (connects Modules 1–4)
│   └── analysis.py               Module 5 – Monte Carlo experiments and summaries (pandas)
├── docs/
│   └── Group7_Final_Report.pdf   final report
├── tests/
│   └── test_model.py             checks of the rules, FIFO/LIFO order, expiry, reserve
├── results/                      CSV output of run_experiments.py
└── figures/                      PNG figures of make_figures.py
```

## 3. How to run

Python 3.9 or newer.

```bash
pip install -r requirements.txt
python tests/test_model.py        # 6 checks, a few seconds
python run_experiments.py         # 36 scenarios x 1000 runs, about 5 minutes
python make_figures.py            # figures/fig1 ... fig7
```

A quicker test run: `python run_experiments.py --runs 100`.
A single simulated year: `cd src && python simulation.py`.

All runs use fixed random seeds (run *i* uses seed *i*), so the results are
reproducible, and FIFO and LIFO are always tested on the **same** random days.

## 4. Model

### 4.1 Compatibility (Module 1)

A patient of group *r* may receive a unit of group *d* only if *d* is in
`COMPATIBLE_DONORS[r]`: the donor cells must not carry an A, B or RhD antigen that
the patient lacks. O-negative is the universal donor, AB-positive the universal
recipient. Units are tried in this order (own group first, O-negative last):

| Patient | Priority order of donor groups |
|---|---|
| O- | O- |
| O+ | O+, O- |
| A- | A-, O- |
| A+ | A+, A-, O+, O- |
| B- | B-, O- |
| B+ | B+, B-, O+, O- |
| AB- | AB-, A-, B-, O- |
| AB+ | AB+, AB-, A+, A-, B+, B-, O+, O- |

### 4.2 Supply and demand (Module 2)

With total mean demand *λ* (units/day), supply ratio *ρ* and blood group share
*p(g)* from the donor data:

```
requests  R[t, g] ~ Poisson( λ · p(g) )
donations D[t, g] ~ Poisson( ρ · λ · p(g) )
P(X = k) = λ^k e^(−λ) / k!
```

Requests of one day are put in random order (`numpy.random.permutation`).

### 4.3 Inventory (Module 3)

Each unit is stored as its collection day in a deque, oldest on the left:

```
age of a unit      = today − collection day
expired if         age ≥ shelf life (42 days)
FIFO issue         deque.popleft()     (oldest)
LIFO issue         deque.pop()         (freshest)
```

### 4.4 Allocation (Module 4)

```
for each request of group r (random order):
    for donor d in PRIORITY[r]:
        if d == "O-" and r != "O-" and stock(O-) <= reserve:  skip d
        if stock(d) > 0:  issue one unit with FIFO or LIFO;  stop
    if nothing issued:  shortage
```

### 4.5 Daily loop and metrics

Every day: (1) remove expired units, (2) add donations, (3) serve requests.
A run lasts 60 warm-up days + 365 measured days; the starting stock is 7 days of
expected demand with random ages.

```
wastage rate  (%) = expired units      / donated units  × 100
shortage rate (%) = unmet requests     / all requests   × 100
mean age   (days) = Σ (issue day − collection day) / issued units
```

### 4.6 Monte Carlo summary (Module 5)

For each scenario N = 1000 runs: mean, standard deviation *s* and 95 % confidence
half-width `1.96 · s / √N`.

## 5. Experiments and main results

Default scenario: medium hospital (30 units/day), supply ratio 1.05, shelf life 42 days, no reserve.

| Scenario (1000 runs each) | FIFO | LIFO |
|---|---|---|
| Wastage (% of donated units) | 0.42 | 5.83 |
| Shortage (% of requests) | 0.15 | 1.07 |
| Mean age of issued units (days) | 18.3 | 1.3 |
| Unmet O-negative requests (%) | 2.84 | 14.37 |

- FIFO had lower wastage and lower shortage than LIFO in **all 1000** paired runs; LIFO gave much fresher blood.
- Shortages fall mostly on **O-negative** patients (only one compatible group).
- An O-negative reserve of 10 units cut unmet O-negative requests from 14.4 % to 6.3 % under LIFO (2.8 % → 1.9 % under FIFO), while the overall shortage under LIFO rose slightly (1.07 % → 1.22 %).
- The supply/demand ratio is the strongest factor: below 1.0 shortages rise sharply, above 1.1 wastage rises sharply.

All numbers: `results/summary_*.csv`; figures: `figures/`.

## 6. Data sources

- Blood group distribution: Eren C. (2019). *İstanbul İlinde ABO ve Rh Kan Grupları Dağılımının Analizi.* Dicle Tıp Dergisi 46(2):241–246. 123,900 donors, Marmara University Pendik Training and Research Hospital, 2012–2018.
- RBC shelf life (42 days in SAGM at 1–6 °C; 35 days in some countries): Canadian Blood Services, circular of information IM-00005; UK SACBC (2005), *Shelf life of red cells in additive solution (SAG-M)*.
- ABO/Rh compatibility: American Red Cross, *Facts about blood and blood types*.
- Hospital demand levels and supply ratio: modelling assumptions (see `data/SOURCES.md`).

## 7. Requirements

| Package | Used for | Course link |
|---|---|---|
| `numpy` | Poisson random numbers, arrays, seeds | Week 6 – NumPy |
| `pandas` | parameter table, results DataFrames, summaries, boolean masks | Weeks 6–8 – pandas, DataFrames, filtering |
| `matplotlib` | figures | used for plotting in the course's example project proposal |
| `collections.deque` (standard library) | queue / stack inventory | Week 4 – Stacks and Queues |

## 8. Team

## 8. Team

The main Python code of the project was drafted with AI assistance, and then reviewed and run by Elçin Senem Kal. The other members reviewed and tested the code, prepared the data and literature, checked and edited the report, and prepared the presentation. All members took part in the presentation.

| Member | Student number | Main contribution |
|---|---|---|
| Elçin Senem Kal | 240109009007 | Drafted (with AI assistance), reviewed, and ran the main Python code (`src/`, `run_experiments.py`, `make_figures.py`); generated the simulation results and figures; set up and managed the GitHub repository; prepared and presented the baseline, mechanism, blood-group shortage, and O-negative reserve results slides |
| Malak Judah | 240109009944 | Reviewed and corrected the code; checked the FIFO/LIFO issuing, expiry, and paired simulation logic using the tests (`tests/test_model.py`); prepared and presented the Algorithm (deque policies) and Monte Carlo Design slides |
| İclal Karabaş | 250109009190 | Literature research on blood shelf life, ABO/Rh compatibility, and issuing policies; checked the references; wrote parts of the Introduction; prepared and presented the Cover, Motivation, and Research Question slides |
| Abdurrahman Hacumeyir | 240109009003 | Found and entered the blood group data (Eren, 2019) in `data/`; documented the data sources and parameters; checked the daily workflow; prepared and presented the Data and Workflow slides |
| Gökhan Kara | 230109009015 | Checked the numbers in the report against the `results/` files; edited and formatted the final report; prepared and presented the Sensitivity, Interpretation, Limitations, and Conclusion slides |



## 9. AI usage

AI assistance (Claude, Anthropic) was used for code drafting, documentation and
report drafting. All code was run and checked by the group (`tests/test_model.py`,
reproduced results). Details are in Section 1.8 of the final report.
