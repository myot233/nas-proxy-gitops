# CART Decision Tree Router Model

Trained on live telemetry from `192.168.31.2` (`mihomo` controller) across 19 daily sites × 8 candidate proxy groups using [`scripts/train_router_tree.py`](../scripts/train_router_tree.py).

## Optimization Objective

Each `(site, group)` candidate is scored by:

$$\text{score} = \text{avg\_rtt\_ms} + \text{quota\_penalty} + \text{jitter\_ms} \times 1.5 + \text{fail\_rate} \times 2000$$

with hard constraints:
- **CN direct services** → `DIRECT`
- **TB-scale bulk traffic** (`is_bulk = 1`) → penalize >0.5x quota groups to protect 1x & self-hosted quotas (`🌊大流量0.1x`)
- **AI services** (`is_ai_geo = 1`) → exclude HK/CN exits
- **High-risk consoles / exchanges** (`is_high_risk = 1`) → prefer clean residential IP (`🤖oixCloud自动`)

## Learned Decision Tree (`model/router_tree.json`)

```text
if is_bulk == 1:
  if is_cn == 1:
    => DIRECT (n=1, gini=0.00)
  else (is_cn == 0):
    => 🌊大流量0.1x (n=5, gini=0.00)
else (is_bulk == 0):
  if is_ai_geo == 1:
    => 🍄MoguChat-JP / 🤖AI自动 (Tokyo JP / SG AWS)
  else (is_ai_geo == 0):
    if is_cn == 1:
      => DIRECT (n=2, gini=0.00)
    else (is_cn == 0):
      if is_sg_realtime == 1:
        => 📈低延迟实时WS / 📱TG-DC5-亚太 (72-78 ms)
      else (is_sg_realtime == 0):
        if is_high_risk == 1:
          => 🤖oixCloud自动 (n=3, gini=0.00, Google 62ms / OKX 120ms)
        else (is_high_risk == 0):
          => ⚡高速下载聚合 / 🤖AI自动 (GitHub Web 80ms / Figma 62ms)
```

## Retraining Anytime

```bash
MIHOMO_CONTROLLER=http://192.168.31.2:9090 MIHOMO_SECRET=<your-secret> \
  python3 scripts/train_router_tree.py --rounds 3 --export model/router_tree.json
```
