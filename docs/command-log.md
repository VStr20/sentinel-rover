# SENTINEL Command Log: security track, Builds 1-29

What was run, what was seen, what broke, and how it was fixed. For the theory and full story of a build, see the same build number in `docs/plan.md`.

**How to read this**
- Commands come from the lab notes, the scripts in this repo and the session record. Where the exact command was never recorded, it says so.
- `<...>` is a placeholder. Passwords, keys and real device addresses are never written here.
- Attack steps are described, not given as commands: the tool, the setup and the result are what matter for the defence.
- Everything was done on my own PC, my own Mac and my own home network.
- IP addresses changed during the project: the PC was `192.168.0.46`, then `192.168.1.17` from 2026-12-30.

---

## Builds 1-4: sockets and threads
Code: `net/tcp_server.py`, `tcp_client.py`, `udp_receiver.py`, `udp_sender.py`, `tcp_server_threaded.py`.
Terminal output was not recorded. Build 3 (Wireshark) was skipped.

**Seen:** TCP notices when nobody is listening; UDP sends anyway, with no error.

## Builds 5, 6, 15: ARP scanner and rogue-device watcher
```
sudo python3 net/arp_scan.py
sudo python3 net/rogue_watch.py 192.168.0.0/24
```
| Bug | Cause | Fix |
|---|---|---|
| `rogue_watch.py` was missing although marked done | "done" was assumed | wrote it |
| Watcher trusted an attacker after one alert | it overwrote the saved MAC | redesigned in Build 25 |

## Builds 8-9: TLS and mutual TLS
Code: `net/tls_server.py`, `tls_client.py`, `mtls_server.py`, `mtls_client.py`.

| Bug | Cause | Fix |
|---|---|---|
| Python 3.14 rejected the certificates | the CA had no `keyCertSign`; the others had no SAN or usage fields | re-issued with the right extensions |
| Client could not load the CA file | typo `ca.rst` | `ca.crt` |

## Build 7: Bluetooth watcher
Parked. `net/bt_watch.py` exists, but no run was ever recorded.

## Build 10: threat model
No commands. Result: `docs/threat-model.md`, updated after each build.

## Build 11: what does my PC expose?
```
nmap -sT -p- 192.168.0.46            # full connections, run on the PC
sudo nmap -sS -p- 192.168.0.46       # half-open scan, run on the PC
nmap -sV -p22 192.168.0.46           # version check, run on the Mac
sudo ufw status
```
**Seen:** only port 22 (OpenSSH 10.2p1) open. The first scan took 1.65 s and showed the rest closed; the second took 104 s and showed them "filtered".
**Wrong guess:** I blamed `ufw`, but it was inactive. The cause is still unknown.

## Builds 12-13: SSH password attack and hardening
**Attack:** Hydra, from the Mac, against a throwaway account on my PC. It found the password in 7 s.
**Watching it from the server:**
```
journalctl -u ssh -f
```
**Seen:** many `Failed password` lines, one `Accepted password`, then an automatic slow-down from OpenSSH.

**Hardening:** in `/etc/ssh/sshd_config`, set `PasswordAuthentication no`, `KbdInteractiveAuthentication no`, `PermitRootLogin no`. Then:
```
sudo systemctl restart ssh
sudo ufw allow OpenSSH && sudo ufw enable
sudo apt install fail2ban
sudo sshd -T | grep -i passwordauthentication     # the settings really in use
sudo sshd -T | grep -i kbdint
sudo fail2ban-client status sshd
sudo userdel -r sentinel-test                     # remove the throwaway account
```
| Bug | Cause | Fix |
|---|---|---|
| The attack still worked right after hardening | most likely it ran before the restart took effect | checked with `sshd -T`, attacked again |

**Final result:** Hydra reports that the server "does not support password authentication".

## Build 14: Suricata intrusion detection
```
sudo apt install suricata
sudo suricata-update
sudo systemctl enable --now suricata
sudo suricata -T -c /etc/suricata/suricata.yaml   # checks the config only (flags as usually written; not recorded exactly)
sudo systemctl restart suricata
```
Rule in `/var/lib/suricata/rules/local.rules`:
```
alert tcp any any -> $HOME_NET any (msg:"POSSIBLE PORT SCAN detected"; flags:S; detection_filter: track by_src, count 20, seconds 10; sid:1000001; rev:1;)
```
Test, from the Mac: `nmap -Pn -sT -T4 -p1-1000 192.168.0.46`

