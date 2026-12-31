# SENTINEL Lab Notes

Scope: my own machines and my own home network only. No scanning of college, hostel or public networks.

## 2026-12-07: Build 11, recon of my own PC

**Target:** my Ubuntu PC, `192.168.0.46`
**Tool:** Nmap 7.98
**Scanner:** run from the PC itself (not yet from the Mac)

### Scan log

| # | Command | Time | Result |
|---|---|---|---|
| 1 | `nmap -sT -p- 192.168.0.46` | 1.65 s | `22/tcp open ssh`; 65534 ports closed (`conn-refused`) |
| 2 | `nmap -sT -p- 192.168.0.46` (repeat) | 1.65 s | Same as #1 |
| 3 | `sudo nmap -sS -p- 192.168.0.46` | 104.00 s | `22/tcp open ssh`; 65534 ports **filtered** (`no-response`) |

### What I observed

- **Only SSH (port 22) is exposed.** Every other TCP port is closed or filtered.
- **Closed vs filtered:**
  - *Closed* means the host answered with a reset (RST). The port is reachable but nothing is listening.
  - *Filtered* means no answer at all. The packets were silently dropped, which usually means a firewall.
- **The SYN scan took 104 s against 1.65 s for the connect scan.** Nmap waits and retries on ports that never answer. That is a cost of silent dropping to a scanner.
- **The two scan types disagreed about the same machine.** First guess: `ufw` dropping raw SYN packets. **Disproven:** `sudo ufw status` reports `inactive`. Cause still unknown. Candidates: other firewall rules (nftables/iptables), or how Nmap sends raw packets to its own IP address.
- **Mac scan:** Nmap on the Mac reported "host seems down" for `192.168.0.46`. Not yet diagnosed (default ping probe blocked, router Wi-Fi client isolation, or a different subnet).

### Caveat

A scan from the PC against its own IP is not what the rest of the network sees. The real result needs a scan from another device (the Mac), and that is currently failing.

### Mac-side results (2026-12-07/08)

- Connectivity confirmed: ping works, Nmap reaches the PC, **SSH login from the Mac succeeded** (`ssh vinay@192.168.0.46`).
- `nmap -sV -p22 192.168.0.46` from the Mac:
  ```
  PORT   STATE SERVICE VERSION
  22/tcp open  ssh     OpenSSH 10.2p1 Ubuntu 2ubuntu3.8 (Ubuntu Linux; protocol 2.0)
  ```
- Two attempts at `nmap -p- 192.168.0.46` (full 65535-port scan) from the Mac printed only the start banner and never finished/printed results in the time available. Not investigated further — the targeted `-sV -p22` scan already confirms SSH is the only service we care about right now. Revisit if a full inventory of all ports from the Mac's perspective is needed later.

### Still to do

- [ ] `sudo nft list ruleset` and `sudo iptables -S` on the PC to look for firewall rules other than ufw (explains the earlier self-scan "filtered" result on the -sS scan; still unresolved, low priority)
- [ ] Wireshark on the real interface (`ip.addr == 192.168.0.46 && tcp.port == 22`): compare `-sT` (full handshake) with `-sS` (SYN, SYN-ACK, RST)
- [ ] Repeat the scan from the Mac and compare with the results above

### Findings feeding the threat model

- SSH is the only network service. It is the main attack surface for now (threat model row: "SSH on Pi", status `planned`).
- `ufw` is inactive, so there is no host firewall configured through ufw. Enabling it is part of the hardening step.
- Mac-to-PC connectivity and SSH login are both confirmed working.
- SSH version is OpenSSH 10.2p1 (Ubuntu 2ubuntu3.8) — current, no known unpatched CVEs at time of writing. The real risk here is password-based auth, not the software version. That's what the Hydra test below targets.

## 2026-12-08: Build 12, brute force

**Test account:** `sentinel-test`, a disposable local account created only for this exercise, own password, never used anywhere else.

### Run 1: before hardening

From the Mac (`192.168.0.128`): `hydra -l sentinel-test -P passlist.txt ssh://192.168.0.46`. Cracked in **7 seconds**. Password found: own custom password, not one of the common guesses from my own list — a reminder that "custom" doesn't mean "strong" if it's short/guessable.

`journalctl -u ssh -f` on the PC during the attack showed:
- Many parallel connection attempts (Hydra runs tasks concurrently)
- Several `Failed password` lines
- One `Accepted password for sentinel-test`
- After the failed attempts, OpenSSH 10.x's **built-in `srclimit_penalise`** kicked in: an automatic ~18 s per-source penalty on an IP generating repeated failures. This is a feature of modern OpenSSH itself, not something I configured — a partial, out-of-the-box mitigation worth noting, though it only slows an attacker down, it doesn't stop them.

### Hardening applied

