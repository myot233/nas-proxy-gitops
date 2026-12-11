# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 33 Features)

- **Last Trained (UTC)**: `2026-12-11T20:06:22.590704+00:00` (CST hour `04:00`, peak=`0`)
- **Dataset Size**: **186 domains** × 7 tiers × 2 rounds = **2604 live probes**
- **Feature Space**: **33 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **95.7%** | **5-Fold Stratified CV Accuracy**: **81.2%**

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
| `DIRECT` | 45 | 1.00 | 1.00 | **1.00** |
| `🇸🇬SG-高速` | 25 | 0.66 | 0.76 | **0.70** |
| `🌊JP-0.1x大流量` | 33 | 0.68 | 0.64 | **0.66** |
| `🌊大流量0.1x` | 38 | 0.71 | 0.76 | **0.73** |
| `🗾JP-高速` | 3 | 0.00 | 0.00 | **0.00** |
| `🤖oixCloud自动` | 42 | 0.93 | 0.88 | **0.90** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 30.3% |
| `jp01x_minus_us01x_ms` | 12.6% |
| `is_bulk` | 12.1% |
| `is_high_risk` | 8.5% |
| `tw_minus_sg_ms` | 6.5% |
| `bulk_cost_saving_ratio` | 6.5% |
| `is_ai_geo` | 5.5% |
| `tw_rtt_ms` | 3.8% |
| `jp01x_minus_sg_ms` | 3.0% |
| `jp_jitter_ms` | 2.8% |
| `direct_rtt_ms` | 2.8% |
| `us01x_rtt_ms` | 2.8% |
| `us01x_jitter_ms` | 1.9% |
| `jp_rtt_ms` | 1.1% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=45, gini=0.00)
else (is_cn == 0):
  if jp01x_minus_us01x_ms <= 1.8:
    if is_bulk == 1:
      if direct_rtt_ms <= 86.5:
        => 🌊JP-0.1x大流量 (n=2, gini=0.50)
      else (direct_rtt_ms > 86.5):
        => 🌊JP-0.1x大流量 (n=20, gini=0.00)
    else (is_bulk == 0):
      if tw_minus_sg_ms <= 0.5:
        if is_ai_geo == 1:
          if tw_rtt_ms <= 82.8:
            => 🇸🇬SG-高速 (n=4, gini=0.00)
          else (tw_rtt_ms > 82.8):
            if tw_rtt_ms <= 174.0:
              => 🌊JP-0.1x大流量 (n=3, gini=0.00)
            else (tw_rtt_ms > 174.0):
              => 🌊大流量0.1x (n=2, gini=0.50)
        else (is_ai_geo == 0):
          if bulk_cost_saving_ratio <= 1.05:
            if direct_rtt_ms <= 387.8:
              => 🌊JP-0.1x大流量 (n=2, gini=0.00)
            else (direct_rtt_ms > 387.8):
              => 🤖oixCloud自动 (n=2, gini=0.50)
          else (bulk_cost_saving_ratio > 1.05):
            if jp01x_minus_sg_ms <= 62.8:
              => 🤖oixCloud自动 (n=27, gini=0.00)
            else (jp01x_minus_sg_ms > 62.8):
              => 🤖oixCloud自动 (n=2, gini=0.50)
      else (tw_minus_sg_ms > 0.5):
        if jp01x_minus_sg_ms <= 20.2:
          if direct_rtt_ms <= 175.2:
            => 🌊JP-0.1x大流量 (n=2, gini=0.00)
          else (direct_rtt_ms > 175.2):
            => 🗾JP-高速 (n=2, gini=0.50)
        else (jp01x_minus_sg_ms > 20.2):
          if jp_jitter_ms <= 52.5:
            => 🇸🇬SG-高速 (n=14, gini=0.00)
          else (jp_jitter_ms > 52.5):
            if us01x_rtt_ms <= 254.8:
              => 🤖oixCloud自动 (n=2, gini=0.00)
            else (us01x_rtt_ms > 254.8):
              => 🗾JP-高速 (n=2, gini=0.50)
  else (jp01x_minus_us01x_ms > 1.8):
    if is_high_risk == 1:
      => 🤖oixCloud自动 (n=9, gini=0.00)
    else (is_high_risk == 0):
      if bulk_cost_saving_ratio <= 1.32:
        if us01x_jitter_ms <= 45.0:
          if jp_jitter_ms <= 121.0:
            if tw_rtt_ms <= 205.5:
              => 🌊大流量0.1x (n=2, gini=0.50)
            else (tw_rtt_ms > 205.5):
              => 🌊大流量0.1x (n=31, gini=0.00)
          else (jp_jitter_ms > 121.0):
            if jp_rtt_ms <= 412.8:
              => 🌊JP-0.1x大流量 (n=2, gini=0.50)
            else (jp_rtt_ms > 412.8):
              => 🌊大流量0.1x (n=2, gini=0.00)
        else (us01x_jitter_ms > 45.0):
          if us01x_rtt_ms <= 284.2:
            => 🌊JP-0.1x大流量 (n=3, gini=0.00)
          else (us01x_rtt_ms > 284.2):
            => 🌊大流量0.1x (n=2, gini=0.00)
      else (bulk_cost_saving_ratio > 1.32):
        => 🇸🇬SG-高速 (n=4, gini=0.00)
```
