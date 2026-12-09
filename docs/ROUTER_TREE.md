# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers)

- **Last Trained (UTC)**: `2026-12-09T17:44:20.314936+00:00`
- **Dataset Size**: **177 domains** × 7 tiers = **1239 live probes**
- **Training Accuracy**: **96.0%** | **5-Fold Stratified CV Accuracy**: **85.3%**

## Per-Class 5-Fold Cross-Validation Metrics

| Routing Tier | Samples | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| `DIRECT` | 40 | 1.00 | 1.00 | **1.00** |
| `🇸🇬SG-高速` | 30 | 0.68 | 0.83 | **0.75** |
| `🌊大流量0.1x` | 47 | 0.94 | 0.92 | **0.93** |
| `📈低延迟实时WS` | 1 | 0.00 | 0.00 | **0.00** |
| `🗾JP-高速` | 15 | 0.69 | 0.60 | **0.64** |
| `🤖oixCloud自动` | 44 | 0.83 | 0.77 | **0.80** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 30.7% |
| `is_bulk` | 17.7% |
| `jp_minus_sg_ms` | 11.4% |
| `is_high_risk` | 10.1% |
| `jp01x_minus_us01x_ms` | 7.6% |
| `tw_rtt_ms` | 6.8% |
| `is_ai_geo` | 5.0% |
| `is_realtime` | 4.1% |
| `sg_rtt_ms` | 3.6% |
| `jp_rtt_ms` | 2.7% |
| `direct_rtt_ms` | 0.4% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=40, gini=0.00)
else (is_cn == 0):
  if is_bulk == 1:
    => 🌊大流量0.1x (n=30, gini=0.00)
  else (is_bulk == 0):
    if is_high_risk == 1:
      => 🤖oixCloud自动 (n=22, gini=0.00)
    else (is_high_risk == 0):
      if jp_minus_sg_ms <= -11.0:
        if jp01x_minus_us01x_ms <= 145.0:
          if is_ai_geo == 1:
            => 🗾JP-高速 (n=7, gini=0.00)
          else (is_ai_geo == 0):
            if jp01x_minus_us01x_ms <= 105.0:
              => 🤖oixCloud自动 (n=3, gini=0.44)
            else (jp01x_minus_us01x_ms > 105.0):
              => 🗾JP-高速 (n=3, gini=0.00)
        else (jp01x_minus_us01x_ms > 145.0):
          if jp_rtt_ms <= 218.0:
            if direct_rtt_ms <= 424.5:
              => 🗾JP-高速 (n=2, gini=0.00)
            else (direct_rtt_ms > 424.5):
              => 🌊大流量0.1x (n=2, gini=0.50)
          else (jp_rtt_ms > 218.0):
            => 🌊大流量0.1x (n=13, gini=0.00)
      else (jp_minus_sg_ms > -11.0):
        if sg_rtt_ms <= 91.5:
          if tw_rtt_ms <= 62.5:
            => 🤖oixCloud自动 (n=4, gini=0.00)
          else (tw_rtt_ms > 62.5):
            => 🇸🇬SG-高速 (n=19, gini=0.00)
        else (sg_rtt_ms > 91.5):
          if is_ai_geo == 1:
            if tw_rtt_ms <= 315.0:
              => 🌊大流量0.1x (n=4, gini=0.62)
            else (tw_rtt_ms > 315.0):
              => 🇸🇬SG-高速 (n=6, gini=0.00)
          else (is_ai_geo == 0):
            if is_realtime == 1:
              => 🇸🇬SG-高速 (n=7, gini=0.61)
            else (is_realtime == 0):
              => 🤖oixCloud自动 (n=15, gini=0.00)
```
