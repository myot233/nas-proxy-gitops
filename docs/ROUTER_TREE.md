# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers)

- **Last Trained (UTC)**: `2026-12-09T17:35:14.919539+00:00`
- **Dataset Size**: **177 domains** × 7 tiers = **1239 live probes**
- **Training Accuracy**: **97.7%** | **5-Fold Stratified CV Accuracy**: **87.6%**

## Per-Class 5-Fold Cross-Validation Metrics

| Routing Tier | Samples | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| `DIRECT` | 41 | 1.00 | 1.00 | **1.00** |
| `🇸🇬SG-高速` | 29 | 0.77 | 0.83 | **0.80** |
| `🌊JP-0.1x大流量` | 3 | 0.00 | 0.00 | **0.00** |
| `🌊大流量0.1x` | 55 | 0.93 | 0.93 | **0.93** |
| `🗾JP-高速` | 6 | 0.67 | 0.67 | **0.67** |
| `🤖oixCloud自动` | 43 | 0.88 | 0.81 | **0.84** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 31.9% |
| `is_bulk` | 14.6% |
| `is_high_risk` | 12.6% |
| `jp_minus_sg_ms` | 12.0% |
| `jp01x_minus_us01x_ms` | 10.2% |
| `tw_rtt_ms` | 8.6% |
| `is_ai_geo` | 4.9% |
| `sg_rtt_ms` | 3.0% |
| `jp_rtt_ms` | 2.2% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=41, gini=0.00)
else (is_cn == 0):
  if is_bulk == 1:
    if jp01x_minus_us01x_ms <= -11.5:
      => 🌊JP-0.1x大流量 (n=2, gini=0.00)
    else (jp01x_minus_us01x_ms > -11.5):
      => 🌊大流量0.1x (n=31, gini=0.00)
  else (is_bulk == 0):
    if jp_minus_sg_ms <= 3.0:
      if is_high_risk == 1:
        => 🤖oixCloud自动 (n=12, gini=0.00)
      else (is_high_risk == 0):
        if jp01x_minus_us01x_ms <= 145.5:
          if jp_rtt_ms <= 287.5:
            => 🗾JP-高速 (n=5, gini=0.00)
          else (jp_rtt_ms > 287.5):
            if jp_minus_sg_ms <= -95.0:
              => 🌊JP-0.1x大流量 (n=2, gini=0.50)
            else (jp_minus_sg_ms > -95.0):
              => 🤖oixCloud自动 (n=2, gini=0.00)
        else (jp01x_minus_us01x_ms > 145.5):
          if jp_rtt_ms <= 455.0:
            => 🌊大流量0.1x (n=23, gini=0.00)
          else (jp_rtt_ms > 455.0):
            => 🇸🇬SG-高速 (n=2, gini=0.50)
    else (jp_minus_sg_ms > 3.0):
      if is_ai_geo == 1:
        => 🇸🇬SG-高速 (n=10, gini=0.00)
      else (is_ai_geo == 0):
        if is_high_risk == 1:
          => 🤖oixCloud自动 (n=10, gini=0.00)
        else (is_high_risk == 0):
          if sg_rtt_ms <= 105.0:
            if tw_rtt_ms <= 72.5:
              => 🤖oixCloud自动 (n=5, gini=0.00)
            else (tw_rtt_ms > 72.5):
              => 🇸🇬SG-高速 (n=13, gini=0.00)
          else (sg_rtt_ms > 105.0):
            if tw_rtt_ms <= 276.5:
              => 🤖oixCloud自动 (n=14, gini=0.13)
            else (tw_rtt_ms > 276.5):
              => 🇸🇬SG-高速 (n=5, gini=0.32)
```
