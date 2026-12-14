# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 33 Features)

- **Last Trained (UTC)**: `2026-12-14T20:01:34.305126+00:00` (CST hour `04:00`, peak=`0`)
- **Dataset Size**: **186 domains** × 7 tiers × 2 rounds = **2604 live probes**
- **Feature Space**: **33 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **97.3%** | **5-Fold Stratified CV Accuracy**: **91.4%**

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
| `DIRECT` | 49 | 1.00 | 1.00 | **1.00** |
| `🇸🇬SG-高速` | 9 | 0.54 | 0.78 | **0.64** |
| `🌊JP-0.1x大流量` | 31 | 0.91 | 0.94 | **0.92** |
| `🌊大流量0.1x` | 9 | 0.50 | 0.33 | **0.40** |
| `🗾JP-高速` | 60 | 0.97 | 0.98 | **0.97** |
| `🤖oixCloud自动` | 28 | 0.92 | 0.82 | **0.87** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 33.8% |
| `is_bulk` | 17.4% |
| `is_high_risk` | 17.3% |
| `jp_minus_sg_ms` | 10.9% |
| `bulk_cost_saving_ratio` | 7.9% |
| `jp01x_minus_us01x_ms` | 6.6% |
| `tw_minus_sg_ms` | 3.0% |
| `jp01x_minus_tw_ms` | 1.3% |
| `us01x_rtt_ms` | 0.7% |
| `tw_rtt_ms` | 0.6% |
| `direct_rtt_ms` | 0.5% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=49, gini=0.00)
else (is_cn == 0):
  if is_bulk == 1:
    if jp01x_minus_us01x_ms <= 4.2:
      => 🌊JP-0.1x大流量 (n=25, gini=0.00)
    else (jp01x_minus_us01x_ms > 4.2):
      => 🌊大流量0.1x (n=3, gini=0.00)
  else (is_bulk == 0):
    if is_high_risk == 1:
      => 🤖oixCloud自动 (n=22, gini=0.00)
    else (is_high_risk == 0):
      if jp_minus_sg_ms <= -8.0:
        if bulk_cost_saving_ratio <= 1.09:
          if jp01x_minus_us01x_ms <= -5.8:
            => 🌊JP-0.1x大流量 (n=5, gini=0.00)
          else (jp01x_minus_us01x_ms > -5.8):
            => 🌊大流量0.1x (n=3, gini=0.00)
        else (bulk_cost_saving_ratio > 1.09):
          if us01x_rtt_ms <= 476.8:
            if bulk_cost_saving_ratio <= 1.14:
              => 🗾JP-高速 (n=3, gini=0.44)
            else (bulk_cost_saving_ratio > 1.14):
              => 🗾JP-高速 (n=57, gini=0.00)
          else (us01x_rtt_ms > 476.8):
            => 🗾JP-高速 (n=2, gini=0.50)
      else (jp_minus_sg_ms > -8.0):
        if tw_minus_sg_ms <= 22.0:
          if jp01x_minus_tw_ms <= 77.0:
            if direct_rtt_ms <= 78.5:
              => 🤖oixCloud自动 (n=2, gini=0.50)
            else (direct_rtt_ms > 78.5):
              => 🤖oixCloud自动 (n=4, gini=0.00)
          else (jp01x_minus_tw_ms > 77.0):
            => 🇸🇬SG-高速 (n=2, gini=0.50)
        else (tw_minus_sg_ms > 22.0):
          if tw_rtt_ms <= 363.0:
            => 🇸🇬SG-高速 (n=7, gini=0.00)
          else (tw_rtt_ms > 363.0):
            => 🇸🇬SG-高速 (n=2, gini=0.50)
```
