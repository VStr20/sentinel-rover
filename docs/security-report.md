# SENTINEL Rover: Security Report (v2, end of the security track)

Author: VStr20 · Period: 2026-11-29 to 2026-12-31 · Scope: my own machines and home network only, no hardware yet.
Companion documents: `docs/threat-model.md` (STRIDE table), `docs/lab-notes.md` (raw results), `docs/plan.md` (master file: plan, theory, commands, results, bugs and fixes per build).

## 1. Summary

SENTINEL is a planned patrol rover. Before building the hardware I attacked and hardened the software and network pieces it will depend on, one at a time: attack first, fix second, then re-attack to prove the fix.

| # | Attack demonstrated | Fix | Re-test result |
|---|---|---|---|
| 1 | SSH password brute force (Hydra) cracked a test account in 7 s | Key-only SSH, ufw, fail2ban | Hydra: "does not support password authentication" |
| 2 | Port scan (Nmap) maps services; default IDS rules did not notice | Custom Suricata rule (20+ SYNs / 10 s) | Alert `POSSIBLE PORT SCAN detected` (sid 1000001) fired on a real scan |
| 3 | Private keys (incl. the CA key) found committed in a public GitHub repo | New CA, certs re-issued, keys untracked, git history rewritten | Old client cert rejected by mTLS server (`unknown ca`); fresh clone has no key paths |
| 4 | Anonymous MQTT (plaintext) | Password auth, TLS on 8883, per-topic ACLs | Anonymous, wrong-password and plaintext-port attempts refused (observed); ACL verified from the subscriber side (allowed topic delivered, forbidden dropped; subscriber output described by the author). Weak passwords found, replacement pending |
| 5 | ROS 2 `/cmd_vel` hijack: a program with no credentials drove the robot | SROS2 keystore, per-node badges, least-privilege permissions, `Enforce` | No-badge sender ignored; robot badge cannot publish `cmd_vel`; a valid camera badge cannot either. Packet capture: 15 of 15 commands readable without SROS2, 0 with it |
| 6 | ARP spoofing: forged replies redirect a machine's traffic | `net/rogue_watch.py` (network scan) and `net/gateway_check.py` (each host's own ARP table) | Both alerted on real spoofing in an isolated lab, after the lab exposed a bug in the scan |

Overall: each attack in the table was fixed or made detectable, and then re-tested. Items 2 and 6 are detection, not prevention. The most valuable finding was my own mistake (item 3).

## 2. Method and rules
Attack and defend loop per build; explain concepts only when a build needed them; "verify, don't assume" (below). Only my own machines and network; Hydra only against a throwaway account that has since been deleted; keys, certs and device lists never committed (root `.gitignore`).

## 3. Findings in detail

### 3.1 SSH brute force (Builds 12-13)
- Attack: Hydra from the Mac against a weak test account on the PC succeeded in 7 s. Server log showed many `Failed password` and one `Accepted password`; OpenSSH's built-in per-source penalty (`srclimit_penalise`, 18 s) engaged only after the attempts: a partial built-in mitigation I had not configured.
- Fix: `PasswordAuthentication no` and `KbdInteractiveAuthentication no` (checked with `sshd -T`), ufw active with only port 22, fail2ban `sshd` jail.
- False alarm worth keeping: a re-run right after the change still "succeeded", because it ran before the restart took effect. Two config-override theories (an `Include` file, keyboard-interactive auth) were disproved with `sshd -T` before the real cause (timing) was found. Final re-run: password authentication rejected outright.
- Status: mitigated. Residual: the SSH key itself must be protected; fail2ban banning was not exercised (Hydra stayed under its threshold).

### 3.2 Recon and detection (Builds 11, 14)
- Nmap showed only port 22 open (OpenSSH 10.2p1, current). A self-scan and a LAN scan differ: from the PC itself a SYN scan showed ports as "filtered" and a connect scan as "closed"; ufw was inactive at the time, so my first explanation (ufw) was wrong. The cause was never found (open item: check `nft`/`iptables`).
- Suricata's default ruleset (53,718 rules) did not flag a port scan. A custom rule did. Debugging lesson: `suricata -T` validated the file but the running service had loaded rules before the file was correct; the engine's own log (`/var/log/suricata/suricata.log`) showed it. A restart plus a real re-scan proved it.
- Status: mitigated (detection, not prevention).

