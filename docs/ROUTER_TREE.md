# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 32 Features)

- **Last Trained (UTC)**: `2026-12-09T17:56:42.352273+00:00` (CST hour `01:00`, peak=`0`)
- **Dataset Size**: **177 domains** × 7 tiers × 2 rounds = **2478 live probes**
- **Feature Space**: **32 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **94.9%** | **5-Fold Stratified CV Accuracy**: **80.8%**

## Feature Groups (32 Total)

| Category | Count | Features |
|---|---:|---|
| Semantic & Policy Flags | 5 | `is_cn`, `is_bulk`, `is_ai_geo`, `is_high_risk`, `is_realtime` |
| Multi-Round Median RTT | 6 | `direct_rtt_ms`, `tw_rtt_ms`, `jp_rtt_ms`, `sg_rtt_ms`, `us01x_rtt_ms`, `jp01x_rtt_ms` |
| Margins & Speedup Ratios | 9 | `jp_minus_sg_ms`, `jp01x_minus_us01x_ms`, `tw_minus_sg_ms`, `tw_minus_jp_ms`, `jp01x_minus_tw_ms`, `jp01x_minus_sg_ms`, `best_overseas_rtt_ms`, `bulk_cost_saving_ratio`, `direct_speedup_ratio` |
| Stability (Jitter & Fail Rate) | 8 | `tw_jitter_ms`, `jp_jitter_ms`, `sg_jitter_ms`, `us01x_jitter_ms`, `jp01x_jitter_ms`, `us01x_fail_rate`, `jp01x_fail_rate`, `max_overseas_fail_rate` |
| Live Traffic & Peak-Hour | 4 | `log_traffic_kb`, `conn_count`, `is_peak_hour`, `hour_of_day` |

## Per-Class 5-Fold Cross-Validation Metrics

| Routing Tier | Samples | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| `DIRECT` | 40 | 1.00 | 1.00 | **1.00** |
| `🇸🇬SG-高速` | 35 | 0.75 | 0.86 | **0.80** |
| `🌊JP-0.1x大流量` | 41 | 0.76 | 0.68 | **0.72** |
| `🌊大流量0.1x` | 19 | 0.75 | 0.63 | **0.69** |
| `🗾JP-高速` | 6 | 0.14 | 0.17 | **0.15** |
| `🤖oixCloud自动` | 36 | 0.86 | 0.89 | **0.88** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 29.7% |
| `is_high_risk` | 14.5% |
| `tw_minus_sg_ms` | 12.6% |
| `is_bulk` | 10.1% |
| `jp01x_minus_us01x_ms` | 9.4% |
| `bulk_cost_saving_ratio` | 5.9% |
| `us01x_rtt_ms` | 3.8% |
| `sg_jitter_ms` | 3.2% |
| `tw_rtt_ms` | 2.5% |
| `sg_rtt_ms` | 2.1% |
| `tw_minus_jp_ms` | 2.1% |
| `direct_rtt_ms` | 1.8% |
| `us01x_jitter_ms` | 1.7% |
| `jp_minus_sg_ms` | 0.7% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=40, gini=0.00)
else (is_cn == 0):
  if is_high_risk == 1:
    => 🤖oixCloud自动 (n=22, gini=0.00)
  else (is_high_risk == 0):
    if tw_minus_sg_ms <= 15.5:
      if jp01x_minus_us01x_ms <= 1.5:
        if is_bulk == 1:
          if direct_rtt_ms <= 66.2:
            => 🌊JP-0.1x大流量 (n=2, gini=0.50)
          else (direct_rtt_ms > 66.2):
            => 🌊JP-0.1x大流量 (n=20, gini=0.00)
        else (is_bulk == 0):
          if bulk_cost_saving_ratio <= 1.19:
            if tw_minus_jp_ms <= 51.8:
              => 🌊JP-0.1x大流量 (n=10, gini=0.18)
            else (tw_minus_jp_ms > 51.8):
              => 🗾JP-高速 (n=2, gini=0.00)
          else (bulk_cost_saving_ratio > 1.19):
            if us01x_rtt_ms <= 169.2:
              => 🇸🇬SG-高速 (n=4, gini=0.00)
            else (us01x_rtt_ms > 169.2):
              => 🤖oixCloud自动 (n=14, gini=0.26)
      else (jp01x_minus_us01x_ms > 1.5):
        if tw_rtt_ms <= 214.0:
          => 🌊JP-0.1x大流量 (n=3, gini=0.44)
        else (tw_rtt_ms > 214.0):
          if us01x_jitter_ms <= 15.5:
            => 🌊大流量0.1x (n=16, gini=0.00)
          else (us01x_jitter_ms > 15.5):
            => 🌊JP-0.1x大流量 (n=3, gini=0.44)
    else (tw_minus_sg_ms > 15.5):
      if is_bulk == 1:
        => 🌊JP-0.1x大流量 (n=4, gini=0.00)
      else (is_bulk == 0):
        if sg_jitter_ms <= 27.5:
          if sg_rtt_ms <= 300.2:
            if jp_minus_sg_ms <= 16.2:
              => 🌊JP-0.1x大流量 (n=2, gini=0.50)
            else (jp_minus_sg_ms > 16.2):
              => 🇸🇬SG-高速 (n=29, gini=0.00)
          else (sg_rtt_ms > 300.2):
            => 🗾JP-高速 (n=2, gini=0.50)
        else (sg_jitter_ms > 27.5):
          if direct_rtt_ms <= 5297.5:
            => 🗾JP-高速 (n=2, gini=0.00)
          else (direct_rtt_ms > 5297.5):
            => 🌊JP-0.1x大流量 (n=2, gini=0.50)
```
