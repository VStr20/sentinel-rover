import sys
import time
import json
from pathlib import Path
from scapy.all import ARP, Ether, srp

KNOWN_DEVICES_FILE = Path(__file__).parent / "known_devices.json"
SCAN_INTERVAL_SECONDS = 30


def scan(subnet):
    pkt = Ether(dst="ff:ff:ff:ff:ff:ff") / ARP(pdst=subnet)
    answered, _ = srp(pkt, timeout=2, verbose=False)
    return {reply.psrc: reply.hwsrc for _, reply in answered}


def load_known():
    if KNOWN_DEVICES_FILE.exists():
        return json.loads(KNOWN_DEVICES_FILE.read_text())
    return {}


def save_known(devices):
    KNOWN_DEVICES_FILE.write_text(json.dumps(devices, indent=2))


def check(current, known):
    first_run = not known

    for ip, mac in current.items():
        if ip not in known:
            if first_run:
                print(f"[baseline] {ip} -> {mac}")
            else:
                print(f"[ALERT] new device: {ip} -> {mac}")
        elif known[ip] != mac:
            print(f"[ALERT] possible ARP spoofing: {ip} was {known[ip]}, now {mac}")
        known[ip] = mac

    return known


def main():
    if len(sys.argv) != 2:
        print(f"usage: python3 {sys.argv[0]} <subnet, e.g. 192.168.1.0/24>")
        sys.exit(1)

    subnet = sys.argv[1]
    known = load_known()

    while True:
        current = scan(subnet)
        known = check(current, known)
        save_known(known)
        time.sleep(SCAN_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
