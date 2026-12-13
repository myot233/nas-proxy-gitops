# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, 33 Features)

- **Last Trained (UTC)**: `2026-12-13T20:08:19.823481+00:00` (CST hour `04:00`, peak=`0`)
- **Dataset Size**: **186 domains** × 7 tiers × 2 rounds = **2604 live probes**
- **Feature Space**: **33 features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)
- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`
- **Training Accuracy**: **96.8%** | **5-Fold Stratified CV Accuracy**: **87.1%**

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
| `🇸🇬SG-高速` | 33 | 0.77 | 0.82 | **0.79** |
| `🌊JP-0.1x大流量` | 40 | 0.92 | 0.88 | **0.90** |
| `🌊大流量0.1x` | 19 | 0.81 | 0.90 | **0.85** |
| `🗾JP-高速` | 2 | 0.00 | 0.00 | **0.00** |
| `🤖oixCloud自动` | 46 | 0.82 | 0.80 | **0.81** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 31.6% |
| `is_bulk` | 13.1% |
| `tw_minus_sg_ms` | 10.8% |
| `is_high_risk` | 9.6% |
| `bulk_cost_saving_ratio` | 7.5% |
| `jp01x_minus_sg_ms` | 6.7% |
| `jp01x_minus_us01x_ms` | 6.5% |
| `jp_rtt_ms` | 5.3% |
| `is_ai_geo` | 3.1% |
| `tw_jitter_ms` | 3.0% |
| `us01x_jitter_ms` | 2.4% |
| `us01x_rtt_ms` | 0.5% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=46, gini=0.00)
else (is_cn == 0):
  if is_bulk == 1:
    if jp01x_minus_us01x_ms <= -8.0:
      => 🌊JP-0.1x大流量 (n=25, gini=0.00)
    else (jp01x_minus_us01x_ms > -8.0):
      => 🌊大流量0.1x (n=4, gini=0.00)
  else (is_bulk == 0):
    if tw_minus_sg_ms <= 1.5:
      if bulk_cost_saving_ratio <= 1.10:
        if is_high_risk == 1:
          => 🤖oixCloud自动 (n=7, gini=0.00)
        else (is_high_risk == 0):
          if jp_rtt_ms <= 358.2:
            if us01x_jitter_ms <= 42.0:
              => 🌊大流量0.1x (n=15, gini=0.12)
            else (us01x_jitter_ms > 42.0):
              => 🗾JP-高速 (n=2, gini=0.00)
          else (jp_rtt_ms > 358.2):
            => 🌊JP-0.1x大流量 (n=5, gini=0.00)
      else (bulk_cost_saving_ratio > 1.10):
        if is_ai_geo == 1:
          => 🇸🇬SG-高速 (n=3, gini=0.00)
        else (is_ai_geo == 0):
          if jp_rtt_ms <= 149.8:
            if tw_jitter_ms <= 11.5:
              => 🤖oixCloud自动 (n=13, gini=0.14)
            else (tw_jitter_ms > 11.5):
              => 🇸🇬SG-高速 (n=4, gini=0.38)
          else (jp_rtt_ms > 149.8):
            if jp01x_minus_sg_ms <= -40.0:
              => 🌊JP-0.1x大流量 (n=2, gini=0.50)
            else (jp01x_minus_sg_ms > -40.0):
              => 🤖oixCloud自动 (n=22, gini=0.00)
    else (tw_minus_sg_ms > 1.5):
      if jp01x_minus_sg_ms <= 19.5:
        if jp01x_minus_us01x_ms <= 17.8:
          if us01x_rtt_ms <= 162.0:
            => 🇸🇬SG-高速 (n=2, gini=0.50)
          else (us01x_rtt_ms > 162.0):
            => 🌊JP-0.1x大流量 (n=6, gini=0.00)
        else (jp01x_minus_us01x_ms > 17.8):
          => 🤖oixCloud自动 (n=2, gini=0.50)
      else (jp01x_minus_sg_ms > 19.5):
        if is_high_risk == 1:
          => 🤖oixCloud自动 (n=3, gini=0.00)
        else (is_high_risk == 0):
          => 🇸🇬SG-高速 (n=25, gini=0.00)
```
