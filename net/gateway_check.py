#!/usr/bin/env python3
"""Has someone poisoned THIS machine's ARP table?

Compares the gateway's MAC in this machine's own ARP table with the trusted MAC that
rogue_watch.py saved. This catches a forged ARP reply sent only to this machine, which a
network scan cannot see. It only reads: it sends no packets, changes nothing, needs no sudo.

Usage:  python3 net/gateway_check.py
        python3 net/gateway_check.py --gateway 10.99.0.1 --known net/lab/lab_known.json

Exit code: 0 = MAC matches, 1 = MISMATCH (alert), 2 = could not check (this is NOT an "ok").
"""
import argparse
import ipaddress
import json
import subprocess
import sys
from pathlib import Path

import rogue_watch as rw


def ip_json(*args):
    """Run `ip -j ...` and return its output as Python data."""
    result = subprocess.run(["ip", "-j", *args], capture_output=True, text=True, check=True)
    return json.loads(result.stdout or "[]")


def default_gateway():
    """The router this machine sends its internet traffic to, or None."""
    for route in ip_json("-4", "route", "show", "default"):
        if "gateway" in route:
            return route["gateway"]
    return None


def current_macs(gateway):
    """MAC(s) this machine believes own the gateway's IP right now (one per network card)."""
    return sorted({entry["lladdr"].lower() for entry in ip_json("-4", "neigh", "show")
                   if entry.get("dst") == gateway and "lladdr" in entry})


def trusted_mac(known, gateway):
    """The MAC rogue_watch.py trusts for the gateway's IP, or None."""
    address = ipaddress.ip_address(gateway)
    networks = {net for device in known["devices"].values() for net in device["networks"]}
    for network in sorted(networks):
        if address in ipaddress.ip_network(network):
            owner = rw.ip_owners(known["devices"], network).get(gateway)
            if owner:
                return owner
    return None


def judge(gateway, trusted, current):
    """Decide the result. Returns (exit code, message)."""
    if not trusted:
        return 2, f"[cannot check] no trusted MAC saved for {gateway}: run rogue_watch.py on this network first"
    if not current:
        return 2, f"[cannot check] {gateway} is not in the ARP table: ping it once, then try again"
    wrong = [mac for mac in current if mac != trusted]
    if wrong:
        return 1, (f"[ALERT] possible ARP poisoning of this machine: {gateway} should be {trusted}, "
                   f"but the ARP table says {', '.join(wrong)}")
    return 0, f"[ok] {gateway} -> {trusted} (matches the trusted MAC)"


def main():
    parser = argparse.ArgumentParser(description="Check this machine's ARP table for a forged gateway MAC")
    parser.add_argument("--gateway", help="gateway IP (default: read from the routing table)")
    parser.add_argument("--known", type=Path, help="trusted device list (default: net/known_devices.json)")
    args = parser.parse_args()

    if args.known:
        rw.KNOWN_DEVICES_FILE = args.known
    gateway = args.gateway or default_gateway()
    if not gateway:
        print("[cannot check] no default gateway found: use --gateway IP")
        return 2
    code, message = judge(gateway, trusted_mac(rw.load_known(), gateway), current_macs(gateway))
    print(message)
    return code


if __name__ == "__main__":
    sys.exit(main())
