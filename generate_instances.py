"""PRPBSDST ベンチマークインスタンスの生成。

論文の第4章に従い、指定したシード、品目数、期間数、需要点数から問題例を生成し、
各問題例を JSON ファイルに、一覧を index.csv に出力する。
規定時間 R の算出に用いる割当問題 (AP) は HiGHS で解く。
公開済みの計算結果は旧版の入力に対応するため、新しい問題例は別の場所に出力する。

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
from fractions import Fraction
from pathlib import Path
from typing import Dict, List

import highspy

GENERATOR_VERSION = "2.0"

# 既定のインスタンス設定 (5 シード × 5^3 規模 = 625 個)
DEFAULT_SEEDS = [1, 2, 3, 4, 5]
DEFAULT_ITEMS = [5, 10, 15, 20, 25]        # μ: 品目数
DEFAULT_PERIODS = [5, 10, 15, 20, 25]      # t: 期間数
DEFAULT_CUSTOMERS = [10, 20, 30, 40, 50]   # n: 顧客数

# 生成に用いる定数
GRID_SIZE = 100
# 規定時間や倉庫容量を切り上げる前に、浮動小数点の誤差が入らないようにする。
PHI = Fraction(11, 10)   # 規定時間 R の分母の係数（式67）
RHO = Fraction(4, 5)     # 積載効率（式75）
THETA = Fraction(4, 5)   # 倉庫の容量利用率（式76）
Q = 1000                 # 配送車の最大積載量（式74）


def solve_ap(s: List[List[int]], m: int, t: int) -> int:
    """式(68)～(72)の割当問題を解き、段取り時間の総和の上界値を返す。"""
    items = range(1, m + 1)
    periods = range(1, t + 1)
    dummy = (0, 0)
    vertices = [dummy] + [(i, j) for j in periods for i in items]

    # A* 以外の枝は、目的関数の係数を負の無限大とする代わりに除く。
    # 同一期間内では異なる品目間に限り、翌期間へは同じ品目にも移れる。
    a1 = [(dummy, (i, 1)) for i in items]
    a2 = [((i, j), (ip, j)) for j in periods for i in items for ip in items if i != ip]
    a3 = [((i, j), (ip, j + 1)) for j in range(1, t) for i in items for ip in items]
    a4 = [((i, t), dummy) for i in items]
    arcs = a1 + a2 + a3 + a4

    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("threads", 1)
    h.setOptionValue("mip_rel_gap", 0.0)
    y = h.addBinaries(len(arcs), obj=[s[u[0]][v[0]] for u, v in arcs])
    outgoing = {u: [] for u in vertices}
    incoming = {v: [] for v in vertices}
    for (u, v), var in zip(arcs, y):
        outgoing[u].append(var)
        incoming[v].append(var)
    for v in vertices:
        h.addConstr(h.qsum(outgoing[v]) == 1)
        h.addConstr(h.qsum(incoming[v]) == 1)
    h.maximize()
    status = h.getModelStatus()
    if status != highspy.HighsModelStatus.kOptimal:
        raise RuntimeError(f"AP の最適解が得られませんでした (m={m}, t={t}, status={status})")
    value = h.getObjectiveValue()
    if abs(value - round(value)) > 1e-6:
        raise RuntimeError(f"AP の最適値が整数ではありません (m={m}, t={t}, z={value})")
    return round(value)


def generate(num_items: int, num_periods: int, num_customers: int, seed: int) -> Dict:
    """指定した規模とシードから 1 インスタンスを生成する。"""
    m, t, n = num_items, num_periods, num_customers
    if min(m, t, n) < 1:
        raise ValueError("品目数、期間数、需要点数は正の整数で指定してください。")
    rng = random.Random(seed)
    M = range(1, m + 1)                  # 品目 1..m
    T = range(1, t + 1)                  # 期 1..t
    N = range(1, n + 1)                  # 顧客 1..n
    N0 = range(0, n + 1)                 # 0 = 工場 (デポ)
    M0 = range(0, m + 1)                 # 0 = 段取りのダミー品目

    # 1. 式(73)。従来どおり供給点の分も乱数を引き、中央に置き換える。
    coords = [(rng.randint(0, GRID_SIZE), rng.randint(0, GRID_SIZE)) for _ in N0]
    coords[0] = (GRID_SIZE // 2, GRID_SIZE // 2)
    C = [[math.ceil(math.hypot(x - xp, y - yp)) for xp, yp in coords] for x, y in coords]

    # 2. 費用・時間・需要 (この順番で乱数を引く)
    e = [rng.randint(1, 10) * 0.01 for i in M]                                  # 生産費用
    h = [[rng.randint(1, 10) * 0.01 for k in N0] for i in M]                     # 在庫保管費用
    b = [[rng.randint(1, 10) * 0.05 for k in N0] for i in M]                     # バックオーダー費用
    # 式(64)～(66)。第2章の定義に従い、同一品目への段取り時間・費用は0。
    s = [[0 if i == ip else rng.randint(1, 50) for ip in M0] for i in M0]
    c = [[duration / 10 for duration in row] for row in s]
    d_max = 300 // m
    d = [[[rng.randint(0, d_max) for l in N] for j in T] for i in M]             # 需要 d[i][j][l]
    a = [1] * m   # 単位生産時間
    r = [1] * m   # 単位体積
    w = [1] * m   # 単位重量

    # 3. 式(67)。全期間の実生産時間と段取り時間の上界値を用いる。
    z_ap = solve_ap(s, m, t)
    demand_by_item = [sum(map(sum, item)) for item in d]
    total_demand = sum(demand_by_item)
    total_prod_time = sum(a[i] * demand_by_item[i] for i in range(m))
    R = [math.ceil((total_prod_time + z_ap) / (t * PHI))] * t

    # 4. 保管容量 U (添字 0 は工場。モデルでは顧客 1..n の値のみ使用)
    total_volume = sum(r[i] * demand_by_item[i] for i in range(m))
    U = [math.ceil(total_volume / (t * THETA))] + [math.ceil(total_volume / (t * n * THETA))] * n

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
