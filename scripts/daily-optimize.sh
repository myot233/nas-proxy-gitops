#!/usr/bin/env bash
# Daily unattended CART Decision Tree retraining & GitHub auto-commit on NAS.
# Expected environment (or /etc/mihomo/.env):
#   MIHOMO_SECRET (loaded automatically from /etc/mihomo/.env)
#   REPO_DIR (default: /home/rainbit/nas-proxy-gitops)

set -euo pipefail

REPO_DIR="${REPO_DIR:-/home/rainbit/nas-proxy-gitops}"
ENV_FILE="/etc/mihomo/.env"

if [[ -z "${MIHOMO_SECRET:-}" && -r "$ENV_FILE" ]]; then
  MIHOMO_SECRET="$(grep -E '^MIHOMO_SECRET=' "$ENV_FILE" | cut -d= -f2-)"
  export MIHOMO_SECRET
fi
export MIHOMO_CONTROLLER="${MIHOMO_CONTROLLER:-http://127.0.0.1:9090}"

cd "$REPO_DIR"
# Never discard operator edits or publish local commits from the unattended job.
if [[ "$(git branch --show-current)" != main || -n "$(git status --porcelain --untracked-files=no)" ]]; then
  echo "Expected a clean main checkout; leaving local changes untouched." >&2
  exit 1
fi
git fetch origin main
if ! git merge-base --is-ancestor HEAD origin/main; then
  echo "Local main has unpublished commits; refusing to run the optimizer." >&2
  exit 1
fi
git merge --ff-only origin/main

python3 scripts/train_router_tree.py \
  --include-live \
  --export model/router_tree.json \
  --doc docs/ROUTER_TREE.md \
  --apply-config mihomo/config.yaml.tmpl

if git diff --quiet model/router_tree.json docs/ROUTER_TREE.md mihomo/config.yaml.tmpl; then
  echo "No model/rule changes detected today; skipping commit."
  exit 0
fi

git add model/router_tree.json docs/ROUTER_TREE.md mihomo/config.yaml.tmpl
git commit -m "chore(ml): daily CART router tree & auto-optimized rules ($(date +%F))"
git push origin main
echo "Daily router tree update pushed to GitHub."
