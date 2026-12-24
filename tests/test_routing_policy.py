from __future__ import annotations

import importlib.util
import os
import re
import shutil
import sys
import tempfile
import unittest
import yaml

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMPL_PATH = os.path.join(REPO_ROOT, "mihomo", "config.yaml.tmpl")
TRAINER_PATH = os.path.join(REPO_ROOT, "scripts", "train_router_tree.py")

# Realistic provider inventory mirroring live subscriptions (including nodes empirically
# verified 200 vs 403 against Sagawa's AkamaiGHost WAF).
PROVIDER_FIXTURES = {
    "iKuuu": [
        "🇯🇵 日本Y01 | IEPL",
        "🇯🇵 日本Y02 | IEPL",
        "🇯🇵 日本Y05 | 下载专用 | x0.01",
        "🇯🇵 日本Y06 | 下载专用 | x0.01",
        "🇯🇵 免费-日本1-Ver.7",
    ],
    "机场2": [
        "🇯🇵AWS日本01 | 电信移动联通推荐",
        "🇯🇵AWS日本03 | 电信移动联通推荐",
        "🇯🇵AWS日本10 | 电信移动联通推荐",
        "🇯🇵日本东京02-0.1倍 | 电信联通推荐",
        "🇯🇵日本东京03-0.1倍 | 电信联通推荐",
        "🇸🇬AWS新加坡01 | 电信移动联通推荐",
        "🇺🇸美国01-0.1倍 | 电信联通移动推荐",
    ],
    "自建": [
        "自建-jp年付",
        "自建-jp年付-ipv6",
        "较少流量-自建新加坡-ipv6",
    ],
    "oixCloud": [
        "🇨🇳 台湾 CHT 2",
        "🇭🇰 香港 HKBN 1",
        "🇯🇵 日本 DMIT",
        "🇯🇵 日本 Edge 1",
        "🇯🇵 日本 Edge 3",
        "🇯🇵 日本 Edge 4",
    ],
    "oixCloud-专线落地": [
        "[专线] 🇨🇳 台湾 CHT 2",
        "[专线] 🇭🇰 香港 HKBN 1",
        "[专线] 🇯🇵 日本 DMIT",
        "[专线] 🇯🇵 日本 Edge 1",
        "[专线] 🇯🇵 日本 Edge 3",
    ],
    "JMS": [
        "jms-c16s5",
    ],
}

# Nodes empirically verified to return HTTP 400 Bad Request (F5 BIG-IP ASM GeoIP)
# or HTTP 000 TCP/TLS reset against livingassistnet.rakuten-sonpo.co.jp.
RAKUTEN_F5_BLOCKED_NODES = {
    "🇯🇵 日本Y01 | IEPL",
    "🇯🇵 日本Y02 | IEPL",
    "🇯🇵AWS日本01 | 电信移动联通推荐",
    "🇯🇵AWS日本03 | 电信移动联通推荐",
    "🇯🇵AWS日本10 | 电信移动联通推荐",
    "自建-jp年付",
    "自建-jp年付-ipv6",
    "🇯🇵 日本 DMIT",
    "[专线] 🇯🇵 日本 DMIT",
    "🇯🇵 日本 Edge 3",
    "🇯🇵 日本 Edge 4",
    "[专线] 🇯🇵 日本 Edge 3",
    "🇨🇳 台湾 CHT 2",
    "[专线] 🇨🇳 台湾 CHT 2",
    "🇭🇰 香港 HKBN 1",
    "[专线] 🇭🇰 香港 HKBN 1",
    "🇸🇬AWS新加坡01 | 电信移动联通推荐",
    "🇺🇸美国01-0.1倍 | 电信联通移动推荐",
    "🚀WARP-Tokyo-BBR",
    "🚀WARP-Tokyo-Brutal",
    "🚀WARP-LAX-BBR",
    "🚀WARP-LAX-Brutal",
    "jms-c16s5",
}

