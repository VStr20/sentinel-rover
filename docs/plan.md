# SENTINEL Rover: Master Plan and Learning Log

**This is the single master file.** Every step goes here as soon as it is done: what we did, the theory behind it, the experiment and its real output, every bug and its fix. Rule set by the user on 2026-12-13 and widened on 2026-12-30: *include everything and every step, for all future steps too.*

Companions: `docs/lab-notes.md` (raw lab record) · `docs/threat-model.md` (STRIDE table) · `docs/security-report.md` (final write-up) · `docs/ros-walkthrough.md` (ROS 2 / SROS2 study guide).

---

## 0. How this file is kept (the update rule)
**This file must be complete on its own** (user, 2026-12-31). The other docs are extras; nothing may exist only there. After **every** step or build, before starting the next one, append (or update) its chapter with these headings, in this order:
1. **Goal**: what and why (tie it to a SENTINEL feature).
2. **Theory**: only what the step needed, in plain words.
3. **Experiment**: exact commands/files and the real output or counts.
4. **Result**: what we learned, and the status.
5. **Bugs and fixes**: cause -> fix -> lesson (mine as well as the user's).
6. **Not proven / open**: what we did not test.

Also: update the status table in section 4, the next-steps list in section 7, and add anything big to `threat-model.md` / `lab-notes.md`. Mark anything the user did but did not show as **"reported by the user, output not recorded"**, never as observed. Commit and push after each step. Never use `replace()` on a heading that appears more than once (this caused a duplicated section on 2026-12-16).

---

## 1. Goal and setup
**SENTINEL** is a learning project: a small wheeled patrol rover that sees (vision), watches the LAN for rogue devices, is commanded by an LLM agent, and is later attacked and hardened by its builder. Each domain (robotics, physical AI, deep learning, RL, agentic AI, cybersecurity, Linux, OS, networks) has a real job in the system.

- **Main box:** this PC, Ubuntu bare-metal dual boot. **Corrected 2026-12-13: it is Ubuntu 26.04.1 LTS, not 24.04** (Python 3.14.4, no NVIDIA GPU, ~70 GB free). Repo: `~/Downloads/sentinel-bot`, remote `github.com/VStr20/sentinel-rover` (public).
- **Second node:** a Mac, used only as an "other device" (attacker/target, multicast) for lab tests. No ROS 2, PyTorch, Wireshark or notebook work on the Mac.
- **Hardware:** none yet. Skill level: knows basics, learns Linux as needed.
- **Current track:** cybersecurity + networks (6 weeks), before buying hardware.

### Working rules
- Build first; explain concepts just-in-time (about 1/3 explanation, 2/3 hands-on); no course-style theory dumps.
- Be a **mentor, not just an executor**: go one small step at a time, show every file and command in full, wait for the user's OK before acting on anything that wasn't asked for, ask the user to predict results at learning moments.
- **Verify, don't assume:** a change that looks applied is not proof. Read it back from the running component, check the service's own log, re-run the real test, and make the attacker prove it actually ran.
- Scan and attack only this PC and the home network. Never brute-force real accounts.
- Never commit `certs/`, `*.key`, `sros2_keystore/`, `known_devices.json`, `known_bt.json` (root `.gitignore`).
- Remind once: scan/capture only your own network.
- End each session with one next step.

### Project history
| Date | What happened |
|---|---|
| 11-29 | Project starts. Decision: security and networks first, hardware later |
| 12-05 to 12-06 | Builds 1-9. Work moves from the Mac to the Ubuntu PC |
| 12-07 to 12-10 | Builds 11-14: scan, password attack, SSH hardening, Suricata |
| 12-10 to 12-12 | Builds 15-16: spoof detector, MQTT |
| 12-13 | Moved from a cloud Claude session, where commands were copied by hand, to Claude Code on this PC. Leaked keys found and replaced (Build 17) |
| 12-13 to 12-16 | Builds 18-21: ROS 2, hijack, SROS2, first report |
| 12-29 to 12-30 | Builds 22-27: guided replay, new network, watcher redesign, MQTT re-test, traffic capture |
| 12-31 | Builds 28-30: key hygiene, ARP lab, report v2. Everything merged into this file |

Dates for Builds 1-10 come from commits and the original plan and are approximate.

### File map
| Path | Purpose | Build |
|---|---|---|
| `net/tcp_*.py`, `net/udp_*.py` | socket basics | 1-4 |
| `net/arp_scan.py` | list devices on the network once | 5 |
| `net/rogue_watch.py` | keep watching for new or impostor devices | 6, 15, 25, 29 |
| `net/test_rogue_watch.py` | 24 offline tests for the watcher | 25, 29 |
| `net/bt_watch.py` | Bluetooth watcher (parked) | 7 |
| `net/tls_*.py`, `net/mtls_*.py` | encrypted link; link with client certificates | 8-9 |
| `net/cert_expiry.sh` | days left on every certificate | 28 |
| `net/gateway_check.py` | is this machine's ARP table poisoned? | 29 |
| `net/systemd/` | systemd service+timer units that run the two checkers automatically | 29 (scheduled 2027-01-01) |
| `net/lab/monitor.py` | runs the watcher inside the ARP lab | 29 |
| `sros2/policies/*.policy.xml` | what each badge may do | 20-23b |
| `sros2/tests/cmd_vel_node.py`, `sec.sh` | small test robot and sender; security on/off helper | 20 |
| `sros2/tests/wire_capture.sh` | compare readable and encrypted traffic | 27 |
| `certs/`, `sros2_keystore/`, `net/known_devices.json` | secrets and private data, never committed | 8, 20, 6 |

### Before every push
```
git status -s
git add <named files>              # never `git add -A`
git diff --cached | grep '^+' | grep -Ei '([0-9a-f]{2}:){5}[0-9a-f]{2}|password|BEGIN .*KEY'
```
Read every line it prints before pushing. This habit exists because a password and a real device address each nearly reached the public repo.

### Stage 0: system setup (original plan; status)
Original items: `timedatectl set-local-rtc 1 --adjust-system-clock`, disable Windows Fast Startup, install toolkit (git, tcpdump, nmap, wireshark, scapy, openssh-server, timeshift, htop), Timeshift snapshot "clean install", SSH from Mac works, `~/lab` Git repo.
Status: toolkit in use; repo is `sentinel-bot`; SSH works Mac->PC (used in Builds 12-13); clock fix and Timeshift snapshot **not confirmed**. Open.

### Stage 1: Linux fundamentals week
DEFERRED by the user (knows the basics, learns as needed). Skipped items to revisit: permissions, services/journalctl, auth.log watching, system inventory, Bandit. (Several of these were learned the hard way in Builds 13, 14 and 16.)

---

## 2. Roadmap
### Stage 2: 6-week networks and security track
1. How networks work (TCP/IP, ARP, DNS, subnetting, Wireshark): **done** (Builds 1-4).
2. Python sockets: TCP chat, UDP, multicast PC<->Mac, mini pub/sub: **done except multicast** (parked).
3. Scapy: ping, traceroute, ARP scanner -> rogue-device detector, port scanner: **done** (Builds 5, 6, 15).
4. Crypto: openssl CA, TLS, mutual TLS, STRIDE threat model: **done** (Builds 8, 9, 10; CA rotated in 17).
5. Attack/defend lab: Nmap, Hydra, key-only SSH, ufw, fail2ban, Suricata, ARP-spoof detector: **done** (Builds 11-15).
6. Robot comms: MQTT security, ROS 2 topic hijack, SROS2; deliverable security report in GitHub: **done** (Builds 16, 18-21; report written).

### Stage 3: full 7-phase roadmap (about 4-6 months part-time; Phases 1, 4, 6, 7 run in simulation)
1. **Foundations (wk 1-3):** ROS 2 (now **Lyrical**, not Jazzy), URDF rover in Gazebo, Wireshark on RTPS.
2. **Hardware (wk 4-7):** Pi 5, encoders, TB6612FNG, ESP32, IMU, camera; PID; systemd; teleop. Buy the Pi first.
3. **Perception (wk 8-10):** YOLO fine-tune, anomaly autoencoder, edge optimisation. (No NVIDIA GPU here: CPU training only, or cloud.)
4. **RL (wk 11-14):** PPO/SAC navigation policy in sim vs Nav2.
5. **OS deep-dive (wk 15-16):** kernel module, PREEMPT_RT, cyclictest (Linux only).
6. **Agent (wk 17-19):** LLM tool-calling commander (`navigate_to`, `capture_image`, `scan_network`, `send_alert`), hand-built loop then LangGraph.
7. **Security (wk 20-24):** threat model, attack, harden, IDS feature, final report. *Largely done early.*

### Verification targets (original)
- Stage 2: Wireshark evidence per week; ARP detector flags a new device; SROS2 rejects the unauthorised `/cmd_vel` publisher (**achieved, Build 20**); report committed (**achieved**).
- Later: robot drives in sim, YOLO detects a person, agent completes a patrol and raises an alert.

---

## 3. Theory index (where each idea was taught)
| Idea | One-line meaning | Build |
|---|---|---|
| Sockets, ports, TCP vs UDP | TCP = connection + handshake; UDP = fire-and-forget (no error if nobody listens) | 1-2 |
| Threads | one thread per client so a server handles many at once | 4 |
| ARP | maps IP to MAC on the LAN; unauthenticated, hence spoofable | 5, 6, 15 |
| TLS / CA / X.509 | a cert chains to a CA you trust; Python 3.14 is strict about `keyUsage`, SAN, EKU | 8 |
| mTLS | server also demands a client cert (`CERT_REQUIRED`) | 9 |
| STRIDE | Spoofing, Tampering, Repudiation, Info disclosure, DoS, Elevation of privilege | 10 |
| `-sT` vs `-sS` scans | connect scan completes the handshake; SYN scan stops half-open | 11 |
| Brute force and rate limits | OpenSSH `srclimit_penalise` slows repeated failures per source | 12 |
| Config vs live process | an edited/test-loaded config is not proof the running process uses it | 13, 14 |
| IDS | Suricata default rules look for known-bad signatures, not "someone is scanning" | 14 |
| CA key leak | whoever holds `ca.key` can mint trusted certs; the CA is dead, not weakened | 17 |
| Rotation vs revocation | in a lab: new CA, re-issue, stop trusting the old one | 17 |
| Git history is permanent | `git rm` only untracks; purge needs a rewrite + force-push; rotate first | 17b |
| Broker file access | the daemon user needs read on files and traverse on every parent directory | 16 |
| QoS 0 has no ack | a silent publish proves nothing; verify from the subscriber | 16 |
| ROS 2 nodes, topics, DDS | nodes publish/subscribe on named topics; discovery by UDP multicast | 18, 22 |
| QoS durability | `volatile` = late joiners miss old messages; `transient_local` replays the last | 22 |
| No default auth in ROS 2 | same domain + topic name is enough; the loudest publisher dominates | 19, 22 |
| SROS2 | authentication (CA-signed cert) + authorization (signed `permissions.xml`) + crypto (governance) | 20-22 |
| Least privilege | allow only what the node's job needs, plus the three start-up minimums | 20-22 |
| Authentication vs authorization | who are you vs what may you do (Test 2 vs Test 3) | 20, 22 |
| `Enforce` vs `Permissive` | Enforce refuses to start without security; Permissive runs unprotected | 23b |
| Badge, not name | permissions belong to the enclave; nodes sharing one share all its rights | 23b |
| SAN and IP addresses | a certificate is valid only for the names and IPs it lists; check IPs with `-verify_ip` | 24 |
| Atomic save | write a temp file, then rename, so a crash cannot leave half a file | 25 |
| Control test | prove the method can see plaintext before trusting "nothing found" | 27 |
| Revocation | a new badge does not cancel an old one; a signed list (CRL) does, and it must be renewed | 31 |
| Signed is not secret | permission files cannot be changed but can be read | 27 |
| File modes and links | `600` = owner only; check a link's target with `stat -L` | 28 |
| Network namespaces | separate network stacks in one PC; a bridge with no uplink keeps a lab isolated | 29 |
| What a scan can see | only answers to its own question, not what other machines believe | 29 |

---

## 4. Status table
| Build | What | Status | Evidence |
|---|---|---|---|
| 1 | TCP echo server/client | done | user-run |
| 2 | UDP sender/receiver | done | user-run |
| 3 | Wireshark on loopback | skipped/assumed by user | none recorded |
| 4 | Threaded echo server | done | in repo |
| 5 | Scapy ARP scanner `net/arp_scan.py` | done | file pasted by user |
| 6 | Rogue watcher | file did **not** exist until 2026-12-10 | see Build 6 chapter |
| 8-9 | TLS, mTLS | done, re-tested on new CA | Build 17 |
| 10 | STRIDE threat model | done | `docs/threat-model.md` |
| 11 | Nmap recon | done (one loose end) | lab-notes |
| 12-13 | Hydra and SSH hardening | done, re-attack confirmed | lab-notes |
| 14 | Suricata | done, alert fired | lab-notes |
| 15 | ARP-spoof detector | logic tested by Claude; live test **reported by user, output not recorded** | below |
| 16 | MQTT security | auth + TLS + anonymous rejection verified (Build 26); ACL observed by user | below |
| 17, 17b | CA rotation, history purge | done and verified | below |
| 18 | ROS 2 Lyrical install | done | below |
| 19 | `/cmd_vel` hijack | done | below |
| 20 | SROS2 least-privilege + tests | done | below |
| 21 | Camera enclave, final report | done | below |
| 22 | Guided replay of the ROS part | done | below |
| 23 | Self-check questions on the ROS part | done, 2 of 7 correct, revisit Q4/Q6/Q7 | below |
| 23b | Tested my untested claims (Permissive, node name, camera) | done; camera policy bug found and fixed | below |
| 24 | Network change, broker cert re-issue | done, verified over the wire | below |
| 27 | SROS2 wire capture | done: marker 15 found plain, 0 found secure | below |
| 28 | Key hygiene audit | part 1 done (permissions, stray keys); CA keys offline and rotation reminders open | below |
| 29 | ARP-spoof lab | A caught by `gateway_check.py`, B caught by `rogue_watch.py` after the fix; C skipped; lab removed | below |
| 30 | Security track summary | report v2 written; everything merged into this file | below |
| 31 | Stolen badge | done: a copied badge works, even after a new one is issued; only the revocation list stops it | below |
| 32 | ROS 2 attacker on another machine | done: stranger drove across the network with security off, blocked with it on | below |
| 33 | Replay and tamper | done (closed by reasoning; on-wire re-run deferred to hardware/sim) | below |
| 26 | MQTT end-to-end re-test | done; weak passwords found | below |
| 25 | rogue_watch: keyed by MAC, `--baseline`, repeat spoof alerts | done; 24 offline tests; live run reported by user (25 devices), spoof alert proven in the Build 29 lab | below |
| 7 | BLE watcher `net/bt_watch.py` | parked | none |

---

## 5. Build chapters
Reading notes: `<...>` is a placeholder. Passwords, keys and real device addresses are never written here. Attack steps are described, not given as commands. The PC was `192.168.0.46` until 2026-12-30, then `192.168.1.17`; the Mac was `192.168.0.128`.

### Builds 1-4: sockets, UDP, threads (2026-12-05)
**Goal:** feel how programs talk over a network before using bigger tools. Builds 1-2 began on the Mac; the project then moved to the Ubuntu PC.
**Theory:** TCP makes a connection first (a handshake), so the sender knows whether anyone is there. UDP just sends. A server that handles one client at a time blocks the others; one thread per client fixes that.
| Build | Files | What it does |
|---|---|---|
| 1 | `net/tcp_server.py`, `tcp_client.py` | echo server on `127.0.0.1:9000`; the client sends `hello`, `sentinel`, `rover` and prints what comes back |
| 2 | `net/udp_receiver.py`, `udp_sender.py` | receiver on port 9001; the sender sends `reading 0` to `reading 4`, one a second |
| 3 | none | Wireshark: TCP handshake next to UDP datagrams. **Skipped** by the user |
| 4 | `net/tcp_server_threaded.py` | the echo server with one thread per client |

**Commands**
```
python3 net/tcp_server.py       # terminal 1 (or tcp_server_threaded.py)
python3 net/tcp_client.py       # terminal 2
python3 net/udp_receiver.py     # terminal 1
python3 net/udp_sender.py       # terminal 2
```
**Result:** with the UDP receiver stopped, the sender still reports success. **Not recorded:** the terminal output.

### Builds 5-6 and 15: ARP scanner, rogue-device watcher, spoof detector
**Goal:** a seed of SENTINEL's `scan_network` / `send_alert` tools.
**Theory:** ARP asks "who has this IP?" on the LAN and has no authentication, so any device can lie. Watching for (a) a new MAC and (b) an IP whose MAC changed catches common cases.
**Experiment / code:** `net/arp_scan.py` (one Scapy `srp()` over the subnet) -> `net/rogue_watch.py`: scans every 30 s, first run becomes the trusted baseline in `known_devices.json`, alerts `[ALERT] new device` and `[ALERT] possible ARP spoofing: ip was X, now Y`. Needs root for raw sockets.
**Bugs and fixes:**
- Build 6 was marked "done (assumed)" in the earlier plan but the file never existed; it was written on 2026-12-10. *Lesson: "assumed done" is not done.*
- Code test by Claude (2026-12-13): feeding `check()` a wrong-MAC baseline fires the spoof alert, and a new IP fires the new-device alert.
- `known_devices.json` contained an invalid MAC `82:fb:7c:57:fj:85` (`j` is not hex), so the live run was in doubt.
**Result:** the user says they ran the live test ("I checked it") but **no output was recorded**.
**Not proven / open:** (1) design flaw: `check()` ends with `known[ip] = mac`, so after one spoof alert the attacker's MAC becomes trusted and no second alert fires (second pass printed nothing); fix not yet made. (2) first-run baseline trusts anything present. (3) the inventory file has no integrity protection. (4) real ARP poisoning never staged. (5) blind spots: MAC randomisation, IPv6 NDP, BLE, rogue APs.

**Commands, results and fixes**
```
sudo python3 net/arp_scan.py 192.168.0.0/24
sudo python3 net/rogue_watch.py 192.168.0.0/24
```
| Bug | Cause | Fix |
|---|---|---|
| `rogue_watch.py` was missing although marked done | "done" was assumed | wrote it |
| Watcher trusted an attacker after one alert | it overwrote the saved MAC | redesigned in Build 25 |

### Build 8-9: TLS and mutual TLS
**Goal:** encrypt and authenticate a link (SENTINEL's command channel). **Theory:** CA signs server cert; client trusts the CA. mTLS adds a client cert so the server knows who connects. **Bug:** Python 3.14's strict X.509 check rejected a CA without `keyUsage keyCertSign`; fix = regenerate the CA with `basicConstraints CA:TRUE` + `keyCertSign`, and leaf certs with keyUsage/EKU/SAN. **Experiment:** `net/tls_server.py`, `tls_client.py`, `mtls_server.py`, `mtls_client.py`; negative cases: no cert, cert from another CA.

**Commands, results and fixes**
Code: `net/tls_server.py`, `tls_client.py`, `mtls_server.py`, `mtls_client.py`.

| Bug | Cause | Fix |
|---|---|---|
| Python 3.14 rejected the certificates | the CA had no `keyCertSign`; the others had no SAN or usage fields | re-issued with the right extensions |
| Client could not load the CA file | typo `ca.rst` | `ca.crt` |

**Commands** (run from the repo root)
```
python3 net/tls_server.py                                        # port 9443
python3 net/tls_client.py
python3 net/mtls_server.py                                       # port 9444, demands a client certificate
python3 net/mtls_client.py certs/client.crt certs/client.key     # accepted
python3 net/mtls_client.py                                       # no certificate: rejected
python3 net/mtls_client.py certs/evil.crt certs/evil.key         # foreign CA: rejected
```
**Certificate profiles:** the server has `serverAuth` and the names `localhost` and `127.0.0.1`; the client has `clientAuth`; the CA has `CA:TRUE, pathlen:0` with certificate and CRL signing.

### Build 7: Bluetooth watcher (PARKED)
**Goal:** notice Bluetooth devices, which an ARP scan cannot see. `net/bt_watch.py` exists: it scans every 10 s with `bleak`, trusts the first scan, and alerts on new addresses. The PC's Bluetooth controller works. **No run was ever recorded.**

### Build 10: STRIDE threat model
`docs/threat-model.md`: assets, data-flow, 6 STRIDE categories x components, status (mitigated / planned / open). It is the backbone of the final report and is updated after each build.

**Attacks the model said to demonstrate**
| Attack | Status |
|---|---|
| Hijack `/cmd_vel`, then block it with SROS2 | done (Builds 19-20) |
| Anonymous MQTT, then login, TLS and topic rules | done (Builds 16, 26) |
| SSH password guessing, then key-only login | done (Builds 12-13) |
| ARP spoofing in an isolated lab, detected by a script | done (Build 29) |
| Prompt injection against the LLM agent | waits until the agent exists (Phase 6) |

**Design questions still open:** which video protocol; does the agent run in the cloud or locally; does the robot need its own guest network?

### Build 11: recon of my own PC (Nmap)
**Theory:** `-sT` (connect) vs `sudo -sS` (SYN half-open); closed = RST received, filtered = silently dropped. **Result:** from the PC itself: `-sT -p-` -> 22/tcp open, rest closed (1.65 s); `-sS -p-` -> rest **filtered** (104 s). A self-scan is not what the LAN sees; repeat from the Mac (done: only 22 open; OpenSSH 10.2p1, current). **Bugs:** my hypothesis that ufw caused "filtered" was disproved (ufw was inactive). Mac "host seems down" was Nmap's default ping probe quirk (`-Pn`). **Resolved (2027-01-01):** a self-scan artifact, not a firewall — see the resolution block below.

**Commands, results and fixes**
```
nmap -sT -p- 192.168.0.46            # full connections, run on the PC
sudo nmap -sS -p- 192.168.0.46       # half-open scan, run on the PC
nmap -sV -p22 192.168.0.46           # version check, run on the Mac
sudo ufw status
```
**Seen:** only port 22 (OpenSSH 10.2p1) open. The first scan took 1.65 s and showed the rest closed; the second took 104 s and showed them "filtered".
**Wrong guess:** I blamed `ufw`, but it was inactive. The cause is still unknown.

**Resolved (2027-01-01): a self-scan artifact, not a firewall.** Two checks closed this out.
1. Dump the whole packet filter and look for a hidden drop rule or a rule-adding service:
```
sudo nft list ruleset                 # full nftables ruleset
sudo iptables -S; sudo ip6tables -S   # legacy view (ufw uses iptables-nft)
systemctl is-active docker libvirtd   # things that silently add chains
```
The ruleset is **stock ufw only** — every chain is ufw boilerplate, there is **no custom drop**, and `docker`/`libvirtd` are both `inactive`. So no hidden filter ever existed. What it *did* confirm: ufw is now active with `policy drop` on INPUT and only `tcp dport 22 accept` in `ufw-user-input`, so from another machine a scan correctly shows 22 open and the rest filtered (the firewall working as intended). But at Build 11 time ufw was off, so that is not what produced the original "filtered".
2. Isolate the scanner from the firewall by scanning **loopback** (ufw's first rule is `iifname "lo" accept`, so the filter is not a factor there); any `-sS` vs `-sT` difference is then purely the self-scan quirk:
```
nmap      -sT -p 22,8883,9999 127.0.0.1   # connect() scan
sudo nmap -sS -p 22,8883,9999 127.0.0.1   # raw SYN scan
```
Both returned **identical**: 22 and 8883 `open` (SSH, mosquitto-TLS), 9999 `closed`. The raw SYN scan reads its own stack correctly on this kernel, so the artifact does not even reproduce today.
**Conclusion:** the Build 11 `-sS` "filtered" was a measurement artifact of aiming a raw half-open scan at the host's *own* address (the crafted SYN takes the loopback path and the stack did not emit the RST Nmap expected), **not** a packet filter. *Lesson:* "filtered" from your own machine proves nothing about what the network sees — always confirm from a second host, which we did (the Mac saw only 22). Open item closed.

**Getting the Mac connected first:** SSH from the Mac failed because the `ssh` service was inactive on the PC. Fix: `sudo systemctl enable --now ssh`, checked with `ss -tlnp | grep :22`. Nmap's "host seems down" came from its ping probe; `-Pn` skips it. A full port scan from the Mac was started twice and never finished.

### Builds 12-13: Hydra brute force and SSH hardening
**Experiment:** Hydra from the Mac vs a throwaway `sentinel-test` account: cracked in 7 s. Server log: many `Failed password`, one `Accepted password`, then OpenSSH 10's `srclimit_penalise` (18 s per-source penalty), a partial mitigation nobody configured. **Hardening:** `PasswordAuthentication no`, `KbdInteractiveAuthentication no`, ufw (22 only), fail2ban `sshd` jail. **Bugs and fixes:** a re-run right after the change still succeeded. Hypotheses disproved one by one with `sshd -T`: an `Include`d file override (no), keyboard-interactive auth (also `no`). Real cause: the run happened before the restart took effect. **Final re-run:** "does not support password authentication". **Lessons:** read the live config (`sshd -T`), re-attack, and watch the server log. `sentinel-test` account was deleted afterwards (confirmed 2026-12-13). fail2ban ban behaviour was not exercised.

**Commands, results and fixes**
**Attack:** Hydra, from the Mac, against a throwaway account on my PC. It found the password in 7 s.
**Watching it from the server:**
```
journalctl -u ssh -f
```
**Seen:** many `Failed password` lines, one `Accepted password`, then an automatic slow-down from OpenSSH.

**Hardening:** in `/etc/ssh/sshd_config`, set `PasswordAuthentication no`, `KbdInteractiveAuthentication no`. Then:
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

**How the "it still works after hardening" bug was tracked down**
1. Guess: an included file overrides the setting. `grep -r PasswordAuthentication /etc/ssh/sshd_config /etc/ssh/sshd_config.d/` showed only `no`. Wrong.
2. Guess: keyboard-interactive login still accepts passwords. `sudo sshd -T | grep -i kbdint` showed `no`. Wrong.
3. Test: attack again while watching `journalctl -u ssh -f`. Passwords were rejected outright, so timing is the likely cause: the earlier run came before the restart took effect.

fail2ban had counted 8 failures and banned nobody, because its limit was not reached.
**Correction (2026-12-31):** the lab notes say `PermitRootLogin no` was also set. It is **not** in the live config. Passwords are off for every account, root included, but root login with a key is not explicitly blocked. **Closed (2027-01-01):** the user appended `PermitRootLogin no`, ran `sudo sshd -t && sudo systemctl restart ssh`, and confirmed `sudo sshd -T | grep -i permitrootlogin` now prints `permitrootlogin no`. Root login is now blocked on every method.

### Build 14: Suricata IDS
**Theory:** default ET rules (53,718) match known-bad signatures; a plain port scan matched nothing. **Experiment:** custom rule `alert tcp any any -> $HOME_NET any (msg:"POSSIBLE PORT SCAN detected"; flags:S; detection_filter: track by_src, count 20, seconds 10; sid:1000001; rev:1;)`. **Bug:** nothing fired. `suricata -T` said 53,719 rules loaded, true but irrelevant: `-T` runs a throwaway process. The live service had restarted when `local.rules` wasn't yet correct and loaded only the defaults (`/var/log/suricata/suricata.log`: "No rule files match the pattern"). **Fix:** restart once the file was right; check the live log; re-scan from the Mac -> repeated alerts. My earlier `grep local.rules` diagnostic was a red herring (`-T` never prints filenames).

**Commands, results and fixes**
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

**How the silent rule was tracked down**
1. The rule file was correct (`cat /var/lib/suricata/rules/local.rules`).
2. `suricata -T` loaded 53,719 rules: the 53,718 defaults plus ours. Searching its output for the file name found nothing, but it never prints file names, so that check meant nothing.
3. `HOME_NET` was checked: it is `192.168.0.0/16, 10.0.0.0/8, 172.16.0.0/12`, so it covers both networks used in this project.
4. The service's own log showed the cause: it had started before the rule file was right.

### Build 16: MQTT security
**Goal:** SENTINEL telemetry/command messaging. **Steps:** mosquitto + clients; anonymous plaintext pub/sub shown insecure; `allow_anonymous false` + password file; TLS on 8883 with a cert from the project CA; per-topic ACLs (user `telemetry` may only write `sentinel/telemetry`; user `sentinel` full access).
**Bugs and fixes:** (1) broker wouldn't start: passwd file `root:root 600` -> `chown mosquitto:mosquitto`, `chmod 640`; found in `/var/log/mosquitto/mosquitto.log`, not journalctl. (2) TLS failed: certs under `/home/...` not traversable -> copy to `/etc/mosquitto/certs/` with correct owner. (3) `mosquitto_passwd` as root can reset ownership (recurring). (4) TLS listener replaced 1883, so plain `localhost` tests had nothing to connect to. (5) cert SAN is `IP:192.168.0.46`, so connect by IP, not `localhost`. (6) QoS 0 gives no ack, so verify ACLs from a subscriber.
**Evidence:** credentialed pub/sub worked (user paste); TLS 8883 served the new chain (`openssl s_client`, Build 17). **Closed in Build 26** (anonymous-rejection and ACL tests re-run and recorded).

**Commands, results and fixes**
Settings: no anonymous access, a password file, TLS on port 8883, and per-topic rules. 
```
sudo apt install mosquitto mosquitto-clients
sudo mosquitto_passwd -c /etc/mosquitto/passwd sentinel     # -c creates the file (usual form; not recorded exactly)
sudo mosquitto_passwd /etc/mosquitto/passwd telemetry       # no -c, or it would wipe the first user
sudo chown mosquitto:mosquitto /etc/mosquitto/passwd
sudo chmod 640 /etc/mosquitto/passwd
sudo mkdir -p /etc/mosquitto/certs
```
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

**Settings files**
| File | Purpose |
|---|---|
| `/etc/mosquitto/conf.d/auth.conf` | no anonymous access, password file, topic-rule file |
| `/etc/mosquitto/conf.d/tls.conf` | port 8883 and the three certificate files |
| `/etc/mosquitto/aclfile` | `sentinel` may use every topic; `telemetry` may only write `sentinel/telemetry` |

These need root to read, so this table comes from the original plan, not from reading them again.
**Order of work:** open broker shown to be insecure, then login, TLS, topic rules. Both `telemetry` tests first gave `Connection refused`: the client was using the old port, then `localhost`, which the certificate did not cover at the time.

### Build 17: CA rotation after a key leak (2026-12-13)
**Discovery:** `git ls-files` showed `certs/*.key`, `net/ca.key`, `net/server.key` committed in `f14bdf3` and pushed to a **public** repo; the only `.gitignore` lived in `net/` and never covered root `certs/`.
**Fix:** root `.gitignore`; `git rm --cached`; new CA `Sentinel Lab CA 2` (RSA 3072, `CA:TRUE,pathlen:0`); re-issued server, client and mosquitto (SAN IP) certs plus a throwaway Evil CA; old key files deleted; mosquitto given the new certs in `/etc/mosquitto/certs/`.
**Experiment (mTLS):** new client cert -> accepted; no cert -> `certificate required`; Evil CA cert -> `unknown ca`; **old leaked client cert -> `unknown ca`**. Broker: new chain verifies; a client trusting only the old CA gets `self-signed certificate in certificate chain`.
**Bugs:** first test had no server running (my unset `$TMPDIR`): "Connection refused" is not a TLS result. `net/tls_client.py` had `cafile="ca.rst"` (typo). A stray root-level `mosquitto.key` didn't match the new cert; deleted. Mosquitto's log is mode 600, so verified via `openssl s_client`.
**Ops:** leaf certs expire in 180 days, CA in 365 days; re-copy certs to `/etc/mosquitto/certs/` and restart after any re-issue.

**Commands, results and fixes**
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

### Build 17b: purge keys from git history
`git bundle` backup -> `git filter-branch --index-filter 'git rm -r --cached --ignore-unmatch certs net/ca.* net/server.* ...' --prune-empty -- --all` -> delete `refs/original/*`, `git reflog expire --expire=now --all`, `git gc --prune=now` -> `git push --force-with-lease=main:<old-sha>`. **Verified:** no key paths in any commit, no `BEGIN ... PRIVATE KEY` blob in the object database, fresh clone of GitHub clean; backups deleted.
**Gotcha:** right after the rewrite the same check still found the keys because `refs/original` and the reflog kept the old commits alive. `--force-with-lease` with the expected SHA overwrites only what you last saw. Commit hashes changed from `f14bdf3` on; other clones must `git fetch && git reset --hard origin/main`.
**Limit:** GitHub may serve old commits by SHA/forks/caches until its GC; that is why *rotation*, not purge, is what protects you.

**Commands, results and fixes**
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

### Build 18: ROS 2 install (2026-12-13/14)
**Environment finding:** the PC is Ubuntu 26.04, so ROS 2 **Jazzy (24.04 only) is the wrong target**; the ROS apt repo has a `resolute` suite and the current distro is **Lyrical Luth**. I checked the packages exist before giving install commands: `ros-lyrical-{ros-base,demo-nodes-py,sros2,teleop-twist-keyboard}`, `ros-dev-tools`, via `ros2-apt-source_1.3.0.resolute_all.deb`.
**Experiment:** `source /opt/ros/lyrical/setup.bash` -> `ROS_DISTRO=lyrical`; talker/listener demo passed with zero config; discovery sockets on UDP 7400/7412/7413.
**Theory:** ROS 2 nodes talk over DDS/RTPS; discovery by UDP multicast; `ROS_DOMAIN_ID` partitions traffic but is not security.

**Commands, results and fixes**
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

### Build 19: `/cmd_vel` hijack
**Setup (same machine):** stand-in robot `ros2 topic echo /cmd_vel`; legit operator `ros2 topic pub -r 1 ... linear.x 0.1`; rogue `ros2 topic pub -r 10 ... linear.x 2.0, angular.z 5.0` with no credentials.
**Result:** robot received 8 legit and 28 rogue messages. **Theory:** a topic has no owner; every publisher reaches every subscriber, so the loudest dominates; a real robot also needs a watchdog / command arbitration (threat model: Motors DoS/safety). **Not tested:** the Mac as attacker (ufw allows only 22, so its RTPS discovery would be dropped).

**Commands, results and fixes**
**Setup:** a stand-in robot listening with `ros2 topic echo /cmd_vel`, a legitimate operator sending once a second, and a second program with no credentials sending ten times a second.
**Seen:** the robot received 8 legitimate and 28 rogue messages. ROS 2 has no login by default.

### Build 20: SROS2 (2026-12-14 to 2026-12-16)
**Setup:** `ros2 security create_keystore sros2_keystore` (CA `CN=sros2CA`), `create_enclave` for `/sentinel/robot` and `/sentinel/operator`; keystore git-ignored (`git check-ignore` verified). **Finding:** generated governance is strict (reject unauthenticated, encrypt discovery and data, sign RTPS) but generated permissions allow `rt/*` (every topic) -> not least-privilege.
**Policies** (`sros2/policies/*.policy.xml`, tracked): robot may only subscribe `cmd_vel`; operator may only publish `cmd_vel`; both publish `rosout`, `parameter_events` and reply to their own `get_type_description`. Applied with `ros2 security create_permission`, **read back** from the generated XML, signature checked with `openssl smime -verify`.
**Test harness:** `sros2/tests/cmd_vel_node.py` (listen | send | node name) and `sros2/tests/sec.sh` (`secure <enclave>`, `insecure`, `robot_listen`). Env vars: `ROS_SECURITY_ENABLE=true`, `ROS_SECURITY_STRATEGY=Enforce`, `ROS_SECURITY_KEYSTORE`, `ROS_SECURITY_ENCLAVE_OVERRIDE`.
**Results (Enforce):**
| Test | Who | Result |
|---|---|---|
| 1 | operator badge -> robot badge | works: robot received 12, 0 security errors |
| 2 | stranger, no badge | blocked: robot received 0 (sender log: "publisher created", "done") |
| 3 | robot badge tries to publish `cmd_vel` | blocked: `[SECURITY Error] rt/cmd_vel topic not found in allow rule`, exit code 3, robot received 0 |
**Bugs and fixes (cause -> fix -> lesson):**
- `create_permission` rejected empty `<services></services>` but the old `rt/*` permissions stayed in force; only a read-back showed it -> drop empty elements. *Exit code is not proof.*
- `ros2 topic pub --no-daemon` invalid (only `echo` has it): the attacker never started, so "0 received" meant nothing -> *make the attacker prove it ran.*
- `ros2 topic echo` was blocked by the tight policy (CLI helper services) -> use small real nodes instead of widening policy for a debug tool.
- `rclpy.create_node()` takes no extra options (use `Node(...)`), and I guessed a nonexistent argument `start_type_description_service` -> *check the signature.*
- Every rclpy node starts `get_type_description` -> allow that one service per node (user approved).
- First Test 3 "passed" for the wrong reason: the script always named the node `operator`, so with the robot badge it died on its helper service before trying to publish -> added a node-name argument, re-ran, got the real `rt/cmd_vel` denial. *A pass for the wrong reason is not a pass.*
- `sec.sh` vanished from the scratch area (twice) -> now in the repo.
**Theory:** authentication (CA-signed cert) vs authorization (signed `permissions.xml`); `Enforce` refuses to run without security (the default `Permissive` falls back to unsecured: documented, untested here). Same pattern as mTLS (Build 9) and mosquitto ACLs (Build 16).

**Commands, results and fixes**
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

### Build 21: camera enclave and final report (2026-12-16)
**Experiment:** `/sentinel/camera` enclave (`camera.policy.xml`: publish `camera/image_raw`, rosout, parameter_events, own `get_type_description`); read back; badge verified against the keystore CA. **Test 4:** valid camera badge (node `camera`) tries to publish `cmd_vel` -> exit 3, `rt/cmd_vel topic not found in allow rule`, robot received 0: a compromised node *with a genuine badge* still can't drive.
**Report:** `docs/security-report.md` written (six attacks, each fixed and re-tested; the "verify, don't assume" lesson). **Process note:** a private-key grep reported 1 hit after I had already pushed; it was my own report text. Check *before* pushing.
**Not done:** real ARP poisoning; prompt injection (agent not built).

### Build 22: guided replay of the ROS part (2026-12-29)
**Why:** the user switched from Claude web to Claude Code and lost the thread of the ROS work; they wanted to understand every step. Study guide written first (`docs/ros-walkthrough.md`), then a six-lesson replay where the user ran commands and predicted results.
**Lessons, results, and the user's answers:**
1. Talker/listener. User correctly said a late listener misses earlier messages. Theory: QoS durability `volatile`; `transient_local` would replay the last message. Listener started first hears message 0.
2. Hijack demo. User ran it; their output was not pasted. Reference numbers: 8 legit vs 28 rogue. (I did not check whether the operator showed any error.)
3. Practice keystore `~/sros2_practice`: CA cert/key, governance + signature, robot cert/key, permissions + signature. Secrets = the two `*.key.pem` files. The badge subject is `CN=/practice/robot`, issuer `CN=sros2CA`. (User wrote `/practice/bot/`: close, one typo.)
4. Default permissions contain `rt/*`, every service and every action. User spotted the action rules (`send_goal`, `get_result`); the bigger holes are `rt/*` (includes `cmd_vel`) and the service wildcards.
5. Tighten and prove. **Bug:** the first apply failed with `policy file ... does not exist`: I showed the XML but never created the file; the old wide-open permissions stayed. After I wrote a minimal policy (only `cmd_vel` subscribe), the node would not start: `[SECURITY Error] rt/rosout topic not found in allow rule` (my guess, `get_type_description`, was only partly right: `rosout` failed first). Adding `rosout`, `parameter_events` and the node's own `get_type_description` gave exit 0 and a read-back of exactly six entries. **Minimum a node needs to start: those three.**
6. Three tests, user predicted works / blocked / works. Actual: **works** (12 received), **blocked** (0), **blocked** (exit 3). User was wrong on Test 3: a valid badge is not a licence. 
**Verified (previously an assumption):** a robot node counted publishers on `/cmd_vel`: **1** while the badge-holding operator ran, **0** while the badgeless stranger ran. The stranger is never discovered, and it receives no error (it prints "publisher created", "done", exit 0).
**Bugs/mistakes this session:** study-guide claim about Test 2 was an inference until verified (corrected); `plan.md` had duplicated sections from my repeated `replace("## Next steps", ...)` (this file replaces it); Build 18 was still marked "in progress". **Cleanup:** `~/sros2_practice` and `~/practice_robot.policy.xml` are throwaways.

**Commands, results and fixes**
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

### Build 23: self-check questions on the ROS part (2026-12-30)
**Goal:** find what did and did not stick from the replay. Questions are at the end of `docs/ros-walkthrough.md`.
**Answers and marking:**
| # | Question | User's answer | Mark |
|---|---|---|---|
| 1 | What does a node need by default to publish on `/cmd_vel`? | "badge" | partly: a badge is what SROS2 adds; by default only the same domain ID and topic name/type |
| 2 | Which test shows authentication / authorization? | Test 1 both, Test 2 authentication, Test 3 authorization | correct |
| 3 | What did the robot see in Test 2, and why does it help? | robot saw nothing | correct on the first half; missing: the attacker gets no error and no clue what blocks it |
| 4 | What does `Enforce` change? | "encryption" | wrong: Enforce refuses to run if security can't be set up; the default Permissive falls back to no security (documented, not tested here). Encryption is set by the governance file |
| 5 | Why must the policy name the node? | "so it can send commands; if names don't match it can't" | partly: the name is part of the node's own helper-service names |
| 6 | Why did the first Test 3 prove nothing? | don't know | explained: node named `operator` died on its helper service before trying `cmd_vel` |
| 7 | Camera hacked: what can/can't the attacker do? | "only if the node name is there" | wrong: cannot touch `cmd_vel`; can still publish fake `camera/image_raw` (spoofed images could mislead the LLM agent) and flood it |
**Correction to my own guide:** it said "the policy name must match exactly". What was actually observed: a mismatched node name made the node fail on its own `get_type_description` service. Whether the node name affects topic rights was **not tested**; in the generated `permissions.xml` topic rules sit under the badge (enclave), not the node. Guide edited to say so.
**Revisit:** Q4 (Enforce vs encryption), Q7 (a limited badge still allows spoofing within its allowed topics), Q6 (a test can pass for the wrong reason).
**Update:** both items later tested in Build 23b.

### Build 23b: testing the three claims I made but had not tested (2026-12-30)
Requested by the user ("do the changes you mentioned ... and check them"). Throwaway probe script `probe.py pub|sub <topic> <node>` (scratch area, creates one publisher/subscription and prints ALLOWED/DENIED).
**A) Enforce vs Permissive with a missing badge** (enclave `/sentinel/doesnotexist`): Enforce -> `RCLError: failed to initialize rcl: SECURITY ERROR: directory ... does not exist`, exit 1. Permissive -> "publisher created", exit 0: it silently ran with **no security**. Confirms why we use Enforce. (This corrects Q4: Enforce is about failing closed, not encryption.)
**B) Does the node name change rights on a topic?** Practice enclave `/practice/two` with one policy file containing two node profiles: `alpha` (may publish `cmd_vel`) and `beta` (may not). Generated `permissions.xml` **merged both into one list for the badge** (`rt/cmd_vel` plus both nodes' helper services). Probe with that badge: node `alpha` ALLOWED to publish `cmd_vel`; node `beta` also **ALLOWED**. **Finding: permissions belong to the badge (enclave), not to the node name.** Per-node profiles inside one enclave give no isolation. To isolate components, give each its own enclave/badge. The node name only matters for the node's own helper-service names. Earlier guide wording ("name must match exactly") is corrected accordingly.
**C) Hacked camera badge** (node `camera`): `pub cmd_vel` DENIED, `sub cmd_vel` DENIED (so "no access to `cmd_vel` in either direction" is confirmed). But `pub camera/image_raw` was also **DENIED**, `sub camera/image_raw` DENIED (expected for sub). Cause, from the security log: `rt/camera/image_raw/_buf_cpu topic not found in allow rule`. In this ROS version an `Image` publisher also uses a hidden buffer topic `<topic>/_buf_cpu`, which my camera policy did not list. **Bug in my camera policy:** the camera badge cannot publish images at all. My Q7 statement "an attacker can still send fake pictures" was untested and is false for the current policy; it would become true once `camera/image_raw/_buf_cpu` is allowed. Camera test 4 (`cmd_vel` refused) remains valid, but "denied" there is not proof the camera can do its own job.
**Lessons:** a "denied" result is only meaningful next to an "allowed" control (the camera should have passed its own positive test); one badge = one trust level; untested claims in my own explanations were wrong in 2 of 3 cases.
**Fix applied (user approved, 2026-12-30):** added `camera/image_raw/_buf_cpu` to `sros2/policies/camera.policy.xml`; re-applied with `create_permission`; read back (7 entries incl. `rt/camera/image_raw/_buf_cpu`); permissions signature verifies. Re-test with the camera badge: `pub camera/image_raw` **ALLOWED** (positive control), `pub cmd_vel` **DENIED**, `sub cmd_vel` **DENIED**. So Q7 is now true: a hacked camera can still publish (fake) images but cannot touch `cmd_vel`. Not tested: an actual image message received by a subscriber; there is no subscriber badge for the camera topic yet.

### Build 24: network change and broker certificate re-issue (2026-12-30)
**Trigger:** the user moved this PC to a different network. `ip -br addr`: wlp0s20f3 now **192.168.1.17/24** (was 192.168.0.46); old address no longer answers (ping 100% loss). Broker still listening on 8883, ssh/suricata/fail2ban/mosquitto active.
**Theory:** a TLS client checks that the name it connected to appears in the server certificate (SAN). Our broker cert had only `IP:192.168.0.46`, so connecting to the new IP would fail with `host name verification failed`, and the old IP is unreachable. Tying a certificate to a DHCP-assigned address is fragile; include stable names (`localhost`, `127.0.0.1`) plus the current IP, and expect to re-issue on a network change (or use a DHCP reservation / hostname).
**Experiment (revised at the user's request to cover both networks):** new extension file `certs/mosquitto_ext.cnf` (`SAN: DNS:localhost, IP:127.0.0.1, IP:192.168.1.17, IP:192.168.0.46`, `serverAuth`, `keyUsage critical,digitalSignature,keyEncipherment`); fresh RSA-2048 key (`CN=sentinel-broker`), signed by `Sentinel Lab CA 2`, 180 days (expires 2027-06-28). Generated in the scratch area and checked before installing: `openssl verify` OK; SAN as intended; EKU server auth; key matches cert; hostname/IP checks pass for `localhost`, `127.0.0.1`, `192.168.1.17` and `192.168.0.46`, and **fail for an unlisted IP (10.9.9.9)**, as they should. (First version had only the new IP; the user asked to keep the old one so the cert works on both networks; regenerated before anything was installed.) Trade-off: any name listed is trusted for that cert, so only add networks you actually use; re-issue on a new network. Installed to `certs/` (git-ignored). The broker's copy in `/etc/mosquitto/certs/` is **unchanged until the user copies it (needs sudo)**.
**Other effects of the network change:** `net/rogue_watch.py` needs subnet `192.168.1.0/24`; the baseline in `known_devices.json` belonged to the old network, so the user starts a fresh baseline (the first-run baseline trusts whatever is present, a known weakness). Mac is on the same network (user confirmed), so Mac-based tests are possible. ufw and Suricata (private ranges) are unaffected; Suricata `HOME_NET` was not re-checked.
**Install and verify (2026-12-30):** user copied the certificate to `/etc/mosquitto/certs/` and restarted. Checked: mosquitto active, port 8883 listening, installed copy byte-identical to `certs/`, SAN lists all four names. Over the wire with `openssl s_client`: `localhost` OK, `-verify_ip 127.0.0.1` OK, `-verify_ip 192.168.1.17` OK, unlisted IP rejected (`IP address mismatch`).
**Bug in my check:** my first IP checks used `-verify_hostname`, which treats `127.0.0.1` as a *name*, and printed `hostname mismatch`. The broker was fine; IPs must be checked with `-verify_ip`. A failing check is only meaningful if the check itself is right.
**Transient:** the first `git push` failed with `Could not resolve host: github.com` (slow Wi-Fi after the switch: 359 ms to the router). A retry worked.
**Status:** DONE. Next: MQTT ACL/anonymous checks (Item 2), now with `-h localhost`.

**Commands, results and fixes**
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

### Build 25: rogue_watch redesign, keyed by MAC, `--baseline` (2026-12-30)
**Goal:** (user request) keep every device ever seen, old network and new, so alerts still work after switching networks; key the list by MAC; add `--baseline`.
**Why key by MAC:** a MAC identifies a device across networks; an IP does not (another network can reuse `192.168.1.x` for different devices, which would raise false spoofing alerts). But spoof detection is *about* the IP-to-MAC relation, so the file now stores, per device, the IP it had on each network, and the code derives "who owns this IP on this network" from that.
**New file format (version 2):** `{"version": 2, "devices": {"<mac>": {"first_seen": ..., "networks": {"192.168.1.0/24": {"ip": ..., "last_seen": ...}}}}}`. The old `{ip: mac}` file is migrated automatically on load (network guessed as the IP's /24, marked `migrated`). The user's real file (21 entries: 14 old network, 7 new) migrated with no device lost (tested on a copy).
**Behaviour:**
| Situation | Output |
|---|---|
| empty list, or `--baseline`, first scan | `[baseline] ip -> mac`, quietly trusted; later scans alert normally |
| new MAC | `[ALERT] new device` once, then known |
| known MAC on a new network | `[info]` (not an alert) |
| known MAC changed IP (DHCP) | `[info]` |
| an IP's trusted owner differs from who answers | `[ALERT] possible ARP spoofing`, **every scan**, owner not overwritten, attacker MAC not added |
**Design changes that came with it (explained to the user):** (1) the old code ended each pass with `known[ip] = mac`, so an attacker alerted once and was trusted afterwards; now the owner of an IP never changes automatically, so the spoof alert repeats (this closes the flaw listed since Build 15). (2) `scan()` returns a list of `(ip, mac)` pairs, not a dict, so when two devices claim one IP both are seen (a dict silently kept only one). (3) file is saved via temp file + rename. (4) `argparse` gives `--help`.
**Experiment:** `net/test_rogue_watch.py` (offline: fake scans, temp file, no root, real list untouched): 18 checks, **all pass**: migration, round trip, silent when nothing changes, new-device alert once, spoof alert on 3 consecutive scans with owner unchanged and attacker not added, duplicate-IP impostor seen, DHCP move is info, old-network device on new network is info, baseline quiet then newcomer alerts.
**Known limitations (not fixed):** a device that leaves the network for good still "owns" its old IP, so a legitimate new DHCP client given that IP raises a spoofing alert until the entry is edited out of the JSON (solved by `--forget`, see Build 25b); two devices swapping IPs between scans give a false alert; baseline trusts anything present at that moment; the JSON has no integrity protection; **not yet run live** (needs root): user to run `sudo python3 net/rogue_watch.py 192.168.1.0/24` and later on the old network.
**Free live test:** the old list contains the intentionally invalid MAC `82:fb:7c:57:fj:85` for `192.168.0.106` (the user's earlier test). On the old network the real device at that IP will now trigger `possible ARP spoofing` every scan, a real-network demonstration of the alert. The bogus entry is otherwise ignored.
**Not proven / open:** live scan with the new code; real ARP poisoning in an isolated lab.
### Build 25b: `--forget` (2026-12-30)
**Goal (user request):** remove a device from the trusted list, mainly the stale-owner limitation above.
**Usage:** `python3 net/rogue_watch.py --forget aa:bb:cc:dd:ee:ff [more MACs]`. No root and no scan needed; it edits the list and exits. It cannot be combined with a subnet or `--baseline`; a subnet is now optional in the parser but required unless `--forget` is given.
**What it does:** lower-cases the MAC, validates the format, removes the device, prints where it had been seen, and **frees the IPs it owned** (so a different device can take them without a spoof alert). Unknown or malformed MACs are reported and change nothing. The spoof alert itself prints the owner's MAC, which is exactly what you would pass to `--forget`.
**Trap (explained to the user):** a running watcher keeps the list in memory and rewrites the file every 30 s, so it would write a forgotten device straight back. **Stop the watcher (Ctrl+C), run `--forget`, restart it.** The tool prints this warning every time. I did not touch the user's real list; the user was running the watcher at that moment.
**Experiment:** 5 new offline checks (forget case-insensitive, frees the IP, a new owner then counts as a new device not a spoof, unknown MAC reported, invalid MAC rejected): all 23 checks pass. CLI checked on a throwaway copy of the list: forgot one device (22 -> 21 entries), second run says "not found", no arguments and `--forget` + subnet both give clear errors.
**Test fixes:** the test assumed the real list was in the old format; it now accepts either (the live watcher had already migrated it). "File untouched" became "no device lost", because a running watcher legitimately updates timestamps.
**Not proven:** `--forget` against the real list while the live watcher is stopped (user to try).

**Bug caught before it shipped (mine):** my first test file hard-coded the router's real MAC (copied from the user's device list). Committing it would have published a real device identifier on a public repo; the commit-and-push call was blocked, which prompted the review. Fix: the test now reads the router's MAC from the local list at run time. Then every one of the 21 real MACs was searched for in all tracked and about-to-be-committed files: no hits. **Lesson:** test fixtures made from real data are private data; scan what you are about to publish for values from your own private files, not just for key blocks. Also: use `git add <named files>`, not `git add -A`.

**Commands, results and fixes**
```
sudo python3 net/rogue_watch.py 192.168.1.0/24
sudo python3 net/rogue_watch.py 192.168.1.0/24 --baseline
python3 net/rogue_watch.py --forget <mac>            # stop the watcher first; use sudo if the list is owned by root
python3 net/test_rogue_watch.py
```
**Changed:** devices are remembered by MAC across networks, and a spoof alert repeats on every scan. The trusted owner is never overwritten.

### Build 26: MQTT end-to-end re-test (2026-12-30)
**Goal:** turn "reported by the user" into recorded evidence for Build 16's anonymous-rejection and ACL claims.
**Theory:** MQTT CONNACK code 5 = "not authorised". A QoS 0 publish gets **no acknowledgement**, so a publish that an ACL silently drops looks identical to one that worked: the only proof is on the subscriber side.
**Setup:** broker on 8883 only (TLS, our CA, cert valid for localhost and both LAN IPs), `allow_anonymous false`, users `sentinel` (full access) and `telemetry` (write only `sentinel/telemetry`). Clients use `-h localhost --cafile certs/ca.crt`.
**Results:**
| Check | Result | Evidence |
|---|---|---|
| a) no credentials | refused: `Connection Refused: not authorised`, CONNACK 5 | user pasted it; Claude re-ran it, same, exit code 5 |
| a2) no credentials and no CA file | TLS cannot be established (`Protocol error`) | Claude |
| a3) real user, wrong password | refused: `not authorised` | Claude |
| a4) plaintext port 1883 | `Connection refused`; zero listeners | Claude |
| b) `telemetry` publishes to `sentinel/telemetry` | silent in Terminal 2 (success); **appeared** in the full-access subscriber (`battery 42`) | Terminal 2 pasted; Terminal 1 **described by the user, not pasted** |
| c) `telemetry` publishes to `sentinel/cmd_vel` | silent in Terminal 2 (no error, as expected for QoS 0); **did not appear** in the subscriber | Terminal 2 pasted; Terminal 1 described by the user |
**Result:** MQTT marked **mitigated** (threat model, report). Caveat: b and c's subscriber side rests on the user's description because I do not have the broker passwords and could not watch Terminal 1 myself.
**Security finding (new):** the passwords for both MQTT users are weak: short, keyboard-walk style, and the `telemetry` one was pasted in a terminal and in a chat. They would fall to a wordlist attack in seconds (the very attack of Builds 12-13). TLS and ACLs protect the channel and the topics, but not a guessable password. **Fix pending (needs sudo):** long random passwords for both users, restart, re-run the checks. Passwords are deliberately never written into any file in this repo.
**Mistake caught before it shipped (mine):** my first draft of this chapter quoted the actual password. The commit-and-push call was blocked, nothing was written, and I rewrote it without the secret, then searched all tracked files for passwords. **Lesson:** describe a secret, never quote it; docs go to a public repo.
**User decisions (2026-12-30):** (1) replacing the weak MQTT passwords: *leave for now*; (2) purging the old SSH-lab password from public git history (commit `a6c04d2` onward, needs a force-push): *leave for now*. Both stay open in section 7 and in the report.
**Not proven:** TLS rejecting an expired or wrong-name certificate on the broker (only wrong CA/no CA seen); brute-force resistance of MQTT (no fail2ban jail for mosquitto).