| Bug | Cause | Fix |
|---|---|---|
| Default rules (53,718) ignored a port scan | they look for known threats, not scanning | the custom rule above |
| The custom rule stayed silent although `-T` passed | `-T` is a separate process; the running service had started before the file was right | restarted, then read `/var/log/suricata/suricata.log` |

**Result:** `POSSIBLE PORT SCAN detected` in `fast.log`.

## Build 16: MQTT broker security
Settings: no anonymous access, a password file, TLS on port 8883, and per-topic rules. The exact `mosquitto_passwd` commands were not recorded.
```
sudo cp ca.crt mosquitto.crt mosquitto.key /etc/mosquitto/certs/       # from inside certs/
sudo chown mosquitto:mosquitto /etc/mosquitto/certs/*
sudo chmod 640 /etc/mosquitto/certs/mosquitto.key
sudo chmod 644 /etc/mosquitto/certs/ca.crt /etc/mosquitto/certs/mosquitto.crt
sudo systemctl restart mosquitto
sudo tail -15 /var/log/mosquitto/mosquitto.log
```
| Bug | Cause | Fix |
|---|---|---|
| Broker would not start | password file readable by root only | owner `mosquitto`, mode `640` |
| TLS failed | the broker cannot enter `/home` | copied certificates to `/etc/mosquitto/certs/` |
| Old tests could not connect | TLS on 8883 had replaced plain 1883 | `-p 8883 --cafile certs/ca.crt` |

## Build 17: private keys found in the public repo
**Found with** `git ls-files`. Whoever has the CA key can create certificates we would trust, so everything was replaced.
```
git rm --cached <each key and certificate>
openssl req -x509 -newkey rsa:3072 -nodes -keyout ca.key -out ca.crt -days 365 -subj "/CN=Sentinel Lab CA 2" ...
openssl req -newkey rsa:2048 -nodes -keyout <name>.key -out <name>.csr -subj "/CN=<name>"
openssl x509 -req -in <name>.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out <name>.crt -days 180 -extfile <name>.ext
```
(`...` stands for the CA extension options: `CA:TRUE,pathlen:0`, `keyCertSign`, `cRLSign`.)

| Client presents | Result |
|---|---|
| New certificate | accepted |
| No certificate | `certificate required` |
| Certificate from a foreign CA | `unknown ca` |
| Old leaked certificate | `unknown ca` |

| Bug | Cause | Fix |
|---|---|---|
| Every test said "Connection refused" | an unset `$TMPDIR`, so the server never started | re-ran; a refused connection is not a TLS result |

## Build 17b: remove the keys from git history
```
git filter-branch --index-filter 'git rm -r --cached --ignore-unmatch <key paths>' --prune-empty -- --all
git reflog expire --expire=now --all
git gc --prune=now
git push --force-with-lease=main:<old-sha>
```
| Bug | Cause | Fix |
|---|---|---|
| Keys still found after the rewrite | `refs/original` and the reflog kept the old commits | deleted both, then `git gc` |

**Result:** a fresh clone has no keys.

## Build 18: install ROS 2
```
sudo dpkg -i /tmp/ros2-apt-source.deb
sudo apt update
sudo apt install -y ros-lyrical-ros-base ros-lyrical-demo-nodes-py ros-lyrical-sros2 ros-lyrical-teleop-twist-keyboard ros-dev-tools
source /opt/ros/lyrical/setup.bash
ros2 run demo_nodes_py talker        # terminal 1
ros2 run demo_nodes_py listener      # terminal 2
```
| Bug | Cause | Fix |
|---|---|---|
| The planned version (Jazzy) does not fit | it supports Ubuntu 24.04; this PC runs 26.04 | installed Lyrical |

## Build 19: `/cmd_vel` hijack
**Setup:** a stand-in robot listening with `ros2 topic echo /cmd_vel`, a legitimate operator sending once a second, and a second program with no credentials sending ten times a second.
**Seen:** the robot received 8 legitimate and 28 rogue messages. ROS 2 has no login by default.