AKAMAI_BLOCKED_NODES = {
    "🇯🇵 日本Y01 | IEPL",
    "🇯🇵 日本Y02 | IEPL",
    "🇯🇵日本东京02-0.1倍 | 电信联通推荐",
    "🇯🇵 日本 Edge 3",
    "🇯🇵 日本 Edge 4",
    "[专线] 🇯🇵 日本 Edge 3",
    "🇨🇳 台湾 CHT 2",
    "[专线] 🇨🇳 台湾 CHT 2",
    "🇭🇰 香港 HKBN 1",
    "[专线] 🇭🇰 香港 HKBN 1",
    "🇸🇬AWS新加坡01 | 电信移动联通推荐",
    "🇺🇸美国01-0.1倍 | 电信联通移动推荐",
    "🚀WARP-Tokyo-BBR",
    "🚀WARP-Tokyo-Brutal",
    "🚀WARP-LAX-BBR",
    "🚀WARP-LAX-Brutal",
}


def render_template(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        tmpl = f.read()
    placeholders = sorted(set(re.findall(r"\$\{([A-Z0-9_]+)\}", tmpl)))
    dummy = {}
    for k in placeholders:
        if k.startswith("SUB_"):
            dummy[k] = f"https://example.com/{k.lower()}.yaml"
        elif k.endswith("_IP"):
            dummy[k] = "198.51.100.1/32"
        elif k.endswith("_DOMAIN"):
            dummy[k] = "example.invalid"
        else:
            dummy[k] = "dummy-value"
    rendered = re.sub(r"\$\{([A-Z0-9_]+)\}", lambda m: dummy[m.group(1)], tmpl)
    return yaml.safe_load(rendered)


def match_first_tcp_rule(rules: list[str], host: str) -> str:
    host = host.lower()
    for raw in rules:
        parts = [p.strip() for p in raw.split(",")]
        kind = parts[0]
        if kind == "DOMAIN" and len(parts) >= 3:
            if host == parts[1].lower():
                return parts[2]
        elif kind == "DOMAIN-SUFFIX" and len(parts) >= 3:
            sfx = parts[1].lower()
            if host == sfx or host.endswith("." + sfx):
                return parts[2]
        elif kind == "DOMAIN-KEYWORD" and len(parts) >= 3:
            if parts[1].lower() in host:
                return parts[2]
        elif kind == "DOMAIN-REGEX" and re.search(parts[1], host, re.IGNORECASE):
            return parts[2]
        elif kind == "MATCH" and len(parts) >= 2:
            return parts[1]
    raise AssertionError(f"No rule matched {host}")


def resolve_group_leaf_nodes(cfg: dict, target: str, seen: set[str] | None = None) -> set[str]:
    if seen is None:
        seen = set()
    if target in seen:
        return set()
    seen.add(target)

    groups_by_name = {g["name"]: g for g in cfg.get("proxy-groups", [])}
    if target not in groups_by_name:
        return {target}

    grp = groups_by_name[target]
    leaves: set[str] = set()

    for sub in grp.get("proxies", []) or []:
        leaves |= resolve_group_leaf_nodes(cfg, sub, seen)

    providers = list(grp.get("use", []) or [])
    if grp.get("include-all-providers") or grp.get("include-all"):
        providers = list(PROVIDER_FIXTURES.keys())

    flt = grp.get("filter")
    rx = re.compile(flt) if flt else None
    for pname in providers:
        for node in PROVIDER_FIXTURES.get(pname, []):
            if rx is None or rx.search(node):
                leaves.add(node)
    return leaves


class ManualPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("train_router_tree", TRAINER_PATH)
        cls.trainer = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = cls.trainer
        spec.loader.exec_module(cls.trainer)

    def test_manual_policy_wins_across_repeated_training_runs(self):
        prefix = """rules:
  - DOMAIN,pinned.example,DIRECT
  # BEGIN AUTO-OPTIMIZED RULES (managed by scripts/train_router_tree.py)
"""
        suffix = """  # END AUTO-OPTIMIZED RULES
  - DOMAIN-SUFFIX,voice.example,Manual
  - DOMAIN-KEYWORD,private,Manual
  - DOMAIN-REGEX,^rtc[0-9]+\\.example$,Manual
  - MATCH,DIRECT
"""
        hosts = ["pinned.example", "api.voice.example", "private.example", "rtc1.example", "notvoice.example"]
        records = [
            {"domain": host, "optimal_group": "🗾JP-高速", "optimal_rtt_ms": 80, "tw_fail_rate": float(i == 2)}
            for i, host in enumerate(hosts)
        ]
        stats = {host: {"conns": 3, "bytes": 0} for host in hosts}
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "config.yaml.tmpl")
            with open(path, "w", encoding="utf-8") as f:
                f.write(prefix + "  - DOMAIN,api.voice.example,DIRECT\n" + suffix)
            for _ in range(2):
                self.trainer.apply_rules_to_template(path, records, set(hosts[:2]), stats)
                rules = render_template(path)["rules"]
                self.assertEqual(
                    [match_first_tcp_rule(rules, h) for h in hosts],
                    ["DIRECT", "Manual", "Manual", "Manual", "🗾JP-高速"],
                )
                self.assertEqual([r for r in rules if r.startswith("DOMAIN,")],
                                 ["DOMAIN,pinned.example,DIRECT", "DOMAIN,notvoice.example,🗾JP-高速"])

    def test_ambiguous_ownership_never_truncates_manual_rules(self):
        begin = "  # BEGIN AUTO-OPTIMIZED RULES (managed by scripts/train_router_tree.py)"
        end = "  # END AUTO-OPTIMIZED RULES"
        for markers in ([begin], [end, begin], [begin, begin, end], [begin, end, end]):
            with self.subTest(markers=markers), tempfile.TemporaryDirectory() as td:
                path = os.path.join(td, "config.yaml.tmpl")
                original = "rules:\n" + "\n  - DOMAIN,voice.example,DIRECT\n".join(markers) + "\n"
                with open(path, "w", encoding="utf-8") as f:
                    f.write(original)
                with self.assertRaises(ValueError):
                    self.trainer.apply_rules_to_template(path, [], set(), {})
                with open(path, encoding="utf-8") as f:
                    self.assertEqual(f.read(), original)