### 3.3 Key leak and CA rotation (Builds 17, 17b)
- Found: `certs/*.key`, `net/ca.key`, `net/server.key` committed in `f14bdf3` and pushed to a public repo; the only `.gitignore` lived in `net/` and did not cover the root `certs/`.
- Why it matters: whoever holds a CA key can mint certificates that everything trusting that CA accepts.
- Response: root `.gitignore`; keys untracked; new CA (`Sentinel Lab CA 2`) with re-issued server, client and broker certs; old key files deleted; history rewritten with `git filter-branch` and force-pushed with `--force-with-lease`; then verified in a fresh clone (no key paths, no `PRIVATE KEY` blob).
- Test: old (leaked) client cert and key -> `unknown ca`; no cert -> `certificate required`; foreign CA -> `unknown ca`; broker serves the new chain and refuses a client that trusts only the old CA.
- Mistakes on the way (mine): a first test run had no server running ("Connection refused" is not a TLS result); a first history check "still found" keys because `filter-branch` keeps `refs/original` and the reflog.
- Status: partial. GitHub can serve old commits by SHA or via forks until its own cleanup; the new CA key still lives on this PC rather than offline.

### 3.4 MQTT (Build 16)
- Mosquitto with `allow_anonymous false`, password file, TLS on 8883 using a certificate from the project CA, and per-topic ACLs (a `telemetry` user limited to `sentinel/telemetry`).
- Two permission bugs found by reading the daemon's own log, not systemd's: password file owned by root (broker could not read it), then certificates under `/home/...` (broker could not traverse the home directory); fixed by copying to `/etc/mosquitto/certs/`.
- Test hygiene: QoS 0 publishes give no acknowledgement, so silence proves nothing; ACLs must be checked from the subscriber side. Connect by IP, because the certificate name is the IP.
- Re-test (Build 26): no credentials -> `not authorised` (CONNACK 5); wrong password -> refused; plaintext port 1883 closed; `telemetry` user: allowed topic delivered, `sentinel/cmd_vel` silently not delivered (QoS 0 gives no error, so this is checked at the subscriber).
- New finding: the MQTT passwords are weak (short, keyboard-walk style) and one was pasted into a chat. TLS and ACLs do not help against a guessable password; replace both and consider a lockout.
- Status: mitigated, with the weak-password follow-up open.

### 3.5 ROS 2 `/cmd_vel` hijack and SROS2 (Builds 18-20)
- Environment: Ubuntu 26.04 (not 24.04), so ROS 2 Lyrical Luth instead of Jazzy.
- Attack (same machine): stand-in robot echoing `/cmd_vel`; legitimate operator at 0.1 m/s, 1 Hz; unauthenticated rogue at 2.0 m/s plus spin, 10 Hz. The robot received 8 legitimate and 28 rogue messages: no authentication, and the louder publisher dominates.
- Fix: SROS2 keystore with enclaves `robot`, `operator`, `camera`. Generated permissions allowed every topic (`rt/*`), which I narrowed: robot may only subscribe `cmd_vel`; operator may only publish it; camera may only publish `camera/image_raw`. Each node also needs its own `get_type_description` helper service allowed. `Enforce` strategy.
- Results (all with security on):

| Test | Result |
|---|---|
| Operator badge -> robot badge | works, 12 of 12 received |
| Stranger, no badge | ignored, robot received 0 (sender confirmed running) |
| Robot badge tries to publish `cmd_vel` | refused: `rt/cmd_vel topic not found in allow rule` |
| Camera badge (valid) tries to publish `cmd_vel` | refused, same error, robot received 0 |

- Mistakes and lessons: `create_permission` rejected an invalid policy but left the old permissive one in place (only a read-back showed it); a test script crashed on a name mismatch and made a block look successful for the wrong reason; I guessed an API argument that did not exist. Authentication and authorization are separate: a valid badge is not a licence to drive.
- Status: spoofing mitigated (same-machine test). Reading commands off the network: mitigated (Build 27 capture; the signed permission files stay readable, which is accepted). A stolen badge works until it is revoked (Build 31). Not tested: altered or replayed packets, an attacker on another machine.

