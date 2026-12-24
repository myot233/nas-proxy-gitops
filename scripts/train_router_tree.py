#!/usr/bin/env python3
"""Full-scale CART Decision Tree Router Optimizer for mihomo GitOps.

Uses 7 orthogonal capability x region proxy tiers so the CART model achieves
high cross-validation accuracy and zero-overlap routing:
  - DIRECT          : Mainland China & CN-direct services (0x)
  - 🌊大流量0.1x     : US Hysteria2 0.1x TB-scale bulk traffic (0.1x)
  - 🌊JP-0.1x大流量  : JP Tokyo 0.1x APAC bulk traffic (0.1x)
  - 🤖oixCloud自动   : TW/HK zero-loss residential IP (1x, high-risk/default)
  - 🗾JP-高速        : Tokyo AWS low-latency (1x, OpenAI/Anthropic/MoguChat/JP)
  - 🇸🇬SG-高速       : Singapore AWS low-latency (1x, APAC AI/Dev)
  - 📈低延迟实时WS   : Self-hosted SG IPv6 ultra-low latency (scarce, small packets only)

Usage:
  MIHOMO_CONTROLLER=http://127.0.0.1:9090 MIHOMO_SECRET=... \
    python3 scripts/train_router_tree.py \
      --include-live \
      --export model/router_tree.json \
      --doc docs/ROUTER_TREE.md \
      --apply-config mihomo/config.yaml.tmpl
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import os
import re
import statistics
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import yaml

# 7 orthogonal capability x region routing tiers.
# fallback_probe = (provider, node_name) used if a newly added group is not yet live on NAS.
GROUP_META = {
    "DIRECT": {"quota_cost": 0.0, "geo": "CN", "residential": False, "fallback_probe": None},
    "🤖oixCloud自动": {"quota_cost": 1.0, "geo": "TW_HK", "residential": True, "fallback_probe": ("oixCloud", "🇨🇳 台湾 CHT 2")},
    "🗾JP-高速": {"quota_cost": 1.0, "geo": "JP", "residential": False, "fallback_probe": ("机场2", "🇯🇵AWS日本01 | 电信移动联通推荐")},
    "🇸🇬SG-高速": {"quota_cost": 1.0, "geo": "SG", "residential": False, "fallback_probe": ("机场2", "🇸🇬AWS新加坡04 | 电信移动联通推荐")},
    "🌊大流量0.1x": {"quota_cost": 0.1, "geo": "US", "residential": False, "fallback_probe": ("机场2", "🇺🇸美国06-0.1倍 | 电信联通移动推荐")},
    "🌊JP-0.1x大流量": {"quota_cost": 0.1, "geo": "JP", "residential": False, "fallback_probe": ("机场2", "🇯🇵日本东京02-0.1倍 | 电信联通推荐")},
    "📈低延迟实时WS": {"quota_cost": 3.0, "geo": "SG", "residential": False, "fallback_probe": ("自建", "较少流量-自建新加坡-ipv6")},
}

FEATURE_NAMES = [
    # 1. Domain semantic & policy flags (5)
    "is_cn",
    "is_bulk",
    "is_ai_geo",
    "is_high_risk",
    "is_realtime",
    # 2. Multi-round median RTT across tiers (6)
    "direct_rtt_ms",
    "tw_rtt_ms",
    "jp_rtt_ms",
    "sg_rtt_ms",
    "us01x_rtt_ms",
    "jp01x_rtt_ms",
    # 3. Relative latency margins & scale-invariant ratios (9)
    "jp_minus_sg_ms",
    "jp01x_minus_us01x_ms",
    "tw_minus_sg_ms",
    "tw_minus_jp_ms",
    "jp01x_minus_tw_ms",
    "jp01x_minus_sg_ms",
    "best_overseas_rtt_ms",
    "bulk_cost_saving_ratio",
    "direct_speedup_ratio",
    # 4. Multi-round stability: jitter & failure rates (9)
    "tw_jitter_ms",
    "jp_jitter_ms",
    "sg_jitter_ms",
    "us01x_jitter_ms",
    "jp01x_jitter_ms",
    "tw_fail_rate",
    "us01x_fail_rate",
    "jp01x_fail_rate",
    "max_overseas_fail_rate",
    # 5. Live traffic intensity & temporal peak-hour context (4)
    "log_traffic_kb",
    "conn_count",
    "is_peak_hour",
    "hour_of_day",
]

CST = timezone(timedelta(hours=8))

# Full-scale real-world corpus (142 domains across all traffic classes)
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

    # --- 7. Critical Frontend Static / CSS / Font / Image CDNs (9) ---
    ("www.gstatic.com", "https://www.gstatic.com/generate_204", [0, 0, 0, 0, 0]),
    ("ssl.gstatic.com", "https://ssl.gstatic.com/ui/v1/icons/mail/rfr/gmail.ico", [0, 0, 0, 0, 0]),
    ("fonts.gstatic.com", "https://fonts.gstatic.com/", [0, 0, 0, 0, 0]),
    ("fonts.googleapis.com", "https://fonts.googleapis.com/css2?family=Roboto", [0, 0, 0, 0, 0]),
    ("lh3.googleusercontent.com", "https://lh3.googleusercontent.com/", [0, 0, 0, 0, 0]),
    ("cdn.jsdelivr.net", "https://cdn.jsdelivr.net/", [0, 0, 0, 0, 0]),
    ("cdnjs.cloudflare.com", "https://cdnjs.cloudflare.com/", [0, 0, 0, 0, 0]),
    ("unpkg.com", "https://unpkg.com/", [0, 0, 0, 0, 0]),
    ("fonts.bunny.net", "https://fonts.bunny.net/", [0, 0, 0, 0, 0]),
]

PRIVATE_SUFFIXES = (".lan", ".local", ".ts.net", ".internal", ".home", ".mewtant.co", ".qpon", ".e404.top")


def api_get(base: str, secret: str, path: str, timeout: int = 6) -> Any:
    headers = {"Authorization": f"Bearer {secret}"} if secret else {}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(base.rstrip("/") + path, headers=headers)
    with opener.open(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def ingest_live_domains(
    base: str, secret: str, existing: set[str], max_extra: int = 35
) -> tuple[list[tuple[str, str, list[int]]], dict[str, dict[str, int]]]:
    extras = []
    stats: dict[str, dict[str, int]] = {}
    try:
        conns = api_get(base, secret, "/connections", timeout=5).get("connections", [])
    except Exception:
        return extras, stats

    all_counts: Counter[str] = Counter()
    all_bytes: Counter[str] = Counter()
    new_counts: Counter[str] = Counter()
    rule_map: dict[str, str] = {}
    for c in conns:
        m = c.get("metadata", {})
        h = (m.get("host") or "").strip().lower()
        if not h or ":" in h or re.match(r"^\d+\.\d+\.\d+\.\d+$", h):
            continue
        if any(h.endswith(sfx) for sfx in PRIVATE_SUFFIXES):
            continue
        total_b = int(c.get("download", 0)) + int(c.get("upload", 0))
        all_counts[h] += 1
        all_bytes[h] += total_b
        if h in existing or str(m.get("destinationPort")) != "443":
            continue
        new_counts[h] += 1
        rule_map[h] = f"{c.get('rule')}({c.get('rulePayload')})"

    for h in all_counts:
        stats[h] = {"conns": all_counts[h], "bytes": all_bytes[h]}

    for h, cnt in new_counts.most_common(max_extra):
        r = rule_map.get(h, "")
        is_cn = 1 if ("GeoSite(cn)" in r or "GeoIP(cn)" in r or h.endswith(".cn")) else 0
        is_ai = 1 if ("category-ai" in r or h.endswith(".ai")) else 0
        is_bulk = 1 if (
            any(k in h for k in ("cdn", "video", "media", "static", "img", "dl."))
            or all_bytes[h] >= 10 * 1024 * 1024
        ) else 0
        is_rt = 1 if any(k in h for k in ("ws.", "wss.", "push.", "chat", "signal")) else 0
        extras.append((h, f"https://{h}/", [is_cn, is_bulk, is_ai, 0, is_rt]))
    return extras, stats


def probe_one(base: str, secret: str, group: str, url: str, live_groups: set[str]) -> float:
    q = urllib.parse.urlencode({"url": url, "timeout": 3000})
    if group in live_groups or group == "DIRECT":
        ep = f"/proxies/{urllib.parse.quote(group, safe='')}/delay?{q}"
    else:
        fb = GROUP_META[group]["fallback_probe"]
        if not fb:
            return 9999.0
        prov, node = fb
        ep = f"/providers/proxies/{urllib.parse.quote(prov, safe='')}/{urllib.parse.quote(node, safe='')}/healthcheck?{q}"
    try:
        d = api_get(base, secret, ep, timeout=4.5).get("delay", 0)
        return float(d) if d and d > 0 else 9999.0
    except Exception:
        return 9999.0


def probe_multi_round(
    base: str, secret: str, group: str, url: str, live_groups: set[str], rounds: int = 2
) -> tuple[float, float, float]:
    """Run `rounds` probes and return (median_rtt_ms, jitter_ms, fail_rate)."""
    samples = [probe_one(base, secret, group, url, live_groups) for _ in range(max(1, rounds))]
    valid = [s for s in samples if s < 9000.0]
    fail_rate = (len(samples) - len(valid)) / len(samples)
    if not valid:
        return 9999.0, 999.0, 1.0
    med_rtt = float(statistics.median(valid))
    if len(valid) >= 2:
        jitter = float(max(valid) - min(valid))
    elif fail_rate > 0:
        jitter = 500.0
    else:
        jitter = 0.0
    return med_rtt, jitter, fail_rate


def pick_optimal_group(
    domain: str,
    flags: list[int],
    rtts: dict[str, float],
    jitters: dict[str, float],
    fail_rates: dict[str, float],
) -> tuple[str, float]:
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
            continue

        jitter_pen = jitters.get(g, 0.0) * 1.5
        fail_pen = fail_rates.get(g, 0.0) * 2000.0
        quota_pen = meta["quota_cost"] * (500.0 if is_bulk else 18.0)
        sc = rtt + jitter_pen + fail_pen + quota_pen
        if sc < best_sc:
            best_sc, best_g = sc, g

    if best_sc >= 1e17:
        valid = [
            (rtt + jitters.get(g, 0.0) * 1.5 + fail_rates.get(g, 0.0) * 2000.0, g)
            for g, rtt in rtts.items()
            if rtt < 9000 and (is_cn or g != "DIRECT") and GROUP_META[g]["quota_cost"] <= 1.0
        ]
        if valid:
            best_sc, best_g = min(valid)
        else:
            best_g = "DIRECT" if is_cn else ("🌊大流量0.1x" if is_bulk else "🤖oixCloud自动")
            best_sc = rtts.get(best_g, 9999.0)
    return best_g, best_sc


# ---- Pure-Python CART Decision Tree ----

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
    for f in range(len(X[0])):
        vals = sorted(set(row[f] for row in X))
        if len(vals) <= 1:
            continue
        if len(vals) > 26:
            step = len(vals) / 25
            vals = [vals[int(i * step)] for i in range(25)] + [vals[-1]]
        for i in range(len(vals) - 1):
            t = (vals[i] + vals[i + 1]) / 2.0
            ly = [y[j] for j in range(n) if X[j][f] <= t]
            ry = [y[j] for j in range(n) if X[j][f] > t]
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
        y_true_all.extend(te_y)
        y_pred_all.extend(predict(model, x) for x in te_X)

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
        return (
            f"{indent}if {fn} == 1:\n"
            + format_tree(node.right, indent + "  ")
            + f"{indent}else ({fn} == 0):\n"
            + format_tree(node.left, indent + "  ")
        )
    fmt = f"{t:.2f}" if (fn.endswith("_ratio") or fn.endswith("_rate") or fn.startswith("log_")) else f"{t:.1f}"
    return (
        f"{indent}if {fn} <= {fmt}:\n"
        + format_tree(node.left, indent + "  ")
        + f"{indent}else ({fn} > {fmt}):\n"
        + format_tree(node.right, indent + "  ")
    )


def _manual_domain_policy(template: str):
    # GEOSITE membership isn't available offline; reserve these service families too.
    suffixes = {"youtube.com", "ytimg.com", "github.com", "githubusercontent.com"}
    exact = set()
    keywords = []
    patterns = []
    for rule in yaml.safe_load(template)["rules"] or []:
        if not rule.startswith("DOMAIN"):
            continue
        kind, value, _ = (part.strip() for part in rule.split(",", 2))
        if kind == "DOMAIN":
            exact.add(value.lower())
        elif kind == "DOMAIN-SUFFIX":
            suffixes.add(value.lower())
        elif kind == "DOMAIN-KEYWORD":
            keywords.append(value.lower())
        elif kind == "DOMAIN-REGEX":
            patterns.append(re.compile(value, re.IGNORECASE))

    def reserved(host: str) -> bool:
        host = host.lower().rstrip(".")
        return (
            host in exact
            or any(host == s or host.endswith("." + s) for s in suffixes)
            or any(k in host for k in keywords)
            or any(p.search(host) for p in patterns)
        )

    return reserved


def apply_rules_to_template(
    tmpl_path: str,
    records: list[dict],
    corpus_domains: set[str],
    live_stats: dict[str, dict[str, int]],
    max_rules: int = 100,
):
    """Write optimal rules into the managed block of config.yaml.tmpl.

    - Curated corpus domains use their verified optimal tier.
    - Newly discovered live domains are auto-promoted via CART `tree_prediction`
      when they exceed frequency/traffic thresholds (conns >= 2 or bytes >= 1MB),
      capped at `max_rules` total to prevent rule bloat.
    """
    begin_marker = "  # BEGIN AUTO-OPTIMIZED RULES (managed by scripts/train_router_tree.py)"
    end_marker = "  # END AUTO-OPTIMIZED RULES"
    with open(tmpl_path, "r", encoding="utf-8") as f:
        txt = f.read()
    lines = txt.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.rstrip("\n") == begin_marker]
    ends = [i for i, line in enumerate(lines) if line.rstrip("\n") == end_marker]
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        raise ValueError("Expected exactly one ordered AUTO-OPTIMIZED RULES block")
    prefix = "".join(lines[: starts[0] + 1])
    suffix = "".join(lines[ends[0] :])
    reserved = _manual_domain_policy(prefix + suffix)

    target_groups = {"🌊大流量0.1x", "🌊JP-0.1x大流量", "🗾JP-高速", "🇸🇬SG-高速"}
    corpus_rules: list[tuple[str, str]] = []
    live_rules: list[tuple[int, int, str, str, str]] = []

    for r in records:
        d = r["domain"]
        if r["optimal_rtt_ms"] >= 9000:
            continue
        if reserved(d):
            continue

        if d in corpus_domains:
            g = r["optimal_group"]
            if g in target_groups:
                corpus_rules.append((g, d))
        else:
            st = live_stats.get(d, {"conns": 0, "bytes": 0})
            tw_broken = r.get("tw_fail_rate", 0.0) >= 0.5
            if tw_broken:
                g = r["optimal_group"]
                if g in target_groups:
                    live_rules.append((10**12 + st["bytes"], st["conns"], g, d, "circuit-breaker"))
            elif st["conns"] >= 2 or st["bytes"] >= 1_048_576:
                g = r.get("tree_prediction", r["optimal_group"])
                if g in target_groups:
                    live_rules.append((st["bytes"], st["conns"], g, d, "live"))

    corpus_rules.sort()
    live_rules.sort(reverse=True)

    lines = []
    emitted = 0
    for g, d in corpus_rules:
        if emitted >= max_rules:
            break
        lines.append(f"  - DOMAIN,{d},{g}")
        emitted += 1

    promoted = 0
    for _, _, g, d, reason in live_rules:
        if emitted >= max_rules:
            break
        lines.append(f"  - DOMAIN,{d},{g} # auto-promoted {reason}")
        emitted += 1
        promoted += 1

    new_txt = prefix + "".join(line + "\n" for line in lines) + suffix
    with open(tmpl_path, "w", encoding="utf-8") as f:
        f.write(new_txt)
    print(f"Applied {emitted} auto-optimized domain rules ({promoted} auto-promoted live) into {tmpl_path}")


def main():
    parser = argparse.ArgumentParser(description="Full-scale CART Decision Tree Router Optimizer")
    parser.add_argument("--controller", default=os.environ.get("MIHOMO_CONTROLLER", "http://127.0.0.1:9090"))
    parser.add_argument("--secret", default=os.environ.get("MIHOMO_SECRET", ""))
    parser.add_argument("--rounds", type=int, default=2, help="Probe rounds per (domain, tier) for jitter & fail_rate")
    parser.add_argument("--workers", type=int, default=48, help="Concurrent probe worker threads")
    parser.add_argument("--include-live", action="store_true", help="Also ingest active public domains from /connections")
    parser.add_argument("--export", default="", help="Export trained model JSON path")
    parser.add_argument("--doc", default="", help="Auto-render Markdown report path")
    parser.add_argument("--apply-config", default="", help="Update managed rules block in mihomo/config.yaml.tmpl")
    args = parser.parse_args()

    live_groups = set(api_get(args.controller, args.secret, "/proxies")["proxies"].keys())
    candidate_groups = list(GROUP_META.keys())

    items = list(CORPUS)
    corpus_domains = {d for d, _, _ in CORPUS}
    live_stats: dict[str, dict[str, int]] = {}
    if args.include_live:
        live, live_stats = ingest_live_domains(args.controller, args.secret, corpus_domains, max_extra=35)
        items.extend(live)
        print(f"Dataset size: {len(CORPUS)} corpus + {len(live)} live NAS domains = {len(items)} domains")
    else:
        print(f"Dataset size: {len(items)} domains")

    probe_jobs = [(d, g, url) for d, url, _ in items for g in candidate_groups]
    total_probes = len(probe_jobs) * max(1, args.rounds)
    print(
        f"Running {total_probes} live probes ({len(probe_jobs)} pairs x {args.rounds} rounds) "
        f"across {len(candidate_groups)} orthogonal tiers ({args.workers} workers)..."
    )

    rtts_by_domain: dict[str, dict[str, float]] = defaultdict(dict)
    jitters_by_domain: dict[str, dict[str, float]] = defaultdict(dict)
    fails_by_domain: dict[str, dict[str, float]] = defaultdict(dict)
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        fut_map = {
            ex.submit(probe_multi_round, args.controller, args.secret, g, url, live_groups, args.rounds): (d, g)
            for d, g, url in probe_jobs
        }
        for fut in concurrent.futures.as_completed(fut_map):
            d, g = fut_map[fut]
            med_rtt, jitter, fail_rate = fut.result()
            rtts_by_domain[d][g] = med_rtt
            jitters_by_domain[d][g] = jitter
            fails_by_domain[d][g] = fail_rate

    now_cst = datetime.now(CST)
    hour_of_day = float(now_cst.hour)
    is_peak_hour = 1.0 if 19 <= now_cst.hour <= 23 else 0.0

    X, y, records = [], [], []
    for d, url, flags in items:
        rtts = rtts_by_domain[d]
        jitters = jitters_by_domain[d]
        fails = fails_by_domain[d]
        opt_g, _ = pick_optimal_group(d, flags, rtts, jitters, fails)

        direct_rtt = rtts.get("DIRECT", 9999.0)
        tw_rtt = rtts.get("🤖oixCloud自动", 9999.0)
        jp_rtt = rtts.get("🗾JP-高速", 9999.0)
        sg_rtt = rtts.get("🇸🇬SG-高速", 9999.0)
        us01x_rtt = rtts.get("🌊大流量0.1x", 9999.0)
        jp01x_rtt = rtts.get("🌊JP-0.1x大流量", 9999.0)

        jp_minus_sg = (jp_rtt - sg_rtt) if (jp_rtt < 9000 and sg_rtt < 9000) else 0.0
        jp01x_minus_us01x = (jp01x_rtt - us01x_rtt) if (jp01x_rtt < 9000 and us01x_rtt < 9000) else 0.0
        tw_minus_sg = (tw_rtt - sg_rtt) if (tw_rtt < 9000 and sg_rtt < 9000) else 0.0
        tw_minus_jp = (tw_rtt - jp_rtt) if (tw_rtt < 9000 and jp_rtt < 9000) else 0.0
        jp01x_minus_tw = (jp01x_rtt - tw_rtt) if (jp01x_rtt < 9000 and tw_rtt < 9000) else 0.0
        jp01x_minus_sg = (jp01x_rtt - sg_rtt) if (jp01x_rtt < 9000 and sg_rtt < 9000) else 0.0

        overseas_valid = [v for v in (tw_rtt, jp_rtt, sg_rtt, us01x_rtt, jp01x_rtt) if v < 9000]
        best_overseas_rtt = min(overseas_valid) if overseas_valid else 9999.0

        bulk_valid = [v for v in (us01x_rtt, jp01x_rtt) if v < 9000]
        best_bulk_rtt = min(bulk_valid) if bulk_valid else 9999.0
        bulk_cost_saving_ratio = (
            min(10.0, best_bulk_rtt / max(1.0, best_overseas_rtt))
            if (best_bulk_rtt < 9000 and best_overseas_rtt < 9000)
            else 10.0
        )
        direct_speedup_ratio = (
            min(10.0, direct_rtt / max(1.0, best_overseas_rtt))
            if (direct_rtt < 9000 and best_overseas_rtt < 9000)
            else 10.0
        )

        tw_jitter = jitters.get("🤖oixCloud自动", 999.0)
        jp_jitter = jitters.get("🗾JP-高速", 999.0)
        sg_jitter = jitters.get("🇸🇬SG-高速", 999.0)
        us01x_jitter = jitters.get("🌊大流量0.1x", 999.0)
        jp01x_jitter = jitters.get("🌊JP-0.1x大流量", 999.0)

        tw_fail = fails.get("🤖oixCloud自动", 1.0)
        us01x_fail = fails.get("🌊大流量0.1x", 1.0)
        jp01x_fail = fails.get("🌊JP-0.1x大流量", 1.0)
        max_overseas_fail = max(
            fails.get(g, 1.0)
            for g in ("🤖oixCloud自动", "🗾JP-高速", "🇸🇬SG-高速", "🌊大流量0.1x", "🌊JP-0.1x大流量")
        )

        st = live_stats.get(d, {"conns": 0, "bytes": 0})
        log_traffic_kb = math.log10(1.0 + st["bytes"] / 1024.0)
        conn_count = float(st["conns"])

        feat = [float(v) for v in flags] + [
            direct_rtt, tw_rtt, jp_rtt, sg_rtt, us01x_rtt, jp01x_rtt,
            jp_minus_sg, jp01x_minus_us01x, tw_minus_sg, tw_minus_jp,
            jp01x_minus_tw, jp01x_minus_sg,
            best_overseas_rtt, bulk_cost_saving_ratio, direct_speedup_ratio,
            tw_jitter, jp_jitter, sg_jitter, us01x_jitter, jp01x_jitter,
            tw_fail, us01x_fail, jp01x_fail, max_overseas_fail,
            log_traffic_kb, conn_count, is_peak_hour, hour_of_day,
        ]
        X.append(feat)
        y.append(opt_g)
        records.append({
            "domain": d,
            "optimal_group": opt_g,
            "optimal_rtt_ms": round(rtts.get(opt_g, 9999.0), 1),
            "optimal_jitter_ms": round(jitters.get(opt_g, 999.0), 1),
            "optimal_fail_rate": round(fails.get(opt_g, 1.0), 2),
            "tw_fail_rate": round(tw_fail, 2),
            "rtts": {g: round(v, 1) for g, v in rtts.items() if v < 9000},
            "jitters": {g: round(v, 1) for g, v in jitters.items() if v < 900},
        })

    tree = fit_cart(X, y, max_depth=7, min_samples_leaf=2)
    for rec, x in zip(records, X):
        rec["tree_prediction"] = predict(tree, x)
    train_acc = sum(1 for rec, label in zip(records, y) if rec["tree_prediction"] == label) / len(y)
    cv_acc, per_class = stratified_kfold_cv(X, y, k=5)
    imps = feature_importances(tree)
    tree_text = format_tree(tree)

    print(
        f"\n=== EVALUATION ({len(y)} domains, {total_probes} live probes, "
        f"{len(FEATURE_NAMES)} features, 7 orthogonal tiers) ==="
    )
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
            "algorithm": "CART (Gini Impurity, 7 orthogonal capability x region tiers, stability-aware)",
            "sample_count": len(y),
            "probe_rounds": args.rounds,
            "total_probes": total_probes,
            "feature_count": len(FEATURE_NAMES),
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
            f"# Full-Scale CART Decision Tree Router Model (7 Orthogonal Tiers, {len(FEATURE_NAMES)} Features)",
            "",
            f"- **Last Trained (UTC)**: `{now_iso}` (CST hour `{int(hour_of_day):02d}:00`, peak=`{int(is_peak_hour)}`)",
            f"- **Dataset Size**: **{len(y)} domains** × {len(candidate_groups)} tiers × {args.rounds} rounds = **{total_probes} live probes**",
            f"- **Feature Space**: **{len(FEATURE_NAMES)} features** (semantic flags, multi-round median RTT, relative margins/ratios, jitter & fail rate, live traffic intensity, peak-hour context)",
            f"- **Oracle Cost Function**: `score = median_rtt_ms + 1.5 * jitter_ms + 2000 * fail_rate + quota_cost * (500 if bulk else 18)`",
            f"- **Training Accuracy**: **{train_acc*100:.1f}%** | **5-Fold Stratified CV Accuracy**: **{cv_acc*100:.1f}%**",
            "",
            f"## Feature Groups ({len(FEATURE_NAMES)} Total)",
            "",
            "| Category | Count | Features |",
            "|---|---:|---|",
            "| Semantic & Policy Flags | 5 | `is_cn`, `is_bulk`, `is_ai_geo`, `is_high_risk`, `is_realtime` |",
            "| Multi-Round Median RTT | 6 | `direct_rtt_ms`, `tw_rtt_ms`, `jp_rtt_ms`, `sg_rtt_ms`, `us01x_rtt_ms`, `jp01x_rtt_ms` |",
            "| Margins & Speedup Ratios | 9 | `jp_minus_sg_ms`, `jp01x_minus_us01x_ms`, `tw_minus_sg_ms`, `tw_minus_jp_ms`, `jp01x_minus_tw_ms`, `jp01x_minus_sg_ms`, `best_overseas_rtt_ms`, `bulk_cost_saving_ratio`, `direct_speedup_ratio` |",
            "| Stability (Jitter & Fail Rate) | 9 | `tw_jitter_ms`, `jp_jitter_ms`, `sg_jitter_ms`, `us01x_jitter_ms`, `jp01x_jitter_ms`, `tw_fail_rate`, `us01x_fail_rate`, `jp01x_fail_rate`, `max_overseas_fail_rate` |",
            "| Live Traffic & Peak-Hour | 4 | `log_traffic_kb`, `conn_count`, `is_peak_hour`, `hour_of_day` |",
            "",
            "## Per-Class 5-Fold Cross-Validation Metrics",
            "",
            "| Routing Tier | Samples | Precision | Recall | F1 |",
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
        ]
        with open(args.doc, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        print(f"Rendered report to {args.doc}")

    if args.apply_config:
        apply_rules_to_template(args.apply_config, records, corpus_domains, live_stats)


if __name__ == "__main__":
    main()
