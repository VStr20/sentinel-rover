#!/usr/bin/env python3
"""ARP-lab monitor: runs the REAL scan() and check() functions from rogue_watch.py
against the isolated lab network (10.99.0.0/24), using a throwaway known-devices
file. The real net/known_devices.json is never opened or touched.

Run this inside the monitor namespace, from the repo root:
  sudo ip netns exec mon python3 net/lab/monitor.py

First run is the baseline (trusts gw and victim quietly).
Run it again after an attack to see what, if anything, it reports.
To reset the lab's memory and start over: rm net/lab/lab_known.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # so "import rogue_watch" works
import rogue_watch as rw

LAB_NETWORK = "10.99.0.0/24"
LAB_KNOWN_FILE = Path(__file__).parent / "lab_known.json"


def load():
    if LAB_KNOWN_FILE.exists():
        return rw.migrate(json.loads(LAB_KNOWN_FILE.read_text()))
    return {"version": rw.FORMAT_VERSION, "devices": {}}


def save(known):
    LAB_KNOWN_FILE.write_text(json.dumps(known, indent=2))


def main():
    known = load()
    baseline = not known["devices"]
    current = rw.scan(LAB_NETWORK)
    print(f"scan found {len(current)} device(s) answering: {current}")
    known = rw.check(current, known, LAB_NETWORK, baseline)
    save(known)


if __name__ == "__main__":
    main()
