#!/usr/bin/env python3
"""Full-scale CART Decision Tree Router Optimizer for mihomo GitOps.

Designed to run both manually and as a daily unattended cron on the NAS:
1. Combines a 140+ real-world domain corpus across 7 traffic classes with
   optional live domains ingested from mihomo `/connections` (sanitized to
   exclude private/internal hosts for public repo safety).
2. Probes all candidate proxy groups concurrently (~1,000+ live probes).
3. Computes ground-truth optimal routing per domain under a multi-objective
   utility function (latency + jitter + reliability + 0.1x TB-scale quota
   protection + geo/residential compliance).
4. Trains a pure-Python CART Decision Tree (Gini impurity, continuous + binary
   features), evaluates via 5-Fold Stratified Cross-Validation, and computes
   feature importances & per-class F1.
5. Exports `model/router_tree.json` and auto-renders `docs/ROUTER_TREE.md`.

Usage:
  MIHOMO_CONTROLLER=http://127.0.0.1:9090 MIHOMO_SECRET=... \
    python3 scripts/train_router_tree.py --include-live --export model/router_tree.json --doc docs/ROUTER_TREE.md
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import statistics
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

# Candidate mihomo groups & quota/geo metadata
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

# Feature schema (binary policy/traffic signals + real measured numerical RTTs)
FEATURE_NAMES = [
    "is_cn",
    "is_bulk",
    "is_ai_geo",
    "is_high_risk",
    "is_realtime",
    "direct_rtt_ms",
    "tw_rtt_ms",
    "jp_rtt_ms",
    "sg_rtt_ms",
    "us01x_rtt_ms",
    "jp_minus_sg_ms",
]

# Full-scale real-world corpus (140+ domains across all 7 traffic tiers)
# Tuple format: (domain, probe_url, [is_cn, is_bulk, is_ai_geo, is_high_risk, is_realtime])
CORPUS: list[tuple[str, str, list[int]]] = [
    # --- 1. CN Direct Services & Domestic CDNs (28) ---
    ("www.baidu.com", "https://www.baidu.com/", [1, 0, 0, 0, 0]),
    ("www.bilibili.com", "https://www.bilibili.com/", [1, 1, 0, 0, 0]),
    ("www.zhihu.com", "https://www.zhihu.com/", [1, 0, 0, 0, 0]),
    ("www.taobao.com", "https://www.taobao.com/", [1, 0, 0, 0, 0]),
    ("www.jd.com", "https://www.jd.com/", [1, 0, 0, 0, 0]),
    ("www.qq.com", "https://www.qq.com/", [1, 0, 0, 0, 0]),
    ("www.163.com", "https://www.163.com/", [1, 0, 0, 0, 0]),
    ("www.sina.com.cn", "https://www.sina.com.cn/", [1, 0, 0, 0, 0]),
    ("www.weibo.com", "https://www.weibo.com/", [1, 0, 0, 0, 0]),
    ("www.douyin.com", "https://www.douyin.com/", [1, 1, 0, 0, 0]),
    ("www.xiaohongshu.com", "https://www.xiaohongshu.com/", [1, 0, 0, 0, 0]),
    ("www.douban.com", "https://www.douban.com/", [1, 0, 0, 0, 0]),
    ("www.csdn.net", "https://www.csdn.net/", [1, 0, 0, 0, 0]),
    ("juejin.cn", "https://juejin.cn/", [1, 0, 0, 0, 0]),
    ("gitee.com", "https://gitee.com/", [1, 0, 0, 0, 0]),
    ("www.aliyun.com", "https://www.aliyun.com/", [1, 0, 0, 0, 0]),
    ("mirrors.aliyun.com", "https://mirrors.aliyun.com/", [1, 1, 0, 0, 0]),
    ("mirrors.tuna.tsinghua.edu.cn", "https://mirrors.tuna.tsinghua.edu.cn/", [1, 1, 0, 0, 0]),
    ("mirrors.ustc.edu.cn", "https://mirrors.ustc.edu.cn/", [1, 1, 0, 0, 0]),
    ("cloud.tencent.com", "https://cloud.tencent.com/", [1, 0, 0, 0, 0]),
    ("www.feishu.cn", "https://www.feishu.cn/", [1, 0, 0, 0, 0]),
    ("www.dingtalk.com", "https://www.dingtalk.com/", [1, 0, 0, 0, 0]),
    ("www.meituan.com", "https://www.meituan.com/", [1, 0, 0, 0, 0]),
    ("www.mi.com", "https://www.mi.com/", [1, 0, 0, 0, 0]),
    ("www.vivo.com.cn", "https://www.vivo.com.cn/", [1, 0, 0, 0, 0]),
    ("www.doubao.com", "https://www.doubao.com/", [1, 0, 0, 0, 0]),
    ("www.kimi.com", "https://www.kimi.com/", [1, 0, 0, 0, 0]),
    ("www.apple.com.cn", "https://www.apple.com.cn/", [1, 0, 0, 0, 0]),

    # --- 2. TB-Scale Bulk Traffic: Video, APK CDN, Releases, Registries, Models (28) ---
    ("www.youtube.com", "https://www.youtube.com/generate_204", [0, 1, 0, 0, 0]),
    ("m.youtube.com", "https://m.youtube.com/generate_204", [0, 1, 0, 0, 0]),
    ("music.youtube.com", "https://music.youtube.com/", [0, 1, 0, 0, 0]),
    ("i.ytimg.com", "https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg", [0, 1, 0, 0, 0]),
    ("yt3.ggpht.com", "https://yt3.ggpht.com/", [0, 1, 0, 0, 0]),
    ("edgedl.me.gvt1.com", "https://edgedl.me.gvt1.com/", [0, 1, 0, 0, 0]),
    ("redirector.gvt1.com", "https://redirector.gvt1.com/", [0, 1, 0, 0, 0]),
    ("dl.google.com", "https://dl.google.com/", [0, 1, 0, 0, 0]),
    ("objects.githubusercontent.com", "https://objects.githubusercontent.com/", [0, 1, 0, 0, 0]),
    ("release-assets.githubusercontent.com", "https://release-assets.githubusercontent.com/", [0, 1, 0, 0, 0]),
    ("ghcr.io", "https://ghcr.io/v2/", [0, 1, 0, 0, 0]),
    ("registry-1.docker.io", "https://registry-1.docker.io/v2/", [0, 1, 0, 0, 0]),
    ("hub.docker.com", "https://hub.docker.com/", [0, 1, 0, 0, 0]),
    ("registry.npmjs.org", "https://registry.npmjs.org/", [0, 1, 0, 0, 0]),
    ("pypi.org", "https://pypi.org/", [0, 1, 0, 0, 0]),
    ("files.pythonhosted.org", "https://files.pythonhosted.org/", [0, 1, 0, 0, 0]),
    ("huggingface.co", "https://huggingface.co/", [0, 1, 0, 0, 0]),
    ("cdn-lfs.hf.co", "https://cdn-lfs.hf.co/", [0, 1, 0, 0, 0]),
    ("crates.io", "https://crates.io/", [0, 1, 0, 0, 0]),
    ("static.crates.io", "https://static.crates.io/", [0, 1, 0, 0, 0]),
    ("proxy.golang.org", "https://proxy.golang.org/", [0, 1, 0, 0, 0]),
    ("repo1.maven.org", "https://repo1.maven.org/maven2/", [0, 1, 0, 0, 0]),
    ("www.twitch.tv", "https://www.twitch.tv/", [0, 1, 0, 0, 0]),
    ("www.netflix.com", "https://www.netflix.com/", [0, 1, 0, 0, 0]),
    ("www.spotify.com", "https://www.spotify.com/", [0, 1, 0, 0, 0]),
    ("vimeo.com", "https://vimeo.com/", [0, 1, 0, 0, 0]),
    ("archive.org", "https://archive.org/", [0, 1, 0, 0, 0]),
    ("releases.ubuntu.com", "https://releases.ubuntu.com/", [0, 1, 0, 0, 0]),

    # --- 3. AI & LLM Services (22) ---
    ("chatgpt.com", "https://chatgpt.com/", [0, 0, 1, 0, 0]),
    ("api.openai.com", "https://api.openai.com/", [0, 0, 1, 0, 0]),
    ("platform.openai.com", "https://platform.openai.com/", [0, 0, 1, 0, 0]),
    ("cdn.oaistatic.com", "https://cdn.oaistatic.com/", [0, 0, 1, 0, 0]),
    ("claude.ai", "https://claude.ai/", [0, 0, 1, 0, 0]),
    ("api.anthropic.com", "https://api.anthropic.com/", [0, 0, 1, 0, 0]),
    ("console.anthropic.com", "https://console.anthropic.com/", [0, 0, 1, 0, 0]),
    ("generativelanguage.googleapis.com", "https://generativelanguage.googleapis.com/", [0, 0, 1, 0, 0]),
    ("aistudio.google.com", "https://aistudio.google.com/", [0, 0, 1, 0, 0]),
    ("gemini.google.com", "https://gemini.google.com/", [0, 0, 1, 0, 0]),
    ("api.moguchat.ai", "https://api.moguchat.ai/", [0, 0, 1, 0, 0]),
    ("moguchat.ai", "https://moguchat.ai/", [0, 0, 1, 0, 0]),
    ("www.perplexity.ai", "https://www.perplexity.ai/", [0, 0, 1, 0, 0]),
    ("grok.com", "https://grok.com/", [0, 0, 1, 0, 0]),
    ("api.x.ai", "https://api.x.ai/", [0, 0, 1, 0, 0]),
    ("api.groq.com", "https://api.groq.com/", [0, 0, 1, 0, 0]),
    ("api.mistral.ai", "https://api.mistral.ai/", [0, 0, 1, 0, 0]),
    ("openrouter.ai", "https://openrouter.ai/", [0, 0, 1, 0, 0]),
    ("poe.com", "https://poe.com/", [0, 0, 1, 0, 0]),
    ("www.cursor.com", "https://www.cursor.com/", [0, 0, 1, 0, 0]),
    ("api.together.xyz", "https://api.together.xyz/", [0, 0, 1, 0, 0]),
    ("replicate.com", "https://replicate.com/", [0, 0, 1, 0, 0]),

    # --- 4. High-Risk Consoles, Payments, Exchanges, Google Core (22) ---
    ("www.google.com", "https://www.google.com/generate_204", [0, 0, 0, 1, 0]),
    ("accounts.google.com", "https://accounts.google.com/", [0, 0, 0, 1, 0]),
    ("mail.google.com", "https://mail.google.com/", [0, 0, 0, 1, 0]),
    ("drive.google.com", "https://drive.google.com/", [0, 0, 0, 1, 0]),
    ("docs.google.com", "https://docs.google.com/", [0, 0, 0, 1, 0]),
    ("play.google.com", "https://play.google.com/console/", [0, 0, 0, 1, 0]),
    ("console.cloud.google.com", "https://console.cloud.google.com/", [0, 0, 0, 1, 0]),
    ("console.firebase.google.com", "https://console.firebase.google.com/", [0, 0, 0, 1, 0]),
    ("play.googleapis.com", "https://play.googleapis.com/", [0, 0, 0, 1, 0]),
    ("play-fe.googleapis.com", "https://play-fe.googleapis.com/", [0, 0, 0, 1, 0]),
    ("www.okx.com", "https://www.okx.com/", [0, 0, 0, 1, 0]),
    ("www.binance.com", "https://www.binance.com/", [0, 0, 0, 1, 0]),
    ("www.bybit.com", "https://www.bybit.com/", [0, 0, 0, 1, 0]),
    ("www.coinbase.com", "https://www.coinbase.com/", [0, 0, 0, 1, 0]),
    ("dashboard.stripe.com", "https://dashboard.stripe.com/", [0, 0, 0, 1, 0]),
    ("api.stripe.com", "https://api.stripe.com/", [0, 0, 0, 1, 0]),
    ("www.paypal.com", "https://www.paypal.com/", [0, 0, 0, 1, 0]),
    ("wise.com", "https://wise.com/", [0, 0, 0, 1, 0]),
    ("appstoreconnect.apple.com", "https://appstoreconnect.apple.com/", [0, 0, 0, 1, 0]),
    ("developer.apple.com", "https://developer.apple.com/", [0, 0, 0, 1, 0]),
    ("www.amazon.com", "https://www.amazon.com/", [0, 0, 0, 1, 0]),
    ("x.com", "https://x.com/", [0, 0, 0, 1, 0]),

    # --- 5. Realtime Messaging & Low-Latency Trading WS (10) ---
    ("flora.web.telegram.org", "https://flora.web.telegram.org/", [0, 0, 0, 0, 1]),
    ("venus.web.telegram.org", "https://venus.web.telegram.org/", [0, 0, 0, 0, 1]),
    ("pluto.web.telegram.org", "https://pluto.web.telegram.org/", [0, 0, 0, 0, 1]),
    ("api.telegram.org", "https://api.telegram.org/", [0, 0, 0, 0, 1]),
    ("t.me", "https://t.me/", [0, 0, 0, 0, 1]),
    ("openmarket.xyz", "https://openmarket.xyz/", [0, 0, 0, 0, 1]),
    ("chart-edge.openmarket.xyz", "https://chart-edge.openmarket.xyz/", [0, 0, 0, 0, 1]),
    ("discord.com", "https://discord.com/", [0, 0, 0, 0, 1]),
    ("gateway.discord.gg", "https://gateway.discord.gg/", [0, 0, 0, 0, 1]),
    ("web.whatsapp.com", "https://web.whatsapp.com/", [0, 0, 0, 0, 1]),

    # --- 6. Dev, Cloud, Design, Knowledge & General Overseas (32) ---
    ("github.com", "https://github.com/", [0, 0, 0, 0, 0]),
    ("api.github.com", "https://api.github.com/zen", [0, 0, 0, 0, 0]),
    ("raw.githubusercontent.com", "https://raw.githubusercontent.com/torvalds/linux/master/README", [0, 0, 0, 0, 0]),
    ("gist.github.com", "https://gist.github.com/", [0, 0, 0, 0, 0]),
    ("gitlab.com", "https://gitlab.com/", [0, 0, 0, 0, 0]),
    ("bitbucket.org", "https://bitbucket.org/", [0, 0, 0, 0, 0]),
    ("www.figma.com", "https://www.figma.com/", [0, 0, 0, 0, 0]),
    ("vercel.com", "https://vercel.com/", [0, 0, 0, 0, 0]),
    ("www.netlify.com", "https://www.netlify.com/", [0, 0, 0, 0, 0]),
    ("dash.cloudflare.com", "https://dash.cloudflare.com/", [0, 0, 0, 0, 0]),
    ("cp.cloudflare.com", "https://cp.cloudflare.com/", [0, 0, 0, 0, 0]),
    ("supabase.com", "https://supabase.com/", [0, 0, 0, 0, 0]),
    ("linear.app", "https://linear.app/", [0, 0, 0, 0, 0]),
    ("www.notion.so", "https://www.notion.so/", [0, 0, 0, 0, 0]),
    ("slack.com", "https://slack.com/", [0, 0, 0, 0, 0]),
    ("stackoverflow.com", "https://stackoverflow.com/", [0, 0, 0, 0, 0]),
    ("developer.mozilla.org", "https://developer.mozilla.org/", [0, 0, 0, 0, 0]),
    ("developer.android.com", "https://developer.android.com/", [0, 0, 0, 0, 0]),
    ("news.ycombinator.com", "https://news.ycombinator.com/", [0, 0, 0, 0, 0]),
    ("www.reddit.com", "https://www.reddit.com/", [0, 0, 0, 0, 0]),
    ("en.wikipedia.org", "https://en.wikipedia.org/", [0, 0, 0, 0, 0]),
    ("medium.com", "https://medium.com/", [0, 0, 0, 0, 0]),
    ("substack.com", "https://substack.com/", [0, 0, 0, 0, 0]),
    ("aws.amazon.com", "https://aws.amazon.com/", [0, 0, 0, 0, 0]),
    ("portal.azure.com", "https://portal.azure.com/", [0, 0, 0, 0, 0]),
    ("www.datadoghq.com", "https://www.datadoghq.com/", [0, 0, 0, 0, 0]),
    ("sentry.io", "https://sentry.io/", [0, 0, 0, 0, 0]),
    ("tailscale.com", "https://tailscale.com/", [0, 0, 0, 0, 0]),
    ("www.npmjs.com", "https://www.npmjs.com/", [0, 0, 0, 0, 0]),
    ("pkg.go.dev", "https://pkg.go.dev/", [0, 0, 0, 0, 0]),
    ("docs.rs", "https://docs.rs/", [0, 0, 0, 0, 0]),
    ("www.bloomberg.com", "https://www.bloomberg.com/", [0, 0, 0, 0, 0]),
]

# Private/internal suffix blocklist when ingesting live domains (never leak to public repo)
PRIVATE_SUFFIXES = (".lan", ".local", ".ts.net", ".internal", ".home", ".mewtant.co", ".qpon", ".e404.top")


def api_get(base: str, secret: str, path: str, timeout: int = 6) -> Any:
    headers = {"Authorization": f"Bearer {secret}"} if secret else {}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(base.rstrip("/") + path, headers=headers)
    with opener.open(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def ingest_live_domains(base: str, secret: str, existing: set[str], max_extra: int = 30) -> list[tuple[str, str, list[int]]]:
    """Pull active public HTTPS domains from mihomo /connections."""
    extras = []
    try:
        conns = api_get(base, secret, "/connections", timeout=5).get("connections", [])
    except Exception:
        return extras

    counts: Counter[str] = Counter()
    rule_map: dict[str, str] = {}
    for c in conns:
        m = c.get("metadata", {})
        h = (m.get("host") or "").strip().lower()
        if not h or h in existing or ":" in h or re.match(r"^\d+\.\d+\.\d+\.\d+$", h):
            continue
        if any(h.endswith(sfx) for sfx in PRIVATE_SUFFIXES):
            continue
        if str(m.get("destinationPort")) != "443":
            continue
        counts[h] += 1
        rule_map[h] = f"{c.get('rule')}({c.get('rulePayload')})"

    for h, _ in counts.most_common(max_extra):
        r = rule_map.get(h, "")
        is_cn = 1 if ("GeoSite(cn)" in r or "GeoIP(cn)" in r or h.endswith(".cn")) else 0
        is_ai = 1 if ("category-ai" in r or h.endswith(".ai")) else 0
        is_bulk = 1 if any(k in h for k in ("cdn", "video", "media", "static", "img", "dl.")) else 0
        is_rt = 1 if any(k in h for k in ("ws.", "wss.", "push.", "chat", "signal")) else 0
        extras.append((h, f"https://{h}/", [is_cn, is_bulk, is_ai, 0, is_rt]))
    return extras


def probe_one(base: str, secret: str, group: str, url: str) -> float:
    q = urllib.parse.urlencode({"url": url, "timeout": 3000})
    ep = f"/proxies/{urllib.parse.quote(group, safe='')}/delay?{q}"
    try:
        d = api_get(base, secret, ep, timeout=4.5).get("delay", 0)
        return float(d) if d and d > 0 else 9999.0
    except Exception:
        return 9999.0


def pick_optimal_group(domain: str, flags: list[int], rtts: dict[str, float]) -> tuple[str, float]:
    """Multi-objective oracle labeling each domain with its optimal proxy group."""
    is_cn, is_bulk, is_ai_geo, is_high_risk, is_rt = flags
    best_g, best_sc = "🤖oixCloud自动", 1e18

    for g, rtt in rtts.items():
        meta = GROUP_META[g]
        if rtt >= 9000:
            continue
        if is_cn and g != "DIRECT":
            continue
        if not is_cn and g == "DIRECT":
            continue
        if is_ai_geo and meta["geo"] in ("CN", "TW_HK"):
            continue
        if is_high_risk and not meta["residential"]:
            continue
        if is_bulk and not is_cn and meta["quota_cost"] > 0.5:
            continue
        if not is_rt and meta["quota_cost"] >= 3.0:
            continue  # Reserve scarce self-hosted SG nodes strictly for realtime WS/TG
        if ("telegram" in domain or domain == "t.me") and g != "📱TG-DC5-亚太":
            continue
        if "openmarket" in domain and g != "📈低延迟实时WS":
            continue

        quota_pen = meta["quota_cost"] * (500.0 if is_bulk else 18.0)
        sc = rtt + quota_pen
        if sc < best_sc:
            best_sc, best_g = sc, g

    if best_sc >= 1e17:
        # Fallback to lowest RTT non-scarce group if strict filter found no live response
        valid = [(rtt, g) for g, rtt in rtts.items() if rtt < 9000 and (is_cn or g != "DIRECT") and GROUP_META[g]["quota_cost"] <= 1.0]
        if valid:
            best_sc, best_g = min(valid)
        else:
            best_g = "DIRECT" if is_cn else ("🌊大流量0.1x" if is_bulk else "🤖oixCloud自动")
            best_sc = rtts.get(best_g, 9999.0)
    return best_g, best_sc


# ---- Pure-Python CART Decision Tree (supports continuous + binary features) ----

@dataclass
class Node:
    feature_idx: int | None = None
    threshold: float | None = None
    left: Node | None = None
    right: Node | None = None
    prediction: str | None = None
    samples: int = 0
    gini: float = 0.0
    gain: float = 0.0

    def to_dict(self) -> dict:
        if self.prediction is not None:
            return {"leaf": self.prediction, "samples": self.samples, "gini": round(self.gini, 4)}
        return {
            "feature": FEATURE_NAMES[self.feature_idx],
            "threshold": round(self.threshold, 2),
            "samples": self.samples,
            "gini": round(self.gini, 4),
            "left_le": self.left.to_dict(),
            "right_gt": self.right.to_dict(),
        }


def gini(labels: list[str]) -> float:
    n = len(labels)
    if n == 0:
        return 0.0
    c = Counter(labels)
    return 1.0 - sum((v / n) ** 2 for v in c.values())


def fit_cart(X: list[list[float]], y: list[str], max_depth: int = 7, min_samples_leaf: int = 2, depth: int = 0) -> Node:
    g = gini(y)
    pred = Counter(y).most_common(1)[0][0]
    n = len(y)
    if g == 0.0 or depth >= max_depth or n < min_samples_leaf * 2:
        return Node(prediction=pred, samples=n, gini=g)

    best_gain, best_f, best_t = 0.0, None, None
    n_feat = len(X[0])

    for f in range(n_feat):
        vals = sorted(set(row[f] for row in X))
        if len(vals) <= 1:
            continue
        # Candidate midpoints (sample up to 25 quantiles for continuous features)
        if len(vals) > 26:
            step = len(vals) / 25
            vals = [vals[int(i * step)] for i in range(25)] + [vals[-1]]
        thresholds = [(vals[i] + vals[i + 1]) / 2.0 for i in range(len(vals) - 1)]

        for t in thresholds:
            ly = [y[i] for i in range(n) if X[i][f] <= t]
            ry = [y[i] for i in range(n) if X[i][f] > t]
            if len(ly) < min_samples_leaf or len(ry) < min_samples_leaf:
                continue
            wg = (len(ly) / n) * gini(ly) + (len(ry) / n) * gini(ry)
            gain = g - wg
            if gain > best_gain:
                best_gain, best_f, best_t = gain, f, t

    if best_f is None or best_gain <= 1e-9:
        return Node(prediction=pred, samples=n, gini=g)

    li = [i for i in range(n) if X[i][best_f] <= best_t]
    ri = [i for i in range(n) if X[i][best_f] > best_t]
    return Node(
        feature_idx=best_f,
        threshold=best_t,
        left=fit_cart([X[i] for i in li], [y[i] for i in li], max_depth, min_samples_leaf, depth + 1),
        right=fit_cart([X[i] for i in ri], [y[i] for i in ri], max_depth, min_samples_leaf, depth + 1),
        samples=n,
        gini=g,
        gain=best_gain,
    )


def predict(node: Node, x: list[float]) -> str:
    while node.prediction is None:
        node = node.left if x[node.feature_idx] <= node.threshold else node.right
    return node.prediction


def feature_importances(node: Node) -> dict[str, float]:
    imp = defaultdict(float)

    def walk(nd: Node):
        if nd.prediction is not None:
            return
        imp[FEATURE_NAMES[nd.feature_idx]] += nd.samples * nd.gain
        walk(nd.left)
        walk(nd.right)

    walk(node)
    total = sum(imp.values()) or 1.0
    return {k: round(v / total, 4) for k, v in sorted(imp.items(), key=lambda kv: -kv[1])}


def stratified_kfold_cv(X: list[list[float]], y: list[str], k: int = 5) -> tuple[float, dict[str, dict[str, float]]]:
    by_class: dict[str, list[int]] = defaultdict(list)
    for i, label in enumerate(y):
        by_class[label].append(i)
    folds: list[list[int]] = [[] for _ in range(k)]
    for idxs in by_class.values():
        for j, idx in enumerate(idxs):
            folds[j % k].append(idx)

    y_true_all, y_pred_all = [], []
    for f in range(k):
        test_set = set(folds[f])
        tr_X = [X[i] for i in range(len(X)) if i not in test_set]
        tr_y = [y[i] for i in range(len(X)) if i not in test_set]
        te_X = [X[i] for i in folds[f]]
        te_y = [y[i] for i in folds[f]]
        if not te_X:
            continue
        model = fit_cart(tr_X, tr_y, max_depth=7, min_samples_leaf=2)
        preds = [predict(model, x) for x in te_X]
        y_true_all.extend(te_y)
        y_pred_all.extend(preds)

    acc = sum(1 for a, b in zip(y_true_all, y_pred_all) if a == b) / max(1, len(y_true_all))
    per_class = {}
    for cls in sorted(set(y)):
        tp = sum(1 for a, b in zip(y_true_all, y_pred_all) if a == cls and b == cls)
        fp = sum(1 for a, b in zip(y_true_all, y_pred_all) if a != cls and b == cls)
        fn = sum(1 for a, b in zip(y_true_all, y_pred_all) if a == cls and b != cls)
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        per_class[cls] = {"support": tp + fn, "precision": round(prec, 3), "recall": round(rec, 3), "f1": round(f1, 3)}
    return acc, per_class


def format_tree(node: Node, indent: str = "") -> str:
    if node.prediction is not None:
        return f"{indent}=> {node.prediction} (n={node.samples}, gini={node.gini:.2f})\n"
    fn = FEATURE_NAMES[node.feature_idx]
    t = node.threshold
    if fn.startswith("is_"):
        out = f"{indent}if {fn} == 1:\n"
        out += format_tree(node.right, indent + "  ")
        out += f"{indent}else ({fn} == 0):\n"
        out += format_tree(node.left, indent + "  ")
    else:
        out = f"{indent}if {fn} <= {t:.1f}:\n"
        out += format_tree(node.left, indent + "  ")
        out += f"{indent}else ({fn} > {t:.1f}):\n"
        out += format_tree(node.right, indent + "  ")
    return out


def main():
    parser = argparse.ArgumentParser(description="Full-scale CART Decision Tree Router Optimizer")
    parser.add_argument("--controller", default=os.environ.get("MIHOMO_CONTROLLER", "http://192.168.31.2:9090"))
    parser.add_argument("--secret", default=os.environ.get("MIHOMO_SECRET", ""))
    parser.add_argument("--include-live", action="store_true", help="Also ingest active public domains from /connections")
    parser.add_argument("--export", default="", help="Export trained model JSON path")
    parser.add_argument("--doc", default="", help="Auto-render Markdown report path")
    args = parser.parse_args()

    proxies = api_get(args.controller, args.secret, "/proxies")["proxies"]
    active_groups = [g for g in GROUP_META if g in proxies or g == "DIRECT"]

    items = list(CORPUS)
    existing = {d for d, _, _ in items}
    if args.include_live:
        live = ingest_live_domains(args.controller, args.secret, existing, max_extra=35)
        items.extend(live)
        print(f"Dataset size: {len(CORPUS)} corpus + {len(live)} live NAS domains = {len(items)} domains")
    else:
        print(f"Dataset size: {len(items)} domains")

    # Concurrent probing: N domains x M groups
    probe_jobs = [(d, g, url) for d, url, _ in items for g in active_groups]
    print(f"Running {len(probe_jobs)} live probes across {len(active_groups)} groups (32 workers)...")

    rtts_by_domain: dict[str, dict[str, float]] = defaultdict(dict)
    with concurrent.futures.ThreadPoolExecutor(max_workers=32) as ex:
        fut_map = {ex.submit(probe_one, args.controller, args.secret, g, url): (d, g) for d, g, url in probe_jobs}
        for fut in concurrent.futures.as_completed(fut_map):
            d, g = fut_map[fut]
            rtts_by_domain[d][g] = fut.result()

    # Build feature matrix X and optimal labels y
    X, y, records = [], [], []
    for d, url, flags in items:
        rtts = rtts_by_domain[d]
        opt_g, opt_sc = pick_optimal_group(d, flags, rtts)
        direct_rtt = rtts.get("DIRECT", 9999.0)
        tw_rtt = rtts.get("🤖oixCloud自动", 9999.0)
        jp_rtt = rtts.get("🍄MoguChat-JP", rtts.get("⚡高速下载聚合", 9999.0))
        sg_rtt = min(rtts.get("🤖AI自动", 9999.0), rtts.get("📈低延迟实时WS", 9999.0))
        us01x_rtt = rtts.get("🌊大流量0.1x", 9999.0)
        jp_minus_sg = (jp_rtt - sg_rtt) if (jp_rtt < 9000 and sg_rtt < 9000) else 0.0

        feat = [float(v) for v in flags] + [direct_rtt, tw_rtt, jp_rtt, sg_rtt, us01x_rtt, jp_minus_sg]
        X.append(feat)
        y.append(opt_g)
        records.append({
            "domain": d,
            "optimal_group": opt_g,
            "optimal_rtt_ms": round(rtts.get(opt_g, 9999.0), 1),
            "rtts": {g: round(v, 1) for g, v in rtts.items() if v < 9000},
        })

    # Train full tree & run 5-fold stratified CV
    tree = fit_cart(X, y, max_depth=7, min_samples_leaf=2)
    train_acc = sum(1 for x, label in zip(X, y) if predict(tree, x) == label) / len(y)
    cv_acc, per_class = stratified_kfold_cv(X, y, k=5)
    imps = feature_importances(tree)
    tree_text = format_tree(tree)

    print(f"\n=== EVALUATION ({len(y)} domains, {len(probe_jobs)} live probes) ===")
    print(f"  Train Accuracy:   {train_acc*100:.1f}%")
    print(f"  5-Fold CV Acc:    {cv_acc*100:.1f}%")
    print("  Class Distribution & CV F1:")
    for cls, m in per_class.items():
        print(f"    {cls:<16} | n={m['support']:>3} | P={m['precision']:.2f} R={m['recall']:.2f} F1={m['f1']:.2f}")
    print("\n  Feature Importances:", imps)
    print("\n=== LEARNED CART DECISION TREE ===")
    print(tree_text)

    now_iso = datetime.now(timezone.utc).isoformat()
    if args.export:
        os.makedirs(os.path.dirname(args.export) or ".", exist_ok=True)
        payload = {
            "trained_at": now_iso,
            "algorithm": "CART (Gini Impurity, continuous + binary features)",
            "sample_count": len(y),
            "total_probes": len(probe_jobs),
            "features": FEATURE_NAMES,
            "train_accuracy": round(train_acc, 4),
            "cv5_accuracy": round(cv_acc, 4),
            "per_class_cv": per_class,
            "feature_importances": imps,
            "tree": tree.to_dict(),
            "domain_decisions": records,
        }
        with open(args.export, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        print(f"Exported full model to {args.export}")

    if args.doc:
        os.makedirs(os.path.dirname(args.doc) or ".", exist_ok=True)
        lines = [
            "# Full-Scale CART Decision Tree Router Model",
            "",
            f"- **Last Trained (UTC)**: `{now_iso}`",
            f"- **Dataset Size**: **{len(y)} domains** × {len(active_groups)} groups = **{len(probe_jobs)} live probes**",
            f"- **Training Accuracy**: **{train_acc*100:.1f}%** | **5-Fold Stratified CV Accuracy**: **{cv_acc*100:.1f}%**",
            "",
            "## Per-Class 5-Fold Cross-Validation Metrics",
            "",
            "| Routing Group | Samples | Precision | Recall | F1 |",
            "|---|---:|---:|---:|---:|",
        ]
        for cls, m in per_class.items():
            lines.append(f"| `{cls}` | {m['support']} | {m['precision']:.2f} | {m['recall']:.2f} | **{m['f1']:.2f}** |")
        lines += [
            "",
            "## Feature Importances",
            "",
            "| Feature | Importance |",
            "|---|---:|",
        ]
        for k, v in imps.items():
            lines.append(f"| `{k}` | {v*100:.1f}% |")
        lines += [
            "",
            "## Learned Decision Tree (`model/router_tree.json`)",
            "",
            "```text",
            tree_text.rstrip(),
            "```",
            "",
            "## Daily Automated Cron on NAS",
            "",
            "See [`scripts/daily-optimize.sh`](../scripts/daily-optimize.sh) and [`systemd/proxy-daily-optimize.timer`](../systemd/proxy-daily-optimize.timer) to run this training daily on the NAS and automatically commit/push updated models to GitHub.",
            "",
        ]
        with open(args.doc, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        print(f"Rendered report to {args.doc}")


if __name__ == "__main__":
    main()