**Commands, results and fixes**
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

### Build 27: SROS2 wire capture (2026-12-30), DONE
**Goal:** prove with a packet capture that SROS2 traffic is unreadable on the network (closes the "tampering / information disclosure" partial in the threat model).
**Theory:** ROS 2 sends each message as an RTPS packet over UDP; without security the message bytes sit in the packet in plain form. With governance `data_protection ENCRYPT` they should be scrambled. We send a Twist with `linear.x = 1234.5678` and search the capture for the 8-byte little-endian double of that value. Two programs on one machine would use Fast DDS shared memory, which never touches the network, so `FASTDDS_BUILTIN_TRANSPORTS=UDPv4` forces UDP.
**Design (controls first):** case *plain* (security off): robot must receive messages, capture must contain RTPS packets, marker must be **found** (proves the method can see plaintext). Case *secure* (robot + operator badges, Enforce): robot must still receive, RTPS packets must exist, marker must be **absent**. Also counts how often the text `cmd_vel` is visible (discovery protection is ENCRYPT, so it should disappear when secure).
**Tools:** `tcpdump` (installed; the user is not in a capture group, so it needs sudo). Script: `sros2/tests/wire_capture.sh` (only tcpdump runs as root; `-Z` hands the capture file back to the user). Captures go to `~/sentinel_wire_capture/` outside the repo (they contain raw LAN UDP traffic) and must be deleted afterwards.
**Bug on the first run (mine):** the script died with `AMENT_TRACE_SETUP_FILES: unbound variable`. The script used `set -u` (unset variable = error) and ROS's `setup.bash` reads variables it has not set yet. Fix: `set +u` while sourcing `sec.sh`, then `set -u` again. No capture had started.
**Result (second run):**
| case | capture | RTPS packets | robot received | marker bytes found | text `cmd_vel` |
|---|---|---|---|---|---|
| plain (security off) | 54,359 B | 132 | 15 | **15** | 2 |
| secure (Enforce, robot + operator badges) | 119,889 B | 183 | 14 | **0** | 3 |
CONTROL OK (the method sees plaintext: all 15 delivered commands are readable, 15 of 15). SECURE OK (traffic flowed, robot still received 14, the marker is absent). The secure capture is bigger because of the authentication handshake and the extra security data on every packet.
**Surprise (my prediction was wrong):** I predicted the text `cmd_vel` would be unreadable when secure. It appeared 3 times. I looked at the context instead of ignoring it: the three hits are the signed **permissions documents** (XML) of the robot and the operator, sent in plain text during the authentication handshake (`<topic>rt/cmd_vel</topic>` inside `<allow_rule>`). So the commands are hidden but the *policy* is readable.
**Theory:** DDS-Security protects different things separately: *authentication* (identity certificates, a handshake), *access control* (signed permissions and governance documents, which each side must be able to check, so they are exchanged first), *data protection* (encryption per topic, `data_protection_kind` ENCRYPT), and *RTPS/discovery protection*. The permissions document is signed (nobody can alter it) but not secret, because the peer needs it to decide what you may do. Encryption of the payload is why the marker disappears. Capture method: `tcpdump` copies packets at the network card; any machine that can see the traffic (same Wi-Fi, a mirrored switch port, a compromised router) can do the same.
**Consequence:** an eavesdropper cannot read or alter the commands, but learns which topics exist and which badge may use which. That is reconnaissance, not control. Residual risk logged in the threat model.
**Not proven:** only same-machine traffic was captured (forced UDP over the local interface), not a Mac-to-PC capture across the network; no test of an active attacker who replays recorded packets (SROS2 should reject them, untested).
**Cleanup:** `rm -rf ~/sentinel_wire_capture` (raw packet captures stay out of the repo).

