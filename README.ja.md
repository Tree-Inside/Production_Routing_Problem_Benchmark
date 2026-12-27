# バックオーダと順序依存型段取り時間を考慮した多品目生産配送計画問題のベンチマーク

バックオーダと順序依存型段取り時間を考慮した多品目生産配送計画問題（PRPBSDST）の問題例 625 問と、その問題例を使った TP 法（3 段解法）・MIP 法（Gurobi）の実験結果を収録しています。

[English README](README.md) · [実験条件と集計結果](results/README.ja.md)

## 収録データ

| ファイル | 内容 |
|---|---|
| [問題例](instances/)・[一覧](instances/index.csv) | 1 問につき 1 ファイルの JSON と、シード・規模・車両台数の一覧 |
| [実験結果の CSV](results/runs.csv) | 各問題例に対する TP 法 3 条件と MIP 法の計 2,500 件 |
| [Excel 原本（v4）](results/PRPBSDST_results_v4.xlsx) | 実験条件、シード別の結果、相対誤差と統計量 |
| [生成プログラム](generate_instances.py) | 実験に使った問題例と同じ生成規則を実装した Python スクリプト |

## 問題例と実験結果を読み込む

CSV の `instance` は JSON の `name` と一致します。同じファイル名でパラメータの異なる問題例があるため、比較にはこのリポジトリの [`instances/`](instances/) を使用してください。次の例ではファイルの SHA-256 を照合し、TP 法の 3 条件と MIP 法の上界値と計算時間（秒）を表示します。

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

## インスタンスの構成

乱数シード、品目数 μ、期間数 t、顧客数 n をそれぞれ 5 通りに変えた全 625 問です。

| 項目 | 値 |
|---|---|
| 乱数シード | 1, 2, 3, 4, 5 |
| 品目数 μ | 5, 10, 15, 20, 25 |
| 期間数 t | 5, 10, 15, 20, 25 |
| 顧客数 n | 10, 20, 30, 40, 50 |

ファイル名は `PRPBSDST_s{シード}_m{μ}_t{t}_n{n}.json` です（例: `PRPBSDST_s1_m5_t5_n10.json`）。

## ファイル形式

各ファイルは 1 つの JSON オブジェクトです。配列の添字は 0 始まりで、次の対応になっています。

- 品目 i = 1..μ → 配列の添字 i−1（`setup_cost` と `setup_time` のみ添字 0 が段取りのダミー品目、添字 i が品目 i）
- 期 j = 1..t → 添字 j−1
- 拠点 l = 0..n → 添字 l（0 が工場、1..n が顧客）。ただし `demand` の顧客の添字は l−1

| キー | 形 | 記号 | 内容 |
|---|---|---|---|
| `name` | 文字列 | | インスタンス名 |
| `generator_version` | 文字列 | | 生成プログラムの版 |
| `seed`, `num_items`, `num_periods`, `num_customers` | 整数 | | シード, μ, t, n |
| `num_vehicles` | 整数 | \|K\| | 車両台数 |
| `vehicle_capacity` | 整数 | Q | 車両 1 台の積載容量（全車両共通） |
| `production_capacity` | [t] | R_j | 期 j の生産能力（時間） |
| `production_cost` | [μ] | e_i | 品目 i の単位生産費用 |
| `unit_production_time` | [μ] | a_i | 品目 i の単位生産時間 |
| `unit_volume` | [μ] | r_i | 品目 i の単位体積（保管容量の制約に使用） |
| `unit_weight` | [μ] | w_i | 品目 i の単位重量（車両容量の制約に使用） |
| `holding_cost` | [μ][n+1] | h_il | 拠点 l（0 = 工場）での品目 i の単位在庫保管費用 |
| `backorder_cost` | [μ][n+1] | b_il | 顧客 l での品目 i の単位バックオーダー費用（添字 0 は使用しない） |
| `setup_cost` | [μ+1][μ+1] | c_ii' | 品目 i から i' への段取り費用（0 = ダミー品目） |
| `setup_time` | [μ+1][μ+1] | s_ii' | 品目 i から i' への段取り時間（0 = ダミー品目） |
| `demand` | [μ][t][n] | d_ijl | 期 j における顧客 l の品目 i の需要 |
| `storage_capacity` | [n+1] | U_l | 顧客 l の保管容量（添字 0 は使用しない） |
| `coordinates` | [n+1][2] | | 拠点の座標（0 = 工場、100×100 の正方形の中心） |
| `travel_cost` | [n+1][n+1] | C_lm | 拠点 l から m への配送費用（ユークリッド距離を整数に丸めた値、対称、対角 0） |
| `ap_optimal_value` | 数値 | z_AP | 生産能力 R の算出に使った割当問題の最適値（参考） |

