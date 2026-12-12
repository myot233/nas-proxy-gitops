# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 33 Features)

- **Last Trained (UTC)**: `2026-12-12T20:11:15.170014+00:00` (CST hour `04:00`, peak=`0`)
- **Dataset Size**: **186 domains** × 7 tiers × 2 rounds = **2604 live probes**
- **Feature Space**: **33 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **97.3%** | **5-Fold Stratified CV Accuracy**: **83.9%**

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
| `DIRECT` | 43 | 1.00 | 1.00 | **1.00** |
| `🇸🇬SG-高速` | 24 | 0.60 | 0.62 | **0.61** |
| `🌊JP-0.1x大流量` | 29 | 0.76 | 0.76 | **0.76** |
| `🌊大流量0.1x` | 39 | 0.89 | 0.85 | **0.87** |
| `🗾JP-高速` | 3 | 0.00 | 0.00 | **0.00** |
| `🤖oixCloud自动` | 48 | 0.92 | 0.90 | **0.91** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 29.2% |
| `bulk_cost_saving_ratio` | 15.1% |
| `is_bulk` | 13.3% |
| `is_high_risk` | 11.5% |
| `tw_minus_sg_ms` | 9.1% |
| `jp01x_minus_us01x_ms` | 6.2% |
| `is_ai_geo` | 5.9% |
| `jp01x_minus_sg_ms` | 3.3% |
| `tw_rtt_ms` | 1.9% |
| `jp_minus_sg_ms` | 1.7% |
| `direct_rtt_ms` | 1.1% |
| `log_traffic_kb` | 1.0% |
| `us01x_jitter_ms` | 0.7% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=43, gini=0.00)
else (is_cn == 0):
  if bulk_cost_saving_ratio <= 1.03:
    if is_high_risk == 1:
      => 🤖oixCloud自动 (n=8, gini=0.00)
    else (is_high_risk == 0):
      if jp01x_minus_us01x_ms <= 2.2:
        => 🌊JP-0.1x大流量 (n=3, gini=0.00)
      else (jp01x_minus_us01x_ms > 2.2):
        if us01x_jitter_ms <= 15.5:
          => 🌊大流量0.1x (n=34, gini=0.00)
        else (us01x_jitter_ms > 15.5):
          => 🌊大流量0.1x (n=2, gini=0.50)
  else (bulk_cost_saving_ratio > 1.03):
    if is_bulk == 1:
      if jp01x_minus_us01x_ms <= -20.0:
        => 🌊JP-0.1x大流量 (n=20, gini=0.00)
      else (jp01x_minus_us01x_ms > -20.0):
        => 🌊大流量0.1x (n=2, gini=0.00)
    else (is_bulk == 0):
      if tw_minus_sg_ms <= 5.5:
        if is_ai_geo == 1:
          if tw_rtt_ms <= 106.2:
            => 🇸🇬SG-高速 (n=4, gini=0.00)
          else (tw_rtt_ms > 106.2):
            if direct_rtt_ms <= 435.5:
              => 🗾JP-高速 (n=2, gini=0.50)
            else (direct_rtt_ms > 435.5):
              => 🌊JP-0.1x大流量 (n=2, gini=0.00)
        else (is_ai_geo == 0):
          if log_traffic_kb <= 1.40:
            => 🤖oixCloud自动 (n=34, gini=0.00)
          else (log_traffic_kb > 1.40):
            if jp_minus_sg_ms <= 20.0:
              => 🤖oixCloud自动 (n=3, gini=0.00)
            else (jp_minus_sg_ms > 20.0):
              => 🇸🇬SG-高速 (n=2, gini=0.00)
      else (tw_minus_sg_ms > 5.5):
        if is_high_risk == 1:
          => 🤖oixCloud自动 (n=3, gini=0.00)
        else (is_high_risk == 0):
          if jp01x_minus_sg_ms <= 20.8:
            if is_ai_geo == 1:
              => 🌊JP-0.1x大流量 (n=2, gini=0.50)
            else (is_ai_geo == 0):
              => 🌊JP-0.1x大流量 (n=2, gini=0.00)
          else (jp01x_minus_sg_ms > 20.8):
            if bulk_cost_saving_ratio <= 1.23:
              => 🇸🇬SG-高速 (n=5, gini=0.56)
            else (bulk_cost_saving_ratio > 1.23):
              => 🇸🇬SG-高速 (n=15, gini=0.00)
```