**Commands, results and fixes**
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

### Build 28: key hygiene (2026-12-31), part 1 DONE
**Goal:** know where every private key lives, who can read it, and remove what is not needed. Read-only audit first (no key contents printed), then fixes.
**Theory:** a private key is only as safe as the file mode and folder around it. Mode `600` = owner only; `664` = every local user can read. Whoever holds a CA key can mint valid certificates (TLS) or badges (SROS2), so CA keys matter more than leaf keys. A *symlink's own* mode always shows as `777`; the mode that counts is the target's (`stat -L`).
**Findings:** (1) the SROS2 keystore was group/world-readable: `ca.key.pem` and the three enclave `key.pem` files `664`, folders `775` (set by `ros2 security create_keystore` and the umask, not chosen by anyone). (2) `certs/*.key` already `600`; installed broker key `640` owned by mosquitto; nothing key-like tracked in git. (3) Two stray old broker keys from 12-12 in the home and Downloads folders: their public-key fingerprints matched no current certificate (they predate the CA rotation). (4) `~/sros2_practice/` held throwaway practice keys. (5) The SROS2 keystore uses **one** CA key for both identity and permissions (`identity_ca.key.pem` and `permissions_ca.key.pem` are symlinks to `ca.key.pem`).
**Fixes:** `chmod -R go-rwx sros2_keystore` (files `600`, folders `700`). Re-ran the operator-to-robot positive control: robot received 9, 0 security errors, so nothing broke. Deleted the two stray keys and `~/sros2_practice/` (user approved).
**Mistake caught (mine):** I first reported two CA keys as `777` (world-writable). They were symlinks; the real file was `664`. Corrected after `ls -l` and `stat -L`. **Lesson:** `find -printf %m` and `ls` report a symlink's own mode; check the target.
**Expiry dates:** server, client and broker certs expire in **June 2027**; the CA on **13 Dec 2027**; the evil-CA test certs in Jan 2027.
**Part 2, rotation checker (2026-12-31):** `net/cert_expiry.sh [warn-days]` prints days left for each TLS and SROS2 certificate (public files only, never a key) and exits 1 if one is expired or inside the warning window (default 60 days). Tested both paths: threshold 400 flagged the 5 TLS certificates and exited 1; threshold 60 exited 0. First run: `ca.crt` 347 days left, server and client 162, broker 179 (installed copy matches); SROS2 CA and enclaves about 3,630 days (they are issued for 10 years, TLS ones for 6 to 12 months). So the TLS certificates are the ones that will expire first (June 2027). Renewal plan: re-issue leaf certificates by about April 2027 and the CA by about October 2027 (then re-issue every leaf under it). Run the checker now and then, for example monthly.
**Still open:** (a) move the CA keys (`certs/ca.key`, `evil_ca.key`, SROS2 `private/ca.key.pem`) to offline storage (needs a USB stick or a second machine; they are only needed to issue new certificates, badges or permissions); (b) ~~rotation reminders~~ checker written and now scheduled (systemd `cert-expiry.timer`, daily 09:00; see Build 29 scheduling note and `net/systemd/`); (c) the enclave keys must stay with their component.