## Builds 20-21: SROS2 badges and permissions
```
ros2 security create_keystore sros2_keystore
ros2 security create_enclave sros2_keystore /sentinel/robot          # also /sentinel/operator, /sentinel/camera
ros2 security create_permission sros2_keystore /sentinel/robot sros2/policies/robot.policy.xml    # one per badge
```
Running a test:
```
source sros2/tests/sec.sh
robot_listen 14 /tmp/robot.log
( secure /sentinel/operator; python3 "$N" send 0.5 6 operator )
grep -c RECEIVED /tmp/robot.log
```
| Test | Result |
|---|---|
| Operator badge drives the robot | works, 12 received |
| Program with no badge | ignored, 0 received |
| Robot badge tries to drive | refused: `rt/cmd_vel topic not found in allow rule` |
| Camera badge tries to drive | refused, same error |

| Bug | Cause | Fix |
|---|---|---|
| Old open permissions stayed after "applying" new ones | empty XML elements made the tool reject the file | removed them, then read the result back |
| "0 received" meant nothing | the attacker never started (invalid `--no-daemon` option) | made the sender print proof that it ran |
| Test 3 passed for the wrong reason | the node name did not match, so it crashed early | added a node-name argument |
| Nodes refused to start | each needs `rosout`, `parameter_events` and its own helper service | allowed only those three |

## Builds 22-23b: replay and testing my own claims
```
ros2 security create_keystore ~/sros2_practice
ros2 security create_enclave ~/sros2_practice /practice/robot
openssl x509 -in ~/sros2_practice/enclaves/practice/robot/cert.pem -noout -subject -issuer
ros2 security create_permission ~/sros2_practice /practice/robot ~/practice_robot.policy.xml
```
**Seen**
- `Enforce` with a missing badge refuses to start. `Permissive` runs with no security and does not stop.
- Permissions belong to the badge, not the node name.

| Bug | Cause | Fix |
|---|---|---|
| `policy file does not exist` | the file was shown but never created | created it |
| The camera badge could not publish images | a hidden topic, `camera/image_raw/_buf_cpu`, was missing | added it to the policy |

## Build 23: self-check
No commands. Seven questions on the ROS part: 2 of 7 fully correct. Answers and corrections are in `docs/plan.md`.

## Build 24: new network, new broker certificate
```
ip -br addr
openssl req -newkey rsa:2048 -nodes -keyout mosquitto.key -out mosquitto.csr -subj "/CN=sentinel-broker"
openssl x509 -req -in mosquitto.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out mosquitto.crt -days 180 -extfile mosquitto_ext.cnf
openssl verify -CAfile certs/ca.crt certs/mosquitto.crt
openssl s_client -connect 192.168.1.17:8883 -CAfile certs/ca.crt -verify_ip 192.168.1.17
```
It was then installed with the Build 16 copy commands.

| Bug | Cause | Fix |
|---|---|---|
| The certificate did not cover the new address | it named only the old IP | re-issued with `localhost`, `127.0.0.1` and both IPs |
| My check reported a false mismatch | `-verify_hostname` treats an IP as a name | `-verify_ip` |

## Build 25: watcher redesign
```
sudo python3 net/rogue_watch.py 192.168.1.0/24
sudo python3 net/rogue_watch.py 192.168.1.0/24 --baseline
python3 net/rogue_watch.py --forget <mac>            # stop the watcher first; use sudo if the list is owned by root
python3 net/test_rogue_watch.py
```
**Changed:** devices are remembered by MAC across networks, and a spoof alert repeats on every scan. The trusted owner is never overwritten.

## Build 26: MQTT re-test
```
mosquitto_sub -h localhost -p 8883 --cafile certs/ca.crt -u sentinel -P '<password>' -t 'sentinel/#' -v
mosquitto_pub -h localhost -p 8883 --cafile certs/ca.crt -t sentinel/telemetry -m "anon"
mosquitto_pub -h localhost -p 8883 --cafile certs/ca.crt -u telemetry -P '<password>' -t sentinel/telemetry -m "battery 42"
mosquitto_pub -h localhost -p 8883 --cafile certs/ca.crt -u telemetry -P '<password>' -t sentinel/cmd_vel -m "go fast"
```
| Test | Result |
|---|---|
| No login | `Connection Refused: not authorised` |
| Allowed topic | delivered |
| Forbidden topic | not delivered, and no error is shown |

**Found:** both broker passwords are weak. Replacing them is deferred.

