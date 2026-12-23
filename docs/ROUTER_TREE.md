# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 33 Features)

- **Last Trained (UTC)**: `2026-12-23T20:08:19.748896+00:00` (CST hour `04:00`, peak=`0`)
- **Dataset Size**: **183 domains** × 7 tiers × 2 rounds = **2562 live probes**
- **Feature Space**: **33 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **97.3%** | **5-Fold Stratified CV Accuracy**: **89.1%**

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
| `DIRECT` | 39 | 1.00 | 1.00 | **1.00** |
| `🇸🇬SG-高速` | 9 | 0.83 | 0.56 | **0.67** |
| `🌊JP-0.1x大流量` | 31 | 0.82 | 0.90 | **0.86** |
| `🌊大流量0.1x` | 11 | 0.57 | 0.73 | **0.64** |
| `🗾JP-高速` | 67 | 0.92 | 0.91 | **0.92** |
| `🤖oixCloud自动` | 26 | 0.92 | 0.85 | **0.88** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 29.9% |
| `is_high_risk` | 18.3% |
| `is_bulk` | 16.4% |
| `jp_jitter_ms` | 11.4% |
| `jp01x_minus_us01x_ms` | 9.7% |
| `jp_minus_sg_ms` | 6.7% |
| `bulk_cost_saving_ratio` | 3.0% |
| `us01x_rtt_ms` | 1.9% |
| `jp01x_minus_sg_ms` | 1.7% |
| `tw_rtt_ms` | 1.1% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=39, gini=0.00)
else (is_cn == 0):
  if is_high_risk == 1:
    => 🤖oixCloud自动 (n=22, gini=0.00)
  else (is_high_risk == 0):
    if is_bulk == 1:
      if jp01x_minus_us01x_ms <= -19.2:
        => 🌊JP-0.1x大流量 (n=21, gini=0.00)
      else (jp01x_minus_us01x_ms > -19.2):
        if tw_rtt_ms <= 272.0:
          => 🌊大流量0.1x (n=5, gini=0.00)
        else (tw_rtt_ms > 272.0):
          => 🌊JP-0.1x大流量 (n=2, gini=0.50)
    else (is_bulk == 0):
      if jp_jitter_ms <= 13.5:
        if jp_minus_sg_ms <= 6.5:
          => 🗾JP-高速 (n=62, gini=0.00)
        else (jp_minus_sg_ms > 6.5):
          if us01x_rtt_ms <= 225.8:
            => 🤖oixCloud自动 (n=3, gini=0.44)
          else (us01x_rtt_ms > 225.8):
            if tw_rtt_ms <= 241.2:
              => 🇸🇬SG-高速 (n=5, gini=0.00)
            else (tw_rtt_ms > 241.2):
              => 🇸🇬SG-高速 (n=2, gini=0.50)
      else (jp_jitter_ms > 13.5):
        if jp01x_minus_us01x_ms <= 11.5:
          if bulk_cost_saving_ratio <= 1.33:
            if jp_jitter_ms <= 19.5:
              => 🗾JP-高速 (n=3, gini=0.44)
            else (jp_jitter_ms > 19.5):
              => 🌊JP-0.1x大流量 (n=8, gini=0.00)
          else (bulk_cost_saving_ratio > 1.33):
            if jp01x_minus_sg_ms <= 24.5:
              => 🤖oixCloud自动 (n=3, gini=0.44)
            else (jp01x_minus_sg_ms > 24.5):
              => 🇸🇬SG-高速 (n=3, gini=0.00)
        else (jp01x_minus_us01x_ms > 11.5):
          => 🌊大流量0.1x (n=5, gini=0.00)
```
