import asyncio, json, os
from datetime import datetime
from bleak import BleakScanner

DB = "known_bt.json"
known = json.load(open(DB)) if os.path.exists(DB) else {}
first_run = not known

async def main():
    global first_run
    while True:
        found = await BleakScanner.discover(timeout=8, return_adv=True)
        now = datetime.now().strftime("%H:%M:%S")
        for addr, (dev, adv) in found.items():
            if addr not in known:
                tag = "baseline" if first_run else "ALERT new BLE device"
                print(f"[{now}] {tag}: {addr} name={dev.name} rssi={adv.rssi}")
                known[addr] = {"name": dev.name, "first_seen": now}
        first_run = False
        json.dump(known, open(DB, "w"), indent=2)
        await asyncio.sleep(10)

asyncio.run(main())
