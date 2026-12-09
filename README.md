# NAS Proxy GitOps (`mihomo` + CART ML Optimizer + Tailscale OIDC)

A **self-optimizing, zero-secret, public GitOps** soft-router architecture running on a 16-core Linux 6.12 NAS (`mihomo` TProxy + Fake-IP + BBR/CAKE + daily CART decision-tree retraining + automated GitHub Actions deployment over Tailnet OIDC).

---

## System Architecture

```text
====================================================================================================
                                   1. DATA PLANE (Home LAN -> Internet)
====================================================================================================

  +-----------------------+       +---------------------------------------------------------------+
  |     LAN Clients       |       |           Linux 6.12 NAS Soft-Router (BBR + CAKE)             |
  | Mac / Android / iOS   |       |                                                               |
  |                       |       |  +-----------------------------+                              |
  |  DNS :53  ------------+-------+->|  mihomo DNS (Fake-IP)       |--> CN/LAN/TS: Real IP (2ms)  |
  |  TCP/UDP  ------------+-------+->|  198.18.0.1/16 + ARC Cache  |--> Overseas:  Fake-IP (3ms)  |
  +-----------------------+       |  |  Overseas DoU -> 🌐DNS专用   |                              |
                                  |  +-----------------------------+                              |
                                  |                |                                              |
                                  |  +-------------v---------------+    Private/Docker/Tailscale  |
                                  |  |  nftables (hysteria_tproxy) |----------------------------->+---> [ Kernel Direct ]
                                  |  |  TProxy :2500 (zero-leak)   |                              |
                                  |  +-------------+---------------+                              |
                                  |                |                                              |
                                  |  +-------------v-------------------------------------------+  |
                                  |  |          mihomo Engine (standard geodata, TCP-Conc)     |  |
                                  |  |   Controller: 127.0.0.1:9090 (LAN/Tailnet BLOCKED)      |  |
                                  |  +--+------+------+------+------+------+------+------------+  |
                                  +-----|------|------|------|------|------|------|---------------+
                                        |      |      |      |      |      |      |
        +-------------------------------+      |      |      |      |      |      +----------------------+
        |            +-------------------------+      |      |      |      +-------------+               |
        v            v               v                v      v      v                    v               v
  +-----------+ +----------+ +---------------+ +---------+ +-----+ +----------+ +--------------+ +--------------+
  |  DIRECT   | | 🌊大流量  | | 🌊JP-0.1x大流量 | | 🤖oix自动 | | 🗾JP | | 🇸🇬SG-高速 | | 📱TG / 📈WS   | | 🌀Tailnet    |
  |  (0x CN)  | |  0.1x US | | x0.01 (30TB!) | | TW/HK家宽 | | 高速 | | AWS SG   | | 自建SG-IPv6  | | WARP (P2P)   |
  +-----------+ +----------+ +---------------+ +---------+ +-----+ +----------+ +--------------+ +--------------+
  | Baidu 12ms| | YouTube  | | APAC/JP Bulk  | | Google    | |IEPL | | GitHub   | | TG DC5 72ms  | | warp2tailscale|
  | Bili  30ms| | GPlay CDN| | iKuuu x0.01   | | PlayCons. | |OpenAI| | API/Raw  | | TG UDP Voice | | BBR / Brutal |
  | APNs  59ms| | GH/Docker| | JP 0.1x       | | OKX 116ms | |Mogu | | Cursor   | | OpenMkt 70ms | | US LAX 84Mbps|
  | Mirrors   | | HF/Crates| |               | | Stripe    | |Anthr| | Gemini   | | (Small pkt)  | | (Failover)   |
  +-----------+ +----------+ +---------------+ +---------+ +-----+ +----------+ +--------------+ +--------------+


====================================================================================================
                         2. SELF-OPTIMIZING ML CONTROL PLANE (Daily 04:00 Cron)
====================================================================================================

  +---------------------------------+      +------------------------------------------------------+
  | proxy-daily-optimize.timer      |----->| scripts/train_router_tree.py (--include-live)        |
  | (systemd, 04:00 daily on NAS)   |      |  - 142 corpus + Top 35 live /connections (sanitized) |
  +---------------------------------+      |  - 1,239 concurrent probes -> 127.0.0.1:9090         |
                                           |  - Multi-objective oracle (RTT + 0.1x quota + geo)   |
                                           |  - CART Decision Tree (Gini, 5-Fold CV = 87.6%)      |
                                           +--------------------------+---------------------------+
                                                                      |
                      +-----------------------------------------------+--------------------+
                      v                                               v                    v
          model/router_tree.json                             docs/ROUTER_TREE.md   mihomo/config.yaml.tmpl
          (Trained CART + metrics)                           (Auto-rendered doc)   (# BEGIN AUTO-OPTIMIZED RULES)
                                                                                           |
                                           +-----------------------------------------------+
                                           |  Scoped Deploy Key (ssh.github.com:443, write-only)
                                           v
====================================================================================================
                      3. ZERO-SECRET GITOPS DELIVERY PLANE (GitHub -> Tailnet OIDC)
====================================================================================================

  +--------------------------------------------+      PR       +----------------------------------+
  |  Public Repo: myot233/nas-proxy-gitops     |-------------->| GitHub Actions: validate         |
  |  (ZERO secrets: all URLs/tokens = ${VAR})  |               | Render dummy vars + YAML check   |
  +---------------------+----------------------+               +----------------------------------+
                        |
                        | push to main (human merge OR daily NAS bot commit)
                        v
  +-----------------------------------------------------------------------------------------------+
  | GitHub Actions: deploy (ubuntu-latest)                                                        |
  |   1. tailscale/github-action@v4 (OIDC Workload Identity, tag:ci, ephemeral, NO client secret) |
  |   2. SCP mihomo/config.yaml.tmpl + sysctl/99-proxy-perf.conf over Tailnet -> NAS              |
  |   3. SSH (dedicated deploy key) -> sudo /usr/local/bin/proxy-reconcile (least-privilege)      |
  +-----------------------------------------------+-----------------------------------------------+
                                                  |
                                                  v
  +-----------------------------------------------------------------------------------------------+
  | NAS: /usr/local/bin/proxy-reconcile                                                           |
  |   [1] Merge template + /etc/mihomo/.env (0600 root:root, NEVER leaves NAS)                    |
  |   [2] Gate 1: /usr/bin/mihomo -t -d /etc/mihomo  (invalid config -> abort immediately)        |
  |   [3] Apply /etc/sysctl.d/99-proxy-perf.conf + atomic swap /etc/mihomo/config.yaml            |
  |   [4] Restart mihomo + Gate 2: Healthcheck (systemd + 127.0.0.1:9090/version + local DNS)     |
  |   [5] Auto-Rollback to config.yaml.bak.gitops if healthcheck fails (zero-brick guarantee)     |
  +-----------------------------------------------------------------------------------------------+
```

