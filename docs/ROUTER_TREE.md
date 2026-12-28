# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 33 Features)

- **Last Trained (UTC)**: `2026-12-28T20:07:27.444095+00:00` (CST hour `04:00`, peak=`0`)
- **Dataset Size**: **177 domains** × 7 tiers × 2 rounds = **2478 live probes**
- **Feature Space**: **33 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **97.7%** | **5-Fold Stratified CV Accuracy**: **88.7%**

## Feature Groups (33 Total)

| Category | Count | Features |
|---|---:|---|
| Semantic & Policy Flags | 5 | `is_cn`, `is_bulk`, `is_ai_geo`, `is_high_risk`, `is_realtime` |
| Multi-Round Median RTT | 6 | `direct_rtt_ms`, `tw_rtt_ms`, `jp_rtt_ms`, `sg_rtt_ms`, `us01x_rtt_ms`, `jp01x_rtt_ms` |
| Margins & Speedup Ratios | 9 | `jp_minus_sg_ms`, `jp01x_minus_us01x_ms`, `tw_minus_sg_ms`, `tw_minus_jp_ms`, `jp01x_minus_tw_ms`, `jp01x_minus_sg_ms`, `best_overseas_rtt_ms`, `bulk_cost_saving_ratio`, `direct_speedup_ratio` |
| Stability (Jitter & Fail Rate) | 9 | `tw_jitter_ms`, `jp_jitter_ms`, `sg_jitter_ms`, `us01x_jitter_ms`, `jp01x_jitter_ms`, `tw_fail_rate`, `us01x_fail_rate`, `jp01x_fail_rate`, `max_overseas_fail_rate` |
| Live Traffic & Peak-Hour | 4 | `log_traffic_kb`, `conn_count`, `is_peak_hour`, `hour_of_day` |

## Per-Class 5-Fold Cross-Validation Metrics

| Routing Tier | Samples | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| `DIRECT` | 36 | 1.00 | 1.00 | **1.00** |
| `🇸🇬SG-高速` | 9 | 0.50 | 0.44 | **0.47** |
| `🌊JP-0.1x大流量` | 1 | 0.00 | 0.00 | **0.00** |
| `🌊大流量0.1x` | 36 | 0.81 | 0.81 | **0.81** |
| `🗾JP-高速` | 68 | 0.91 | 0.93 | **0.92** |
| `🤖oixCloud自动` | 27 | 0.93 | 0.93 | **0.93** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 30.1% |
| `is_bulk` | 21.3% |
| `is_high_risk` | 20.4% |
| `jp_minus_sg_ms` | 16.3% |
| `bulk_cost_saving_ratio` | 3.7% |
| `sg_jitter_ms` | 3.5% |
| `us01x_jitter_ms` | 2.5% |
| `direct_rtt_ms` | 0.9% |
| `tw_rtt_ms` | 0.7% |
| `jp_rtt_ms` | 0.6% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=36, gini=0.00)
else (is_cn == 0):
  if is_bulk == 1:
    if tw_rtt_ms <= 326.5:
      => 🌊大流量0.1x (n=26, gini=0.00)
    else (tw_rtt_ms > 326.5):
      => 🌊JP-0.1x大流量 (n=2, gini=0.50)
  else (is_bulk == 0):
    if is_high_risk == 1:
      => 🤖oixCloud自动 (n=22, gini=0.00)
    else (is_high_risk == 0):
      if jp_minus_sg_ms <= -7.2:
        if bulk_cost_saving_ratio <= 1.13:
          if us01x_jitter_ms <= 4.0:
            => 🌊大流量0.1x (n=4, gini=0.00)
          else (us01x_jitter_ms > 4.0):
            if direct_rtt_ms <= 5303.0:
              => 🗾JP-高速 (n=2, gini=0.00)
            else (direct_rtt_ms > 5303.0):
              => 🗾JP-高速 (n=2, gini=0.50)
        else (bulk_cost_saving_ratio > 1.13):
          => 🗾JP-高速 (n=64, gini=0.00)
      else (jp_minus_sg_ms > -7.2):
        if jp_minus_sg_ms <= 8.5:
          => 🤖oixCloud自动 (n=4, gini=0.00)
        else (jp_minus_sg_ms > 8.5):
          if sg_jitter_ms <= 13.5:
            if jp_rtt_ms <= 316.8:
              => 🇸🇬SG-高速 (n=8, gini=0.00)
            else (jp_rtt_ms > 316.8):
              => 🇸🇬SG-高速 (n=2, gini=0.50)
          else (sg_jitter_ms > 13.5):
            if direct_rtt_ms <= 5258.5:
              => 🌊大流量0.1x (n=3, gini=0.00)
            else (direct_rtt_ms > 5258.5):
              => 🌊大流量0.1x (n=2, gini=0.50)
```
