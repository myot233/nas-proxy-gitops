# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 33 Features)

- **Last Trained (UTC)**: `2026-12-18T20:04:23.461831+00:00` (CST hour `04:00`, peak=`0`)
- **Dataset Size**: **186 domains** × 7 tiers × 2 rounds = **2604 live probes**
- **Feature Space**: **33 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **97.8%** | **5-Fold Stratified CV Accuracy**: **92.5%**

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
| `DIRECT` | 46 | 1.00 | 1.00 | **1.00** |
| `🇸🇬SG-高速` | 6 | 0.86 | 1.00 | **0.92** |
| `🌊JP-0.1x大流量` | 33 | 0.88 | 0.91 | **0.90** |
| `🌊大流量0.1x` | 11 | 0.70 | 0.64 | **0.67** |
| `📈低延迟实时WS` | 2 | 0.00 | 0.00 | **0.00** |
| `🗾JP-高速` | 61 | 0.92 | 0.97 | **0.94** |
| `🤖oixCloud自动` | 27 | 0.96 | 0.89 | **0.92** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 32.0% |
| `is_bulk` | 18.7% |
| `is_high_risk` | 17.4% |
| `bulk_cost_saving_ratio` | 7.9% |
| `jp_minus_sg_ms` | 7.5% |
| `tw_minus_jp_ms` | 4.5% |
| `us01x_jitter_ms` | 4.0% |
| `jp01x_minus_us01x_ms` | 2.7% |
| `jp_jitter_ms` | 2.1% |
| `is_ai_geo` | 1.9% |
| `jp_rtt_ms` | 1.3% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=46, gini=0.00)
else (is_cn == 0):
  if is_bulk == 1:
    if jp01x_minus_us01x_ms <= 22.2:
      => 🌊JP-0.1x大流量 (n=27, gini=0.00)
    else (jp01x_minus_us01x_ms > 22.2):
      => 🌊大流量0.1x (n=2, gini=0.00)
  else (is_bulk == 0):
    if is_high_risk == 1:
      => 🤖oixCloud自动 (n=22, gini=0.00)
    else (is_high_risk == 0):
      if bulk_cost_saving_ratio <= 1.14:
        if us01x_jitter_ms <= 10.0:
          => 🌊大流量0.1x (n=9, gini=0.00)
        else (us01x_jitter_ms > 10.0):
          if is_ai_geo == 1:
            => 🌊JP-0.1x大流量 (n=4, gini=0.00)
          else (is_ai_geo == 0):
            => 🗾JP-高速 (n=3, gini=0.44)
      else (bulk_cost_saving_ratio > 1.14):
        if jp_minus_sg_ms <= 7.2:
          if tw_minus_jp_ms <= 4.8:
            if jp_rtt_ms <= 101.0:
              => 🤖oixCloud自动 (n=3, gini=0.00)
            else (jp_rtt_ms > 101.0):
              => 🌊JP-0.1x大流量 (n=2, gini=0.50)
          else (tw_minus_jp_ms > 4.8):
            if jp_jitter_ms <= 14.0:
              => 🗾JP-高速 (n=59, gini=0.00)
            else (jp_jitter_ms > 14.0):
              => 📈低延迟实时WS (n=2, gini=0.50)
        else (jp_minus_sg_ms > 7.2):
          if jp_minus_sg_ms <= 21.8:
            => 🇸🇬SG-高速 (n=5, gini=0.00)
          else (jp_minus_sg_ms > 21.8):
            => 🤖oixCloud自动 (n=2, gini=0.50)
```
