"""Offline tests for rogue_watch.py (fake scans, temp file, no root, never touches the real list).
Run:  python3 net/test_rogue_watch.py   (needs a net/known_devices.json for the migration test)"""
import contextlib, io, json, shutil, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rogue_watch as rw

tmp = Path(tempfile.mkdtemp())
rw.KNOWN_DEVICES_FILE = tmp / "known.json"        # never touch the real file

def run(current, known, net, baseline=False):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rw.check(current, known, net, baseline)
    return buf.getvalue().strip().splitlines()

fails = 0
def expect(name, cond, detail=""):
    global fails
    print(("PASS " if cond else "FAIL ") + name + (f"   {detail}" if detail and not cond else ""))
    fails += 0 if cond else 1

# 1. migration of the REAL current file (copy), nothing lost
real = HERE / "known_devices.json"
old = json.loads(real.read_text())
shutil.copy(real, rw.KNOWN_DEVICES_FILE)
known = rw.load_known()
macs_in_old = {m.lower() for m in old.values()}
expect("migration keeps every device", set(known["devices"]) == macs_in_old,
       f"{len(known['devices'])} vs {len(macs_in_old)}")
nets = {n for d in known["devices"].values() for n in d["networks"]}
expect("migration records both networks", nets == {"192.168.0.0/24", "192.168.1.0/24"}, str(nets))
rw.save_known(known)
expect("save/load round-trip", rw.load_known() == known)

NET = "192.168.1.0/24"
router = ("192.168.1.1", rw.ip_owners(known["devices"], NET)["192.168.1.1"])   # read from the real list; no real MAC lives in this source file

# 2. a known device on its own network: silent
out = run([router], known, NET)
expect("known device, same place: silent", out == [], str(out))

# 3. brand-new device: ALERT once, then silent
new = ("192.168.1.50", "aa:bb:cc:00:00:50")
out = run([new], known, NET)
expect("new device alerts", len(out) == 1 and "[ALERT] new device" in out[0], str(out))
out = run([new], known, NET)
expect("same device next scan: silent", out == [], str(out))

# 4. spoofing: someone else answers for the router's IP -> alert EVERY scan, owner never changes
evil = ("192.168.1.1", "de:ad:be:ef:00:01")
for i in (1, 2, 3):
    out = run([evil], known, NET)
    expect(f"spoof alert on scan {i}", len(out) == 1 and "possible ARP spoofing" in out[0] and "UNKNOWN" in out[0], str(out))
expect("trusted owner NOT overwritten", rw.ip_owners(known["devices"], NET)["192.168.1.1"] == router[1])
expect("attacker MAC not added as a device", evil[1] not in known["devices"])

# 5. both devices answer for the same IP in one scan: the impostor must be seen
out = run([router, evil], known, NET)
expect("duplicate IP: only the impostor alerts", len(out) == 1 and evil[1] in out[0], str(out))

# 6. DHCP move: known device gets a new IP -> info, not alert
mover = ("192.168.1.99", new[1])
out = run([mover], known, NET)
expect("address change is info, not alert", len(out) == 1 and out[0].startswith("[info]"), str(out))

# 7. a known device from the OLD network shows up here: info, not alert
old_mac = next(m for m, d in known["devices"].items() if "192.168.0.0/24" in d["networks"] and NET not in d["networks"])
out = run([("192.168.1.120", old_mac)], known, NET)
expect("known device on a new network: info", len(out) == 1 and out[0].startswith("[info]"), str(out))

# 8. baseline mode: new network, everything quietly trusted, no [ALERT]
fresh = {"version": 2, "devices": {}}
scan = [("10.0.0.1", "11:11:11:11:11:11"), ("10.0.0.2", "22:22:22:22:22:22")]
out = run(scan, fresh, "10.0.0.0/24", baseline=True)
expect("baseline: no alerts", all(l.startswith("[baseline]") for l in out) and len(out) == 2, str(out))
out = run(scan, fresh, "10.0.0.0/24")
expect("after baseline: silent", out == [], str(out))
out = run([("10.0.0.3", "33:33:33:33:33:33")], fresh, "10.0.0.0/24")
expect("after baseline: newcomer alerts", len(out) == 1 and "[ALERT] new device" in out[0], str(out))

# 9. the real file was not modified by any of this
expect("real known_devices.json untouched", json.loads(real.read_text()) == old)
print("\nRESULT:", "ALL PASS" if fails == 0 else f"{fails} FAILED")
sys.exit(1 if fails else 0)
