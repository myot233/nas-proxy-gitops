# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 33 Features)

- **Last Trained (UTC)**: `2026-12-24T20:07:44.725164+00:00` (CST hour `04:00`, peak=`0`)
- **Dataset Size**: **186 domains** × 7 tiers × 2 rounds = **2604 live probes**
- **Feature Space**: **33 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **95.7%** | **5-Fold Stratified CV Accuracy**: **85.5%**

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
| `🇸🇬SG-高速` | 11 | 0.64 | 0.82 | **0.72** |
| `🌊JP-0.1x大流量` | 1 | 0.00 | 0.00 | **0.00** |
| `🌊大流量0.1x` | 41 | 0.88 | 0.85 | **0.86** |
| `🗾JP-高速` | 47 | 0.82 | 0.77 | **0.79** |
| `🤖oixCloud自动` | 51 | 0.85 | 0.86 | **0.85** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 27.6% |
| `is_bulk` | 18.0% |
| `is_high_risk` | 15.4% |
| `jp01x_jitter_ms` | 10.8% |
| `jp_minus_sg_ms` | 8.6% |
| `bulk_cost_saving_ratio` | 8.2% |
| `tw_minus_jp_ms` | 5.1% |
| `sg_jitter_ms` | 3.1% |
| `is_ai_geo` | 1.4% |
| `direct_rtt_ms` | 1.0% |
| `tw_rtt_ms` | 0.7% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=35, gini=0.00)
else (is_cn == 0):
  if is_bulk == 1:
    if tw_rtt_ms <= 317.0:
      => 🌊大流量0.1x (n=26, gini=0.00)
    else (tw_rtt_ms > 317.0):
      => 🌊JP-0.1x大流量 (n=2, gini=0.50)
  else (is_bulk == 0):
    if jp01x_jitter_ms <= 749.5:
      if is_high_risk == 1:
        => 🤖oixCloud自动 (n=21, gini=0.00)
      else (is_high_risk == 0):
        if jp_minus_sg_ms <= -6.8:
          if bulk_cost_saving_ratio <= 1.06:
            if direct_rtt_ms <= 456.8:
              => 🌊大流量0.1x (n=4, gini=0.50)
            else (direct_rtt_ms > 456.8):
              => 🌊大流量0.1x (n=8, gini=0.00)
          else (bulk_cost_saving_ratio > 1.06):
            if tw_minus_jp_ms <= -3.2:
              => 🤖oixCloud自动 (n=4, gini=0.00)
            else (tw_minus_jp_ms > -3.2):
              => 🗾JP-高速 (n=46, gini=0.12)
        else (jp_minus_sg_ms > -6.8):
          if sg_jitter_ms <= 25.0:
            if jp_minus_sg_ms <= -2.2:
              => 🇸🇬SG-高速 (n=2, gini=0.50)
            else (jp_minus_sg_ms > -2.2):
              => 🇸🇬SG-高速 (n=10, gini=0.00)
          else (sg_jitter_ms > 25.0):
            if is_ai_geo == 1:
              => 🌊大流量0.1x (n=2, gini=0.00)
            else (is_ai_geo == 0):
              => 🤖oixCloud自动 (n=3, gini=0.44)
    else (jp01x_jitter_ms > 749.5):
      => 🤖oixCloud自动 (n=23, gini=0.00)
```
