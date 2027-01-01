# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 33 Features)

- **Last Trained (UTC)**: `2027-01-01T20:01:37.660389+00:00` (CST hour `04:00`, peak=`0`)
- **Dataset Size**: **186 domains** × 7 tiers × 2 rounds = **2604 live probes**
- **Feature Space**: **33 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **96.2%** | **5-Fold Stratified CV Accuracy**: **89.8%**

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
| `DIRECT` | 50 | 1.00 | 1.00 | **1.00** |
| `🇸🇬SG-高速` | 9 | 0.64 | 0.78 | **0.70** |
| `🌊JP-0.1x大流量` | 23 | 1.00 | 0.91 | **0.95** |
| `🌊大流量0.1x` | 18 | 0.68 | 0.83 | **0.75** |
| `📈低延迟实时WS` | 1 | 0.00 | 0.00 | **0.00** |
| `🗾JP-高速` | 57 | 0.94 | 0.90 | **0.92** |
| `🤖oixCloud自动` | 28 | 0.82 | 0.82 | **0.82** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 33.5% |
| `is_high_risk` | 16.2% |
| `is_bulk` | 16.2% |
| `jp01x_minus_us01x_ms` | 9.2% |
| `jp_minus_sg_ms` | 7.1% |
| `jp_jitter_ms` | 5.4% |
| `bulk_cost_saving_ratio` | 4.1% |
| `jp_rtt_ms` | 2.6% |
| `jp01x_minus_tw_ms` | 2.1% |
| `tw_minus_sg_ms` | 1.7% |
| `direct_rtt_ms` | 1.0% |
| `tw_rtt_ms` | 0.9% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=50, gini=0.00)
else (is_cn == 0):
  if is_high_risk == 1:
    => 🤖oixCloud自动 (n=22, gini=0.00)
  else (is_high_risk == 0):
    if is_bulk == 1:
      if jp01x_minus_us01x_ms <= -3.0:
        => 🌊JP-0.1x大流量 (n=22, gini=0.00)
      else (jp01x_minus_us01x_ms > -3.0):
        => 🌊大流量0.1x (n=7, gini=0.00)
    else (is_bulk == 0):
      if jp_minus_sg_ms <= 13.2:
        if jp_jitter_ms <= 16.0:
          if bulk_cost_saving_ratio <= 1.09:
            if tw_rtt_ms <= 251.0:
              => 🌊大流量0.1x (n=3, gini=0.00)
            else (tw_rtt_ms > 251.0):
              => 🗾JP-高速 (n=2, gini=0.50)
          else (bulk_cost_saving_ratio > 1.09):
            if tw_rtt_ms <= 63.0:
              => 🗾JP-高速 (n=3, gini=0.44)
            else (tw_rtt_ms > 63.0):
              => 🗾JP-高速 (n=51, gini=0.00)
        else (jp_jitter_ms > 16.0):
          if jp01x_minus_tw_ms <= 13.0:
            if tw_minus_sg_ms <= -25.5:
              => 🌊大流量0.1x (n=4, gini=0.00)
            else (tw_minus_sg_ms > -25.5):
              => 🗾JP-高速 (n=3, gini=0.67)
          else (jp01x_minus_tw_ms > 13.0):
            if direct_rtt_ms <= 210.2:
              => 🤖oixCloud自动 (n=3, gini=0.00)
            else (direct_rtt_ms > 210.2):
              => 🗾JP-高速 (n=2, gini=0.50)
      else (jp_minus_sg_ms > 13.2):
        if jp_rtt_ms <= 434.0:
          if jp01x_minus_us01x_ms <= -95.2:
            => 🗾JP-高速 (n=2, gini=0.50)
          else (jp01x_minus_us01x_ms > -95.2):
            if direct_rtt_ms <= 205.2:
              => 🇸🇬SG-高速 (n=2, gini=0.50)
            else (direct_rtt_ms > 205.2):
              => 🇸🇬SG-高速 (n=7, gini=0.00)
        else (jp_rtt_ms > 434.0):
          => 🌊大流量0.1x (n=3, gini=0.00)
```
