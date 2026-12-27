# TP 法と MIP 法の計算結果

[English](README.md) · [ベンチマークの概要](../README.ja.md) · [問題例一覧](../instances/index.csv) · [CSV](runs.csv) · [Excel](PRPBSDST_results_v4.xlsx)

品目数、期間数、顧客数の組合せ 125 通りに対して、それぞれ 5 種類の乱数シードを用いた。全 625 問に 3 段解法（TP 法）の 3 条件と一括求解法（MIP 法）を適用し、計 2,500 件の実験を行った。

## 計算環境

| 項目 | 仕様 |
|---|---|
| CPU | Intel Core Ultra 9 285K（24 コア） |
| メモリ | 64 GB |
| OS | Ubuntu 26.04 LTS |
| 使用言語 | Python 3.11 |
| MIP ソルバー | Gurobi Optimizer 13.0.3 |
| Python インターフェース | gurobipy 13.0.3 |

## 求解条件

TP 法では第 1 段階の終了条件を 3 通りに設定した。第 2 段階と第 3 段階の終了条件は共通とした。MIP 法では AllStrong 定式化による混合整数計画モデルを Gurobi で一括求解した。

| 手法 | 対象 | 終了条件 |
|---|---|---|
| TP-C1 | 第 1 段階 | 相対ギャップ < 0.05 または 300 秒 |
| TP-C2 | 第 1 段階 | 相対ギャップ < 0.03 または 600 秒 |
| TP-C3 | 第 1 段階 | 相対ギャップ < 0.01 または 1,200 秒 |
| TP 法共通 | 第 2 段階 | 相対ギャップ < 0.03 または 600 秒 |
| TP 法共通 | 第 3 段階 | 最適解を得るまで |
| MIP 法 | 一括求解 | 最適解を得るか 3,600 秒に到達 |

TP 法の計算時間は、各問題例で個別に計測した同次クラスター問題（HCP）の計算時間と、第 1〜3 段階の計算時間の和である。HCP と各段階では、Gurobi 環境とモデルの作成開始から求解終了までの経過時間を計測した。

## 計算結果

各手法で全 625 問の実行可能解が得られた。表の最終列は、同一の問題例で TP 法の上界値と計算時間がともに MIP 法を下回った件数を示す。

| 手法 | 計算時間の中央値（秒） | 平均改善率 δ | 上界値と計算時間がともに小さい問題数 |
|---|---:|---:|---:|
| TP-C1 | 33.19 | 47.56% | 453 / 625 |
| TP-C2 | 174.25 | 48.38% | 454 / 625 |
| TP-C3 | 1,203.41 | 48.79% | 454 / 625 |
| MIP | 3,600.00 | — | — |

上界値を $z_U$、下界値を $z_L$ とする。MIP 法の相対ギャップ $\varepsilon$ と、MIP 法の求解終了時の暫定解に対する TP 法の改善率 $\delta$ を次式で定義する。

$$
\varepsilon = \frac{\lvert z_U^{\mathrm{MIP}} - z_L^{\mathrm{MIP}} \rvert}{\lvert z_U^{\mathrm{MIP}} \rvert},
\qquad
\delta = \frac{z_U^{\mathrm{MIP}} - z_U^{\mathrm{TP}}}{z_U^{\mathrm{MIP}}}.
$$

$\delta > 0$ は TP 法の上界値が MIP 法の上界値より小さいことを示す。平均改善率は、各条件について 625 問の $\delta$ を算術平均した値である。

## データ形式

[CSV](runs.csv) は問題例と手法の組合せごとに 1 行である。[Excel](PRPBSDST_results_v4.xlsx) にはシード別の計算結果、相対誤差、シード別および問題規模別の統計量を収録した。

| CSV の列 | 内容 |
|---|---|
| `instance` | [問題例](../instances/)の JSON ファイル名（拡張子を除く） |
| `seed`, `num_items`, `num_periods`, `num_customers`, `num_vehicles` | 乱数シード、品目数 μ、期間数 t、顧客数 n、車両台数 |
| `method` | `TP-C1`、`TP-C2`、`TP-C3`、`MIP` |
| `upper_bound` | 得られた実行可能解の目的関数値（上界値） |
| `lower_bound`, `mip_gap` | MIP 法の下界値と相対ギャップ ε |
| `delta` | MIP 法の暫定解に対する TP 法の改善率 δ |
| `time_total_s` | 総計算時間（秒） |
| `time_hcp_s`, `time_stage1_s`, `time_stage2_s`, `time_stage3_s` | TP 法の HCP と第 1〜3 段階の各計算時間（秒） |
| `instance_sha256` | 対応する JSON ファイルの SHA-256 |

比率は小数で記録した（0.05 は 5%）。空欄は当該手法の対象外の項目を示す。
