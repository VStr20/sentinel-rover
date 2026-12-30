"""Rogue-device watcher: scans the LAN with ARP and alerts on new or suspicious devices.

Usage:  sudo python3 rogue_watch.py <subnet> [--baseline]
  e.g.  sudo python3 rogue_watch.py 192.168.1.0/24 --baseline

Devices are remembered by MAC address in known_devices.json, together with the
network(s) they were seen on, so the same list works when you switch networks.
"""
import argparse
import ipaddress
import json
import time
from pathlib import Path
from scapy.all import ARP, Ether, srp

KNOWN_DEVICES_FILE = Path(__file__).parent / "known_devices.json"
SCAN_INTERVAL_SECONDS = 30
FORMAT_VERSION = 2


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def scan(subnet):
    """ARP-scan the subnet. Returns a list of (ip, mac) pairs, one per reply.
    (A list, not a dict: if two devices claim the same IP we must see BOTH.)"""
    pkt = Ether(dst="ff:ff:ff:ff:ff:ff") / ARP(pdst=subnet)
    answered, _ = srp(pkt, timeout=2, verbose=False)
    return sorted({(reply.psrc, reply.hwsrc.lower()) for _, reply in answered})


def migrate(raw):
    """Turn the old file format {ip: mac} into the new one, keyed by MAC."""
    if raw.get("version") == FORMAT_VERSION:
        return raw
    devices = {}
    for ip, mac in raw.items():
        network = str(ipaddress.ip_network(f"{ip}/24", strict=False))  # old format had no network: assume /24
        device = devices.setdefault(mac.lower(), {"first_seen": "migrated", "networks": {}})
        device["networks"][network] = {"ip": ip, "last_seen": "migrated"}
    return {"version": FORMAT_VERSION, "devices": devices}


def load_known():
    if KNOWN_DEVICES_FILE.exists():
        return migrate(json.loads(KNOWN_DEVICES_FILE.read_text()))
    return {"version": FORMAT_VERSION, "devices": {}}


def save_known(known):
    """Write to a temp file, then rename, so a crash can never leave a half-written baseline."""
    tmp = KNOWN_DEVICES_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(known, indent=2))
    tmp.replace(KNOWN_DEVICES_FILE)


def ip_owners(devices, network):
    """Who is the trusted owner of each IP on this network? {ip: mac}"""
    return {
        entry["ip"]: mac
        for mac, device in devices.items()
        for net, entry in device["networks"].items()
        if net == network
    }


def check(current, known, network, baseline=False):
    """Compare one scan against the saved list, print alerts, update the list."""
    devices = known["devices"]
    owners = ip_owners(devices, network)   # taken BEFORE this scan changes anything

    for ip, mac in current:
        owner = owners.get(ip)

        # Spoofing signal: this IP has a trusted owner, and someone else is answering for it.
        # We alert on EVERY scan while it lasts, and never hand the IP to the newcomer.
        if owner is not None and owner != mac:
            who = "a known device" if mac in devices else "an UNKNOWN device"
            print(f"[ALERT] possible ARP spoofing on {network}: {ip} belongs to {owner}, "
                  f"but {mac} ({who}) is answering for it")
            continue

        if mac not in devices:
            label = "[baseline]" if baseline else "[ALERT] new device:"
            print(f"{label} {ip} -> {mac}")
            devices[mac] = {"first_seen": now(), "networks": {}}
        elif network not in devices[mac]["networks"]:
            print(f"[info] known device {mac} seen on a new network {network} at {ip}")
        elif devices[mac]["networks"][network]["ip"] != ip:
            old_ip = devices[mac]["networks"][network]["ip"]
            print(f"[info] {mac} changed address on {network}: {old_ip} -> {ip}")

        devices[mac]["networks"][network] = {"ip": ip, "last_seen": now()}

    return known


def main():
    parser = argparse.ArgumentParser(description="ARP rogue-device watcher")
    parser.add_argument("subnet", help="subnet to scan, e.g. 192.168.1.0/24")
    parser.add_argument("--baseline", action="store_true",
                        help="trust every device seen in the FIRST scan (quietly), then alert normally")
    args = parser.parse_args()

    network = str(ipaddress.ip_network(args.subnet, strict=False))
    known = load_known()
    baseline = args.baseline or not known["devices"]   # an empty list is always a baseline run
    if baseline:
        print(f"[baseline mode] first scan of {network} will be trusted without alerts")

    while True:
        current = scan(network)
        known = check(current, known, network, baseline)
        save_known(known)
        baseline = False                                # only the first scan is a baseline
        time.sleep(SCAN_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
