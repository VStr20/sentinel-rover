#!/usr/bin/env bash
# Wire-capture experiment: is ROS 2 traffic readable on the network with security OFF,
# and unreadable with security ON?
#
# Run:  bash sros2/tests/wire_capture.sh
# It asks for your sudo password once (only tcpdump runs as root). Captures are saved in
# ~/sentinel_wire_capture/ (outside the repo, never committed). Delete them when you are done.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
set +u                                     # ROS's setup.bash reads variables it has not set yet
source "$HERE/sec.sh"                      # gives us: secure, insecure, and $N (the test node)
set -u

OUT="$HOME/sentinel_wire_capture"
mkdir -p "$OUT"
MARKER=1234.5678                           # a distinctive forward speed we can search for in the packets

# Two programs on one machine would normally talk through shared memory, which never touches
# the network. Force plain UDP so there is real traffic to record.
export FASTDDS_BUILTIN_TRANSPORTS=UDPv4

sudo -v || { echo "This needs sudo for tcpdump."; exit 1; }

run_case() {            # run_case <plain|secure>
  local mode=$1
  local pcap="$OUT/$mode.pcap" robot_log="$OUT/$mode.robot.log" sender_log="$OUT/$mode.sender.log"
  rm -f "$pcap" "$robot_log" "$sender_log"
  echo "=== recording case: $mode"

  # Record all UDP traffic for at most 25 s. -Z makes the file belong to you, not root.
  sudo timeout -s INT 25 tcpdump -i any -U -w "$pcap" -Z "$USER" udp 2>/dev/null &
  sleep 3                                   # give tcpdump time to start

  if [ "$mode" = secure ]; then
    ( secure /sentinel/robot;    python3 "$N" listen 0 14 motor_driver > "$robot_log"  2>&1 ) &
    sleep 4
    ( secure /sentinel/operator; python3 "$N" send "$MARKER" 6 operator > "$sender_log" 2>&1 )
  else
    ( insecure; python3 "$N" listen 0 14 motor_driver > "$robot_log"  2>&1 ) &
    sleep 4
    ( insecure; python3 "$N" send "$MARKER" 6 operator > "$sender_log" 2>&1 )
  fi
  wait                                      # wait for the robot and for tcpdump to finish
}

run_case plain
run_case secure

echo
echo "=== analysis"
python3 - "$OUT" "$MARKER" <<'EOF'
import struct, sys
out, marker = sys.argv[1], float(sys.argv[2])
needle = struct.pack("<d", marker)            # the 8 bytes a plain message would contain
res = {}
for name in ("plain", "secure"):
    data = open(f"{out}/{name}.pcap", "rb").read()
    robot = open(f"{out}/{name}.robot.log", errors="ignore").read()
    res[name] = dict(rtps=data.count(b"RTPS"), received=robot.count("RECEIVED"),
                     marker=data.count(needle), topic=data.count(b"cmd_vel"), size=len(data))
    r = res[name]
    print(f"{name:7} capture={r['size']:>8} bytes | RTPS packets={r['rtps']:>5} | robot received={r['received']:>3} "
          f"| marker bytes found={r['marker']:>3} | 'cmd_vel' text visible={r['topic']:>3}")
p, s = res["plain"], res["secure"]
print()
control_ok = p["rtps"] > 0 and p["received"] > 0 and p["marker"] > 0
print("CONTROL (security off: marker must be visible):", "OK" if control_ok else "FAILED - method cannot see plaintext, the result below means nothing")
secure_ok = s["rtps"] > 0 and s["received"] > 0 and s["marker"] == 0
print("SECURE  (traffic flowed, marker must be hidden):", "OK" if secure_ok else "NOT PROVEN - see the numbers above")
EOF