class SagawaRoutingPolicyTests(unittest.TestCase):
    def test_sagawa_domains_resolve_only_to_akamai_accepted_native_jp_nodes(self):
        cfg = render_template(TMPL_PATH)
        for host in (
            "k2k.sagawa-exp.co.jp",
            "www.sagawa-exp.co.jp",
            "www.e-service.sagawa-exp.co.jp",
            "tracking.sagawa-sgx.com",
        ):
            with self.subTest(host=host):
                group = match_first_tcp_rule(cfg["rules"], host)
                leaves = resolve_group_leaf_nodes(cfg, group)
                self.assertTrue(leaves, f"{host} -> {group} matched 0 candidate exit nodes")
                blocked = leaves & AKAMAI_BLOCKED_NODES
                self.assertEqual(
                    blocked,
                    set(),
                    f"{host} -> {group} exposes Akamai-403-blocked exit nodes: {sorted(blocked)}",
                )
                self.assertTrue(
                    {"🇯🇵AWS日本01 | 电信移动联通推荐", "自建-jp年付", "🇯🇵 日本 DMIT"}.issubset(leaves),
                    f"{host} -> {group} missing expected multi-provider native JP redundancy: {sorted(leaves)}",
                )

    def test_daily_cart_optimizer_does_not_override_sagawa_routing(self):
        spec = importlib.util.spec_from_file_location("train_router_tree", TRAINER_PATH)
        trainer = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = trainer
        spec.loader.exec_module(trainer)

        with tempfile.TemporaryDirectory() as td:
            tmp_tmpl = os.path.join(td, "config.yaml.tmpl")
            shutil.copy2(TMPL_PATH, tmp_tmpl)

            fake_records = [
                {
                    "domain": "k2k.sagawa-exp.co.jp",
                    "optimal_group": "🌊大流量0.1x",
                    "tree_prediction": "🌊大流量0.1x",
                    "optimal_rtt_ms": 120.0,
                    "tw_fail_rate": 1.0,
                }
            ]
            fake_live_stats = {"k2k.sagawa-exp.co.jp": {"conns": 40, "bytes": 5_000_000}}
            trainer.apply_rules_to_template(tmp_tmpl, fake_records, set(), fake_live_stats)

            cfg = render_template(tmp_tmpl)
            group = match_first_tcp_rule(cfg["rules"], "k2k.sagawa-exp.co.jp")
            leaves = resolve_group_leaf_nodes(cfg, group)
            self.assertEqual(leaves & AKAMAI_BLOCKED_NODES, set())