## 生成規則

乱数は Python 標準の `random`（メルセンヌ・ツイスタ）をシードで初期化し、次の順に引きます。
順番を変えると別のインスタンスになるので、再実装する場合は `generate_instances.py` の順番に従ってください。

1. 拠点 0..n の座標を [0, 100] の一様乱数で (x, y) の順に引く。その後、工場（拠点 0）の座標を中心 (50, 50) に置き換える
2. `C_lm` = 座標間のユークリッド距離を Python の `round`（偶数丸め）で整数にした値
3. `e_i` = randint(1, 10) × 0.01（品目順）
4. `h_il` = randint(1, 10) × 0.01（品目 i ごとに拠点 l = 0..n の順）
5. `b_il` = randint(1, 10) × 0.05（同上）
6. `c_ii'` = randint(1, 50) × 0.1（i, i' = 0..μ。i = i' のときは乱数を引かずに 0）
7. `s_ii'` = randint(1, 50)（同上）
8. `d_ijl` = randint(0, ⌊300 / n⌋)（品目 i → 期 j → 顧客 l の順）
9. `a_i = r_i = w_i = 1`, `Q = 1000`

乱数を使わない量は次のとおりです（φ = 0.8, θ = 0.8, ρ = 0.8）。

- 生産能力: `R_j = ⌈(Σ_ijl a_i·d_ijl + z_AP) / (t·φ)⌉`（全期で同じ値）。
  z_AP は、ノード (i, j)（i = 0..μ, j = 0..t）の間で段取り時間 s_ii' の合計が**最大**になる割当（各ノードから 1 本出て 1 本入る）の最適値。
  段取りに最悪どれだけ時間がかかるかを見込んで、生産能力に余裕を持たせるための値
- 保管容量: `U_l = Σ_ijl d_ijl / (t·n·θ)`（顧客 l = 1..n。1 期 1 顧客あたりの平均需要を θ で割った値）
- 車両台数: `|K| = ⌈Σ_ijl d_ijl / (t·Q·ρ)⌉`

小数のパラメータは、本来の値で保存しています（例: `3 × 0.1` は `0.30000000000000004` ではなく `0.3`）。

### 再生成

```bash
pip install -r requirements.txt
python generate_instances.py --jobs 4 --out my_instances  # 625 問を別フォルダに再生成
python generate_instances.py --seeds 7 --items 30 --periods 10 --customers 60 --out my_instances/custom   # 別の規模
```

z_AP を求める割当問題は、オープンソースのソルバー [HiGHS](https://highs.dev/) で、0-1 変数と割当制約を持つモデルとして解きます。
数値実験では同じモデルを Gurobi で解いていました。使うのは最適値だけなので、どちらのソルバーでも同じインスタンスになります。
最大の規模（μ = t = 25）では、変数は約 46 万個です。

## 収録範囲

TP 法と MIP 法の求解プログラムは含みません。問題例の生成と、記録された結果の読み込みは Gurobi なしで行えます。

[ライセンス](LICENSE)
