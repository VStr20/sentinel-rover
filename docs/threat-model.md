# SENTINEL Threat Model (v1)

Method: STRIDE per component. Status values: `mitigated`, `planned`, `open`.
Scope: my own robot and my own home network only.

STRIDE = **S**poofing, **T**ampering, **R**epudiation, **I**nformation disclosure, **D**enial of service, **E**levation of privilege.

## 1. Assets

- Physical safety (robot motion near people and objects)
- Camera images (privacy of the room)
- Command channel (`/cmd_vel`, agent tools)
- CA private keys and node certificates
- Robot host (Raspberry Pi) and the Linux PC
- Integrity of the device inventory (`known_devices.json`)

## 2. Architecture and trust boundaries

```
 [Camera][IMU][Encoders]        (hardware, trusted)
        |
   [Pi: ROS 2 nodes] ---UDP multicast/RTPS---> [ROS 2 peers]   <- boundary: LAN
        |  MQTT (telemetry)  |  RTSP/WebRTC (video)
   [Broker] ------------------+-----------> [Operator PC]       <- boundary: LAN
        |
   [LLM agent] --tool calls--> navigate_to / capture_image / scan_network / send_alert
        |                                                      <- boundary: cloud API
   [rogue_watch.py] --ARP--> LAN devices
```

Trust boundaries: the LAN (any device on it is untrusted by default), the cloud LLM API, and physical access to the robot.

## 3. STRIDE table

