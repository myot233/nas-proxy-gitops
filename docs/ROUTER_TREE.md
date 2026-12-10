# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 33 Features)

- **Last Trained (UTC)**: `2026-12-10T20:10:13.654553+00:00` (CST hour `04:00`, peak=`0`)
- **Dataset Size**: **186 domains** × 7 tiers × 2 rounds = **2604 live probes**
- **Feature Space**: **33 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **97.3%** | **5-Fold Stratified CV Accuracy**: **84.9%**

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
| `DIRECT` | 35 | 1.00 | 1.00 | **1.00** |
| `🇸🇬SG-高速` | 34 | 0.83 | 0.88 | **0.86** |
| `🌊JP-0.1x大流量` | 35 | 0.77 | 0.74 | **0.75** |
| `🌊大流量0.1x` | 25 | 0.81 | 0.68 | **0.74** |
| `🗾JP-高速` | 5 | 0.29 | 0.40 | **0.33** |
| `🤖oixCloud自动` | 52 | 0.91 | 0.92 | **0.91** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 25.0% |
| `jp01x_minus_us01x_ms` | 16.4% |
| `tw_minus_sg_ms` | 14.2% |
| `is_bulk` | 13.6% |
| `is_high_risk` | 10.6% |
| `bulk_cost_saving_ratio` | 4.5% |
| `us01x_jitter_ms` | 3.8% |
| `tw_jitter_ms` | 3.4% |
| `tw_rtt_ms` | 2.9% |
| `direct_rtt_ms` | 1.9% |
| `jp01x_jitter_ms` | 1.0% |
| `jp_minus_sg_ms` | 1.0% |
| `jp01x_rtt_ms` | 0.9% |
| `jp01x_minus_sg_ms` | 0.9% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=35, gini=0.00)
else (is_cn == 0):
  if is_bulk == 1:
    if jp01x_minus_us01x_ms <= 34.0:
      if jp01x_rtt_ms <= 212.0:
        => 🌊JP-0.1x大流量 (n=22, gini=0.00)
      else (jp01x_rtt_ms > 212.0):
        if tw_rtt_ms <= 300.0:
          => 🌊大流量0.1x (n=3, gini=0.44)
        else (tw_rtt_ms > 300.0):
          => 🌊JP-0.1x大流量 (n=2, gini=0.00)
    else (jp01x_minus_us01x_ms > 34.0):
      => 🌊大流量0.1x (n=5, gini=0.00)
  else (is_bulk == 0):
    if tw_minus_sg_ms <= 5.8:
      if jp01x_minus_us01x_ms <= 6.5:
        if jp01x_minus_sg_ms <= -11.0:
          if tw_jitter_ms <= 6.0:
            => 🤖oixCloud自动 (n=3, gini=0.00)
          else (tw_jitter_ms > 6.0):
            => 🌊JP-0.1x大流量 (n=2, gini=0.00)
        else (jp01x_minus_sg_ms > -11.0):
          if jp01x_jitter_ms <= 1.5:
            if tw_jitter_ms <= 7.0:
              => 🤖oixCloud自动 (n=3, gini=0.00)
            else (tw_jitter_ms > 7.0):
              => 🇸🇬SG-高速 (n=2, gini=0.00)
          else (jp01x_jitter_ms > 1.5):
            => 🤖oixCloud自动 (n=33, gini=0.00)
      else (jp01x_minus_us01x_ms > 6.5):
        if is_high_risk == 1:
          => 🤖oixCloud自动 (n=6, gini=0.00)
        else (is_high_risk == 0):
          if us01x_jitter_ms <= 22.0:
            => 🌊大流量0.1x (n=14, gini=0.00)
          else (us01x_jitter_ms > 22.0):
            if direct_rtt_ms <= 322.2:
              => 🌊JP-0.1x大流量 (n=3, gini=0.00)
            else (direct_rtt_ms > 322.2):
              => 🗾JP-高速 (n=5, gini=0.56)
    else (tw_minus_sg_ms > 5.8):
      if is_high_risk == 1:
        => 🤖oixCloud自动 (n=6, gini=0.00)
      else (is_high_risk == 0):
        if bulk_cost_saving_ratio <= 1.04:
          if tw_rtt_ms <= 554.8:
            => 🌊大流量0.1x (n=3, gini=0.00)
          else (tw_rtt_ms > 554.8):
            => 🌊JP-0.1x大流量 (n=3, gini=0.00)
        else (bulk_cost_saving_ratio > 1.04):
          if jp01x_minus_us01x_ms <= -212.0:
            => 🗾JP-高速 (n=2, gini=0.00)
          else (jp01x_minus_us01x_ms > -212.0):
            if jp_minus_sg_ms <= 16.0:
              => 🇸🇬SG-高速 (n=5, gini=0.48)
            else (jp_minus_sg_ms > 16.0):
              => 🇸🇬SG-高速 (n=29, gini=0.00)
```
