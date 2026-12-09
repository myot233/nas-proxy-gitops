# NAS Proxy GitOps (`mihomo` + Linux Sysctl)

Public GitOps repository for managing a home Linux soft-router (`mihomo` TProxy + Fake-IP + BBR/CAKE TCP tuning), deployed automatically via **GitHub Actions + Tailscale (`tailscale/github-action`)**.

## Architecture

- **Zero secrets in Git**: All subscription URLs, controller secret, and private IPs/domains are parameterized as `${VAR}` in `mihomo/config.yaml.tmpl` and rendered on the NAS using `/etc/mihomo/.env` (`chmod 600`).
- **PR Validation (`validate` job)**: Renders the template with dummy placeholders and validates YAML structure without touching any secrets.
- **Automated Deployment (`deploy` job on `main`)**:
  1. Ephemerally joins the Tailnet via `tailscale/github-action@v3` (`tag:ci`).
  2. Uploads `mihomo/config.yaml.tmpl` and `sysctl/99-proxy-perf.conf` over Tailnet SSH using a dedicated deploy key.
  3. Runs least-privilege `sudo /usr/local/bin/proxy-reconcile`:
     - Renders template with `/etc/mihomo/.env`
     - Validates with `/usr/bin/mihomo -t -d /etc/mihomo`
     - Applies `sysctl` and atomically swaps `/etc/mihomo/config.yaml` (only restarts if changed)
     - Runs post-deploy healthcheck (`mihomo` active, controller API `200`, local DNS resolution)
     - **Auto-rolls back** to previous config if healthcheck fails

## Repository Layout

- `mihomo/config.yaml.tmpl` — Sanitized `mihomo` configuration template
- `sysctl/99-proxy-perf.conf` — Linux kernel TCP/BBR/CAKE performance tuning
- `scripts/proxy-reconcile` — Reference copy of `/usr/local/bin/proxy-reconcile` installed on NAS
- `scripts/bench.py` — 10-site latency baseline benchmark script
- `scripts/train_router_tree.py` — Data-driven CART decision tree router optimizer
- `model/router_tree.json` — Trained CART routing policy model
- `docs/BASELINE.md` — Recorded 10-site baseline measurements
- `docs/ROUTER_TREE.md` — Learned decision tree rules & retraining guide
- `.github/workflows/deploy.yml` — CI validation & Tailnet deployment pipeline
