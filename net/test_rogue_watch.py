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
macs_in_old = set(rw.migrate(old)["devices"])      # works whether the real file is old-format or already migrated
expect("migration keeps every device", set(known["devices"]) == macs_in_old,
       f"{len(known['devices'])} vs {len(macs_in_old)}")
nets = {n for d in known["devices"].values() for n in d["networks"]}
expect("migration records both networks", nets == {"192.168.0.0/24", "192.168.1.0/24"}, str(nets))
rw.save_known(known)
expect("save/load round-trip", rw.load_known() == known)

NET = "192.168.1.0/24"
router = ("192.168.1.1", rw.ip_owners(known["devices"], NET)["192.168.1.1"])   # read from the real list; no real MAC lives in this source file

# pick addresses no real device uses (a hard-coded .50 broke these tests once a real device got it)
used = set(rw.ip_owners(known["devices"], NET))
free_ips = [ip for ip in (f"192.168.1.{n}" for n in range(2, 255)) if ip not in used]

# 2. a known device on its own network: silent
out = run([router], known, NET)
expect("known device, same place: silent", out == [], str(out))

# 3. brand-new device: ALERT once, then silent
new = (free_ips[0], "aa:bb:cc:00:00:50")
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

# 5b. the real scan() must ask Scapy for EVERY answer, or the second one is dropped before check()
seen = {}
real_srp = rw.srp
def fake_srp(pkt, **kwargs):
    seen.update(kwargs)
    return [], []
rw.srp = fake_srp
rw.scan("10.0.0.0/30")
rw.srp = real_srp
expect("scan() keeps multiple answers (multi=True)", seen.get("multi") is True, str(seen))

# 6. DHCP move: known device gets a new IP -> info, not alert
mover = (free_ips[1], new[1])
out = run([mover], known, NET)
expect("address change is info, not alert", len(out) == 1 and out[0].startswith("[info]"), str(out))

# 7. a known device from the OLD network shows up here: info, not alert
old_mac = next(m for m, d in known["devices"].items() if "192.168.0.0/24" in d["networks"] and NET not in d["networks"])
out = run([(free_ips[2], old_mac)], known, NET)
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

# 9. --forget: removes the device, frees its IPs, reports honestly
router_mac = router[1]
msgs = rw.forget(known, [router_mac.upper()])
expect("forget removes the device (case-insensitive)", router_mac not in known["devices"] and msgs[0].startswith("[forgot]"), str(msgs))
expect("forget frees the IP it owned", "192.168.1.1" not in rw.ip_owners(known["devices"], NET))
out = run([evil], known, NET)
expect("after forgetting, a new owner is a new device, not a spoof", len(out) == 1 and "new device" in out[0], str(out))
msgs = rw.forget(known, ["00:00:00:00:00:00", "not-a-mac"])
expect("unknown MAC reported, nothing changed", msgs[0].startswith("[not found]"), str(msgs))
expect("invalid MAC rejected", msgs[1].startswith("[error]"), str(msgs))

# 10. the real list was only read: no device lost (timestamps may change if the live watcher is running)
expect("real known_devices.json: no device lost", macs_in_old <= set(rw.migrate(json.loads(real.read_text()))["devices"]))
print("\nRESULT:", "ALL PASS" if fails == 0 else f"{fails} FAILED")
sys.exit(1 if fails else 0)
