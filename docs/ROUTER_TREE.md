# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 33 Features)

- **Last Trained (UTC)**: `2026-12-30T20:07:22.334143+00:00` (CST hour `04:00`, peak=`0`)
- **Dataset Size**: **186 domains** × 7 tiers × 2 rounds = **2604 live probes**
- **Feature Space**: **33 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **97.3%** | **5-Fold Stratified CV Accuracy**: **89.2%**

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
| `DIRECT` | 34 | 1.00 | 1.00 | **1.00** |
| `🇸🇬SG-高速` | 8 | 0.46 | 0.62 | **0.53** |
| `🌊JP-0.1x大流量` | 24 | 1.00 | 0.88 | **0.93** |
| `🌊大流量0.1x` | 13 | 0.77 | 0.77 | **0.77** |
| `🗾JP-高速` | 68 | 0.87 | 0.90 | **0.88** |
| `🤖oixCloud自动` | 39 | 0.95 | 0.90 | **0.92** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 26.6% |
| `jp_minus_sg_ms` | 17.7% |
| `is_bulk` | 17.1% |
| `is_high_risk` | 12.4% |
| `jp01x_minus_us01x_ms` | 6.9% |
| `bulk_cost_saving_ratio` | 4.4% |
| `jp01x_jitter_ms` | 4.2% |
| `sg_jitter_ms` | 4.0% |
| `is_realtime` | 2.4% |
| `jp_rtt_ms` | 2.1% |
| `jp_jitter_ms` | 2.1% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=34, gini=0.00)
else (is_cn == 0):
  if is_bulk == 1:
    if jp01x_minus_us01x_ms <= 8.8:
      => 🌊JP-0.1x大流量 (n=22, gini=0.00)
    else (jp01x_minus_us01x_ms > 8.8):
      => 🌊大流量0.1x (n=6, gini=0.00)
  else (is_bulk == 0):
    if jp_minus_sg_ms <= -26.5:
      if is_high_risk == 1:
        => 🤖oixCloud自动 (n=11, gini=0.00)
      else (is_high_risk == 0):
        if bulk_cost_saving_ratio <= 1.12:
          if jp_rtt_ms <= 248.0:
            => 🌊大流量0.1x (n=5, gini=0.00)
          else (jp_rtt_ms > 248.0):
            => 🗾JP-高速 (n=3, gini=0.44)
        else (bulk_cost_saving_ratio > 1.12):
          if jp_jitter_ms <= 35.5:
            => 🗾JP-高速 (n=60, gini=0.00)
          else (jp_jitter_ms > 35.5):
            if jp01x_jitter_ms <= 54.0:
              => 🌊大流量0.1x (n=4, gini=0.62)
            else (jp01x_jitter_ms > 54.0):
              => 🗾JP-高速 (n=3, gini=0.00)
    else (jp_minus_sg_ms > -26.5):
      if sg_jitter_ms <= 1.5:
        => 🇸🇬SG-高速 (n=4, gini=0.00)
      else (sg_jitter_ms > 1.5):
        if is_realtime == 1:
          => 🇸🇬SG-高速 (n=2, gini=0.00)
        else (is_realtime == 0):
          if jp01x_jitter_ms <= 2.5:
            => 🗾JP-高速 (n=2, gini=0.00)
          else (jp01x_jitter_ms > 2.5):
            if jp_minus_sg_ms <= 22.5:
              => 🤖oixCloud自动 (n=26, gini=0.00)
            else (jp_minus_sg_ms > 22.5):
              => 🤖oixCloud自动 (n=4, gini=0.62)
```
