# PRPBSDST benchmark instances and computational results

This repository provides 625 benchmark instances of the production-routing problem with backorders and sequence-dependent setup times (PRPBSDST). [Generator 2.0](generate_instances.py) follows the instance generation rules in Section 4 of the paper.

The 2,500 runs in [results/](results/) correspond to the [**version 1.0 instances**](https://github.com/Tree-Inside/Production_Routing_Problem_Benchmark/tree/f05a2d1bfa8af94401cf81d6cb1c075a10b38a6e/instances). The [current instances](instances/) use version 2.0. Both sets use the same filenames for the same seeds and problem sizes, but the input values differ. The JSON field `generator_version` identifies each version.

[日本語版 README](README.ja.md) · [Experimental settings and results](results/README.md)

## Computational environment for the published runs

| Component | Specification |
|---|---|
| CPU | Intel Core Ultra 9 285K (24 cores) |
| Memory | 64 GB |
| Operating system | Ubuntu 26.04 LTS |
| Programming language | Python 3.11 |
| MIP solver | Gurobi Optimizer 13.0.3 |
| Python interface | gurobipy 13.0.3 |

## Contents

| File | Description |
|---|---|
| [Instances](instances/) and [index](instances/index.csv) | One JSON file per instance and a list of seeds, problem sizes and vehicle counts |
| [Results CSV](results/runs.csv) | 2,500 runs covering three TP settings and one MIP run per version 1.0 instance |
| [Results workbook (Japanese)](results/PRPBSDST_results_v4.xlsx) | Experimental settings, results by seed, relative differences and statistics |
| [Instance generator](generate_instances.py) | Python script that generates version 2.0 instances using the rules in Section 4 of the paper |

## Read a version 2.0 instance

Run the examples from the repository root. The first example prints the generator version, the number of vehicles and the available production time in the first period.

```python
import json
from pathlib import Path

path = Path("instances/PRPBSDST_s1_m5_t5_n10.json")
instance = json.loads(path.read_text(encoding="utf-8"))
print(instance["generator_version"], instance["num_vehicles"], instance["production_capacity"][0])
```

## Read the published results for version 1.0

For each version 1.0 instance, the CSV reports results for three settings of the three-phase method (TP) and one run of the mixed-integer programming formulation (MIP). This example prints the method, upper bound and total time in seconds for the four runs.

```python
import csv

name = "PRPBSDST_s1_m5_t5_n10"
with open("results/runs.csv", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        if row["instance"] == name:
            print(row["method"], row["upper_bound"], row["time_total_s"])
```

## Instance set

The 625 instances cover all combinations of the five values for each of the four parameters below.

| Parameter | Values |
|---|---|
| Random seed | 1, 2, 3, 4, 5 |
| Items μ | 5, 10, 15, 20, 25 |
| Periods t | 5, 10, 15, 20, 25 |
| Customers n | 10, 20, 30, 40, 50 |

File names follow `PRPBSDST_s{seed}_m{μ}_t{t}_n{n}.json` (e.g. `PRPBSDST_s1_m5_t5_n10.json`).

## File format

Each file is a single JSON object. Arrays are 0-indexed and map to the model indices as follows.

- Item i = 1..μ → index i−1 (except `setup_cost` and `setup_time`, where index 0 is the dummy item and index i is item i)
- Period j = 1..t → index j−1
- Site l = 0..n → index l (0 is the plant/depot, 1..n are customers), except in `demand`, where customer l is at index l−1

| Key | Shape | Symbol | Description |
|---|---|---|---|
| `name` | string | | Instance name |
| `generator_version` | string | | Generator version |
| `seed`, `num_items`, `num_periods`, `num_customers` | int | | Seed, μ, t, n |
| `num_vehicles` | int | κ | Number of vehicles |
| `vehicle_capacity` | int | Q | Capacity of each vehicle (identical vehicles) |
| `production_capacity` | [t] | R_j | Production capacity (time) in period j |
| `production_cost` | [μ] | e_i | Unit production cost of item i |
| `unit_production_time` | [μ] | a_i | Unit production time of item i |
| `unit_volume` | [μ] | r_i | Unit volume of item i (storage capacity constraint) |
| `unit_weight` | [μ] | w_i | Unit weight of item i (vehicle capacity constraint) |
| `holding_cost` | [μ][n+1] | h_il | Unit inventory holding cost of item i at site l (0 = plant) |
| `backorder_cost` | [μ][n+1] | b_il | Unit backorder cost of item i at customer l (index 0 is unused) |
| `setup_cost` | [μ+1][μ+1] | c_ii' | Setup cost from item i to item i' (0 = dummy item) |
| `setup_time` | [μ+1][μ+1] | s_ii' | Setup time from item i to item i' (0 = dummy item) |
| `demand` | [μ][t][n] | d_ijl | Demand of item i at customer l in period j |
| `storage_capacity` | [n+1] | U_l | Storage capacity at customer l (index 0 is unused) |
| `coordinates` | [n+1][2] | | Integer coordinates of each site (plant at (50, 50)) |
| `travel_cost` | [n+1][n+1] | C_lm | Symmetric travel cost from site l to m (Euclidean distance rounded up to an integer, zero diagonal) |
| `ap_optimal_value` | int | z_AP | Optimal value of the assignment problem used to set R (for reference) |

## Generation rules

For each instance, version 2.0 initializes Python's `random.Random(seed)`. The steps below follow the order in which the generator draws random numbers. Both endpoints of each integer range are included.

1. Draw integer coordinates `(x, y)` uniformly from `[0, 100] × [0, 100]` for sites `0…n` in order, drawing `x` first. Replace the depot coordinates with `(50, 50)`.
2. Round the Euclidean distance between sites `l` and `m` up to an integer to obtain `C_lm`.
3. Draw `e_i = randint(1, 10) × 0.01` in item order.
4. Draw `h_il = randint(1, 10) × 0.01` in item order, then site order (`0…n`).
5. Draw `b_il = randint(1, 10) × 0.05` in the same order. The model uses only customer entries.
6. Draw `s_ii' = randint(1, 50)` for each ordered pair of distinct items in `0…μ`, including the dummy item. Set `s_ii = 0` without a draw.
7. Set `c_ii' = 0.1 × s_ii'` using the setup time for the same ordered pair.
8. Draw `d_ijl = randint(0, ⌊300 / μ⌋)` in order of item, period and customer. Here μ is the number of items.
9. Set `a_i = r_i = w_i = 1` and `Q = 1000`.

### Assignment problem (AP)

The generator uses [HiGHS](https://highs.dev/) to compute `z_AP`, an upper bound on total setup time. The vertices are the dummy vertex `(0, 0)` and all item–period pairs `(i, j)` with `1 ≤ i ≤ μ` and `1 ≤ j ≤ t`. The assignment selects exactly one incoming and one outgoing arc at each vertex to maximize the sum of setup times. Only the four types of arcs in the paper's set $A^{\ast}$ are allowed.

- From `(0, 0)` to any item in period 1.
- Between distinct items in the same period.
- From an item in period `j` to any item in period `j + 1`, including the same item.
- From any item in period `t` to `(0, 0)`.

### Capacity and fleet size

The sums below cover all items, periods and customers. The generator rounds each quotient up to an integer.

- Available production time in each period $j$ (Eq. 67) is $R_j = \left\lceil \frac{\sum_{i,j',l} a_i d_{ij'l} + z_{\mathrm{AP}}}{1.1t} \right\rceil$.
- The number of vehicles (Eq. 75) is $\kappa = \left\lceil \frac{\sum_{i,j,l} d_{ijl}}{0.8tQ} \right\rceil$.
- Storage capacity at each customer $l$ (Eq. 76) is $U_l = \left\lceil \frac{\sum_{i,j,l'} r_i d_{ijl'}}{0.8tn} \right\rceil$.

### Regenerating the instances

Run the following commands from the repository root. By default the generator writes 625 JSON files and `index.csv` to `my_instances/`, leaving `instances/` unchanged. Use `--out` to choose another directory.

```bash
python -m pip install -r requirements.txt
python generate_instances.py
```

To generate one instance of a different size, use the following command.

```bash
python generate_instances.py --seeds 7 --items 30 --periods 10 --customers 60 --out my_instances/custom
```

[License](LICENSE)