class PayPayRoutingPolicyTests(unittest.TestCase):
    def test_paypay_domains_resolve_only_to_native_jp_nodes(self):
        cfg = render_template(TMPL_PATH)
        for host in (
            "www.paypay.ne.jp",
            "app.paypay.ne.jp",
            "apigw.paypay.ne.jp",
            "apigw.sandbox.paypay.ne.jp",
            "www.paypay-corp.co.jp",
        ):
            with self.subTest(host=host):
                group = match_first_tcp_rule(cfg["rules"], host)
                self.assertEqual(group, "🗾JP-原生")
                leaves = resolve_group_leaf_nodes(cfg, group)
                self.assertTrue(leaves, f"{host} -> {group} matched 0 candidate exit nodes")
                non_jp = {n for n in leaves if "日本" not in n and not n.startswith("自建-jp")}
                self.assertEqual(non_jp, set(), f"{host} -> {group} can leave Japan: {sorted(non_jp)}")


class RakutenSonpoRoutingPolicyTests(unittest.TestCase):
    def test_rakuten_sonpo_and_sso_resolve_only_to_f5_accepted_jp_exits(self):
        cfg = render_template(TMPL_PATH)
        groups_by_name = {g["name"]: g for g in cfg.get("proxy-groups", [])}
        for host in (
            "livingassistnet.rakuten-sonpo.co.jp",
            "mypage.rakuten-sonpo.co.jp",
            "fire.rakuten-sonpo.co.jp",
            "login.account.rakuten.com",
            "grp01.id.rakuten.co.jp",
        ):
            with self.subTest(host=host):
                group = match_first_tcp_rule(cfg["rules"], host)
                leaves = resolve_group_leaf_nodes(cfg, group)
                self.assertTrue(leaves, f"{host} -> {group} matched 0 candidate exit nodes")
                blocked = leaves & RAKUTEN_F5_BLOCKED_NODES
                self.assertEqual(
                    blocked,
                    set(),
                    f"{host} -> {group} exposes F5-400/TLS-blocked exit nodes: {sorted(blocked)}",
                )
                self.assertTrue(
                    {
                        "[专线] 🇯🇵 日本 Edge 1",
                        "🇯🇵 日本 Edge 1",
                        "🇯🇵 日本Y06 | 下载专用 | x0.01",
                        "🇯🇵日本东京03-0.1倍 | 电信联通推荐",
                    }.issubset(leaves),
                    f"{host} -> {group} missing expected multi-provider JP redundancy: {sorted(leaves)}",
                )
                grp_cfg = groups_by_name[group]
                self.assertEqual(grp_cfg.get("expected-status"), 200)
                self.assertIn("livingassistnet.rakuten-sonpo.co.jp", grp_cfg.get("url", ""))

    def test_daily_cart_optimizer_does_not_override_rakuten_sonpo_routing(self):
        spec = importlib.util.spec_from_file_location("train_router_tree", TRAINER_PATH)
        trainer = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = trainer
        spec.loader.exec_module(trainer)

        with tempfile.TemporaryDirectory() as td:
            tmp_tmpl = os.path.join(td, "config.yaml.tmpl")
            shutil.copy2(TMPL_PATH, tmp_tmpl)

            fake_records = [
                {
                    "domain": "livingassistnet.rakuten-sonpo.co.jp",
                    "optimal_group": "🗾JP-高速",
                    "tree_prediction": "🗾JP-高速",
                    "optimal_rtt_ms": 205.0,
                    "tw_fail_rate": 0.0,
                }
            ]
            fake_live_stats = {"livingassistnet.rakuten-sonpo.co.jp": {"conns": 50, "bytes": 4_000_000}}
            trainer.apply_rules_to_template(tmp_tmpl, fake_records, set(), fake_live_stats)

            cfg = render_template(tmp_tmpl)
            group = match_first_tcp_rule(cfg["rules"], "livingassistnet.rakuten-sonpo.co.jp")
            leaves = resolve_group_leaf_nodes(cfg, group)
            self.assertEqual(leaves & RAKUTEN_F5_BLOCKED_NODES, set())


if __name__ == "__main__":
    unittest.main()
