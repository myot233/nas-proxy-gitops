#!/usr/bin/env python3
"""10-site proxy baseline benchmark (zero external dependencies).

Measures DNS, TLS, TTFB, and total response time directly through the LAN
transparent proxy (--noproxy '*'), and optionally queries the mihomo controller
API to print active proxy-group selections.

Usage:
  python3 scripts/bench.py
  MIHOMO_CONTROLLER=http://192.168.31.2:9090 MIHOMO_SECRET=... python3 scripts/bench.py
"""

import argparse
import json
import os
import subprocess
import urllib.request

SITES = [
    ("Baidu (CN Direct)", "https://www.baidu.com/"),
    ("Bilibili (CN Direct)", "https://www.bilibili.com/"),
    ("Telegram DC5", "http://91.108.56.181/"),
    ("Google (204)", "https://www.google.com/generate_204"),
    ("OKX", "https://www.okx.com/"),
    ("YouTube (204)", "https://www.youtube.com/generate_204"),
    ("Play Console", "https://play.google.com/console/"),
    ("MoguChat (API)", "https://api.moguchat.ai/"),
    ("GitHub (Home)", "https://github.com/"),
    ("ChatGPT (Home)", "https://chatgpt.com/"),
]

GROUPS = [
    "🤖oixCloud自动",
    "⚡高速下载聚合",
    "🌊大流量0.1x",
    "🤖AI自动",
    "🍄MoguChat-JP",
    "📈低延迟实时WS",
    "📱TG-DC5-亚太",
    "🛍️Google Play",
    "🌐DNS专用",
]


def measure(url: str, timeout: int):
    cmd = [
        "curl",
        "--noproxy",
        "*",
        "-so",
        "/dev/null",
        "-m",
        str(timeout),
        "-w",
        "%{http_code} %{time_namelookup} %{time_connect} %{time_appconnect} %{time_starttransfer} %{time_total}",
        url,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not r.stdout.strip():
        return None
    c, d, cn, tl, ttfb, tot = r.stdout.strip().split()
    return (
        c,
        float(d) * 1000,
        float(cn) * 1000,
        float(tl) * 1000,
        float(ttfb) * 1000,
        float(tot) * 1000,
    )


def print_active_groups(controller: str, secret: str):
    headers = {"Authorization": f"Bearer {secret}"} if secret else {}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(f"{controller.rstrip('/')}/proxies", headers=headers)
    try:
        with opener.open(req, timeout=5) as resp:
            proxies = json.load(resp).get("proxies", {})
    except Exception as e:
        print(f"\n(Skipped controller lookup: {e})")
        return

    print("\n### Active Proxy Groups\n")
    for g in GROUPS:
        if g in proxies:
            print(f"- `{g}` -> `{proxies[g].get('now')}`")


def main():
    parser = argparse.ArgumentParser(description="Run 10-site proxy baseline benchmark")
    parser.add_argument("--timeout", type=int, default=8, help="Per-request timeout in seconds")
    parser.add_argument(
        "--controller",
        default=os.environ.get("MIHOMO_CONTROLLER", ""),
        help="Optional mihomo controller URL (e.g. http://192.168.31.2:9090)",
    )
    parser.add_argument(
        "--secret",
        default=os.environ.get("MIHOMO_SECRET", ""),
        help="Optional mihomo controller secret (or set MIHOMO_SECRET env var)",
    )
    args = parser.parse_args()

    print("| # | Site | Code | DNS | TLS | TTFB | Total | 1st Run |")
    print("|---|---|---|---:|---:|---:|---:|---:|")
    for idx, (label, url) in enumerate(SITES, 1):
        r1 = measure(url, args.timeout)
        r2 = measure(url, args.timeout)
        if r2:
            c, d, _, tl, ttfb, tot = r2
            t1 = f"{r1[5]:.0f} ms" if r1 else "FAIL"
            tls_str = f"{tl:.0f} ms" if url.startswith("https://") else "—"
            print(
                f"| {idx} | {label} | `{c}` | {d:.0f} ms | {tls_str} | {ttfb:.0f} ms | **{tot:.0f} ms** | {t1} |"
            )
        else:
            print(f"| {idx} | {label} | `FAIL` | — | — | — | **FAIL** | FAIL |")

    if args.controller:
        print_active_groups(args.controller, args.secret)


if __name__ == "__main__":
    main()
