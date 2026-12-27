"""PRPBSDST ベンチマークインスタンスの生成。

論文の第4章に従い、指定したシード、品目数、期間数、需要点数から問題例を生成し、
各問題例を JSON ファイルに、一覧を index.csv に出力する。
規定時間 R の算出に用いる割当問題 (AP) は HiGHS で解く。

使い方:
    python generate_instances.py                      # 既定の 625 インスタンスを my_instances/ に出力
    python generate_instances.py --seeds 1 --items 5 --periods 5 --customers 10
    python generate_instances.py --out my_dir

必要なもの: Python 3.8 以上, numpy, highspy (HiGHS の Python インターフェース)
"""
from __future__ import annotations

import argparse
import json
import math
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Dict, List

import highspy
import numpy as np

GENERATOR_VERSION = "1.0"

# 既定のインスタンス設定 (5 シード × 5^3 規模 = 625 個)
DEFAULT_SEEDS = [1, 2, 3, 4, 5]
DEFAULT_ITEMS = [5, 10, 15, 20, 25]        # μ: 品目数
DEFAULT_PERIODS = [5, 10, 15, 20, 25]      # t: 期間数
DEFAULT_CUSTOMERS = [10, 20, 30, 40, 50]   # n: 需要点数

# 生成に用いる定数
GRID_SIZE = 100.0   # 需要点を配置する正方形の一辺
PHI = 0.8           # 規定時間 R の分母の係数（式67）
RHO = 0.8           # 積載効率（式74）
THETA = 0.8         # 倉庫の容量利用率（式75）
Q = 1000            # 配送車の最大積載量（式73）


def solve_ap(s: List[List[int]], m: int, t: int) -> float:
    """式(68)～(71)の割当問題 (AP) を HiGHS で解き、段取り時間の総和の上界値を返す。

    ノード (i, j) (品目 i = 0..m, 期 j = 0..t) の各組 (u, v) に 0-1 変数 y_uv を置き、
    各ノードから 1 本出て 1 本入る (割当制約) 条件の下で、段取り時間 s の合計を最大化する。
    u = v (自己ループ) も変数に含む。
    """
    V = [(i, j) for i in range(m + 1) for j in range(t + 1)]
    nV = len(V)
    S = np.array([[s[u[0]][v[0]] for v in V] for u in V], dtype=float)
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("threads", 1)
    y = h.addBinaries(nV, nV)                     # y[u, v] = 1: ノード u からノード v へ
    for u in range(nV):
        h.addConstr(y[u, :].sum() == 1)           # 各ノードから 1 本出る
    for v in range(nV):
        h.addConstr(y[:, v].sum() == 1)           # 各ノードに 1 本入る
    h.maximize((S * y).sum())
    status = h.getModelStatus()
    if status != highspy.HighsModelStatus.kOptimal:
        raise RuntimeError(f"AP の最適解が得られませんでした (m={m}, t={t}, status={status})")
    return float(h.getObjectiveValue())


