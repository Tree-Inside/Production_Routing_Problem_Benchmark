# PRPBSDST benchmark instances and computational results

This repository contains 625 instances of the production-routing problem with backorders and sequence-dependent setup times (PRPBSDST), together with results for the three-phase method (TP) and a mixed-integer programming formulation solved by Gurobi (MIP).

[日本語版 README](README.ja.md) · [Experimental settings and results](results/README.md)

## Contents

| File | Description |
|---|---|
| [Instances](instances/) and [index](instances/index.csv) | One JSON file per instance and a list of seeds, problem sizes and vehicle counts |
| [Results CSV](results/runs.csv) | 2,500 runs covering three TP settings and one MIP run per instance |
| [Original workbook (v4, Japanese)](results/PRPBSDST_results_v4.xlsx) | Experimental settings, results by seed, relative differences and statistics |
| [Instance generator](generate_instances.py) | Python implementation of the generation rules used in the experiments |

## Read an instance and its results

The CSV field `instance` matches the JSON field `name`. Use the [included instances](instances/) for comparisons because other datasets may use the same filenames for different parameters. The following example checks the SHA-256 digest of the input and prints the upper bound and time in seconds for each of the four runs.

```python
import csv
import hashlib
import json
from pathlib import Path

name = "PRPBSDST_s1_m5_t5_n10"
data = Path(f"instances/{name}.json").read_bytes()
instance = json.loads(data)
with open("results/runs.csv", encoding="utf-8", newline="") as f:
    runs = [r for r in csv.DictReader(f) if r["instance"] == instance["name"]]

assert len(runs) == 4
assert all(r["instance_sha256"] == hashlib.sha256(data).hexdigest() for r in runs)
for r in runs:
    print(r["method"], r["upper_bound"], r["time_total_s"])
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
| `num_vehicles` | int | \|K\| | Number of vehicles |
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
| `coordinates` | [n+1][2] | | Site coordinates (0 = plant, at the center of a 100 × 100 square) |
| `travel_cost` | [n+1][n+1] | C_lm | Symmetric travel cost from site l to m (Euclidean distance rounded to an integer, zero diagonal) |
| `ap_optimal_value` | number | z_AP | Optimal value of the assignment problem used to set R (for reference) |

## Generation rules

Random numbers come from Python's standard `random` module (Mersenne Twister) seeded with the instance seed, drawn in the order below. Drawing them in a different order produces different instances, so a re-implementation must follow the order in `generate_instances.py`.

1. Coordinates (x, y) of sites 0..n, uniform on [0, 100]. After drawing the coordinates, move the plant (site 0) to the center (50, 50).
2. `C_lm` = Euclidean distance rounded with Python's `round` (round half to even)
3. `e_i` = randint(1, 10) × 0.01, for each item
4. `h_il` = randint(1, 10) × 0.01, for each item i and site l = 0..n
5. `b_il` = randint(1, 10) × 0.05, same order
6. `c_ii'` = randint(1, 50) × 0.1 for i, i' = 0..μ. Set diagonal entries to 0 without drawing.
7. `s_ii'` = randint(1, 50), same order
8. `d_ijl` = randint(0, ⌊300 / n⌋), in the order item i → period j → customer l
9. `a_i = r_i = w_i = 1`, `Q = 1000`

The remaining parameters use φ = 0.8, θ = 0.8 and ρ = 0.8.

- Production capacity: `R_j = ⌈(Σ_ijl a_i·d_ijl + z_AP) / (t·φ)⌉`, identical in all periods.
  z_AP is the optimal value of an assignment problem over the nodes (i, j) (i = 0..μ, j = 0..t) that **maximizes** the total setup time s_ii' (each node has exactly one outgoing and one incoming arc). It is a worst-case allowance for setup time.
- Storage capacity: `U_l = Σ_ijl d_ijl / (t·n·θ)` for customers l = 1..n (average demand per customer per period divided by θ)
- Number of vehicles: `|K| = ⌈Σ_ijl d_ijl / (t·Q·ρ)⌉`

Decimal parameters are stored as their intended values (e.g. `3 × 0.1` is stored as `0.3`, not `0.30000000000000004`).

### Regenerating the instances

```bash
pip install -r requirements.txt
python generate_instances.py --jobs 4 --out my_instances  # regenerate all 625 instances separately
python generate_instances.py --seeds 7 --items 30 --periods 10 --customers 60 --out my_instances/custom   # other sizes
```

The generator solves the assignment problem for z_AP with the open-source solver [HiGHS](https://highs.dev/) as a 0-1 model with assignment constraints. The experiments used Gurobi for the same model. Both solvers give the same inputs because only the optimal value is used. At the largest size (μ = t = 25), the model has about 460,000 variables.

## Scope

The TP and MIP solver implementations are not included. You can generate instances and read the recorded results without Gurobi.

[License](LICENSE)
