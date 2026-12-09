# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 32 Features)

- **Last Trained (UTC)**: `2026-12-09T20:08:19.341777+00:00` (CST hour `04:00`, peak=`0`)
- **Dataset Size**: **177 domains** × 7 tiers × 2 rounds = **2478 live probes**
- **Feature Space**: **32 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **96.6%** | **5-Fold Stratified CV Accuracy**: **89.8%**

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
| `DIRECT` | 39 | 1.00 | 1.00 | **1.00** |
| `🇸🇬SG-高速` | 31 | 0.90 | 0.90 | **0.90** |
| `🌊JP-0.1x大流量` | 33 | 0.82 | 0.85 | **0.84** |
| `🌊大流量0.1x` | 27 | 0.96 | 0.93 | **0.94** |
| `🗾JP-高速` | 6 | 0.20 | 0.17 | **0.18** |
| `🤖oixCloud自动` | 41 | 0.91 | 0.93 | **0.92** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 27.7% |
| `bulk_cost_saving_ratio` | 13.2% |
| `is_high_risk` | 12.4% |
| `is_bulk` | 11.3% |
| `tw_minus_sg_ms` | 10.3% |
| `jp01x_minus_sg_ms` | 6.7% |
| `us01x_jitter_ms` | 4.1% |
| `jp01x_minus_us01x_ms` | 3.9% |
| `jp_minus_sg_ms` | 3.5% |
| `is_ai_geo` | 2.4% |
| `tw_minus_jp_ms` | 2.1% |
| `sg_jitter_ms` | 1.8% |
| `tw_rtt_ms` | 0.7% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=39, gini=0.00)
else (is_cn == 0):
  if is_high_risk == 1:
    => 🤖oixCloud自动 (n=22, gini=0.00)
  else (is_high_risk == 0):
    if bulk_cost_saving_ratio <= 1.05:
      if us01x_jitter_ms <= 31.0:
        if tw_rtt_ms <= 191.8:
          => 🗾JP-高速 (n=2, gini=0.50)
        else (tw_rtt_ms > 191.8):
          => 🌊大流量0.1x (n=23, gini=0.00)
      else (us01x_jitter_ms > 31.0):
        if jp_minus_sg_ms <= -73.8:
          => 🗾JP-高速 (n=2, gini=0.50)
        else (jp_minus_sg_ms > -73.8):
          => 🌊JP-0.1x大流量 (n=3, gini=0.00)
    else (bulk_cost_saving_ratio > 1.05):
      if is_bulk == 1:
        if jp01x_minus_us01x_ms <= -18.2:
          => 🌊JP-0.1x大流量 (n=21, gini=0.00)
        else (jp01x_minus_us01x_ms > -18.2):
          => 🌊大流量0.1x (n=3, gini=0.00)
      else (is_bulk == 0):
        if tw_minus_sg_ms <= 7.0:
          if is_ai_geo == 1:
            => 🌊JP-0.1x大流量 (n=3, gini=0.44)
          else (is_ai_geo == 0):
            if sg_jitter_ms <= 1.5:
              => 🇸🇬SG-高速 (n=2, gini=0.50)
            else (sg_jitter_ms > 1.5):
              => 🤖oixCloud自动 (n=19, gini=0.10)
        else (tw_minus_sg_ms > 7.0):
          if jp01x_minus_sg_ms <= 20.2:
            if jp_minus_sg_ms <= -42.8:
              => 🗾JP-高速 (n=2, gini=0.00)
            else (jp_minus_sg_ms > -42.8):
              => 🌊JP-0.1x大流量 (n=6, gini=0.00)
          else (jp01x_minus_sg_ms > 20.2):
            if tw_minus_jp_ms <= 265.8:
              => 🇸🇬SG-高速 (n=28, gini=0.00)
            else (tw_minus_jp_ms > 265.8):
              => 🌊JP-0.1x大流量 (n=2, gini=0.50)
```
