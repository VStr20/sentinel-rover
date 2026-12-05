import sys
from scapy.all import ARP, Ether, srp

subnet = sys.argv[1]                       # e.g. 192.168.1.0/24
pkt = Ether(dst="ff:ff:ff:ff:ff:ff") / ARP(pdst=subnet)
answered, _ = srp(pkt, timeout=2, verbose=False)

print(f"{'IP':<16} MAC")
for _, reply in answered:
    print(f"{reply.psrc:<16} {reply.hwsrc}")