**Commands, results and fixes**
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

### Build 29: ARP-spoof lab (2026-12-31), DONE (variant C not run)
**Goal:** test `rogue_watch.py` against real ARP spoofing without touching the home network.
**Lab:** four network namespaces (`gw`, `victim`, `mon`, `atk`) joined by veth cables to a bridge `br-lab` with no uplink; built by the user, isolation checked with `bridge link`. `net/lab/monitor.py` runs the real `scan()` and `check()` with a throwaway device list.
**Theory:** ARP has no authentication, so a host believes a forged reply. `scan()` sees only answers to its own question; it does not see what other hosts believe.
**Results so far:**
| Variant | User predicted | Result |
|---|---|---|
| A: forged reply aimed at the victim | spoofing alert | victim's table changed to the attacker's MAC; watcher silent; **caught by `gateway_check.py` on the victim** |
| B: attacker also answers the monitor's scan | spoofing alert | silent at first because of the bug below; **after the fix: `[ALERT] possible ARP spoofing`** (both MACs seen for the gateway) |
| C: attacker with no IP of its own | new device; later (12-31): both tools notice it | **skipped by the user, not tested.** Expected from A: the scan stays silent, because this attacker never answers it; `gateway_check.py` on the victim alerts, because the victim's table is wrong |

**Bug found by the lab:** `srp()` defaults to `multi=False` and keeps only the first answer per question, so the impostor's second answer was dropped before `check()` saw it. Fix: `multi=True`. The 23 offline tests missed it because they feed fake results to `check()` and never ran `scan()`; a test now covers the setting.
**Wrong predictions (mine):** B was expected to alert, twice. The first B attempt was also a bad test: the forged packet was sent before the scan started.
**Gap A, options:** (1) each host compares its own neighbour table with the trusted gateway MAC; (2) the watcher also listens passively for ARP replies, which catches forged frames that reach it (broadcast ones), not unicast ones on a switch; (3) prevention: static gateway entry, or Dynamic ARP Inspection on a managed switch. TLS and SROS2 limit what an interceptor gains. Option 1 is built; 2 and 3 are not.
**`net/gateway_check.py` (option 1):** compares the gateway's MAC in this machine's own ARP table with the MAC saved by `rogue_watch.py`. Read-only, no sudo on a normal host. Exit 0 match, 1 mismatch, 2 could not check (never reported as ok). On the PC: real router ok; deliberately wrong trusted MAC alerts; missing list and missing ARP entry give "cannot check".
**Lab proof (run by the user):** table flushed, gateway pinged: `[ok]` twice; one forged reply sent: `[ALERT]`. The clean result first shows that the packet caused the alert. An earlier alert without a clean "before" was not counted as proof.
**Observation:** the forged reply named the monitor's IP, yet the victim was poisoned too, because the Ethernet frame was a broadcast.
**Limits:** `gateway_check.py` protects only the host it runs on and trusts the baseline. The final monitor alert was caused by the listener answering the scan, not by the victim's poisoned table. Variant C not run. **Teardown:** namespaces and bridge removed by the user, checked.