def generate(num_items: int, num_periods: int, num_customers: int, seed: int) -> Dict:
    """指定した規模とシードから 1 インスタンスを生成する。"""
    m, t, n = num_items, num_periods, num_customers
    rng = random.Random(seed)
    M = range(1, m + 1)                  # 品目 1..m
    T = range(1, t + 1)                  # 期 1..t
    N = range(1, n + 1)                  # 需要点 1..n
    N0 = range(0, n + 1)                 # 0 = 工場 (デポ)
    M0 = range(0, m + 1)                 # 0 = 段取りのダミー品目

    # 1. 拠点の座標と配送費用（式72）。デポの座標は乱数を引いた後で中心に置き換える
    coords = [(rng.uniform(0, GRID_SIZE), rng.uniform(0, GRID_SIZE)) for _ in N0]
    coords[0] = (GRID_SIZE / 2, GRID_SIZE / 2)
    C = [[0 if l == k else round(math.sqrt((coords[l][0] - coords[k][0]) ** 2 + (coords[l][1] - coords[k][1]) ** 2))
          for k in N0] for l in N0]

    # 2. 費用・時間・需要 (この順番で乱数を引く)
    e = [rng.randint(1, 10) * 0.01 for i in M]                                  # 生産費用
    h = [[rng.randint(1, 10) * 0.01 for k in N0] for i in M]                     # 在庫保管費用
    b = [[rng.randint(1, 10) * 0.05 for k in N0] for i in M]                     # バックオーダー費用
    c = [[0 if i == ip else rng.randint(1, 50) * 0.1 for ip in M0] for i in M0]  # 段取り費用
    s = [[0 if i == ip else rng.randint(1, 50) for ip in M0] for i in M0]        # 段取り時間
    d_max = int(300 / n)
    d = [[[rng.randint(0, d_max) for l in N] for j in T] for i in M]             # 需要 d[i][j][l]
    a = [1] * m   # 単位生産時間
    r = [1] * m   # 単位体積
    w = [1] * m   # 単位重量

    # 3. 規定時間 R: 段取り時間が最大になる割当問題 (AP) の最適値 z_AP を使う
    z_ap = solve_ap(s, m, t)
    total_demand = sum(d[i][j][l] for i in range(m) for j in range(t) for l in range(n))
    total_prod_time = sum(d[i][j][l] * a[i] for i in range(m) for j in range(t) for l in range(n))
    R = [math.ceil((total_prod_time + z_ap) / (t * PHI)) for _ in T]

    # 4. 倉庫容量 U (添字 0 は工場。モデルでは需要点 1..n の値のみ使用)
    U = [total_demand / (t * THETA) if l == 0 else total_demand / (t * n * THETA) for l in N0]

    # 5. 車両台数 K: 1 期あたりの平均需要を積載効率 ρ で割り、Q で割って切り上げ
    K = math.ceil(total_demand / (t * Q * RHO))

    def clean(x):  # 0.30000000000000004 のような 2 進誤差を除く (値は小数第 2 位までの倍数)
        return round(x, 10)

    return {
        "name": f"PRPBSDST_s{seed}_m{m}_t{t}_n{n}",
        "generator_version": GENERATOR_VERSION,
        "seed": seed,
        "num_items": m,
        "num_periods": t,
        "num_customers": n,
        "num_vehicles": K,
        "vehicle_capacity": Q,
        "production_capacity": R,
        "production_cost": [clean(x) for x in e],
        "unit_production_time": a,
        "unit_volume": r,
        "unit_weight": w,
        "holding_cost": [[clean(x) for x in row_] for row_ in h],
        "backorder_cost": [[clean(x) for x in row_] for row_ in b],
        "setup_cost": [[clean(x) for x in row_] for row_ in c],
        "setup_time": s,
        "demand": d,
        "storage_capacity": U,
        "coordinates": [list(p) for p in coords],
        "travel_cost": C,
        "ap_optimal_value": z_ap,
    }


def _generate_task(task):
    return generate(*task)


def main(argv: List[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="PRPBSDST ベンチマークインスタンスを生成する")
    p.add_argument("--seeds", type=int, nargs="+", default=DEFAULT_SEEDS)
    p.add_argument("--items", type=int, nargs="+", default=DEFAULT_ITEMS)
    p.add_argument("--periods", type=int, nargs="+", default=DEFAULT_PERIODS)
    p.add_argument("--customers", type=int, nargs="+", default=DEFAULT_CUSTOMERS)
    p.add_argument(
        "--out", type=Path, default=Path(__file__).resolve().parent / "my_instances",
        help="問題例の出力先（既定値: my_instances/）",
    )
    p.add_argument("--jobs", type=int, default=1, help="問題例の生成に使用するプロセス数")
    args = p.parse_args(argv)

    args.out.mkdir(parents=True, exist_ok=True)
    tasks = [(m, t, n, seed) for seed in args.seeds for m in args.items for t in args.periods for n in args.customers]
    rows = []
    with ProcessPoolExecutor(args.jobs) as ex:
        for inst in ex.map(_generate_task, tasks):
            (args.out / f"{inst['name']}.json").write_text(json.dumps(inst, separators=(",", ":")), encoding="utf-8")
            rows.append(f"{inst['name']},{inst['seed']},{inst['num_items']},{inst['num_periods']},"
                        f"{inst['num_customers']},{inst['num_vehicles']}")
    (args.out / "index.csv").write_text("name,seed,num_items,num_periods,num_customers,num_vehicles\n" + "\n".join(rows) + "\n",
                                        encoding="utf-8")
    print(f"{len(rows)} インスタンスを {args.out} に出力しました")


if __name__ == "__main__":
    main()
