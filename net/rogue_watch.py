"""Rogue-device watcher: scans the LAN with ARP and alerts on new or suspicious devices.

Usage:  sudo python3 rogue_watch.py <subnet> [--baseline]
  e.g.  sudo python3 rogue_watch.py 192.168.1.0/24 --baseline
        python3 rogue_watch.py --forget aa:bb:cc:dd:ee:ff     (stop the watcher first)

Devices are remembered by MAC address in known_devices.json, together with the
network(s) they were seen on, so the same list works when you switch networks.
"""
import argparse
import ipaddress
import json
import re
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
    # multi=True: keep EVERY answer. By default Scapy keeps only the first answer per question,
    # which hid an impostor answering for the router's IP (found in the ARP lab).
    answered, _ = srp(pkt, timeout=2, verbose=False, multi=True)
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


def forget(known, macs):
    """Remove devices from the trusted list. Returns one message per MAC.
    Forgetting a device also frees the IPs it owned, so a different device can take them without a spoofing alert."""
    messages = []
    for mac in macs:
        mac = mac.lower()
        if not re.fullmatch(r"([0-9a-f]{2}:){5}[0-9a-f]{2}", mac):
            messages.append(f"[error] '{mac}' is not a valid MAC address (expected aa:bb:cc:dd:ee:ff)")
        elif mac not in known["devices"]:
            messages.append(f"[not found] {mac} is not in the list; nothing changed")
        else:
            seen = known["devices"].pop(mac)["networks"]
            places = ", ".join(f"{entry['ip']} on {net}" for net, entry in seen.items()) or "no network"
            messages.append(f"[forgot] {mac} (was {places})")
    return messages


def main():
    parser = argparse.ArgumentParser(description="ARP rogue-device watcher")
    parser.add_argument("subnet", nargs="?", help="subnet to scan, e.g. 192.168.1.0/24")
    parser.add_argument("--baseline", action="store_true",
                        help="trust every device seen in the FIRST scan (quietly), then alert normally")
    parser.add_argument("--forget", nargs="+", metavar="MAC",
                        help="remove device(s) from the trusted list and exit (stop the watcher first)")
    args = parser.parse_args()

    if args.forget:
        if args.subnet or args.baseline:
            parser.error("--forget cannot be combined with scanning; run it on its own")
        known = load_known()
        for line in forget(known, args.forget):
            print(line)
        save_known(known)
        print("Saved. If the watcher was running, stop it BEFORE using --forget: it keeps its own copy "
              "of the list in memory and would write the forgotten device back on its next scan.")
        return
    if not args.subnet:
        parser.error("a subnet is required (e.g. 192.168.1.0/24), or use --forget MAC")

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