**Scheduled (2027-01-01):** both checkers now run automatically as systemd timers (unit files in `net/systemd/`, install steps in `net/systemd/README.md`). `gateway-check.timer` runs `gateway_check.py` every 15 minutes (as user `vinay`, from the repo, read-only); `cert-expiry.timer` runs `cert_expiry.sh` daily at 09:00. A gateway mismatch (exit 1) or "cannot check" (exit 2) marks the unit **failed**, so `systemctl --failed` is the one-line health check; details go to the journal (`journalctl -u gateway-check.service`). Installed and verified: `systemctl list-timers` shows both armed (gateway next in ~15 min, cert at 09:03 next day); a manual `systemctl start gateway-check.service` printed `[ok] ... (matches the trusted MAC)` and exited 0. (The real gateway MAC is in the local journal only; it is deliberately not written into these public docs.)
**Bug (mine):** I told the user to stop the listener with `sudo kill %1`. `%1` is a shell job number that `sudo` cannot see, so it kept running. Stop it with `fg` then Ctrl+C, or by process number.

**Commands, results and fixes**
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

### Build 30: closing the security track (2026-12-31)
**Report v2** (`docs/security-report.md`): results through Build 29, and open items split into accepted, unfinished, untested and waiting for later phases.
**Next:** the untested items (section 7), then Phase 1, the simulated rover.
**Audit (2026-12-31):** the user asked whether everything was recorded. Found and fixed: the theory index stopped at Build 22, the Build 25 status was out of date, and Builds 7, 10 and 23 had no commands entry.
**Merge (2026-12-31):** the separate command log was folded into the build chapters above and removed, so there is one master file. Added from the original plan: project history, file map, Build 7, and the SSH, Suricata and MQTT debugging steps. Checking against the live settings found that `PermitRootLogin no` was recorded but never set.
**Cannot be recovered:** output of Builds 1-4, the first live ARP test, the MQTT subscriber's side, and the alert lines from the live watcher run.

