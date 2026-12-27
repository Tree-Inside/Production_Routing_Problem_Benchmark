# TP and MIP results

[日本語](README.ja.md) · [Benchmark overview](../README.md)

[CSV (2,500 runs)](runs.csv) · [Original workbook (v4, Japanese)](PRPBSDST_results_v4.xlsx) · [Instance index](../instances/index.csv)

Each CSV row represents one instance and method. The workbook reports objectives and times in `seed=1` through `seed=5`, comparisons in `相対誤差`, and statistics by seed and problem size in `誤差統計`.

## Results

The experiments compared three settings of the three-phase method (TP) with a monolithic mixed-integer program solved by Gurobi (MIP) across 5 seeds and 125 problem sizes. Each method found a feasible solution for all 625 instances.

| Method | Stopping rule (phase 1 for TP) | Median time (s) | Mean δ | Better objective and faster than MIP |
|---|---|---:|---:|---:|
| TP-C1 | Gap < 0.05 or 300 s | 33.19 | 47.56% | 453 / 625 |
| TP-C2 | Gap < 0.03 or 600 s | 174.25 | 48.38% | 454 / 625 |
| TP-C3 | Gap < 0.01 or 1,200 s | 1,203.41 | 48.79% | 454 / 625 |
| MIP | Optimality or 3,600 s | 3,600.00 | — | — |

δ measures improvement relative to the MIP incumbent on the same instance. Positive values favor TP and negative values favor MIP. The table reports the arithmetic mean over all 625 instances. When MIP reaches its time limit, the incumbent can still be far from optimal.

## CSV columns

| Column | Meaning |
|---|---|
| `instance` | [JSON filename](../instances/) without its extension. Together with `method`, this identifies a row. |
| `instance_sha256` | SHA-256 digest of the corresponding JSON file. Use it to check the exact input for a run. |
| `seed`, `num_items`, `num_periods`, `num_customers`, `num_vehicles` | Random seed, items μ, periods t, customers n and vehicle count |
| `method` | `TP-C1`, `TP-C2`, `TP-C3` or `MIP` |
| `upper_bound` | Objective value of the feasible solution found (upper bound z_U). Smaller is better. |
| `lower_bound`, `mip_gap` | MIP lower bound z_L and relative gap ε = abs(z_U − z_L) / abs(z_U) |
| `delta` | Relative improvement for TP, δ = (z_U(MIP) − z_U(TP)) / z_U(MIP) |
| `time_total_s` | Total time in seconds. For TP this includes preprocessing and all three phases. |
| `time_hcp_s`, `time_stage1_s`, `time_stage2_s`, `time_stage3_s` | TP preprocessing (homogeneous clustering problem, HCP) and phase times in seconds |

Blank fields do not apply to the method. Both `mip_gap` and `delta` are fractions, so `0.05` means 5%. The CSV preserves the values in the workbook's per-seed and `相対誤差` sheets. Bounds and times have two decimal places, except HCP times, which have four. Ratios have four decimal places. Independent rounding can cause small differences when recomputing totals and ratios.

## Experimental settings

- **TP** (2026-11-06 to 2026-11-08) stopped phase 2 at a gap below 0.03 or after 600 seconds and solved phase 3 to optimality for all three settings. Version 4 uses the revised phase 2 setup-state variables for every seed and corrects phase 3 routing costs when a vehicle is unused.
- **MIP** (2026-09-15 to 2026-09-21) used the AllStrong formulation. The workbook retains the v2 MIP runs because the formulation was unchanged. After a process failure, the MIP run for `PRPBSDST_s3_m10_t15_n10` was repeated on its own with four threads.
- **Environment** included an Intel Core Ultra 9 285K (24 cores), 60 GB RAM and Gurobi 13.0.3. Six cases ran in parallel with four threads each, except for the single rerun.
- **TP times** cover wall-clock time from Gurobi environment and model creation through the end of optimization. HCP times were remeasured under the same conditions. Solutions may vary between runs when a time limit is reached.