### 3.6 Rogue devices and ARP spoofing (Builds 5, 6, 15, 25, 29)
- `net/rogue_watch.py` scans every 30 s, remembers devices by MAC across networks, and alerts on new devices and on a second device answering for a trusted address. An early flaw (it trusted the attacker after one alert) was fixed in Build 25.
- Lab: four network namespaces on a virtual switch with no link to the real network. A forged ARP reply changed the victim's gateway MAC.
- Bug found by the lab: Scapy keeps only the first answer per question by default, so an impostor answering alongside the real gateway was never seen. The offline tests had missed it because they used made-up scan results. Fixed with `multi=True`; the live re-test alerted.
- Blind spot found by the lab: a scan cannot see a lie told to one machine. `net/gateway_check.py` closes it by checking the machine's own ARP table: `[ok]` before the attack, `[ALERT]` after.
- Status: detection works; nothing prevents the attack. Remaining limits: `gateway_check.py` must run on every host (now scheduled on this one, every 15 min, via systemd); both tools trust the first baseline; the device list has no integrity protection; IPv6, BLE and randomised MACs are not covered.

### 3.7 Key hygiene (Build 28)
- The SROS2 private keys were readable by every local user, because of the tool's default file modes. Now owner-only, and the robot test still passes.
- Old broker keys and a practice keystore were deleted. `net/cert_expiry.sh` reports days left; the first certificates expire in June 2027.
- Status: partial. The CA keys are still on the daily-use PC.

## 4. Cross-cutting lesson: verify, don't assume
Several of the bugs above shared one shape: something looked applied and was not, or looked blocked for the wrong reason.
- SSH hardening "failed" because of restart timing; Suricata "loaded" a rule the running process never read; mosquitto "configured" but could not read its own files; `create_permission` "succeeded" but changed nothing; a SROS2 test "blocked" an attacker that had crashed on startup.
- The watcher passed all its offline tests, yet missed a real impostor, because the tests never ran the scan itself.
- Rule I now apply: after every change, read it back from the running component, and make the attacker prove it actually ran before believing a block.

## 5. What stays open
**Risks I chose to accept for now**
1. The MQTT passwords are weak (Build 26). Fix this before the broker carries real robot traffic.
2. An old password for a deleted test account is still in the public git history. The account no longer exists.

**Not finished**
3. The CA keys are on the daily-use PC. Move them to offline storage.
4. ~~`gateway_check.py` and `cert_expiry.sh` run only by hand.~~ Scheduled (2027-01-01) as systemd timers: the ARP check every 15 min, the cert check daily; a gateway mismatch shows in `systemctl --failed`. Units in `net/systemd/`.
5. The device list and its first baseline have no integrity protection.

**Not tested**
6. ~~An attacker on another machine against ROS 2, and altered or replayed packets.~~ Tested: Build 32 staged a second machine (a network namespace) — with security off a stranger drove the robot; with security on it was blocked. Build 33 (replay/tamper) is closed by reasoning: on one host the two namespaces share `/dev/shm`, so Fast DDS used shared memory and the packets never reached the wire to be recorded; the SIGN+ENCRYPT governance defeats both a flipped byte (broken MAC) and an exact replay (stale session), and the attacker never holds the session keys. A true on-wire replay is deferred to the hardware/sim phase (two real machines). Caveat: Build 32's "across a network" claim is also weakened by the shared-memory detour; the block holds on any transport, but a clean wire test waits for separate machines.
7. ~~A stolen badge.~~ Tested in Build 31: it works until it is put on a revocation list. Theft is not detected.
8. The ARP variant where the attacker has no address of its own (skipped; expected to be missed by the scan and caught by `gateway_check.py`).
9. ~~The unexplained "filtered" result from the Build 11 self-scan.~~ Resolved (2027-01-01): not a firewall. The full `nft` dump is stock ufw with no custom drop (docker/libvirt inactive), and a loopback scan showed `-sS` and `-sT` identical (22/8883 open, 9999 closed) — the original "filtered" was an artifact of aiming a raw SYN scan at the host's own address. Confirmed earlier from a second machine (the Mac saw only 22).

**Waiting for later phases**
10. Prompt injection against the LLM agent, video stream protection, motor watchdog and emergency stop, central logging, Wi-Fi and BLE rogue devices.

## 6. What this shows
Each security control here (certificate-based identity, per-topic permissions, detection of recon, key hygiene) maps directly to the robot: the same CA ideas protect the MQTT broker and the ROS 2 graph, and the same "who may do what" thinking will constrain the LLM agent's tools. The hardware phase should start from the threat model, not add security afterwards.