1. `sudo nano /etc/ssh/sshd_config` → `PasswordAuthentication no`, `PermitRootLogin no` (**correction 2026-12-31:** `PermitRootLogin` is not in the live config)
2. `sudo systemctl restart ssh`
3. `sudo ufw allow OpenSSH && sudo ufw enable` → confirmed active, only port 22 allowed
4. `sudo apt install fail2ban`, enabled, jail `sshd` active

### Run 2: immediately after hardening — unexpectedly still succeeded

Hydra from the Mac succeeded again in 5 seconds, a password the user had chosen (deliberately not recorded here). This looked like the hardening had failed outright. Diagnosed methodically instead of guessing:

| Check | Command | Result |
|---|---|---|
| Config override by an included file? | `grep -r PasswordAuthentication /etc/ssh/sshd_config /etc/ssh/sshd_config.d/` | Only the main file sets it, to `no` — disproven |
| Live resolved config | `sudo sshd -T \| grep -i passwordauthentication` | `passwordauthentication no` — correctly active |
| Keyboard-interactive/PAM fallback? | `sudo sshd -T \| grep -i kbdint` | `no` — also correctly disabled, disproven |
| fail2ban doing its job? | `sudo fail2ban-client status sshd` | Jail active, failures counted, Mac not yet banned (under maxretry threshold) |

So the configuration was **genuinely correct** by the time it was checked. The most likely explanation for the Run 2 "success": it was fired before `systemctl restart ssh` had fully taken hold — a timing issue during the hardening sequence itself, not a persistent misconfiguration.

### Run 3: decisive re-test

With the config freshly verified correct, re-ran Hydra from the Mac while watching `journalctl -u ssh -f` live. Result: **Hydra reports the server "does not support password authentication"** — a flat, immediate rejection, not a slow crack. This confirms the hardening is now genuinely effective.

### Lesson

A config change that "looks" applied (file edited, service restarted, no error shown) isn't proof it's actually in effect. The only real proof is re-running the attack and watching the live server-side log — this is the same principle SROS2 enclaves rely on later: verify security claims by testing them, not by reading the config once.

### Remaining checklist

- [x] Hydra brute force demonstrated (Build 12)
- [x] Key-only SSH enforced, verified via `sshd -T` and a real re-attack
- [x] `ufw` active, port 22 only
- [x] `fail2ban` installed and running
- [ ] `sudo nft list ruleset` / `sudo iptables -S` — still-unresolved, low-priority loose end from Build 11 (why `-sS` self-scan showed "filtered")
- [x] Install Suricata, read its alerts for the Nmap/Hydra traffic generated in Builds 11-13
- [ ] ARP-spoofing detector exercise (extends `rogue_watch.py`)
- [ ] Delete `sentinel-test` account now that hardening is confirmed (`sudo userdel -r sentinel-test`)

## 2026-12-09/10: Build 14, Suricata (IDS)

**Install:** `sudo apt install suricata`, `sudo suricata-update`, `sudo systemctl enable --now suricata`. Confirmed running, actively capturing traffic on `wlp0s20f3` (zero packet drops throughout).

**Finding 1 — default rules don't flag recon.** Default ET ruleset (53718 signatures) is built around known-bad signatures (malware C2, suspicious DNS, exploit patterns) — a plain Nmap port scan matched nothing, even though Suricata was clearly seeing the traffic (packet/SYN counters climbed during the scan). An IDS with default rules watches for known threats, not for "someone is scanning me" — that requires a deliberate detection rule.

**Custom rule added** (`/var/lib/suricata/rules/local.rules`, included via `rule-files:` in `suricata.yaml`):
```
alert tcp any any -> $HOME_NET any (msg:"POSSIBLE PORT SCAN detected"; flags:S; detection_filter: track by_src, count 20, seconds 10; sid:1000001; rev:1;)
```
Flags any source sending 20+ bare SYN packets to the home network within 10 seconds — a simple behavioral heuristic rather than a signature match.

**Finding 2 — a real debugging lesson: "loaded correctly" and "running correctly" are different claims.** After adding the rule and restarting the service, nothing fired for a long time despite the scan clearly hitting the PC (confirmed via Suricata's own packet/flow counters). `suricata -T` (the config test-load command) kept reporting the rule loaded fine (53719 rules, 0 failed) — which was true, but irrelevant: `-T` spins up a separate, throwaway process just to validate config syntax and exits immediately; it never touches the actual running service.

The real cause was in Suricata's own engine log (`/var/log/suricata/suricata.log`, not systemd's journal — Suricata logs its startup/engine state to its own file): the **live** process's most recent real restart had logged `Warning: detect: No rule files match the pattern /var/lib/suricata/rules/local.rules` and loaded only the default 53718 rules — because at that exact moment the file wasn't yet in its final, correct state. By the time later `-T` checks passed, the file *was* fixed, but the already-running service was never told to reload again, so it kept serving stale rules indefinitely.

