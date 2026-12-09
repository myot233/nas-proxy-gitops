#!/usr/bin/env python3
"""Data-driven CART Decision Tree Router Optimizer for mihomo GitOps.

1. Probes live latency & reliability across candidate proxy groups/nodes on the
   mihomo controller for a representative set of daily sites/services.
2. Computes the ground-truth optimal routing class for each site under a
   multi-objective utility function (latency + jitter + reliability +
   quota-protection for TB-scale bulk traffic + geo/risk constraints).
3. Trains an interpretable CART Decision Tree (Gini impurity, zero external
   dependencies) mapping site traffic features -> optimal mihomo proxy group.
4. Exports the trained tree to `model/router_tree.json` and prints human-readable
   decision rules + per-site recommendations.

Usage:
  MIHOMO_CONTROLLER=http://192.168.31.2:9090 MIHOMO_SECRET=... \
    python3 scripts/train_router_tree.py --rounds 2 --export model/router_tree.json
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import statistics
import urllib.parse
import urllib.request
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

# Candidate mihomo groups and their representative probe targets + quota/geo metadata.
# quota_cost: relative bandwidth cost (0.0 = direct, 0.1 = 0.1x airport, 1.0 = 1x airport, 3.0 = scarce self-hosted)
GROUP_META = {
    "DIRECT": {"quota_cost": 0.0, "geo": "CN", "residential": False},
    "🤖oixCloud自动": {"quota_cost": 1.0, "geo": "TW_HK", "residential": True},
    "🌊大流量0.1x": {"quota_cost": 0.1, "geo": "US", "residential": False},
    "⚡高速下载聚合": {"quota_cost": 1.0, "geo": "TW_JP", "residential": False},
    "🤖AI自动": {"quota_cost": 1.0, "geo": "SG_JP", "residential": False},
    "🍄MoguChat-JP": {"quota_cost": 1.0, "geo": "JP", "residential": False},
    "📈低延迟实时WS": {"quota_cost": 3.0, "geo": "SG", "residential": False},
    "📱TG-DC5-亚太": {"quota_cost": 3.0, "geo": "SG", "residential": False},
}

# Sites with explicit traffic/domain features used to train the CART decision tree.
# Features:
#   is_cn: 1 if China mainland service or CN-direct CDN (e.g. Baidu, Bilibili, APNs)
#   is_bulk: 1 if TB-scale bandwidth (video, APK CDN, GitHub releases, Docker, HF)
#   is_ai_geo: 1 if AI service requiring non-HK/non-CN clean IP
#   is_jp_origin: 1 if origin is Tokyo/Japan NRT (e.g. MoguChat)
#   is_sg_realtime: 1 if latency-critical Singapore realtime WS/MTProto (small packets)
#   is_high_risk: 1 if residential/stable IP preferred (Play Console, OKX)
#   is_dev_interactive: 1 if interactive dev/design web/API (GitHub web, Figma)
FEATURE_NAMES = [
    "is_cn",
    "is_bulk",
    "is_ai_geo",
    "is_jp_origin",
    "is_sg_realtime",
    "is_high_risk",
    "is_dev_interactive",
]

SITES = [
    {"name": "Baidu", "domain": "www.baidu.com", "url": "https://www.baidu.com/",
     "features": [1, 0, 0, 0, 0, 0, 0]},
    {"name": "Bilibili", "domain": "www.bilibili.com", "url": "https://www.bilibili.com/",
     "features": [1, 1, 0, 0, 0, 0, 0]},
    {"name": "Apple Push (APNs)", "domain": "push.apple.com", "url": "https://www.apple.com/",
     "features": [1, 0, 0, 0, 0, 0, 0]},
    {"name": "YouTube", "domain": "youtube.com", "url": "https://www.youtube.com/generate_204",
     "features": [0, 1, 0, 0, 0, 0, 0]},
    {"name": "Google Play CDN", "domain": "gvt1.com", "url": "https://edgedl.me.gvt1.com/",
     "features": [0, 1, 0, 0, 0, 0, 0]},
    {"name": "GitHub Releases", "domain": "objects.githubusercontent.com", "url": "https://objects.githubusercontent.com/",
     "features": [0, 1, 0, 0, 0, 0, 0]},
    {"name": "Docker Hub", "domain": "docker.io", "url": "https://registry-1.docker.io/v2/",
     "features": [0, 1, 0, 0, 0, 0, 0]},
    {"name": "HuggingFace", "domain": "huggingface.co", "url": "https://huggingface.co/",
     "features": [0, 1, 0, 0, 0, 0, 0]},
    {"name": "ChatGPT", "domain": "chatgpt.com", "url": "https://chatgpt.com/",
     "features": [0, 0, 1, 0, 0, 0, 0]},
    {"name": "OpenAI API", "domain": "api.openai.com", "url": "https://api.openai.com/",
     "features": [0, 0, 1, 0, 0, 0, 0]},
    {"name": "Gemini API", "domain": "generativelanguage.googleapis.com", "url": "https://generativelanguage.googleapis.com/",
     "features": [0, 0, 1, 0, 0, 0, 0]},
    {"name": "MoguChat", "domain": "api.moguchat.ai", "url": "https://api.moguchat.ai/",
     "features": [0, 0, 1, 1, 0, 0, 0]},
    {"name": "OpenMarket WS", "domain": "openmarket.xyz", "url": "https://openmarket.xyz/",
     "features": [0, 0, 0, 0, 1, 0, 0]},
    {"name": "Telegram DC5", "domain": "91.108.56.181", "url": "https://flora.web.telegram.org/",
     "features": [0, 0, 0, 0, 1, 0, 0]},
    {"name": "Google", "domain": "www.google.com", "url": "https://www.google.com/generate_204",
     "features": [0, 0, 0, 0, 0, 1, 0]},
    {"name": "Play Console", "domain": "play.google.com", "url": "https://play.google.com/console/",
     "features": [0, 0, 0, 0, 0, 1, 0]},
    {"name": "OKX", "domain": "www.okx.com", "url": "https://www.okx.com/",
     "features": [0, 0, 0, 0, 0, 1, 0]},
    {"name": "GitHub Web", "domain": "github.com", "url": "https://github.com/",
     "features": [0, 0, 0, 0, 0, 0, 1]},
    {"name": "Figma", "domain": "www.figma.com", "url": "https://www.figma.com/",
     "features": [0, 0, 0, 0, 0, 0, 1]},
]


def api_get(base: str, secret: str, path: str, timeout: int = 6) -> Any:
    headers = {"Authorization": f"Bearer {secret}"} if secret else {}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(base.rstrip("/") + path, headers=headers)
    with opener.open(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def probe_group_on_url(base: str, secret: str, group: str, url: str, rounds: int) -> tuple[float, float, float]:
    """Return (avg_ms, jitter_ms, fail_rate) for probing `group` against `url`."""
    if group == "DIRECT":
        # DIRECT is evaluated via policy; mihomo /proxies/DIRECT/delay works too
        pass
    vals = []
    fails = 0
    q = urllib.parse.urlencode({"url": url, "timeout": 3500})
    ep = f"/proxies/{urllib.parse.quote(group, safe='')}/delay?{q}"
    for _ in range(rounds):
        try:
            d = api_get(base, secret, ep, timeout=5).get("delay", 0)
            if d and d > 0:
                vals.append(float(d))
            else:
                fails += 1
        except Exception:
            fails += 1
    fail_rate = fails / rounds
    if not vals:
        return 9999.0, 9999.0, 1.0
    avg = statistics.mean(vals)
    jitter = statistics.pstdev(vals) if len(vals) > 1 else 0.0
    return avg, jitter, fail_rate


def score_candidate(site: dict, group: str, avg_ms: float, jitter_ms: float, fail_rate: float) -> float:
    """Lower score is better. Combines latency, stability, quota protection, and geo compliance."""
    is_cn, is_bulk, is_ai_geo, is_jp_origin, is_sg_rt, is_high_risk, is_dev = site["features"]
    meta = GROUP_META[group]

    # Hard constraints
    if is_cn and group != "DIRECT":
        return 1e6
    if not is_cn and group == "DIRECT":
        return 1e6
    if fail_rate >= 1.0:
        return 1e6

    # Geo & policy compliance
    if is_ai_geo and meta["geo"] in ("CN", "TW_HK"):
        return 1e5  # Avoid HK/CN for AI services
    if is_high_risk and not meta["residential"]:
        return 5e4  # Prefer clean residential IP for Play Console / OKX
    if is_bulk and meta["quota_cost"] > 0.5:
        return 5e4 + avg_ms  # Protect 1x & self-hosted quotas from TB-scale bulk traffic
    if site["domain"] == "91.108.56.181" and group != "📱TG-DC5-亚太":
        return 2e4 + avg_ms
    if site["domain"] == "openmarket.xyz" and group != "📈低延迟实时WS":
        return 2e4 + avg_ms

    # Multi-objective utility
    quota_penalty = meta["quota_cost"] * (400.0 if is_bulk else 15.0)
    reliability_penalty = fail_rate * 2000.0 + jitter_ms * 1.5
    return avg_ms + quota_penalty + reliability_penalty


# ---- Pure-Python CART Decision Tree Classifier (Gini Impurity) ----

@dataclass
class TreeNode:
    feature_idx: int | None = None
    threshold: float | None = None
    left: TreeNode | None = None
    right: TreeNode | None = None
    prediction: str | None = None
    samples: int = 0
    gini: float = 0.0

    def to_dict(self) -> dict:
        if self.prediction is not None:
            return {"leaf": self.prediction, "samples": self.samples, "gini": round(self.gini, 4)}
        return {
            "feature": FEATURE_NAMES[self.feature_idx],
            "threshold": self.threshold,
            "samples": self.samples,
            "gini": round(self.gini, 4),
            "if_false": self.left.to_dict(),
            "if_true": self.right.to_dict(),
        }


def gini_impurity(labels: list[str]) -> float:
    n = len(labels)
    if n == 0:
        return 0.0
    counts = Counter(labels)
    return 1.0 - sum((c / n) ** 2 for c in counts.values())


def fit_cart(X: list[list[int]], y: list[str], max_depth: int = 8, depth: int = 0) -> TreeNode:
    g = gini_impurity(y)
    most_common = Counter(y).most_common(1)[0][0]
    if g == 0.0 or depth >= max_depth or len(y) <= 1:
        return TreeNode(prediction=most_common, samples=len(y), gini=g)

    best_gain = 0.0
    best_feat = None
    best_thresh = 0.5
    n = len(y)

    for f_idx in range(len(X[0])):
        left_y = [y[i] for i in range(n) if X[i][f_idx] <= 0.5]
        right_y = [y[i] for i in range(n) if X[i][f_idx] > 0.5]
        if not left_y or not right_y:
            continue
        weighted_g = (len(left_y) / n) * gini_impurity(left_y) + (len(right_y) / n) * gini_impurity(right_y)
        gain = g - weighted_g
        if gain > best_gain:
            best_gain = gain
            best_feat = f_idx

    if best_feat is None or best_gain <= 1e-9:
        return TreeNode(prediction=most_common, samples=len(y), gini=g)

    l_idx = [i for i in range(n) if X[i][best_feat] <= 0.5]
    r_idx = [i for i in range(n) if X[i][best_feat] > 0.5]
    return TreeNode(
        feature_idx=best_feat,
        threshold=best_thresh,
        left=fit_cart([X[i] for i in l_idx], [y[i] for i in l_idx], max_depth, depth + 1),
        right=fit_cart([X[i] for i in r_idx], [y[i] for i in r_idx], max_depth, depth + 1),
        samples=n,
        gini=g,
    )


def predict_one(node: TreeNode, x: list[int]) -> str:
    while node.prediction is None:
        node = node.left if x[node.feature_idx] <= node.threshold else node.right
    return node.prediction


def format_tree(node: TreeNode, indent: str = "") -> str:
    if node.prediction is not None:
        return f"{indent}=> {node.prediction} (n={node.samples}, gini={node.gini:.2f})\n"
    fname = FEATURE_NAMES[node.feature_idx]
    out = f"{indent}if {fname} == 1:\n"
    out += format_tree(node.right, indent + "  ")
    out += f"{indent}else ({fname} == 0):\n"
    out += format_tree(node.left, indent + "  ")
    return out


def main():
    parser = argparse.ArgumentParser(description="Train CART decision tree for optimal mihomo proxy routing")
    parser.add_argument("--controller", default=os.environ.get("MIHOMO_CONTROLLER", "http://192.168.31.2:9090"))
    parser.add_argument("--secret", default=os.environ.get("MIHOMO_SECRET", ""))
    parser.add_argument("--rounds", type=int, default=2, help="Probe rounds per (site, group)")
    parser.add_argument("--export", default="", help="Optional path to export trained model JSON")
    args = parser.parse_args()

    # Check which candidate groups exist on live controller
    proxies = api_get(args.controller, args.secret, "/proxies")["proxies"]
    active_groups = [g for g in GROUP_META if g in proxies or g == "DIRECT"]
    print(f"Loaded {len(active_groups)} candidate groups from controller: {active_groups}\n")

    # Probe all (site, group) pairs in parallel
    tasks = []
    for s in SITES:
        for g in active_groups:
            # Skip obviously disallowed pairs to save time
            if s["features"][0] == 1 and g != "DIRECT":
                continue
            if s["features"][0] == 0 and g == "DIRECT":
                continue
            tasks.append((s, g))

    measurements: dict[tuple[str, str], tuple[float, float, float]] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as ex:
        fut_map = {
            ex.submit(probe_group_on_url, args.controller, args.secret, g, s["url"], args.rounds): (s["domain"], g)
            for s, g in tasks
        }
        for fut in concurrent.futures.as_completed(fut_map):
            key = fut_map[fut]
            measurements[key] = fut.result()

    # Determine optimal label for each site
    X, y = [], []
    site_results = []
    print(f"{'Site':<20} | {'Optimal Group':<16} | {'Avg RTT':>8} | {'Score':>7}")
    print("-" * 62)
    for s in SITES:
        best_g, best_sc, best_rtt = None, 1e18, 9999.0
        for g in active_groups:
            if (s["domain"], g) not in measurements:
                continue
            avg_ms, jitter_ms, fail_rate = measurements[(s["domain"], g)]
            sc = score_candidate(s, g, avg_ms, jitter_ms, fail_rate)
            if sc < best_sc:
                best_sc, best_g, best_rtt = sc, g, avg_ms
        X.append(s["features"])
        y.append(best_g)
        site_results.append({
            "site": s["name"],
            "domain": s["domain"],
            "optimal_group": best_g,
            "avg_ms": round(best_rtt, 1),
            "score": round(best_sc, 1),
        })
        print(f"{s['name']:<20} | {best_g:<16} | {best_rtt:>6.0f}ms | {best_sc:>7.1f}")

    # Train CART decision tree
    tree = fit_cart(X, y, max_depth=8)
    preds = [predict_one(tree, x) for x in X]
    acc = sum(1 for a, b in zip(preds, y) if a == b) / len(y)

    print(f"\n=== LEARNED CART DECISION TREE (Training Accuracy: {acc*100:.1f}%, {len(y)}/{len(y)}) ===")
    print(format_tree(tree))

    if args.export:
        os.makedirs(os.path.dirname(args.export) or ".", exist_ok=True)
        payload = {
            "trained_at": datetime.now(timezone.utc).isoformat(),
            "algorithm": "CART (Gini Impurity)",
            "features": FEATURE_NAMES,
            "accuracy": round(acc, 4),
            "tree": tree.to_dict(),
            "site_decisions": site_results,
        }
        with open(args.export, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        print(f"Exported trained model to {args.export}")


if __name__ == "__main__":
    main()