### Build 31: stolen badge (2026-12-31), DONE
**Goal:** find out what a copied operator badge allows, and how to cancel it.
**Theory:** a badge is a certificate, its private key and a signed permission file. The robot checks that they are valid; it cannot tell who holds them.
**User's predictions:** (1) the robot will not obey a copied badge; (2) making a new operator badge from the same CA stops the stolen one.
**Setup:** throwaway keystore in `~/sentinel_badge_lab/keystore` (outside the repo, owner-only), with the same robot and operator policies as the real one.
```
export ROS_SECURITY_KEYSTORE=~/sentinel_badge_lab/keystore
source sros2/tests/sec.sh
ros2 security create_keystore ~/sentinel_badge_lab/keystore
ros2 security create_enclave ~/sentinel_badge_lab/keystore /sentinel/robot       # and /sentinel/operator
ros2 security create_permission ~/sentinel_badge_lab/keystore /sentinel/robot sros2/policies/robot.policy.xml    # and operator
```
**Control:** real operator badge to robot: 9 received, 0 security errors. So a later "0 received" will mean something.
**Test 1, stolen copy (run by the user):** only the operator's badge folder was copied (no CA key), and the sender read its badge from the copy.
```
cp -rL ~/sentinel_badge_lab/keystore/enclaves/sentinel/operator ~/sentinel_badge_lab/stolen/enclaves/sentinel/
robot_listen 12 ~/sentinel_badge_lab/stolen.log
( export ROS_SECURITY_KEYSTORE=~/sentinel_badge_lab/stolen; secure /sentinel/operator; python3 "$N" send 1.5 4 operator )
grep -c RECEIVED ~/sentinel_badge_lab/stolen.log
```
**Result:** the robot received 9 commands at the thief's speed (1.5; the control used 0.5), 0 security errors. **Prediction 1 was wrong:** the robot obeys. A valid badge works for whoever holds it, and nothing is logged as unusual.
**Test 2, new operator badge from the same CA (run by the user):** the old badge was moved away first, because `create_enclave` keeps an existing one.
```
mv ~/sentinel_badge_lab/keystore/enclaves/sentinel/operator ~/sentinel_badge_lab/operator_old
ros2 security create_enclave ~/sentinel_badge_lab/keystore /sentinel/operator
ros2 security create_permission ~/sentinel_badge_lab/keystore /sentinel/operator sros2/policies/operator.policy.xml
```
**Checked:** the two certificates have different fingerprints and the same issuer (`CN=sros2CA`), so the badge really was replaced.
**Result:** new badge 9 received, stolen badge **also 9**, 0 security errors. **Prediction 2 was wrong:** issuing a new badge does not cancel the old one. Both are signed by the CA the robot trusts, and the stolen one is valid until December 2036.
**Test 3, revocation list (run by the user):** the CA signs a list of cancelled badges, and the robot reads it from `crl.pem` in its own badge folder. `ca/ca.cnf` holds the settings (`database`, `crlnumber`, `default_md = sha256`, `default_crl_days = 30`), next to an empty `ca/index.txt` and a `ca/crlnumber` containing `01`.
```
cd ~/sentinel_badge_lab
CA="-config ca/ca.cnf -cert keystore/public/ca.cert.pem -keyfile keystore/private/ca.key.pem"
openssl ca $CA -revoke stolen/enclaves/sentinel/operator/cert.pem
openssl ca $CA -gencrl -out ca/crl.pem
cp ca/crl.pem keystore/enclaves/sentinel/robot/crl.pem
```
**Result:** new badge 9 received, stolen badge **0**. The serial on the list matches the stolen badge, not the new one.
**Test 4, bad and expired lists (scratch copies):** with rubbish in `crl.pem`, or with a list past its `Next Update` date, the robot **does not start at all**, so even the good badge gets 0. That is safe but stops the robot, so the list must be renewed on time.
| Situation | New badge | Stolen badge |
|---|---|---|
| Badge copied | not made yet | 9 |
| New badge issued | 9 | 9 |
| Stolen badge revoked | 9 | 0 |
| List expired | 0 (robot will not start) | not run |

