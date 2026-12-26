# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 33 Features)

- **Last Trained (UTC)**: `2026-12-26T20:07:14.616101+00:00` (CST hour `04:00`, peak=`0`)
- **Dataset Size**: **183 domains** × 7 tiers × 2 rounds = **2562 live probes**
- **Feature Space**: **33 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **92.9%** | **5-Fold Stratified CV Accuracy**: **80.9%**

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
| `DIRECT` | 36 | 1.00 | 1.00 | **1.00** |
| `🇸🇬SG-高速` | 9 | 0.88 | 0.78 | **0.82** |
| `🌊JP-0.1x大流量` | 24 | 0.69 | 0.75 | **0.72** |
| `🌊大流量0.1x` | 32 | 0.79 | 0.81 | **0.80** |
| `📈低延迟实时WS` | 1 | 0.00 | 0.00 | **0.00** |
| `🗾JP-高速` | 46 | 0.77 | 0.80 | **0.79** |
| `🤖oixCloud自动` | 35 | 0.77 | 0.69 | **0.73** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 26.8% |
| `jp01x_minus_us01x_ms` | 17.0% |
| `is_high_risk` | 14.7% |
| `is_bulk` | 13.9% |
| `jp_minus_sg_ms` | 6.4% |
| `us01x_jitter_ms` | 4.6% |
| `jp_rtt_ms` | 3.6% |
| `direct_rtt_ms` | 3.5% |
| `jp01x_minus_sg_ms` | 3.2% |
| `tw_minus_jp_ms` | 2.6% |
| `tw_minus_sg_ms` | 1.9% |
| `sg_rtt_ms` | 1.4% |
| `is_ai_geo` | 0.5% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=36, gini=0.00)
else (is_cn == 0):
  if is_high_risk == 1:
    => 🤖oixCloud自动 (n=22, gini=0.00)
  else (is_high_risk == 0):
    if jp01x_minus_us01x_ms <= 24.0:
      if is_bulk == 1:
        if jp01x_minus_us01x_ms <= -10.2:
          => 🌊JP-0.1x大流量 (n=19, gini=0.00)
        else (jp01x_minus_us01x_ms > -10.2):
          => 🌊大流量0.1x (n=2, gini=0.00)
      else (is_bulk == 0):
        if jp_minus_sg_ms <= -8.0:
          if jp_rtt_ms <= 202.2:
            if tw_minus_jp_ms <= 5.8:
              => 🗾JP-高速 (n=14, gini=0.49)
            else (tw_minus_jp_ms > 5.8):
              => 🗾JP-高速 (n=30, gini=0.00)
          else (jp_rtt_ms > 202.2):
            if jp_minus_sg_ms <= -55.2:
              => 🌊JP-0.1x大流量 (n=3, gini=0.00)
            else (jp_minus_sg_ms > -55.2):
              => 🌊大流量0.1x (n=4, gini=0.62)
        else (jp_minus_sg_ms > -8.0):
          if jp01x_minus_sg_ms <= 70.8:
            if tw_minus_sg_ms <= 21.2:
              => 🤖oixCloud自动 (n=7, gini=0.41)
            else (tw_minus_sg_ms > 21.2):
              => 🌊JP-0.1x大流量 (n=2, gini=0.00)
          else (jp01x_minus_sg_ms > 70.8):
            if is_ai_geo == 1:
              => 🇸🇬SG-高速 (n=2, gini=0.50)
            else (is_ai_geo == 0):
              => 🇸🇬SG-高速 (n=5, gini=0.00)
    else (jp01x_minus_us01x_ms > 24.0):
      if us01x_jitter_ms <= 9.5:
        => 🌊大流量0.1x (n=25, gini=0.00)
      else (us01x_jitter_ms > 9.5):
        if direct_rtt_ms <= 353.5:
          if direct_rtt_ms <= 201.0:
            => 🗾JP-高速 (n=3, gini=0.00)
          else (direct_rtt_ms > 201.0):
            if is_bulk == 1:
              => 🌊大流量0.1x (n=2, gini=0.00)
            else (is_bulk == 0):
              => 🌊大流量0.1x (n=2, gini=0.50)
        else (direct_rtt_ms > 353.5):
          if sg_rtt_ms <= 314.5:
            => 🇸🇬SG-高速 (n=3, gini=0.00)
          else (sg_rtt_ms > 314.5):
            => 📈低延迟实时WS (n=2, gini=0.50)
```
