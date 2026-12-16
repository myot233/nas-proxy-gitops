# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 33 Features)

- **Last Trained (UTC)**: `2026-12-16T20:10:19.336455+00:00` (CST hour `04:00`, peak=`0`)
- **Dataset Size**: **186 domains** × 7 tiers × 2 rounds = **2604 live probes**
- **Feature Space**: **33 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **96.8%** | **5-Fold Stratified CV Accuracy**: **87.6%**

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
| `DIRECT` | 41 | 1.00 | 1.00 | **1.00** |
| `🇸🇬SG-高速` | 11 | 0.73 | 0.73 | **0.73** |
| `🌊JP-0.1x大流量` | 27 | 1.00 | 0.81 | **0.90** |
| `🌊大流量0.1x` | 22 | 0.74 | 0.91 | **0.82** |
| `📈低延迟实时WS` | 1 | 0.00 | 0.00 | **0.00** |
| `🗾JP-高速` | 55 | 0.89 | 0.89 | **0.89** |
| `🤖oixCloud自动` | 29 | 0.79 | 0.79 | **0.79** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 28.1% |
| `is_high_risk` | 15.5% |
| `is_bulk` | 14.5% |
| `bulk_cost_saving_ratio` | 12.5% |
| `jp_minus_sg_ms` | 11.4% |
| `jp01x_minus_us01x_ms` | 10.6% |
| `jp_jitter_ms` | 2.7% |
| `tw_minus_jp_ms` | 2.1% |
| `tw_rtt_ms` | 1.9% |
| `us01x_jitter_ms` | 0.7% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=41, gini=0.00)
else (is_cn == 0):
  if is_high_risk == 1:
    => 🤖oixCloud自动 (n=22, gini=0.00)
  else (is_high_risk == 0):
    if is_bulk == 1:
      if jp01x_minus_us01x_ms <= -3.0:
        => 🌊JP-0.1x大流量 (n=23, gini=0.00)
      else (jp01x_minus_us01x_ms > -3.0):
        => 🌊大流量0.1x (n=6, gini=0.00)
    else (is_bulk == 0):
      if bulk_cost_saving_ratio <= 1.08:
        if jp01x_minus_us01x_ms <= -14.0:
          => 🌊JP-0.1x大流量 (n=3, gini=0.00)
        else (jp01x_minus_us01x_ms > -14.0):
          if jp01x_minus_us01x_ms <= 32.8:
            => 🌊大流量0.1x (n=2, gini=0.50)
          else (jp01x_minus_us01x_ms > 32.8):
            => 🌊大流量0.1x (n=13, gini=0.00)
      else (bulk_cost_saving_ratio > 1.08):
        if jp_minus_sg_ms <= 2.8:
          if jp_jitter_ms <= 9.5:
            if us01x_jitter_ms <= 137.0:
              => 🗾JP-高速 (n=49, gini=0.00)
            else (us01x_jitter_ms > 137.0):
              => 🗾JP-高速 (n=2, gini=0.50)
          else (jp_jitter_ms > 9.5):
            if tw_minus_jp_ms <= 21.0:
              => 🤖oixCloud自动 (n=3, gini=0.00)
            else (tw_minus_jp_ms > 21.0):
              => 🗾JP-高速 (n=7, gini=0.57)
        else (jp_minus_sg_ms > 2.8):
          if tw_rtt_ms <= 62.2:
            => 🤖oixCloud自动 (n=2, gini=0.00)
          else (tw_rtt_ms > 62.2):
            if bulk_cost_saving_ratio <= 1.26:
              => 📈低延迟实时WS (n=2, gini=0.50)
            else (bulk_cost_saving_ratio > 1.26):
              => 🇸🇬SG-高速 (n=11, gini=0.00)
```