**If a badge is stolen:** make a new badge, revoke the old one, put the list on every robot and node, restart them. If the CA key itself is stolen, a list does not help: replace the CA (Build 17).
**Limits:** the robot logged nothing about the refused thief, so theft can go unnoticed. The list protects only the nodes that have it. Not tested: whether a running robot picks up a new list without a restart, or keeps going when its list expires. The real keystore has no list, because no badge is revoked.

### Build 32: ROS 2 attacker on another machine (2027-01-01), DONE
**Goal:** repeat the stranger test across a network. Until now the robot and the stranger ran on the same computer.
**Theory:** a network namespace has its own network stack, so two of them joined by a virtual switch behave like two computers. `FASTDDS_BUILTIN_TRANSPORTS=UDPv4` stops ROS 2 from using shared memory, which would bypass the network.
**User's predictions:** security off, the robot obeys; security on, it does not.
**Setup (built by the user):** namespaces `robot` (10.98.0.1) and `other` (10.98.0.2) on the bridge `ros-lab`, same recipe as Build 29. Checked: only `veth-robot` and `veth-other` are attached, so the lab cannot reach the real network.
**Plan:** (1) security off, stranger drives: proves the two machines can talk; (2) security on, no badge; (3) security on, operator badge: proves a "0" in (2) is the guard and not a broken network.
**Commands** (one terminal per machine):
```
sudo ip netns exec robot sudo -u "$USER" -H bash        # terminal 1; use "other" in terminal 2
source sros2/tests/sec.sh
export FASTDDS_BUILTIN_TRANSPORTS=UDPv4
insecure                 ; python3 "$N" listen 0 40 motor_driver | tee /tmp/off.log     # terminal 1
insecure                 ; python3 "$N" send 1.5 6 stranger                             # terminal 2
secure /sentinel/robot   ; python3 "$N" listen 0 60 motor_driver | tee /tmp/on.log      # terminal 1
( insecure; python3 "$N" send 1.5 6 stranger )                                          # terminal 2
( secure /sentinel/operator; python3 "$N" send 0.5 6 operator )                         # terminal 2
```
**Results (run by the user, counts checked in the logs):**
| Security | Stranger (1.5) | Operator (0.5) |
|---|---|---|
| off | 15 received | not run |
| on | 0 received | 14 received |

