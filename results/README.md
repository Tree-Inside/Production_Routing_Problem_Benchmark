# Computational results for TP and MIP

[日本語](README.ja.md) · [Benchmark overview](../README.md) · [Instance index](../instances/index.csv) · [CSV](runs.csv) · [Excel](PRPBSDST_results_v4.xlsx)

The benchmark comprises 125 combinations of item, period and customer counts, each generated with five random seeds. The experiments compared three configurations of the three-phase method (TP) and a monolithic mixed-integer programming formulation (MIP) on the same 625 instances, for a total of 2,500 runs.

## Computational environment

| Component | Specification |
|---|---|
| CPU | Intel Core Ultra 9 285K (24 cores) |
| Memory | 64 GB |
| Operating system | Ubuntu 26.04 LTS |
| Programming language | Python 3.11 |
| MIP solver | Gurobi Optimizer 13.0.3 |
| Python interface | gurobipy 13.0.3 |

## Solution methods and stopping rules

The three TP configurations differ in their phase 1 stopping rules. Phases 2 and 3 use the same rules across configurations. The MIP method solves the AllStrong formulation in a single Gurobi model.

| Method | Phase | Stopping rule |
|---|---|---|
| TP-C1 | 1 | Relative gap < 0.05 or 300 s |
| TP-C2 | 1 | Relative gap < 0.03 or 600 s |
| TP-C3 | 1 | Relative gap < 0.01 or 1,200 s |
| All TP configurations | 2 | Relative gap < 0.03 or 600 s |
| All TP configurations | 3 | Optimality |
| MIP | Full model | Optimality or 3,600 s |

Total TP time is the sum of the preprocessing time for the homogeneous clustering problem (HCP), measured separately for each instance, and the times for phases 1–3. For the HCP and each phase, the wall-clock measurement starts with Gurobi environment and model creation and ends when optimization finishes.

## Results

All four configurations produced feasible solutions for all 625 instances. The last column counts instances for which TP obtained a lower objective value in less time than MIP.

| Method | Median time (s) | Mean improvement δ | Lower objective and shorter time |
|---|---:|---:|---:|
| TP-C1 | 33.19 | 47.56% | 453 / 625 |
| TP-C2 | 174.25 | 48.38% | 454 / 625 |
| TP-C3 | 1,203.41 | 48.79% | 454 / 625 |
| MIP | 3,600.00 | — | — |

Let $z_U$ and $z_L$ denote the upper and lower bounds. The MIP relative gap $\varepsilon$ and the relative improvement $\delta$ of TP over the final MIP incumbent are

$$
\varepsilon = \frac{\lvert z_U^{\mathrm{MIP}} - z_L^{\mathrm{MIP}} \rvert}{\lvert z_U^{\mathrm{MIP}} \rvert},
\qquad
\delta = \frac{z_U^{\mathrm{MIP}} - z_U^{\mathrm{TP}}}{z_U^{\mathrm{MIP}}}.
$$

A positive $\delta$ indicates a lower objective value for TP. Mean improvement is the arithmetic mean of $\delta$ across the 625 instances for each TP configuration.

## Data format

Each [CSV](runs.csv) row represents one instance and method configuration. The [Excel workbook](PRPBSDST_results_v4.xlsx) contains results by seed, relative differences and summary statistics by seed and problem size.

| CSV column | Definition |
|---|---|
| `instance` | [Instance filename](../instances/) without the JSON extension |
| `seed`, `num_items`, `num_periods`, `num_customers`, `num_vehicles` | Random seed, items μ, periods t, customers n and vehicle count |
| `method` | `TP-C1`, `TP-C2`, `TP-C3` or `MIP` |
| `upper_bound` | Objective value of the feasible solution (upper bound) |
| `lower_bound`, `mip_gap` | MIP lower bound and relative gap ε |
| `delta` | Relative improvement δ of TP over the MIP incumbent |
| `time_total_s` | Total computation time in seconds |
| `time_hcp_s`, `time_stage1_s`, `time_stage2_s`, `time_stage3_s` | Time in seconds for the HCP and each of the three TP phases |
| `instance_sha256` | SHA-256 digest of the corresponding JSON file |

Ratios are stored as fractions (0.05 represents 5%). Blank fields indicate metrics that do not apply to the method.