**Fix:** `sudo systemctl restart suricata` once the file was confirmed correct, verified via `suricata.log` showing `53719 rules successfully loaded` with no warning on that specific restart (not just via `-T`, which proves nothing about the live service).

**Result:** Re-ran `nmap -Pn -sT -T4 -p1-1000 192.168.0.46` from the Mac. `fast.log` immediately showed repeated `POSSIBLE PORT SCAN detected` alerts (sid 1000001) against `192.168.0.46:53` from the Mac's IP. Confirmed working.

**Lesson (same one as the SSH hardening near-miss in Build 13):** a config change that "looks" applied — file edited, syntax validated, service shows "active" — isn't proof it's actually in effect in the running process. The only real proof is checking the live process's own startup log for what it actually loaded, and/or re-running the attack and watching for the real result.

### Threat model updates
- Add a row (or update an existing one) marking network-layer recon/scanning detection as mitigated via the custom Suricata rule — see `threat-model.md`.

## 2026-12-13: Build 17, CA rotation after a key leak

**Discovery.** While picking up from the earlier session I found `git ls-files` listing `certs/ca.key`, `server.key`, `client.key`, `evil_ca.key`, plus `net/ca.key` and `net/server.key`. They were committed in `f14bdf3` and pushed; the GitHub repo is public. The only `.gitignore` was `net/.gitignore` (`certs/`), which does not cover the root `certs/` folder. Why it matters: whoever holds `ca.key` can mint certificates that every service trusting that CA accepts (mTLS server, MQTT broker), so the CA is not "weakened", it is compromised.

**Containment (local, not pushed).** Root `.gitignore` (keys, CSRs, `.srl`, `certs/`, `known_*.json`), then `git rm --cached` on every tracked key/cert. Files stay on disk. History still contains the keys.

**Rotation.** Old material moved to `certs/compromised-old/` (git-ignored, kept only as a test fixture). New `Sentinel Lab CA 2` (RSA 3072, `CA:TRUE,pathlen:0`, keyCertSign/cRLSign), then server, client and mosquitto leaf certs from the existing `.ext` profiles, plus a fresh `Evil CA` for negative tests. Leaf certs 180 days.

**Verification (real handshakes, not just `openssl verify`).**

| mTLS client presents | Result |
|---|---|
| New client cert | accepted, echo returned |
| No cert | `certificate required` |
| Cert from Evil CA | `unknown ca` |
| Old leaked client cert + key | `unknown ca` |

Mosquitto (8883): after copying new `ca.crt`/`mosquitto.crt`/`mosquitto.key` to `/etc/mosquitto/certs/` and restarting, `openssl s_client` shows issuer `Sentinel Lab CA 2` verifying OK, while a client trusting only the old CA gets `self-signed certificate in certificate chain`. Files in `/etc/mosquitto/certs/` byte-identical to the new ones.

**Mistakes/gaps worth remembering.**
- My first test run had no server running (unset `$TMPDIR`) and every client printed `Connection refused`. That was not a TLS result; a test that cannot reach the target proves nothing.
- The mosquitto log is mode 600 `mosquitto:mosquitto`, so verification used the live listener instead of the log.
- Rotation does not undo the leak: old keys stay valid for anyone trusting the old CA and remain in public git history.

**Still open from Build 15/16.** Live ARP-spoof test (needs sudo; `known_devices.json` held an invalid MAC `...:fj:85`); `rogue_watch.py` overwrites the trusted MAC after the first spoof alert, so the attacker is trusted from then on; MQTT anonymous-rejection and ACL tests not yet run; decide whether to purge history (force-push to a public repo) and whether to keep the CA key off this machine.

### Build 17b: history purge (2026-12-13)
Rewrote history with `git filter-branch` (no `git-filter-repo` installed) to drop `certs/` and the old `net/` CA/server files from every commit, cleared `refs/original` and the reflog, ran `git gc --prune=now`, and force-pushed with `--force-with-lease` pinned to the previous remote SHA. Checks: no key paths in any commit; no private-key blob in the object database; fresh clone of GitHub clean. Gotcha: right after the rewrite the same check still reported the keys, because `refs/original/*` and the reflog kept the old commits alive. Commit hashes changed (f14bdf3 -> 7097922 and everything after). Old key files deleted from disk; backups deleted after verification.

## 2026-12-14: Builds 18-19, ROS 2 install and `/cmd_vel` hijack

**Environment surprise.** The PC is Ubuntu 26.04.1, not 24.04. Jazzy supports only 24.04; the ROS apt repo has a `resolute` suite and the current distro is Lyrical Luth. Installed `ros-lyrical-{ros-base,demo-nodes-py,sros2,teleop-twist-keyboard}`, `ros-dev-tools` via `ros2-apt-source_1.3.0.resolute_all.deb`. Checked package availability in the repo index before giving the install commands.