Both predictions match. The robot logged no errors. Checked from the PC: the two shells are in different network namespaces, and packets crossed both cables. **Caveat (found in Build 33):** two namespaces on one host share `/dev/shm`, so the command *data* may have travelled over shared memory, not the wire; only discovery was confirmed on the wire. The stranger was still blocked (SROS2 is transport-independent), but a clean network test needs the `udp_only.xml` profile (Build 33). Re-run pending.
**Confirmed:** the user reports terminal 2 ran correctly (stranger started and finished) in the secured test, so the 0 is the guard refusing it, not a crashed sender. Output not pasted, so recorded as reported by the user.
### Build 33: replay and tamper (2027-01-01), DONE (closed by reasoning)
**Goal:** the last untested item. An eavesdropper cannot read the encrypted commands (Build 27); can they still harm the robot by *reusing* or *changing* recorded packets?
**Theory:** the governance the robot enforces sets `rtps_protection_kind=SIGN` and `data_protection_kind=ENCRYPT`. A signature over each message should make a changed byte fail; the signature also covers a counter / session id, so an exact copy should be seen as stale. The attacker never holds the session keys; it only copies bytes off the wire.
**User's prediction:** no, a replayed command will not drive the robot again.
**Tool:** `sros2/tests/replay_attack.py` reads a pcap of real encrypted `/cmd_vel` packets and re-sends them (`replay` = exact bytes; `tamper` = one byte flipped, checksums recomputed so only the DDS check can reject it).
**Design (controls first):** (1) security on, operator sends real commands while `tcpdump` on the other machine records them: the robot prints RECEIVED (the path works and the capture holds real commands); (2) replay those bytes: watch the robot; (3) tamper one byte: watch the robot; (4) a capture on the robot side proves the fake packets physically arrived, so "no RECEIVED" means the robot refused them, not that they were lost.
**Bug found mid-test (important):** the first run captured nothing. The robot's own wire held only 12 multicast discovery packets; the commands (19 received) never appeared as UDP. Cause: two network namespaces on one host **share `/dev/shm`** (`ip netns exec` does not isolate it), so Fast DDS used **shared memory** for the data even though `FASTDDS_BUILTIN_TRANSPORTS=UDPv4` was set. Shared memory bypasses the wire, so there is nothing to capture or replay.
**Consequence for Build 32:** its "across a network" result is weaker than written. Discovery crossed the wire; the data may have used shared memory. The block still holds (SROS2 refuses the stranger on any transport), but to call it a true network test it must be re-run with UDP forced. Flagged in that chapter.
**Fix:** `sros2/tests/udp_only.xml`, a Fast DDS profile that allows only UDPv4 and sets `useBuiltinTransports=false` (turning shared memory off). Loaded with `FASTRTPS_DEFAULT_PROFILES_FILE`. On a real robot the machines are separate, so traffic is always UDP; this profile makes one host behave that way.
**Decision (2027-01-01):** we stop here and record the theory rather than force the on-wire re-run. Reason: on this one host the two namespaces share `/dev/shm`, so Fast DDS keeps choosing shared memory for the data and the wire capture stays empty; chasing a clean capture on one PC fights the lab, not the robot. On a real robot the operator and robot are **separate machines**, so commands always travel as UDP and a recorded packet can be physically re-sent — the case the test was meant to stage.
**Conclusion (by reasoning, from the governance the robot already enforces):**
- *Tamper* (flip a byte): `rtps_protection_kind=SIGN` means every RTPS submessage carries a MAC over its bytes. One changed byte breaks the MAC, so the receiver drops the message before it reaches the app. Already demonstrated in spirit by Build 27 (the payload is also `data_protection ENCRYPT`, so the attacker cannot even aim the flip).
- *Replay* (resend exact bytes): the secure session includes key material and sequence/session state negotiated in the handshake the attacker never saw. A copied packet is outside the live session's window, so it is discarded as stale, not re-executed.
- *Key point:* the attacker only ever holds ciphertext copied off the wire; it never holds the session keys, so neither a changed nor a repeated packet can produce a valid, fresh, signed message. The SROS2 block is transport-independent — the shared-memory detour does not weaken it, it only stopped us staging the packets on one machine.
**Status:** closed by reasoning; a true on-wire replay would need two real machines (or the `udp_only.xml` profile plus separate `/dev/shm`), deferred to the hardware/sim phase. `udp_only.xml` and `replay_attack.py` are kept in the repo for that day.

---

## 6. Debugging log (all builds, cause -> fix -> lesson)
| Date | Symptom | Cause | Fix | Lesson |
|---|---|---|---|---|
| 12-05 | TLS client failed on Python 3.14 | CA lacked `keyUsage keyCertSign`; leaf lacked SAN/EKU | regenerate with proper extensions | strict X.509 checks |
| 12-07 | Self-scan `-sS` all "filtered" | not a firewall: full `nft` dump (01-01) is stock ufw, no custom drop, no docker/libvirt; a raw SYN scan aimed at the host's own address misread its own stack | confirmed on loopback: `-sS` and `-sT` now identical (22/8883 open, 9999 closed) | "filtered" from your own host is a scan artifact; confirm from a second machine |
| 12-08 | Hydra still succeeded after hardening | ran before restart took effect | `sshd -T`, re-attack | verify the live config |
| 12-09/10 | Suricata rule silent | live process loaded rules before the file was right; `-T` is a separate process | restart, read `suricata.log` | "loaded" is not "running" |
| 12-10 | `rogue_watch.py` missing | Build 6 marked done by assumption | wrote it | assumed is not done |
| 12-12 | Mosquitto wouldn't start | passwd `root:root 600` | chown/chmod | read the daemon's own log |
| 12-12 | Mosquitto TLS failed | certs under `/home`, not traversable | copy to `/etc/mosquitto/certs/` | parent dirs matter |
| 12-12 | ACL tests silent/refused | TLS replaced 1883; cert SAN is the IP; QoS 0 no ack | use `-p 8883 --cafile`, connect by IP, test from subscriber | silence proves nothing |
| 12-13 | Private keys public | no root `.gitignore` | rotate CA, untrack, purge | rotate first, purge second |
| 12-13 | Every rotation test "refused" | my unset `$TMPDIR`: server never started | rerun | a test that can't reach its target proves nothing |
| 12-13 | History check still found keys | `refs/original` + reflog | delete, `gc --prune=now` | rewriting is not purging |
| 12-14 | Hijack/guard tests invalid | `--no-daemon` on `pub`; CLI helper services blocked; wrong API calls | small real nodes; check signatures | attacker must prove it ran |
| 12-14 | Old permissions stayed after "apply" | empty XML elements rejected | remove them; read back | exit code is not proof |
| 12-16 | Test 3 passed for the wrong reason | node name mismatch crashed it early | node-name argument; rerun | ask *why* it was blocked |
| 12-16 | `sec.sh` vanished | scratch area cleaned | stored in repo | keep helpers in the repo |
| 12-16 | Pushed after a "1 private-key line" check | check printed but I didn't read it | verified it was report text | check before pushing |
| 12-30 | Doc draft quoted a real MQTT password (about to be pushed publicly) | wrote the finding with the secret inline | describe, never quote; searched tracked files for passwords | docs are public |
| 12-30 | Test file contained a real device MAC (about to be pushed publicly) | fixture copied from private data | read it at run time; searched all files for all 21 real MACs | scan outgoing files for your private values |
| 12-30 | `wire_capture.sh` died: `AMENT_TRACE_SETUP_FILES: unbound variable` | `set -u` plus ROS `setup.bash` reading unset variables | `set +u` around the `source` | strict shell modes and ROS setup files clash |
| 12-30 | My prediction "`cmd_vel` text invisible when secure" was wrong (3 hits) | permissions XML is signed, not secret, and travels in plaintext in the handshake | read the bytes around each hit | check surprises, do not wave them away |
| 12-31 | Reported two SROS2 CA keys as world-writable (`777`) | they were symlinks; `ls` and `find` show the link's own mode | `ls -l`, `stat -L`: real file was `664`; now `600` | check the target of a symlink, not the link |
| 12-31 | Watcher silent while an impostor answered for the gateway | Scapy `srp()` keeps one answer per question by default | `multi=True`, plus a test | tests with fake input do not cover the code that gathers it |
| 12-31 | 3 offline tests failed | tests hard-coded `192.168.1.50`, which a real device now uses | pick unused addresses | do not mix fixed test data with live data |
| 12-31 | `PermitRootLogin no` recorded as set, but missing from the live SSH config | the notes were never checked against the running system | notes corrected; setting it is open | check records against the live system too |
| 12-29 | Practice apply failed | policy file never created | wrote it | tell the user to create files |
| 12-29 | Minimal-policy node wouldn't start | `rosout` etc. not allowed | add the three start-up minimums | every node needs housekeeping |
| 12-30 | `plan.md` had duplicate sections | repeated `replace()` on a repeated heading | rewrite | never replace a non-unique heading |

---

## 7. Next steps (update after every step)
**User decisions (2026-12-31):** ignore the MQTT passwords and the old password in git history; leave the unfinished items (CA keys offline, scheduling the checkers). Document everything first, then **do the untested items before Phase 1**, in this order: (a) ~~stolen badge~~ done (Build 31), (b) ~~ARP variant C~~ skipped by the user (expected result in Build 29), (c) ~~ROS 2 attacker on another machine~~ done (Build 32), (d) ~~altered or replayed packets~~ closed by reasoning (Build 33, 2027-01-01). **All untested items handled; next is Phase 1 (Gazebo rover).**
1. ~~Self-check questions~~ done (Build 23); Permissive and node-name claims tested (Build 23b). Camera policy fixed and re-tested. Optional: retry Q4, Q6, Q7.
2. **MQTT passwords (DEFERRED by the user, 2026-12-30; risk accepted for now):** replace the two weak passwords (see Build 26) with long random ones; remember `mosquitto_passwd` as root resets file ownership (chown/chmod again) and restart; re-run the tests.
3. ~~SROS2 wire check~~ done (Build 27): payload hidden, permissions document readable. Delete `~/sentinel_wire_capture`. Optional: capture Mac-to-PC and try replaying recorded packets.
4. **Mac as attacker** vs ROS 2: *skipped for now (2026-12-31)*: the Mac has no ROS 2 installed (would need Docker or a native install). Also needs a temporary ufw rule for the Mac's IP only, removed afterwards. Would also cover the cross-machine capture and the packet-replay gap from Build 27.
5. **`rogue_watch.py`:** live run on the new network (2026-12-31): the user reports the real list now holds 25 devices (22 before the move), and predicted correctly that a phone joining after start-up gives `[ALERT] new device` (unknown MAC), not `[info]` (known MAC, new network or IP). The terminal output itself was not pasted, so the alert lines are not recorded. Flaw fixed and tested offline (Build 25). Real ARP-spoof lab done (Build 29). Still to do: the old network, where the `.106` test entry should fire a spoof alert.
6. **Key hygiene:** permissions fixed and stray keys deleted (Build 28). Rotation checker written (`net/cert_expiry.sh`) and ~~optionally schedule~~ now scheduled (systemd `cert-expiry.timer`, daily 09:00). Still to do: move the CA keys offline (USB or second machine) (leaf certs expire June 2027, CA 13 Dec 2027).
7. **Parked:** BLE watcher (`net/bt_watch.py`, bleak), IPv6 NDP, VLAN/guest isolation, rotating MACs, rogue APs (`nmcli dev wifi list`), MAC spoofing, multicast PC<->Mac, the `nft`/`iptables` check for the `-sS` result, Stage 0 leftovers (RTC clock fix, Timeshift snapshot), prompt-injection test once the agent exists.
8. ~~**SSH:** set `PermitRootLogin no`~~ done (2027-01-01); verified `permitrootlogin no` in `sshd -T`.
9. **Lab teardown done (2027-01-01):** the `robot`/`other` namespaces and `ros-lab` veth were already gone (namespaces do not survive a reboot); practice folders `~/sentinel_badge_lab`, `~/sentinel_wire_capture` removed. The repo keeps `replay_attack.py`, `udp_only.xml`, `cmd_vel_node.py`, `sec.sh`, `wire_capture.sh` for the hardware/sim phase.
10. **Monitoring automated (2027-01-01):** `gateway_check.py` (every 15 min) and `cert_expiry.sh` (daily 09:00) now run as systemd timers — unit files in `net/systemd/`, details in the Build 29 scheduling note. `systemctl --failed` surfaces a gateway mismatch.
11. **Build 11 scan mystery closed (2027-01-01):** the self-scan "filtered" was an artifact, not a firewall (see Build 11 resolution).
12. **After the untested items: Phase 1** (URDF rover in Gazebo), then hardware. Security track summarised in Build 30.
