# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 33 Features)

- **Last Trained (UTC)**: `2026-12-29T20:04:53.805402+00:00` (CST hour `04:00`, peak=`0`)
- **Dataset Size**: **186 domains** × 7 tiers × 2 rounds = **2604 live probes**
- **Feature Space**: **33 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **97.8%** | **5-Fold Stratified CV Accuracy**: **91.4%**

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
| `🇸🇬SG-高速` | 8 | 0.33 | 0.50 | **0.40** |
| `🌊大流量0.1x` | 35 | 0.94 | 0.94 | **0.94** |
| `🗾JP-高速` | 62 | 0.96 | 0.89 | **0.92** |
| `🤖oixCloud自动` | 45 | 0.91 | 0.93 | **0.92** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 28.1% |
| `is_bulk` | 21.5% |
| `is_high_risk` | 17.8% |
| `tw_minus_jp_ms` | 14.3% |
| `bulk_cost_saving_ratio` | 7.2% |
| `is_ai_geo` | 3.8% |
| `jp_jitter_ms` | 2.5% |
| `sg_jitter_ms` | 2.5% |
| `tw_rtt_ms` | 2.3% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=36, gini=0.00)
else (is_cn == 0):
  if is_bulk == 1:
    => 🌊大流量0.1x (n=28, gini=0.00)
  else (is_bulk == 0):
    if tw_minus_jp_ms <= 6.5:
      if is_ai_geo == 1:
        if tw_rtt_ms <= 282.0:
          => 🇸🇬SG-高速 (n=3, gini=0.00)
        else (tw_rtt_ms > 282.0):
          => 🗾JP-高速 (n=2, gini=0.00)
      else (is_ai_geo == 0):
        if sg_jitter_ms <= 2.5:
          => 🇸🇬SG-高速 (n=2, gini=0.00)
        else (sg_jitter_ms > 2.5):
          if bulk_cost_saving_ratio <= 1.39:
            => 🤖oixCloud自动 (n=2, gini=0.50)
          else (bulk_cost_saving_ratio > 1.39):
            if jp_jitter_ms <= 1.5:
              => 🇸🇬SG-高速 (n=2, gini=0.50)
            else (jp_jitter_ms > 1.5):
              => 🤖oixCloud自动 (n=26, gini=0.00)
    else (tw_minus_jp_ms > 6.5):
      if is_high_risk == 1:
        => 🤖oixCloud自动 (n=17, gini=0.00)
      else (is_high_risk == 0):
        if bulk_cost_saving_ratio <= 1.10:
          if tw_rtt_ms <= 475.8:
            => 🌊大流量0.1x (n=5, gini=0.00)
          else (tw_rtt_ms > 475.8):
            => 🌊大流量0.1x (n=2, gini=0.50)
        else (bulk_cost_saving_ratio > 1.10):
          if jp_jitter_ms <= 25.5:
            => 🗾JP-高速 (n=58, gini=0.00)
          else (jp_jitter_ms > 25.5):
            => 🇸🇬SG-高速 (n=3, gini=0.44)
```
