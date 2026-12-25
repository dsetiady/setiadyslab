#!/usr/bin/env python3
"""Adopt the DNS records the dashboard already created, so the first apply
imports them instead of failing with "record already exists".

Writes dns_record_imports.auto.tfvars.json (gitignored) mapping each hostname in
routes.yaml to "<zone_id>/<record_id>". Also prints the account and tunnel IDs
from the host's cloudflared unit, for terraform.tfvars.

Needs CLOUDFLARE_API_TOKEN with Zone:Read and DNS:Read.
Once the first apply has succeeded, delete the generated file.
"""
import base64
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dns_record_imports.auto.tfvars.json"
API = "https://api.cloudflare.com/client/v4"


def api(path, token, **params):
    url = f"{API}{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = json.load(resp)
    if not body.get("success"):
        sys.exit(f"Cloudflare API error on {path}: {body.get('errors')}")
    return body["result"]


def print_tunnel_ids():
    unit = subprocess.run(["systemctl", "cat", "cloudflared"], capture_output=True, text=True).stdout
    m = re.search(r"--token\s+(\S+)", unit)
    if not m:
        print("Couldn't find a tunnel token in the cloudflared unit; fill terraform.tfvars by hand.")
        return
    tok = m.group(1)
    data = json.loads(base64.b64decode(tok + "=" * (-len(tok) % 4)))
    # Only the IDs; the `s` field is the tunnel secret and is never printed.
    print(f'account_id = "{data["a"]}"')
    print(f'tunnel_id  = "{data["t"]}"\n')


def main():
    token = os.environ.get("CLOUDFLARE_API_TOKEN")
    if not token:
        sys.exit("Set CLOUDFLARE_API_TOKEN first.")

    print_tunnel_ids()

    spec = yaml.safe_load((ROOT / "routes.yaml").read_text())
    zone_ids = {}
    for name in spec["zones"]:
        zones = api("/zones", token, name=name)
        if not zones:
            sys.exit(f"Zone {name} not found, or the token can't read it.")
        zone_ids[name] = zones[0]["id"]

    imports, missing = {}, []
    for route in spec["routes"]:
        host = route["hostname"]
        zone = next(z for z in spec["zones"] if host == z or host.endswith("." + z))
        records = [r for r in api(f"/zones/{zone_ids[zone]}/dns_records", token, name=host)
                   if r["type"] in ("CNAME", "A", "AAAA")]
        if not records:
            missing.append(host)
        elif len(records) > 1:
            sys.exit(f"{host} has {len(records)} A/AAAA/CNAME records; clean it up in the dashboard first.")
        else:
            imports[host] = f"{zone_ids[zone]}/{records[0]['id']}"
            print(f"import  {host:36} {records[0]['type']:5} -> {records[0]['content']}")

    for host in missing:
        print(f"create  {host:36} (no existing record)")

    OUT.write_text(json.dumps({"dns_record_imports": imports}, indent=2) + "\n")
    print(f"\nWrote {len(imports)} imports to {OUT.name}")


if __name__ == "__main__":
    main()