**Verify:** `source /opt/ros/lyrical/setup.bash`, `ros2` works, talker/listener demo: every message heard. Discovery sockets on UDP 7400/7412/7413.

**Attack:** stand-in robot echoing `/cmd_vel`, legit publisher 0.1 m/s at 1 Hz, rogue publisher 2.0 m/s + spin at 10 Hz with no credentials. Robot received 8 legit and 28 rogue messages; the rogue commands dominated. Same-machine test; the Mac test is blocked by ufw (only 22 open) until a lab rule is added.

## 2026-12-14 to 12-16: Build 20, SROS2 blocks the `/cmd_vel` hijack

Keystore and enclaves (`/sentinel/robot`, `/sentinel/operator`) created with `ros2 security`; least-privilege policies in `sros2/policies/` applied with `create_permission` and read back from the generated `permissions.xml`. Tests with `sros2/tests/cmd_vel_node.py` (security `Enforce`):
- operator badge -> robot badge: robot received 12/12 messages, 0 security errors.
- stranger with no badge: sender ran, robot received 0.
- robot badge trying to publish `cmd_vel`: `[SECURITY Error] rt/cmd_vel topic not found in allow rule`, publisher not created.

Lessons: (1) read back what a tool generated, an exit code is not proof; (2) a test that "passes" for the wrong reason (node name mismatch crashed the sender early) is not a pass: check why it was blocked; (3) tight policies must also cover helper services every node starts (`get_type_description`); (4) the keystore's private keys are now the crown jewels. Full story and theory in `docs/plan.md`.

## 2026-12-29/30: Build 22, guided replay of the ROS part
User re-learned the ROS 2 / SROS2 work in six lessons (talker/listener, hijack, practice keystore, default-permissions review, tightening, three tests). Key outputs: minimal policy (only `cmd_vel`) -> node failed with `[SECURITY Error] rt/rosout topic not found in allow rule`; adding `rosout`, `parameter_events`, own `get_type_description` -> exit 0. Three tests: works (12 received) / blocked (0) / blocked (exit 3). Discovery check: robot sees 1 publisher with the operator running, 0 with the badgeless stranger. Full detail in `docs/plan.md` Build 22 and `docs/ros-walkthrough.md`.

## 2026-12-30: Builds 24-25, network change, broker cert, rogue_watch redesign
New network: PC is 192.168.1.17 (was 192.168.0.46). Broker certificate re-issued with SAN `localhost, 127.0.0.1, 192.168.1.17, 192.168.0.46`, installed by the user, verified with `openssl s_client` (`-verify_ip` for IPs; `-verify_hostname` wrongly reports mismatch for an IP). `rogue_watch.py` rewritten: devices keyed by MAC with per-network IPs, `--baseline`, spoof alert repeats and the trusted owner is never overwritten; old file migrated automatically (21 entries kept). Offline tests `net/test_rogue_watch.py`: 18/18 pass. Live run pending. Details in `docs/plan.md` Builds 24-25.

## 2026-12-30: Build 26, MQTT end-to-end re-test
Anonymous publish over TLS: `Connection Refused: not authorised` (CONNACK 5). No CA file: TLS fails. Wrong password: refused. Port 1883: closed. `telemetry` user: publish to `sentinel/telemetry` delivered to the full-access subscriber; publish to `sentinel/cmd_vel` silently not delivered (QoS 0: no error either way). MQTT marked mitigated; weak passwords found, replacement pending. See `docs/plan.md` Build 26.

## 2026-12-30: Build 27, wire capture of ROS 2 traffic
`tcpdump -i any udp` while the operator sent `cmd_vel` with a marker speed (1234.5678) to the robot. Security off: 15 of 15 delivered commands readable in the capture. SROS2 Enforce: robot still received 14, marker found 0 times. Surprise: the text `cmd_vel` still showed 3 times in the secure capture; it is the signed permissions XML sent in plaintext during the handshake (policy visible, commands hidden). First run failed on `set -u` vs ROS `setup.bash` (fixed). Details and theory in `docs/plan.md` Build 27.

## 2026-12-31: Build 29, ARP spoofing in an isolated lab
Four network namespaces on a bridge with no uplink. A forged reply changed the victim's gateway MAC while `rogue_watch.py` stayed silent, because a scan only sees answers to its own question. New `net/gateway_check.py` on the victim: `[ok]` before the forged reply, `[ALERT]` after. With an attacker answering the scan, the watcher also stayed silent at first: Scapy's `srp()` keeps one answer per question unless `multi=True`. After the fix it saw both MACs and alerted. Details in `docs/plan.md` Build 29.
