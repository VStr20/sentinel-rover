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
| `/cmd_vel` | Spoofing | Rogue node publishes motion commands | High | SROS2 per-node certificates | planned |
| `/cmd_vel` | Tampering | Commands modified on the LAN | High | SROS2 encryption and signing | planned |
| ROS 2 discovery | Information disclosure | RTPS multicast reveals topics and nodes | Low | `ROS_DOMAIN_ID`, SROS2, separate VLAN | planned |
| Camera stream | Information disclosure | Plain RTSP/WebRTC sniffed | High | TLS/SRTP, no unencrypted RTSP | planned |
| MQTT | Spoofing, Tampering | Anonymous publish/subscribe | Medium | Auth, TLS, topic ACLs | planned |
| Echo test server | Information disclosure | Plaintext sniffed | Medium | TLS | mitigated (Build 8) |
| Echo test server | Spoofing | Unauthorized client connects | High | Mutual TLS | mitigated (Build 9) |
| SSH on Pi | Spoofing, Elevation | Password brute force | High | Key-only login, ufw, fail2ban | planned |
| LLM agent | Elevation of privilege | Prompt injection via camera text or network data | High | Tool allowlist, argument validation, human confirmation for motion, rate limits | planned |
| LLM agent | Repudiation | No record of why a tool ran | Medium | Log prompt, tool, arguments, result | planned |
| Any service | Denial of service | Flooding, Wi-Fi jamming | Medium | Rate limits, local fail-safe stop, physical e-stop | planned |
| Motors | Denial of service, safety | Link lost while moving | High | Watchdog: stop if no command for N ms | planned |
| `rogue_watch.py` | Spoofing | Attacker clones a known MAC | Medium | ARP-spoof detector (IP-to-MAC changes) | planned |
| `rogue_watch.py` | Tampering, Repudiation | `known_devices.json` edited | Low | File permissions, git-ignored, hash | open |
| `rogue_watch.py` | Information disclosure | First-run baseline trusts anything present | Medium | Manual review of the baseline | open |
| Wi-Fi / BLE | Spoofing | Rogue AP or BLE device invisible to ARP | Medium | BLE watcher, `nmcli dev wifi list` | open (parked) |
| CA keys | Information disclosure | `ca.key` leaked or committed | High | `certs/` git-ignored, keep CA key offline | partial |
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
