# バックオーダと順序依存型段取り時間を考慮した多品目生産配送計画問題のベンチマーク

バックオーダと順序依存型段取り時間を考慮した多品目生産配送計画問題（PRPBSDST）の問題例を 625 題収録しています。[生成プログラム 2.0](generate_instances.py) は、論文第 4 章の条件に従って問題例を作成します。

[公開済みの計算結果](results/) 2,500 件に対応するのは、[**バージョン 1.0 の問題例**](https://github.com/Tree-Inside/Production_Routing_Problem_Benchmark/tree/f05a2d1bfa8af94401cf81d6cb1c075a10b38a6e/instances)です。[現在の問題例](instances/) はバージョン 2.0 です。両版でファイル名は共通ですが、入力値は異なります。各 JSON の `generator_version` で版を確認できます。

[English README](README.md) · [実験条件と集計結果](results/README.ja.md)

## 数値実験の計算環境

| 項目 | 仕様 |
|---|---|
| CPU | Intel Core Ultra 9 285K（24 コア） |
| メモリ | 64 GB |
| OS | Ubuntu 26.04 LTS |
| 使用言語 | Python 3.11 |
| MIP ソルバー | Gurobi Optimizer 13.0.3 |
| Python インターフェース | gurobipy 13.0.3 |

## 収録データ

| ファイル | 内容 |
|---|---|
| [問題例](instances/)・[一覧](instances/index.csv) | 1 題につき 1 ファイルの JSON と、シード・規模・車両台数の一覧 |
| [実験結果の CSV](results/runs.csv) | バージョン 1.0 の 625 題に対する TP 法 3 条件と MIP 法の計 2,500 件 |
| [実験結果（Excel）](results/PRPBSDST_results_v4.xlsx) | 実験条件、シード別の結果、相対誤差と統計量 |
| [生成プログラム](generate_instances.py) | 論文第 4 章の条件でバージョン 2.0 の問題例を生成する Python スクリプト |

## バージョン 2.0 の問題例を読み込む

以下の例はリポジトリのルートで実行します。最初の例では、生成プログラムの版、配送車数、期間 1 の規定時間を表示します。

```python
import json
from pathlib import Path

path = Path("instances/PRPBSDST_s1_m5_t5_n10.json")
instance = json.loads(path.read_text(encoding="utf-8"))
print(instance["generator_version"], instance["num_vehicles"], instance["production_capacity"][0])
```

## バージョン 1.0 の問題例に対する計算結果を読み込む

CSV にはバージョン 1.0 の各問題例について、3 段階法（TP 法）を 3 条件で実行した結果と、混合整数計画モデルを一括で解く方法（MIP 法）の結果を収録しています。次の例では、4 件の計算結果について手法、上界値、総計算時間（秒）を表示します。

```python
import csv

name = "PRPBSDST_s1_m5_t5_n10"
with open("results/runs.csv", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        if row["instance"] == name:
            print(row["method"], row["upper_bound"], row["time_total_s"])
```

## 問題例の構成

乱数シード、品目数 μ、期間数 t、需要点数 n をそれぞれ 5 通りに変えた全 625 題です。

| 項目 | 値 |
|---|---|
| 乱数シード | 1, 2, 3, 4, 5 |
| 品目数 μ | 5, 10, 15, 20, 25 |
| 期間数 t | 5, 10, 15, 20, 25 |
| 需要点数 n | 10, 20, 30, 40, 50 |

ファイル名は `PRPBSDST_s{シード}_m{μ}_t{t}_n{n}.json` です（例: `PRPBSDST_s1_m5_t5_n10.json`）。

## ファイル形式

各ファイルは 1 つの JSON オブジェクトです。配列の添字は 0 始まりで、次の対応になっています。

- 品目 i = 1..μ → 配列の添字 i−1（`setup_cost` と `setup_time` のみ添字 0 が段取りのダミー品目、添字 i が品目 i）
- 期間 j = 1..t → 添字 j−1
- 拠点 l = 0..n → 添字 l（0 が工場、1..n が需要点）。ただし `demand` の需要点の添字は l−1

| キー | 形 | 記号 | 内容 |
|---|---|---|---|
| `name` | 文字列 | | 問題例名 |
| `generator_version` | 文字列 | | 生成プログラムの版 |
| `seed`, `num_items`, `num_periods`, `num_customers` | 整数 | | シード、μ、t、n |
| `num_vehicles` | 整数 | κ | 車両台数 |
| `vehicle_capacity` | 整数 | Q | 車両 1 台の積載容量（全車両共通） |
| `production_capacity` | [t] | R_j | 期間 j における供給点の規定時間 |
| `production_cost` | [μ] | e_i | 品目 i の単位生産費用 |
| `unit_production_time` | [μ] | a_i | 品目 i の単位生産時間 |
| `unit_volume` | [μ] | r_i | 品目 i の単位体積（倉庫容量の制約に使用） |
| `unit_weight` | [μ] | w_i | 品目 i の単位重量（車両容量の制約に使用） |
| `holding_cost` | [μ][n+1] | h_il | 拠点 l（0 = 工場）での品目 i の単位在庫保管費用 |
| `backorder_cost` | [μ][n+1] | b_il | 需要点 l での品目 i の単位バックオーダ費用（添字 0 は使用しない） |
| `setup_cost` | [μ+1][μ+1] | c_ii' | 品目 i から i' への段取り費用（0 = ダミー品目） |
| `setup_time` | [μ+1][μ+1] | s_ii' | 品目 i から i' への段取り時間（0 = ダミー品目） |
| `demand` | [μ][t][n] | d_ijl | 期間 j における需要点 l の品目 i の需要 |
| `storage_capacity` | [n+1] | U_l | 需要点 l の倉庫容量（添字 0 は使用しない） |
| `coordinates` | [n+1][2] | | 各拠点の整数座標（供給点は (50, 50)） |
| `travel_cost` | [n+1][n+1] | C_lm | 拠点 l から m への配送費用（ユークリッド距離の小数点以下を切り上げた値、対称、対角 0） |
| `ap_optimal_value` | 整数 | z_AP | 規定時間 R の算出に使った割当問題の最適値（参考） |

## 生成規則

バージョン 2.0 では、問題例ごとに Python の `random.Random(seed)` を初期化し、以下の順にパラメータを定めます。一様整数乱数の範囲には両端の値を含みます。

1. 拠点 `0…n` の順に、座標 `(x, y)` を `[0, 100] × [0, 100]` の一様整数乱数で定めます。各拠点で `x`、`y` の順に乱数を引き、最後に供給点 0 の座標を `(50, 50)` に置き換えます。
2. 拠点 `l` から拠点 `m` への配送費用 `C_lm` は、2 拠点間のユークリッド距離の小数点以下を切り上げた値です。
3. 生産費用 `e_i = randint(1, 10) × 0.01` を品目順に定めます。
4. 在庫保管費用 `h_il = randint(1, 10) × 0.01` を品目ごとに拠点 `0…n` の順に定めます。
5. バックオーダ費用 `b_il = randint(1, 10) × 0.05` を同じ順に定めます。モデルでは需要点の値のみを用います。
6. ダミー品目 0 を含む品目 `0…μ` のうち、異なる品目の順序対ごとに段取り時間 `s_ii' = randint(1, 50)` を定めます。同じ品目の場合は乱数を引かず、`s_ii = 0` とします。
7. 段取り費用は、同じ順序対の段取り時間を用いて `c_ii' = 0.1 × s_ii'` とします。
8. 需要量 `d_ijl = randint(0, ⌊300 / μ⌋)` を品目、期間、需要点の順に定めます。μ は品目数です。
9. `a_i = r_i = w_i = 1`、`Q = 1000` とします。

### 割当問題（AP）

段取り時間の総和の上界値 `z_AP` を求めるため、[HiGHS](https://highs.dev/) で割当問題を解きます。頂点は、ダミー頂点 `(0, 0)` と、品目と期間のすべての組合せ `(i, j)`（`1 ≤ i ≤ μ`、`1 ≤ j ≤ t`）です。各頂点に入る枝と各頂点から出る枝をそれぞれ 1 本ずつ選び、段取り時間の総和を最大化します。選択できる枝は、論文の集合 $A^{\ast}$ に含まれる次の 4 種類です。

- `(0, 0)` から期間 1 のいずれかの品目への枝
- 同じ期間内の異なる品目間の枝
- 期間 `j` の品目から期間 `j + 1` のいずれかの品目への枝（同じ品目も含む）
- 最終期間 `t` の品目から `(0, 0)` への枝

### 規定時間・配送車数・倉庫容量

以下の総和は、すべての品目、期間、需要点にわたって求めます。いずれも商の小数点以下を切り上げます。

- 期間 $j$ の供給点の規定時間（式 67）は $R_j = \left\lceil \frac{\sum_{i,j',l} a_i d_{ij'l} + z_{\mathrm{AP}}}{1.1t} \right\rceil$ です。
- 配送車数（式 75）は $\kappa = \left\lceil \frac{\sum_{i,j,l} d_{ijl}}{0.8tQ} \right\rceil$ です。
- 需要点 $l$ の倉庫容量（式 76）は $U_l = \left\lceil \frac{\sum_{i,j,l'} r_i d_{ijl'}}{0.8tn} \right\rceil$ です。

### 再生成

リポジトリのルートで次のコマンドを実行します。既定の出力先は `my_instances/` です。625 題の JSON と `index.csv` が作成され、`instances/` の内容は変わりません。出力先は `--out` で指定できます。

```bash
python -m pip install -r requirements.txt
python generate_instances.py
```

異なる規模の問題例を 1 題だけ生成する場合は、次のように指定します。

```bash
python generate_instances.py --seeds 7 --items 30 --periods 10 --customers 60 --out my_instances/custom
```

[ライセンス](LICENSE)