| Component | Threat | How | Impact | Mitigation | Status |
|---|---|---|---|---|---|
| `/cmd_vel` | Spoofing | Rogue node publishes motion commands | High | SROS2 per-node certificates and per-topic permissions (Enforce) | mitigated (Build 20 same-machine; Build 32 across a network in an isolated two-namespace lab: no-badge stranger on another machine received 0, operator 14) |
| `/cmd_vel` | Elevation of privilege | A compromised node WITH a valid badge (e.g. camera) tries to drive | High | Per-enclave least-privilege permissions (camera may publish `camera/image_raw` only) | mitigated (Build 20, test 4: valid camera badge refused `rt/cmd_vel`) |
| `/cmd_vel` | Tampering | Commands modified on the LAN | High | SROS2 encryption and signing | mitigated (Build 27: packet capture, marker speed readable 15/15 with security off, 0 found with SROS2; robot still received; same-machine capture only) |
| SROS2 handshake | Information disclosure | Eavesdropper reads the signed permissions documents (which topics exist, which badge may publish or subscribe) | Low | None needed for control: documents are signed, so they cannot be changed; accepted | accepted (Build 27: topic names seen 3 times in the secure capture, all inside permissions XML) |
| SROS2 badges | Spoofing | A copied badge (certificate and key) is used by an attacker | High | Owner-only key files; revocation list `crl.pem` on each node; new CA if the CA key leaks | partial (Build 31: the robot obeys a copied badge, a new badge does not cancel it, a revocation list does; theft is not detected, and an expired list stops the robot from starting) |
| SROS2 policy | Elevation of privilege | Several nodes share one enclave; profiles merge, so a weak node inherits a strong node's topic rights (tested: `beta` published `cmd_vel` with `alpha`'s rights) | Medium | One enclave (badge) per component | mitigated by design (Build 23b; applied: robot, operator, camera each have their own) |
| ROS 2 discovery | Information disclosure | RTPS multicast reveals topics and nodes | Low | `ROS_DOMAIN_ID`, SROS2, separate VLAN | planned |
| Camera stream | Information disclosure | Plain RTSP/WebRTC sniffed | High | TLS/SRTP, no unencrypted RTSP | planned |
| MQTT | Spoofing, Tampering | Anonymous publish/subscribe | Medium | Password auth, TLS on 8883 (served cert verified with `openssl s_client`), topic ACLs | mitigated (Build 26: anonymous, wrong-password and plaintext-port attempts refused; ACL: allowed topic delivered, forbidden topic not delivered). Residual: weak passwords (replace), no brute-force lockout for mosquitto |
| Echo test server | Information disclosure | Plaintext sniffed | Medium | TLS | mitigated (Build 8) |
| Echo test server | Spoofing | Unauthorized client connects | High | Mutual TLS | mitigated (Build 9) |
| SSH on PC/Pi | Spoofing, Elevation | Password brute force | High | Key-only login (`PasswordAuthentication no` + `KbdInteractiveAuthentication no`, verified via `sshd -T`), ufw (port 22 only), fail2ban | mitigated (Build 13, re-attack confirmed failure) |
| SSH on PC/Pi | Information disclosure | `nmap -sV` reveals exact version (OpenSSH 10.2p1, confirmed current, no known CVE) | Low | Keep patched; version alone isn't the main risk here | mitigated (patched) |
| Any network service | Information disclosure (recon) | Port scanning (Nmap) to map open services before attacking | Medium | Suricata IDS with a custom scan-detection rule (20+ SYNs/10s from one source, since default ET rules don't flag recon) | mitigated (Build 14) |
| LLM agent | Elevation of privilege | Prompt injection via camera text or network data | High | Tool allowlist, argument validation, human confirmation for motion, rate limits | planned |
| LLM agent | Repudiation | No record of why a tool ran | Medium | Log prompt, tool, arguments, result | planned |
| Any service | Denial of service | Flooding, Wi-Fi jamming | Medium | Rate limits, local fail-safe stop, physical e-stop | planned |
| Motors | Denial of service, safety | Link lost while moving | High | Watchdog: stop if no command for N ms | planned |
| `rogue_watch.py` | Spoofing | Attacker answers ARP for a trusted device's IP | Medium | Per-network IP-owner check; alerts every scan while it lasts, owner never overwritten (Build 25); keeps every ARP answer (Build 29) | mitigated for attackers that answer the scan (Build 29: detected live in an isolated lab, after fixing a bug that hid the second answer) |
| Host ARP table | Spoofing | Forged ARP reply poisons one host; the network scan cannot see it | Medium | `net/gateway_check.py` compares the host's gateway MAC with the trusted one | partial (Build 29: detected live in the lab; must run on each host, not scheduled, trusts the baseline; detects, does not prevent) |
| `rogue_watch.py` | Tampering, Repudiation | `known_devices.json` edited | Low | File permissions, git-ignored, hash | open |
| `rogue_watch.py` | Information disclosure | Baseline trusts anything present when it is taken | Medium | Explicit `--baseline` flag only for new networks; manual review of the printed list | open |
| Wi-Fi / BLE | Spoofing | Rogue AP or BLE device invisible to ARP | Medium | BLE watcher, `nmcli dev wifi list` | open (parked) |
| CA keys | Information disclosure | `ca.key` leaked or committed | High | Root `.gitignore`, keys untracked, CA rotated (Build 17), keep CA key offline | partial (old CA retired and purged from git history; new CA key still lives on this PC, not offline) |
| Logs | Repudiation | Logs overwritten or lost | Medium | Persistent journald, remote copy | planned |

## 4. Attacks to demonstrate (feeds the final security report)

1. Hijack `/cmd_vel` from a second node (Week 6), then block it with SROS2.
2. Anonymous MQTT publish, then block it with auth, TLS and ACLs.
3. SSH brute force against my own weak password, then key-only login plus fail2ban.
4. ARP spoofing in an isolated lab, detected by my script.
5. Prompt-injection text shown to the camera, blocked by agent guardrails.

## 5. Open questions

- Which video protocol will the robot use?
- Does the agent run in the cloud or locally?
- Does the Pi need its own VLAN or guest network?

## Change log

- v1: initial draft after Builds 1-9 (TCP, UDP, threads, ARP scan, rogue watcher, TLS, mutual TLS).
- v1.1: added recon findings from Build 11 (only port 22 exposed, OpenSSH 10.2p1 confirmed current).
- v1.2: SSH brute-force row marked mitigated after Build 12-13 (Hydra attack demonstrated, key-only auth + ufw + fail2ban applied, re-attack confirmed rejected; see lab-notes.md for the full diagnostic story, including the false alarm where an in-progress restart briefly made the hardening look ineffective).
- v1.3: added network recon row, marked mitigated after Build 14 (Suricata installed, custom portscan-detection rule added and verified against a real Nmap scan; see lab-notes.md for the debugging story around a stale running process serving an outdated ruleset).
- v1.4: CA key leak found during review: private keys (`certs/*.key`, `net/ca.key`) had been committed in f14bdf3 and pushed to the public repo. Untracked and git-ignored; CA rotated (Build 17) and old CA verified as rejected by the mTLS server and the MQTT broker. History later purged with filter-branch and force-pushed (v1.5). MQTT row marked partial after Build 16.
- v1.5: git history rewritten to remove all key material (`certs/`, `net/ca.*`, `net/server.*`); verified in a fresh clone. Residual risk: GitHub may keep old commits reachable by SHA or in forks/caches until its own garbage collection; irrelevant for trust because the old CAs are retired everywhere.
- v1.6: `/cmd_vel` hijack demonstrated on ROS 2 Lyrical (Build 19); mitigation (SROS2) still planned.
- v1.7: `/cmd_vel` spoofing marked mitigated after SROS2 (Build 20) with three valid tests; tampering row partial pending a packet capture. Residual risks: the keystore private keys are the credential (stored on this PC, git-ignored); stolen-badge and Mac-as-attacker cases untested.
- v1.8: camera enclave added; authenticated-but-unauthorized publish to `/cmd_vel` refused (Build 20, test 4). Final report written: `docs/security-report.md`.
- v1.10: camera policy fixed (`_buf_cpu` topic allowed); a camera-badge attacker can spoof images but not drive.
- v1.9: tested that SROS2 permissions are per badge, not per node name (Build 23b); a camera-policy bug was found (hidden `_buf_cpu` topic).
- v1.11: `rogue_watch.py` now keyed by MAC across networks with repeating spoof alerts (Build 25); broker certificate re-issued for the network change (Build 24).
- v1.16: stolen badge tested (Build 31); new row for SROS2 badges.
- v1.15: ARP-spoof lab (Build 29): scan bug fixed, spoofing detected live; new row for single-host ARP poisoning with `gateway_check.py`.
- v1.14: key hygiene audit (Build 28): SROS2 keystore tightened from group/world-readable to owner-only; stray pre-rotation keys deleted. CA keys still on the daily PC.
- v1.13: wire capture (Build 27) confirms `/cmd_vel` payload encryption; tampering row mitigated; new accepted row for the plaintext permissions documents. Not tested: cross-machine capture, replay of recorded packets.
- v1.12: MQTT marked mitigated after end-to-end re-test (Build 26); new finding: weak MQTT passwords.
