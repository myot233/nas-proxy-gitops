# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 33 Features)

- **Last Trained (UTC)**: `2026-12-25T20:09:06.580318+00:00` (CST hour `04:00`, peak=`0`)
- **Dataset Size**: **173 domains** × 7 tiers × 2 rounds = **2422 live probes**
- **Feature Space**: **33 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **95.4%** | **5-Fold Stratified CV Accuracy**: **88.4%**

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
| `🇸🇬SG-高速` | 12 | 0.64 | 0.75 | **0.69** |
| `🌊JP-0.1x大流量` | 27 | 0.91 | 0.78 | **0.84** |
| `🌊大流量0.1x` | 8 | 0.43 | 0.38 | **0.40** |
| `🗾JP-高速` | 67 | 0.90 | 0.95 | **0.93** |
| `🤖oixCloud自动` | 25 | 0.92 | 0.88 | **0.90** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 29.1% |
| `is_high_risk` | 21.8% |
| `is_bulk` | 20.4% |
| `jp_minus_sg_ms` | 12.8% |
| `jp_jitter_ms` | 4.7% |
| `jp01x_minus_us01x_ms` | 4.2% |
| `sg_jitter_ms` | 3.0% |
| `is_ai_geo` | 1.3% |
| `direct_rtt_ms` | 1.1% |
| `direct_speedup_ratio` | 0.9% |
| `jp01x_jitter_ms` | 0.7% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=34, gini=0.00)
else (is_cn == 0):
  if is_bulk == 1:
    if jp01x_minus_us01x_ms <= -15.0:
      if jp01x_jitter_ms <= 33.5:
        => 🌊JP-0.1x大流量 (n=22, gini=0.00)
      else (jp01x_jitter_ms > 33.5):
        => 🌊JP-0.1x大流量 (n=2, gini=0.50)
    else (jp01x_minus_us01x_ms > -15.0):
      if direct_rtt_ms <= 5146.8:
        => 🌊大流量0.1x (n=2, gini=0.00)
      else (direct_rtt_ms > 5146.8):
        => 🌊大流量0.1x (n=2, gini=0.50)
  else (is_bulk == 0):
    if is_high_risk == 1:
      => 🤖oixCloud自动 (n=22, gini=0.00)
    else (is_high_risk == 0):
      if jp_minus_sg_ms <= -8.2:
        if jp_jitter_ms <= 35.5:
          if direct_speedup_ratio <= 0.95:
            if jp01x_minus_us01x_ms <= -58.0:
              => 🗾JP-高速 (n=3, gini=0.00)
            else (jp01x_minus_us01x_ms > -58.0):
              => 🇸🇬SG-高速 (n=2, gini=0.50)
          else (direct_speedup_ratio > 0.95):
            if jp_jitter_ms <= 25.5:
              => 🗾JP-高速 (n=62, gini=0.00)
            else (jp_jitter_ms > 25.5):
              => 🌊大流量0.1x (n=2, gini=0.50)
        else (jp_jitter_ms > 35.5):
          if jp_minus_sg_ms <= -78.0:
            => 🌊大流量0.1x (n=2, gini=0.00)
          else (jp_minus_sg_ms > -78.0):
            => 🇸🇬SG-高速 (n=2, gini=0.50)
      else (jp_minus_sg_ms > -8.2):
        if sg_jitter_ms <= 21.5:
          if direct_rtt_ms <= 305.2:
            => 🤖oixCloud自动 (n=2, gini=0.50)
          else (direct_rtt_ms > 305.2):
            => 🇸🇬SG-高速 (n=9, gini=0.00)
        else (sg_jitter_ms > 21.5):
          if is_ai_geo == 1:
            => 🌊JP-0.1x大流量 (n=2, gini=0.00)
          else (is_ai_geo == 0):
            => 🌊大流量0.1x (n=3, gini=0.67)
```
