# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 33 Features)

- **Last Trained (UTC)**: `2026-12-31T20:10:26.329339+00:00` (CST hour `04:00`, peak=`0`)
- **Dataset Size**: **186 domains** × 7 tiers × 2 rounds = **2604 live probes**
- **Feature Space**: **33 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **95.7%** | **5-Fold Stratified CV Accuracy**: **83.9%**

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
| `DIRECT` | 44 | 1.00 | 1.00 | **1.00** |
| `🇸🇬SG-高速` | 13 | 0.75 | 0.69 | **0.72** |
| `🌊JP-0.1x大流量` | 31 | 0.83 | 0.77 | **0.80** |
| `🌊大流量0.1x` | 13 | 0.62 | 0.77 | **0.69** |
| `🗾JP-高速` | 48 | 0.82 | 0.83 | **0.82** |
| `🤖oixCloud自动` | 37 | 0.81 | 0.78 | **0.80** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 30.1% |
| `is_high_risk` | 13.6% |
| `is_bulk` | 11.8% |
| `tw_minus_jp_ms` | 9.7% |
| `bulk_cost_saving_ratio` | 8.7% |
| `jp01x_minus_us01x_ms` | 7.6% |
| `jp_minus_sg_ms` | 7.3% |
| `us01x_rtt_ms` | 3.2% |
| `direct_speedup_ratio` | 2.2% |
| `jp_jitter_ms` | 1.7% |
| `jp01x_rtt_ms` | 1.4% |
| `direct_rtt_ms` | 1.1% |
| `jp_rtt_ms` | 1.0% |
| `tw_rtt_ms` | 0.5% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=44, gini=0.00)
else (is_cn == 0):
  if is_high_risk == 1:
    => 🤖oixCloud自动 (n=22, gini=0.00)
  else (is_high_risk == 0):
    if is_bulk == 1:
      if jp01x_minus_us01x_ms <= -13.8:
        => 🌊JP-0.1x大流量 (n=21, gini=0.00)
      else (jp01x_minus_us01x_ms > -13.8):
        => 🌊大流量0.1x (n=7, gini=0.00)
    else (is_bulk == 0):
      if tw_minus_jp_ms <= 2.5:
        if jp_minus_sg_ms <= 2.0:
          if direct_speedup_ratio <= 2.21:
            => 🌊JP-0.1x大流量 (n=3, gini=0.44)
          else (direct_speedup_ratio > 2.21):
            if jp_rtt_ms <= 58.8:
              => 🗾JP-高速 (n=4, gini=0.50)
            else (jp_rtt_ms > 58.8):
              => 🤖oixCloud自动 (n=10, gini=0.00)
        else (jp_minus_sg_ms > 2.0):
          if bulk_cost_saving_ratio <= 1.22:
            if direct_rtt_ms <= 5307.8:
              => 🌊JP-0.1x大流量 (n=2, gini=0.00)
            else (direct_rtt_ms > 5307.8):
              => 🗾JP-高速 (n=2, gini=0.50)
          else (bulk_cost_saving_ratio > 1.22):
            if jp01x_rtt_ms <= 135.5:
              => 🤖oixCloud自动 (n=3, gini=0.44)
            else (jp01x_rtt_ms > 135.5):
              => 🇸🇬SG-高速 (n=8, gini=0.00)
      else (tw_minus_jp_ms > 2.5):
        if bulk_cost_saving_ratio <= 1.13:
          if us01x_rtt_ms <= 227.5:
            if tw_rtt_ms <= 260.5:
              => 🌊大流量0.1x (n=5, gini=0.00)
            else (tw_rtt_ms > 260.5):
              => 🗾JP-高速 (n=2, gini=0.50)
          else (us01x_rtt_ms > 227.5):
            => 🌊JP-0.1x大流量 (n=4, gini=0.00)
        else (bulk_cost_saving_ratio > 1.13):
          if jp_minus_sg_ms <= 32.2:
            if jp_jitter_ms <= 18.5:
              => 🗾JP-高速 (n=43, gini=0.05)
            else (jp_jitter_ms > 18.5):
              => 🌊JP-0.1x大流量 (n=3, gini=0.44)
          else (jp_minus_sg_ms > 32.2):
            => 🇸🇬SG-高速 (n=3, gini=0.00)
```