---

## 7 Orthogonal Routing Tiers

| Tier | Traffic Profile | Cost | Primary Backends |
|---|---|---:|---|
| `DIRECT` | CN sites, domestic mirrors, Apple Push (APNs) | `0x` | Local ISP direct |
| `🌊大流量0.1x` | YouTube, GPlay APK CDN, GH Releases, Docker, HF, PyPI, Crates, US bulk | `0.1x` | US Hysteria2 0.1x |
| `🌊JP-0.1x大流量` | APAC/JP bulk downloads | `0.01x–0.1x` | iKuuu JP `x0.01` (30 TB!) + JP 0.1x |
| `🤖oixCloud自动` | High-risk consoles (Play Console, OKX, Stripe, Google, Apple Dev) | `1x` | TW/HK zero-loss residential |
| `🗾JP-高速` | OpenAI, Anthropic, MoguChat, Tokyo-origin APIs | `1x` | iKuuu Tokyo IEPL + AWS JP |
| `🇸🇬SG-高速` | APAC AI/Dev (GitHub API/Raw, Cursor, Gemini, Claude CDN) | `1x` | AWS SG |
| `📈低延迟实时WS` / `📱TG-DC5` | Telegram MTProto + UDP voice, OpenMarket SG WebSocket (small packets) | `3x` | Self-hosted SG IPv6 (~72 ms) |

> Plus **`🌀Tailnet-WARP`** ([warp2tailscale](https://github.com/mzdluo123/warp2tailscale) LAX/Tokyo BBR & TCP Brutal) for US-native AI / airport-independent failover, and **`🏠家宽专线落地`** (`dialer-proxy` IEPL/AWS relay -> residential exit) on demand.

---

## Security Model (Safe for Public Repo)

- **Zero secrets in Git**: All subscription URLs, controller secret, Tailscale IPs, and private rules live strictly in `/etc/mihomo/.env` (`0600 root:root`) on the NAS.
- **No exposed dashboard**: `external-controller` is bound to `127.0.0.1:9090` (LAN & Tailnet blocked; access via `ssh -L 9090:127.0.0.1:9090`).
- **No long-lived Tailscale secret**: CI authenticates via **Tailscale OIDC Workload Identity** scoped to immutable GitHub owner/repo IDs (`tag:ci`, ephemeral node logged out after deploy).
- **Least-privilege execution**: CI deploy key can only run `sudo /usr/local/bin/proxy-reconcile`; NAS daily optimizer uses a repo-scoped Deploy Key over `ssh.github.com:443`.

---

## Repository Layout

- `mihomo/config.yaml.tmpl` — Sanitized `mihomo` configuration template (with `# BEGIN AUTO-OPTIMIZED RULES` managed block)
- `sysctl/99-proxy-perf.conf` — Linux kernel TCP / BBR / CAKE tuning
- `scripts/proxy-reconcile` — Reference copy of NAS atomic deploy & auto-rollback script
- `scripts/bench.py` — Zero-dependency 10-site latency baseline benchmark
- `scripts/train_router_tree.py` — Full-scale CART decision tree trainer (177 domains, 5-fold CV, auto-promotion of high-frequency live domains)
- `scripts/daily-optimize.sh` — Daily NAS unattended retrain & auto-commit script
- `systemd/proxy-daily-optimize.{service,timer}` — Systemd 04:00 daily timer
- `model/router_tree.json` — Trained CART routing policy model
- `docs/BASELINE.md` — Recorded 10-site latency baseline
- `docs/ROUTER_TREE.md` — Auto-generated decision tree & 5-fold CV report
- `.github/workflows/deploy.yml` — PR validation & Tailnet OIDC deployment pipeline
