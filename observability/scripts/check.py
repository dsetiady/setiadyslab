#!/usr/bin/env python3
"""Check that the observability files are complete and agree with the stacks.

  ./observability/scripts/check.py         report problems, exit 1 if there are any
  ./observability/scripts/check.py --fix   also update the config names (see below)

Checks:
  configs    - the hash in each Swarm config name matches its file. Swarm cannot
               change a config, so a changed file needs a new name.
  inventory  - prometheus/inventory.yaml lists exactly the services in the stacks.
  pages      - every hostname in cloudflare/routes.yaml has an uptime check, and
               pages with `access: true` are checked for the login.
  dashboards - valid JSON, unique uid; every alert links to one that exists.

Needs PyYAML, like cloudflare/scripts/check-routes.py.
"""
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import yaml

ROOT = Path(__file__).resolve().parents[2]
OBS = ROOT / "observability"
STACK = ROOT / "docker-compose.observability.yaml"

# Allowed to stop, or run once per deploy. Keep in step with inventory.yaml.
OPTIONAL = {"matajaga-site-connector", "matajaga-staging-ollama-init", "matajaga-staging-storage-init"}
# Standalone containers that no compose file in this repo describes.
STANDALONE = {"beszel-agent", "glances"}
# No web page to open.
NO_PAGE = {"ssh.setiady.com"}

problems = []


def check_configs(fix):
    text = STACK.read_text()

    def renamed(match):
        key, old, path = match["key"], match["hash"], match["path"]
        new = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:8]
        if new != old and not fix:
            problems.append(f"configs: {path} changed; run with --fix")
        return match[0].replace(f"_{old}\n", f"_{new}\n") if fix else match[0]

    pattern = r"    name: observability_(?P<key>\w+)_(?P<hash>[0-9a-f]{8})\n    file: \./(?P<path>\S+)\n"
    updated = re.sub(pattern, renamed, text)
    if updated != text:
        STACK.write_text(updated)
        print("Updated the config names in", STACK.name)

    used = set(re.findall(r"file: \./(\S+)", text))
    files = {str(p.relative_to(ROOT)) for p in OBS.rglob("*") if p.suffix in (".yaml", ".json")}
    for path in sorted(files - used):
        problems.append(f"configs: {path} is not used in {STACK.name}")


def check_inventory():
    rules = yaml.safe_load((OBS / "prometheus/inventory.yaml").read_text())["groups"][0]["rules"]
    expected = {r["labels"]["service"] for r in rules}
    actual = set()
    for path in [*ROOT.glob("docker-compose.*.yaml"), ROOT / "portainer-agent-stack.yml"]:
        actual |= set(yaml.safe_load(path.read_text())["services"])
    for name in sorted(actual - expected - OPTIONAL):
        problems.append(f"inventory: {name} is in a stack but not in inventory.yaml")
    for name in sorted(expected - actual - STANDALONE):
        problems.append(f"inventory: {name} is in inventory.yaml but in no stack")


def check_pages():
    jobs = {j["job_name"]: j for j in yaml.safe_load((OBS / "prometheus/prometheus.yaml").read_text())["scrape_configs"]}
    hosts = {
        name: {urlparse(t).hostname for s in jobs[name]["static_configs"] for t in s["targets"]}
        for name in ("public", "access")
    }
    routes = yaml.safe_load((ROOT / "cloudflare/routes.yaml").read_text())["routes"]
    for route in routes:
        if route["hostname"] in NO_PAGE:
            continue
        job = "access" if route.get("access") else "public"
        if route["hostname"] not in hosts[job]:
            problems.append(f"pages: {route['hostname']} is missing from the '{job}' job in prometheus.yaml")
    for host in sorted((hosts["public"] | hosts["access"]) - {r["hostname"] for r in routes}):
        problems.append(f"pages: {host} is checked but not in routes.yaml")


def check_dashboards():
    uids = [json.loads(p.read_text())["uid"] for p in (OBS / "grafana/dashboards").glob("*.json")]
    if len(uids) != len(set(uids)):
        problems.append("dashboards: two dashboards share a uid")
    seen = set()
    for path in (OBS / "grafana/alerting").glob("rules-*.yaml"):
        for group in yaml.safe_load(path.read_text())["groups"]:
            for rule in group["rules"]:
                if rule["uid"] in seen:
                    problems.append(f"dashboards: alert uid {rule['uid']} is used twice")
                seen.add(rule["uid"])
                if rule["annotations"]["dashboard"].rsplit("/", 1)[-1] not in uids:
                    problems.append(f"dashboards: alert {rule['uid']} links to a dashboard that does not exist")


check_configs("--fix" in sys.argv)
check_inventory()
check_pages()
check_dashboards()
for p in problems:
    print("PROBLEM", p)
if problems:
    sys.exit(1)
print("OK")
