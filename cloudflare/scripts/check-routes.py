#!/usr/bin/env python3
"""End-to-end check of every route in routes.yaml, without an API token.

For each hostname:
  tunnel  - does the config cloudflared is actually running match routes.yaml?
            (read from the last "Updated to new configuration" journal line)
  origin  - does the service answer on the host where cloudflared dials it?
  public  - does https://<hostname> work from the internet side? Access-protected
            routes must redirect to the Access login, everything else must not 5xx.

Exits non-zero if anything fails. Run on the NUC: ./scripts/check-routes.py
"""
import json
import socket
import ssl
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

import yaml

ROOT = Path(__file__).resolve().parent.parent
TIMEOUT = 8

GREEN, RED, YELLOW, RESET = "\033[32m", "\033[31m", "\033[33m", "\033[0m"
if not sys.stdout.isatty():
    GREEN = RED = YELLOW = RESET = ""


def live_ingress():
    """hostname -> service from the config the connector last received, or None."""
    log = subprocess.run(
        ["journalctl", "-u", "cloudflared", "--no-pager", "-o", "cat", "--grep", "Updated to new configuration"],
        capture_output=True, text=True,
    ).stdout.strip().splitlines()
    if not log:
        return None
    raw = log[-1].split("config=", 1)[1]
    cfg, _ = json.JSONDecoder().raw_decode(raw)
    if isinstance(cfg, str):
        cfg = json.loads(cfg)
    return {r["hostname"]: r["service"] for r in cfg.get("ingress", []) if "hostname" in r}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(url, verify=True):
    """(status, location) or (None, error)."""
    ctx = ssl.create_default_context()
    if not verify:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    opener = urllib.request.build_opener(NoRedirect, urllib.request.HTTPSHandler(context=ctx))
    req = urllib.request.Request(url, headers={"User-Agent": "setiadyslab-check-routes"})
    try:
        with opener.open(req, timeout=TIMEOUT) as resp:
            return resp.status, resp.headers.get("Location", "")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location", "")
    except Exception as e:  # noqa: BLE001 - any failure to connect is the answer
        return None, type(e).__name__


def check_origin(route):
    svc = urlparse(route["service"])
    if svc.scheme in ("http", "https"):
        status, err = fetch(route["service"] + "/", verify=not route.get("no_tls_verify"))
        return (True, f"HTTP {status}") if status else (False, err)
    try:
        socket.create_connection((svc.hostname, svc.port), timeout=TIMEOUT).close()
        return True, "TCP open"
    except OSError as e:
        return False, type(e).__name__


def check_public(route):
    status, loc = fetch(f"https://{route['hostname']}/")
    if status is None:
        return False, loc
    behind_access = status in (302, 303) and "cloudflareaccess.com" in loc
    if route.get("access"):
        return (True, "Access login") if behind_access else (False, f"HTTP {status}, NOT behind Access")
    if status >= 500:
        return False, f"HTTP {status}"
    return True, f"HTTP {status}" + (" (Access login)" if behind_access else "")


def main():
    spec = yaml.safe_load((ROOT / "routes.yaml").read_text())
    live = live_ingress()
    failures = 0

    def cell(ok, text):
        color = GREEN if ok else (YELLOW if ok is None else RED)
        text = text if len(text) < 30 else text[:27] + "..."
        return f"{color}{text:<31}{RESET}"

    print(f"{'HOSTNAME':<34}{'TUNNEL':<31}{'ORIGIN':<31}PUBLIC")
    for route in spec["routes"]:
        host = route["hostname"]
        if live is None:
            tunnel = (None, "no config in journal")
        elif host not in live:
            tunnel = (False, "not in live config")
        elif live[host] != route["service"]:
            tunnel = (None, f"live: {live[host]}")
        else:
            tunnel = (True, "matches")
        origin, public = check_origin(route), check_public(route)
        failures += sum(1 for ok, _ in (tunnel, origin, public) if ok is False)
        print(f"{host:<34}{cell(*tunnel)}{cell(*origin)}{cell(*public)}")

    extra = sorted(set(live or {}) - {r["hostname"] for r in spec["routes"]})
    for host in extra:
        failures += 1
        print(f"{RED}{host:<34}live only; not in routes.yaml (removed on next apply){RESET}")

    print(f"\n{failures} failure(s)" if failures else "\nAll routes OK")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
