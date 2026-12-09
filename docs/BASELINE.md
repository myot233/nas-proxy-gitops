# Network Baseline (10 Daily Sites)

Recorded on **2026-12-10** from LAN client (Hangzhou China Unicom AS4837 → `mihomo` TProxy + Fake-IP + BBR/CAKE) using [`scripts/bench.py`](../scripts/bench.py).

## Latency Baseline (Steady-State 2nd Run, `--noproxy '*'`)

| # | Site | Code | DNS | TLS | TTFB | Total | Routing Group |
|---|---|---|---:|---:|---:|---:|---|
| 1 | Baidu (CN Direct) | `200` | 2 ms | 66 ms | 87 ms | **87 ms** | `DIRECT` |
| 2 | Bilibili (CN Direct) | `200` | 3 ms | 40 ms | 80 ms | **80 ms** | `DIRECT` |
| 3 | Telegram DC5 | `404` | 1 ms | — | 86 ms | **86 ms** | `📱TG-DC5-亚太` |
| 4 | Google (`generate_204`) | `204` | 3 ms | 105 ms | 203 ms | **204 ms** | `🤖oixCloud自动` |
| 5 | OKX | `200` | 2 ms | 83 ms | 157 ms | **249 ms** | `🤖oixCloud自动` |
| 6 | YouTube (`generate_204`) | `204` | 2 ms | 169 ms | 311 ms | **311 ms** | `🌊大流量0.1x` |
| 7 | Play Console | `302` | 2 ms | 98 ms | 367 ms | **367 ms** | `🤖oixCloud自动` |
| 8 | MoguChat (`api.moguchat.ai`) | `200` | 3 ms | 295 ms | 411 ms | **413 ms** | `🍄MoguChat-JP` |
| 9 | GitHub (Home) | `200` | 4 ms | 315 ms | 424 ms | **837 ms** | `⚡高速下载聚合` |
| 10 | ChatGPT (Home) | `200` | 3 ms | 254 ms | 537 ms | **881 ms** | `🤖AI自动` |

## Re-running the Benchmark

```bash
python3 scripts/bench.py
# Or include active mihomo proxy group selections:
MIHOMO_CONTROLLER=http://192.168.31.2:9090 MIHOMO_SECRET=<your-secret> python3 scripts/bench.py
```
