# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 33 Features)

- **Last Trained (UTC)**: `2026-12-19T20:09:26.543606+00:00` (CST hour `04:00`, peak=`0`)
- **Dataset Size**: **167 domains** × 7 tiers × 2 rounds = **2338 live probes**
- **Feature Space**: **33 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **95.8%** | **5-Fold Stratified CV Accuracy**: **86.2%**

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
| `🇸🇬SG-高速` | 6 | 0.71 | 0.83 | **0.77** |
| `🌊JP-0.1x大流量` | 6 | 0.33 | 0.33 | **0.33** |
| `🌊大流量0.1x` | 33 | 0.85 | 0.85 | **0.85** |
| `📈低延迟实时WS` | 2 | 0.00 | 0.00 | **0.00** |
| `🗾JP-高速` | 58 | 0.85 | 0.86 | **0.85** |
| `🤖oixCloud自动` | 27 | 0.89 | 0.89 | **0.89** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 30.2% |
| `is_bulk` | 21.4% |
| `is_high_risk` | 20.1% |
| `direct_speedup_ratio` | 7.1% |
| `bulk_cost_saving_ratio` | 6.7% |
| `tw_minus_jp_ms` | 4.7% |
| `us01x_jitter_ms` | 3.3% |
| `jp01x_minus_us01x_ms` | 2.4% |
| `sg_rtt_ms` | 1.9% |
| `tw_rtt_ms` | 1.2% |
| `jp_jitter_ms` | 1.1% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=35, gini=0.00)
else (is_cn == 0):
  if is_bulk == 1:
    if tw_rtt_ms <= 292.2:
      => 🌊大流量0.1x (n=26, gini=0.00)
    else (tw_rtt_ms > 292.2):
      => 🌊大流量0.1x (n=2, gini=0.50)
  else (is_bulk == 0):
    if is_high_risk == 1:
      => 🤖oixCloud自动 (n=22, gini=0.00)
    else (is_high_risk == 0):
      if direct_speedup_ratio <= 1.10:
        if sg_rtt_ms <= 241.8:
          => 🇸🇬SG-高速 (n=6, gini=0.00)
        else (sg_rtt_ms > 241.8):
          => 🌊大流量0.1x (n=2, gini=0.50)
      else (direct_speedup_ratio > 1.10):
        if bulk_cost_saving_ratio <= 1.17:
          if us01x_jitter_ms <= 12.0:
            if jp01x_minus_us01x_ms <= 26.8:
              => 🗾JP-高速 (n=3, gini=0.44)
            else (jp01x_minus_us01x_ms > 26.8):
              => 🌊大流量0.1x (n=5, gini=0.00)
          else (us01x_jitter_ms > 12.0):
            => 🌊JP-0.1x大流量 (n=4, gini=0.00)
        else (bulk_cost_saving_ratio > 1.17):
          if tw_minus_jp_ms <= -6.8:
            if tw_rtt_ms <= 65.2:
              => 🤖oixCloud自动 (n=2, gini=0.00)
            else (tw_rtt_ms > 65.2):
              => 🌊JP-0.1x大流量 (n=2, gini=0.50)
          else (tw_minus_jp_ms > -6.8):
            if jp_jitter_ms <= 15.5:
              => 🗾JP-高速 (n=54, gini=0.04)
            else (jp_jitter_ms > 15.5):
              => 🗾JP-高速 (n=4, gini=0.62)
```