## Build 27: can ROS 2 traffic be read on the network?
```
bash sros2/tests/wire_capture.sh
rm -rf ~/sentinel_wire_capture
```
| Case | Robot received | Readable commands in the capture |
|---|---|---|
| Security off | 15 | 15 |
| SROS2 on | 14 | 0 |

| Bug | Cause | Fix |
|---|---|---|
| `AMENT_TRACE_SETUP_FILES: unbound variable` | `set -u` clashes with ROS's setup file | `set +u` around the `source` line |

**Surprise:** the text `cmd_vel` still appeared 3 times. It was in the permission files, which are signed but not secret.

## Build 28: key hygiene
```
find sros2_keystore -name '*key.pem' -printf '%m %p\n'
stat -L -c '%a %n' sros2_keystore/private/*.pem      # -L checks the real file, not the link
chmod -R go-rwx sros2_keystore
bash net/cert_expiry.sh                              # warns at 60 days
bash net/cert_expiry.sh 90
```
| Bug | Cause | Fix |
|---|---|---|
| SROS2 private keys were readable by every local user | the tool's default file modes | `chmod -R go-rwx`, then re-tested: 9 received, 0 errors |
| I reported two keys as mode `777` | they were links | `stat -L` |

Two old broker keys and the practice keystore were deleted.

## Build 29: ARP-spoof lab
**Build it:** four small computers on a private switch with no link to the real network.
```
sudo ip link add br-lab type bridge
sudo ip link set br-lab up
for spec in gw:10.99.0.1 victim:10.99.0.2 mon:10.99.0.9 atk:10.99.0.66; do
  n=${spec%%:*}; ip=${spec##*:}
  sudo ip netns add $n
  sudo ip link add veth-$n type veth peer name eth0 netns $n
  sudo ip link set veth-$n master br-lab
  sudo ip link set veth-$n up
  sudo ip netns exec $n ip addr add $ip/24 dev eth0
  sudo ip netns exec $n ip link set eth0 up
  sudo ip netns exec $n ip link set lo up
done
bridge link        # safety check: only veth-* may be listed
```
**Normal state and baseline:**
```
sudo ip netns exec victim ping -c 2 10.99.0.1
sudo ip netns exec victim ip neigh
sudo ip netns exec mon python3 net/lab/monitor.py
```
**Attack:** `atk` sent forged ARP replies claiming the gateway's address (Scapy). Variant A was a single forged reply. In variant B the attacker also answered the monitor's scan.

**Detect:**
```
sudo ip netns exec victim ip neigh flush dev eth0
sudo ip netns exec victim ping -c 1 10.99.0.1
sudo ip netns exec victim python3 net/gateway_check.py --gateway 10.99.0.1 --known net/lab/lab_known.json
sudo ip netns exec mon python3 net/lab/monitor.py
```
| Case | Seen |
|---|---|
| Before the attack | `[ok]`, gateway MAC matches |
| A, network scan | silent: a scan cannot see another machine's ARP table |
| A, `gateway_check.py` on the victim | `[ALERT] possible ARP poisoning of this machine` |
| B, network scan, before the fix | silent |
| B, network scan, after the fix | `[ALERT] possible ARP spoofing` |

| Bug | Cause | Fix |
|---|---|---|
| Watcher ignored the impostor's answer | Scapy's `srp()` keeps one answer per question | `multi=True`, plus a test |
| First variant B test proved nothing | the forged packet was sent before the scan began | answered during the scan instead |
| 3 offline tests failed | they used `192.168.1.50`, which a real device now has | tests pick unused addresses |
| `sudo kill %1` cannot stop a background job | `%1` is known only to the shell, not to `sudo` | `fg` then Ctrl+C, or kill by process number |

**Take it down:**
```
for n in gw victim mon atk; do sudo ip netns del $n; done
sudo ip link del br-lab
sudo rm -rf net/__pycache__        # created by running Python as root
```
**On the real network:** `python3 net/gateway_check.py` (no sudo). Result: `[ok]`.

---

## Before every push
```
git status -s
git add <named files>              # never `git add -A`
git diff --cached | grep '^+' | grep -Ei '([0-9a-f]{2}:){5}[0-9a-f]{2}|password|BEGIN .*KEY'
```
Read every line it prints before pushing. This habit exists because a password and a real device address each nearly reached the public repo.
