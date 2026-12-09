# Full-Scale CART Decision Tree Router Model

- **Last Trained (UTC)**: `2026-12-09T17:21:16.285564+00:00`
- **Dataset Size**: **177 domains** × 8 groups = **1416 live probes**
- **Training Accuracy**: **89.8%** | **5-Fold Stratified CV Accuracy**: **74.0%**

## Per-Class 5-Fold Cross-Validation Metrics

| Routing Group | Samples | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| `DIRECT` | 39 | 1.00 | 1.00 | **1.00** |
| `⚡高速下载聚合` | 6 | 0.00 | 0.00 | **0.00** |
| `🌊大流量0.1x` | 59 | 0.82 | 0.86 | **0.84** |
| `🍄MoguChat-JP` | 10 | 0.00 | 0.00 | **0.00** |
| `📈低延迟实时WS` | 3 | 0.00 | 0.00 | **0.00** |
| `📱TG-DC5-亚太` | 5 | 0.40 | 0.40 | **0.40** |
| `🤖AI自动` | 11 | 0.42 | 0.46 | **0.43** |
| `🤖oixCloud自动` | 44 | 0.71 | 0.77 | **0.74** |

## Feature Importances

| Feature | Importance |
|---|---:|
| `is_cn` | 34.8% |
| `is_bulk` | 17.6% |
| `is_high_risk` | 10.2% |
| `sg_rtt_ms` | 9.8% |
| `tw_rtt_ms` | 8.2% |
| `jp_minus_sg_ms` | 6.1% |
| `is_ai_geo` | 4.0% |
| `direct_rtt_ms` | 3.8% |
| `is_realtime` | 3.5% |
| `us01x_rtt_ms` | 1.9% |

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_cn == 1:
  => DIRECT (n=39, gini=0.00)
else (is_cn == 0):
  if is_bulk == 1:
    => 🌊大流量0.1x (n=34, gini=0.00)
  else (is_bulk == 0):
    if is_high_risk == 1:
      => 🤖oixCloud自动 (n=22, gini=0.00)
    else (is_high_risk == 0):
      if sg_rtt_ms <= 227.0:
        if is_ai_geo == 1:
          if jp_minus_sg_ms <= 24.0:
            if direct_rtt_ms <= 196.5:
              => 🤖AI自动 (n=2, gini=0.00)
            else (direct_rtt_ms > 196.5):
              => 🍄MoguChat-JP (n=5, gini=0.00)
          else (jp_minus_sg_ms > 24.0):
            if tw_rtt_ms <= 250.0:
              => ⚡高速下载聚合 (n=2, gini=0.00)
            else (tw_rtt_ms > 250.0):
              => 🤖AI自动 (n=3, gini=0.00)
        else (is_ai_geo == 0):
          if is_realtime == 1:
            if direct_rtt_ms <= 5167.0:
              => 📈低延迟实时WS (n=2, gini=0.00)
            else (direct_rtt_ms > 5167.0):
              => 📱TG-DC5-亚太 (n=2, gini=0.50)
          else (is_realtime == 0):
            if tw_rtt_ms <= 83.0:
              => 🤖oixCloud自动 (n=9, gini=0.00)
            else (tw_rtt_ms > 83.0):
              => 🤖oixCloud自动 (n=16, gini=0.60)
      else (sg_rtt_ms > 227.0):
        if jp_minus_sg_ms <= 100.0:
          if us01x_rtt_ms <= 914.0:
            if is_realtime == 1:
              => 🌊大流量0.1x (n=5, gini=0.48)
            else (is_realtime == 0):
              => 🌊大流量0.1x (n=24, gini=0.23)
          else (us01x_rtt_ms > 914.0):
            => 🍄MoguChat-JP (n=2, gini=0.50)
        else (jp_minus_sg_ms > 100.0):
          if tw_rtt_ms <= 262.5:
            => 🤖oixCloud自动 (n=4, gini=0.00)
          else (tw_rtt_ms > 262.5):
            if tw_rtt_ms <= 301.0:
              => 📱TG-DC5-亚太 (n=2, gini=0.00)
            else (tw_rtt_ms > 301.0):
              => 🌊大流量0.1x (n=4, gini=0.75)
```

## Daily Automated Cron on NAS

See [`scripts/daily-optimize.sh`](../scripts/daily-optimize.sh) and [`systemd/proxy-daily-optimize.timer`](../systemd/proxy-daily-optimize.timer) to run this training daily on the NAS and automatically commit/push updated models to GitHub.
