# SENTINEL Rover: Project Plan and Progress Log

Living plan file. Rule (from the user, 2026-12-13): everything done, all debugging, and all theory taught goes here, appended per build. `lab-notes.md` keeps the raw lab record; `threat-model.md` keeps the STRIDE table.

## Goal
Learning project: a small patrol rover that sees (vision), watches the LAN for rogue devices, is commanded by an LLM agent, and is later attacked and hardened by its builder. Currently on the cybersecurity + networks track, on this Ubuntu 24.04 PC (Mac = second node / attacker for lab tests only).

## Working rules
- Build-first; explain concepts just-in-time (about 1/3 explanation, 2/3 hands-on); tie each build to a SENTINEL feature.
- Verify, don't assume: a change that looks applied is not proof. Check the service's own log or re-run the real test/attack.
- Scan and attack only this PC and the home network. Never brute-force real accounts.
- Never commit `certs/`, `*.key`, `known_devices.json`, `known_bt.json` (enforced by root `.gitignore` since Build 17).
- End each session with one next step.

## Roadmap (6-week networks/security track)
1. How networks work: DONE (Builds 1-4: TCP echo, UDP, Wireshark, threaded server)
2. Python sockets / pub-sub: DONE (multicast with Mac still parked)
3. Scapy: ARP scanner and rogue-device detector: DONE (Builds 5, 6, 15)
4. Crypto: CA, TLS, mutual TLS, STRIDE model: DONE (Builds 8-10, rotated in 17)
5. Attack and defend lab: DONE (Nmap 11, Hydra 12, hardening 13, Suricata 14)
6. Robot comms: MQTT security (Build 16, ACL verified by user), NEXT: ROS 2 topic hijack + SROS2, then final security report
Later phases: ROS 2 / Gazebo, hardware (Pi 5), perception (YOLO), RL navigation, OS deep-dive (PREEMPT_RT), LLM agent (tools: navigate_to, capture_image, scan_network, send_alert), final hardening.

## Build log (summary; details in lab-notes.md)
- Builds 1-6: sockets, TCP/UDP, threads, ARP scan, rogue watcher.
- Build 8-9: TLS then mutual TLS. Python 3.14 strict X.509 needed CA keyUsage keyCertSign and leaf SAN/EKU.
- Build 10: STRIDE threat model v1 (`docs/threat-model.md`).
- Build 11: Nmap recon of own PC. `-sT` vs `-sS` differences; self-scan is not what the LAN sees.
- Build 12-13: Hydra against own test account, then key-only SSH + ufw + fail2ban. Too-early re-test looked like a failure (restart timing); `sshd -T` + a fresh re-attack settled it.
- Build 14: Suricata. Default rules ignore scans; custom threshold rule added. `suricata -T` proves the file is valid, not that the live service loaded it; check `/var/log/suricata/suricata.log`.
- Build 15: ARP-spoof detector (`net/rogue_watch.py`). User confirmed the live test.
- Build 16: Mosquitto: password auth, TLS on 8883, per-topic ACLs. Verified by the user. Two permission bugs (below).
- Build 17: CA rotation after a key leak (below).

## Theory notes (taught just-in-time)
- **CA trust**: a client trusts a server because the server's cert chains to a CA the client already holds. Whoever holds `ca.key` can mint certs that everything trusting that CA accepts. A leaked CA key means the CA is dead, not weakened.
- **Rotation vs revocation**: for a private lab, rotating (new CA, re-issue, stop trusting the old one) is simpler than CRL/OCSP. Rotation protects services that switched; it does nothing about copies of the old key already public.
- **Git history is permanent**: `git rm` only stops tracking. Keys stay in every earlier commit and in any clone. Fix = rotate first, purge second (purge needs a force-push).
- **mTLS**: server sets `CERT_REQUIRED` and loads the CA used to verify client certs. Three negative cases: no cert, cert from another CA, old cert from a retired CA.
- **Why `.gitignore` in a subfolder is not enough**: patterns apply relative to that folder; `net/.gitignore` containing `certs/` never covered the root `certs/`.
- **MQTT QoS 0 publish gets no ack**: a silent publish is not proof an ACL allowed or denied it; verify from the subscriber side.
- **Mosquitto and file access**: the broker runs as user `mosquitto`; it needs read access to passwd/ACL/cert files and traversal rights on every parent directory (so keys under `/home/...` fail). Rewriting the passwd file with `mosquitto_passwd` can reset ownership.
- **Test hygiene**: a test whose target is not running proves nothing (Connection refused is not a TLS result).

## Debugging log (cause -> fix -> lesson)
- SSH hardening looked ineffective -> re-ran Hydra before the restart took effect -> verify the live config (`sshd -T`) then re-attack.
- Suricata rule silent -> running process had loaded rules before `local.rules` was correct -> restart, read `suricata.log`.
- Mosquitto would not start (pwfile) -> file `root:root 600` -> `chown mosquitto:mosquitto`, `chmod 640`.
- Mosquitto TLS failed -> certs under `/home` not traversable -> copy to `/etc/mosquitto/certs/` with correct owner.
- ACL test confusion -> TLS listener replaced 1883; cert SAN is the IP, so connect by IP not `localhost`.
- 2026-12-13 Private keys found in public GitHub repo (commit f14bdf3: `certs/*.key`, `net/ca.key`, `net/server.key`); no root `.gitignore`. Fix: root `.gitignore`, `git rm --cached`, new CA, re-issued server/client/mosquitto certs, old key files deleted from disk.
- 2026-12-13 `net/tls_client.py` used `cafile="ca.rst"` (typo) -> now `certs/ca.crt`; TLS echo and mTLS re-tested on the new chain.
- 2026-12-13 My first rotation test run showed Connection refused for every case because the server never started (unset `$TMPDIR` in my shell). Re-ran properly.
- 2026-12-13 Mosquitto log is mode 600 `mosquitto:mosquitto`; verified the broker via `openssl s_client` instead.
- 2026-12-13 A stray root-level `mosquitto.key` from before rotation did not match the new cert; deleted.

## Build 17: CA rotation (2026-12-13) - DONE
New `Sentinel Lab CA 2` (RSA 3072, `CA:TRUE,pathlen:0`). Leaf certs: server, client, mosquitto (SAN `IP:192.168.0.46`), plus a throwaway Evil CA for negative tests. Verified: valid cert accepted; no cert, evil-CA cert and the old leaked cert all rejected; broker serves new chain, old CA refused. Old key material deleted from disk. History purged on 2026-12-13 (see below).
Ops notes: new certs live in `certs/` (git-ignored); mosquitto uses copies in `/etc/mosquitto/certs/` (re-copy and restart after any re-issue). Leaf certs expire in 180 days, CA in 365 days.

## Build 17b: purge keys from git history (2026-12-13) - DONE
Steps: bundle backup, `git filter-branch --index-filter 'git rm -r --cached --ignore-unmatch certs net/ca.* net/server.* ...' --prune-empty -- --all`, then delete `refs/original/*`, `git reflog expire --expire=now --all`, `git gc --prune=now`, then `git push --force-with-lease=main:<old-sha>`. Verified: no key paths in any commit, no `BEGIN ... PRIVATE KEY` blob in the object database, and a fresh clone of GitHub shows the same. Backups (which held the keys) deleted afterwards.
Theory: `filter-branch` leaves the old commits reachable through `refs/original` and the reflog, so the first check after rewriting still "finds" the keys; they are only gone after those refs are deleted and `gc --prune=now` runs. `--force-with-lease` with an explicit expected SHA overwrites only the remote state you last saw, unlike a blind `--force`. Rewriting changes every commit hash from the first touched commit onward; any other clone must be re-cloned (`git fetch && git reset --hard origin/main`).
Limits: GitHub can still serve old commits by SHA, via forks or caches until its own GC (support can purge on request). That is why rotation, not purge, is what actually protects you.

## Build 18: ROS 2 setup (2026-12-13) - IN PROGRESS
Environment check (verified, not assumed): the PC runs **Ubuntu 26.04.1 LTS** (not 24.04 as the original plan said), Python 3.14.4, no ROS installed, no NVIDIA GPU (`nvidia-smi` missing), 70 GB free. ROS 2 **Jazzy only supports Ubuntu 24.04**, so it is the wrong target. The ROS apt repo has a `resolute` (26.04) suite and the current release is **Lyrical Luth** (patch release 2026/08/07). Confirmed in the repo index: ros-lyrical-ros-base, demo-nodes-py, sros2, ros2cli, rmw-fastrtps-cpp, rmw-zenoh-cpp, teleop-twist-keyboard, ros-dev-tools. Apt-source package: `ros2-apt-source_1.3.0.resolute_all.deb`. Plan: use Lyrical wherever the plan said Jazzy (commands and SROS2 concepts are the same).
Theory (just-in-time): ROS 2 nodes talk over DDS/RTPS. Discovery uses UDP multicast on the LAN (same mechanism as the parked multicast build); `ROS_DOMAIN_ID` only partitions traffic, it is not security. SROS2 adds DDS-Security: each node gets a certificate from a CA (same idea as our mTLS/CA work), plus signed permissions saying which topics it may publish/subscribe (same idea as mosquitto ACLs).
Status: DONE. User ran the install; verified `/opt/ros/lyrical`, `ROS_DISTRO=lyrical`, packages ros-base, demo-nodes-py, sros2, teleop-twist-keyboard, ros-dev-tools. Talker/listener demo passed with zero configuration (the listener heard every "Hello World" message). Discovery sockets seen on UDP 7400/7412/7413 (RTPS), default RMW, no security env vars set.

## Build 19: ROS 2 `/cmd_vel` hijack (2026-12-14) - DONE (attack half)
Setup (all on this PC, same ROS domain): stand-in robot = `ros2 topic echo /cmd_vel`; legit operator = `ros2 topic pub -r 1 /cmd_vel ... linear.x 0.1`; rogue node = `ros2 topic pub -r 10 /cmd_vel ... linear.x 2.0, angular.z 5.0` with no cert, no credentials. Result: robot executed rogue commands (28 of 36 received messages were the rogue 2.0 m/s; 8 were legit 0.1 m/s). Nothing asked the rogue node who it was. Matches threat-model rows /cmd_vel Spoofing and Tampering.
Theory: DDS topics are open by default; a publisher only needs the same domain ID and topic name/type. No authentication, no "who is allowed to command". Rate matters: the loudest publisher dominates a topic with no arbitration, which is why a real robot also needs a command-multiplexer/watchdog (threat model: Motors DoS/safety). Next half: SROS2 to block it.
Not yet tested: doing the same from the Mac (second machine). ufw on this PC allows only port 22, so the Mac's RTPS discovery (UDP 7400+) would be dropped; the same-machine result is the cleaner proof of the missing auth, and the Mac test needs a deliberate ufw rule for the lab.

## Build 20: SROS2 (2026-12-14 to 2026-12-16) - DONE
Done so far: `sros2_keystore/` created with `ros2 security create_keystore` (CA `CN=sros2CA`, 10-year validity), enclaves `/sentinel/robot` and `/sentinel/operator`; keystore added to `.gitignore` (verified with `git check-ignore`); keystore lives in the repo root, never committed.
Findings: generated governance is strict (unauthenticated participants rejected, discovery + data ENCRYPT, rtps SIGN). Generated permissions are NOT least-privilege: every enclave gets `rt/*` (all topics, publish and subscribe), so an authenticated-but-compromised node could still command the motors. Same lesson as the mosquitto ACL.
Plan: tighten permissions (robot subscribes only `rt/cmd_vel`; operator publishes `rt/cmd_vel`; both rosout/parameter_events; default DENY), add a `/sentinel/camera` enclave with valid certs but no `cmd_vel` right to test the authenticated-but-unauthorized case. Then run: legit operator works; no-credentials rogue blocked; camera-enclave rogue blocked.
Theory: DDS-Security = Authentication (cert signed by the keystore CA) + Access control (signed permissions.xml per enclave) + Cryptography (ENCRYPT/SIGN). Topic names are prefixed in DDS: `rt/` topics, `rq/` `rr/` services. User approved narrowing the badges (robot may only subscribe `cmd_vel`; operator may only publish `cmd_vel`). Camera enclave NOT created (user did not confirm it); `rt/odom` deferred.
Done: policy files `sros2/policies/{robot,operator}.policy.xml` (no secrets, tracked in git) applied with `ros2 security create_permission <keystore> <enclave> <policy>`. Read-back verified: robot publish = rosout, parameter_events (+ discovery); subscribe = cmd_vel; operator publish = cmd_vel, rosout, parameter_events; default DENY; permissions.p7s signature verifies against the keystore CA with `openssl smime -verify`.
Debugging: first attempt had empty `<services></services>`/`<actions></actions>` in the policy; `create_permission` rejected it (schema needs at least one child, or omit the element) and left the OLD permissions (`rt/*`) in place. Only the read-back of the generated permissions caught it, so the exit code alone is not proof. Fix: delete the empty elements (profile is a sequence of optional choices).
Test run 2026-12-14 (user approved the 3 tests) - NOT YET VALID, four mistakes/findings, none are security results:
1. First attempt used `ros2 topic pub --no-daemon`; only `echo` accepts that flag, so the rogue/robot-publisher never started and "0 messages received" proved nothing (test whose attacker never ran).
2. `ros2 topic echo` as the legit robot was blocked by the guard: the CLI creates helper services (`rq/_ros2cli_*/get_type_descriptionRequest`, plus parameter services) that the least-privilege policy does not allow. Security log: "topic not found in allow rule". Lesson: the policy enforced exactly what it said; debug tools need their own rights.
3. Switched to a small real node, `sros2/tests/cmd_vel_node.py` (listen | send). Two script bugs of mine: `rclpy.create_node()` rejects extra options (use `Node(...)`), and I guessed an argument (`start_type_description_service`) that this rclpy does not have. Check the signature, do not guess.
4. Even a real rclpy node starts `rq/<node>/get_type_descriptionRequest` / `rr/.../Reply`, blocked by the policy -> node fails to start properly, robot received 0 (still NOT a valid security result).
User approved (2026-12-16): add only each node's own `get_type_description` service (`<services reply="ALLOW"><service>motor_driver/get_type_description</service>`, same for `operator`). Applied, read back: robot publish = rr/motor_driver/get_type_descriptionReply, parameter_events, rosout; subscribe = rq/motor_driver/get_type_descriptionRequest, cmd_vel. operator: publish cmd_vel, rosout, parameter_events + its own Reply; subscribe only its own Request. Default DENY; signatures verify.

### Build 20 RESULTS (final, valid)
Setup: `ROS_SECURITY_ENABLE=true ROS_SECURITY_STRATEGY=Enforce ROS_SECURITY_KEYSTORE=<repo>/sros2_keystore ROS_SECURITY_ENCLAVE_OVERRIDE=<enclave>`; robot = `sros2/tests/cmd_vel_node.py listen`; senders = `... send <x> <secs> [name]`.
| Test | Who | Result |
|---|---|---|
| 1 | operator badge sends, robot badge listens | WORKS: robot received 12 messages, 0 security errors |
| 2 | stranger, security OFF, sends 2.0 m/s (sender log shows it ran: "publisher created", "done") | BLOCKED: robot received 0 |
| 3 | robot badge (node `motor_driver`) tries to publish `cmd_vel` | BLOCKED: `[SECURITY Error] rt/cmd_vel topic not found in allow rule`, `create_publisher() could not create data writer`, exit code 3, robot received 0 |
Not tested: stolen/valid badge used by an attacker (the badge IS the credential, so keystore private keys must stay private), the Mac as attacker (ufw allows only port 22), wire encryption (needs sudo tcpdump to capture and confirm payload is unreadable).

### Debugging story for Build 20 (cause -> fix -> lesson)
- `create_permission` rejected empty `<services></services>`; old `rt/*` permissions stayed in force -> only a read-back showed it -> remove empty elements. Exit code alone is not proof.
- `ros2 topic pub --no-daemon` is not a valid flag (only `echo` has it); attacker never started, "0 received" meant nothing -> always check the attacker's own output.
- `ros2 topic echo` was blocked: CLI tools create helper services the tight policy does not allow -> use small real nodes instead of widening the policy for a debug tool.
- My test script: `rclpy.create_node()` takes no extra options (use `Node(...)`); I guessed an argument (`start_type_description_service`) this rclpy lacks -> check the signature, do not guess.
- Every rclpy node starts `get_type_description`; policy needs that one service per node (user approved).
- Test 3 first "passed" for the wrong reason: script always named the node `operator`, so with the robot badge it died on its helper service before trying to publish. A pass for the wrong reason is not a pass -> added a node-name argument, re-ran, got the real `rt/cmd_vel` denial.
- Scratchpad `sec.sh` was cleaned between sessions -> recreated (keep helpers in the repo if they matter).

### Theory (Build 20)
- Authentication = who are you (badge = certificate signed by keystore CA). Authorization = what may you do (signed permissions.xml). Test 2 shows the first, Test 3 shows the second: a node WITH a valid badge still cannot drive if its permissions do not say so.
- Least privilege applies to helper services too; the policy name must match the node name.
- Strategy: `Enforce` = refuse to run without valid security. The default `Permissive` falls back to unsecured when the enclave is not found (documented behaviour, not tested here), so use Enforce.
- The governance file (generated) already requires authentication, encrypts discovery and data, and signs RTPS; that is why the unauthenticated stranger was never even discovered by the robot.
- Same pattern as earlier builds: mTLS (CA + client cert) and mosquitto ACLs (per-user topic rights).
Theory: in ROS 2 every node also exposes introspection/helper services (type description, parameters); least-privilege access control must account for them. Roles: reply = serves requests, request = sends them.
Next (needs user OK): run the real tests with `ROS_SECURITY_ENABLE=true ROS_SECURITY_STRATEGY=Enforce` and enclave selection: (1) operator + robot work, (2) rogue with no credentials is blocked, (3) wrong-direction test (robot enclave tries to publish cmd_vel) is blocked.

## Build 21: camera enclave + final report (2026-12-16) - DONE
Camera enclave `/sentinel/camera` created (`sros2/policies/camera.policy.xml`: publish `camera/image_raw`, rosout, parameter_events + own `get_type_description` reply). Read back and verified: badge signed by keystore CA (`openssl verify`: OK), permissions signature valid. Test 4 (valid camera badge, node `camera`, tries to publish `cmd_vel`): exit code 3, `[SECURITY Error] rt/cmd_vel topic not found in allow rule`, robot received 0. Proves authorization is enforced separately from authentication.
Final report written: `docs/security-report.md` (summary table, per-attack findings, cross-cutting "verify, don't assume" lesson, residual risks). Evidence rule used: items the user verified but did not paste (ARP live test, MQTT anonymous/ACL) are labelled "reported by the author, output not recorded", not claimed as observed. Not done: real ARP poisoning, prompt injection (agent not built).

## Next steps

## Build 20: SROS2 (2026-12-14 to 2026-12-16) - DONE
Done so far: `sros2_keystore/` created with `ros2 security create_keystore` (CA `CN=sros2CA`, 10-year validity), enclaves `/sentinel/robot` and `/sentinel/operator`; keystore added to `.gitignore` (verified with `git check-ignore`); keystore lives in the repo root, never committed.
Findings: generated governance is strict (unauthenticated participants rejected, discovery + data ENCRYPT, rtps SIGN). Generated permissions are NOT least-privilege: every enclave gets `rt/*` (all topics, publish and subscribe), so an authenticated-but-compromised node could still command the motors. Same lesson as the mosquitto ACL.
Plan: tighten permissions (robot subscribes only `rt/cmd_vel`; operator publishes `rt/cmd_vel`; both rosout/parameter_events; default DENY), add a `/sentinel/camera` enclave with valid certs but no `cmd_vel` right to test the authenticated-but-unauthorized case. Then run: legit operator works; no-credentials rogue blocked; camera-enclave rogue blocked.
Theory: DDS-Security = Authentication (cert signed by the keystore CA) + Access control (signed permissions.xml per enclave) + Cryptography (ENCRYPT/SIGN). Topic names are prefixed in DDS: `rt/` topics, `rq/` `rr/` services. User approved narrowing the badges (robot may only subscribe `cmd_vel`; operator may only publish `cmd_vel`). Camera enclave NOT created (user did not confirm it); `rt/odom` deferred.
Done: policy files `sros2/policies/{robot,operator}.policy.xml` (no secrets, tracked in git) applied with `ros2 security create_permission <keystore> <enclave> <policy>`. Read-back verified: robot publish = rosout, parameter_events (+ discovery); subscribe = cmd_vel; operator publish = cmd_vel, rosout, parameter_events; default DENY; permissions.p7s signature verifies against the keystore CA with `openssl smime -verify`.
Debugging: first attempt had empty `<services></services>`/`<actions></actions>` in the policy; `create_permission` rejected it (schema needs at least one child, or omit the element) and left the OLD permissions (`rt/*`) in place. Only the read-back of the generated permissions caught it, so the exit code alone is not proof. Fix: delete the empty elements (profile is a sequence of optional choices).
Test run 2026-12-14 (user approved the 3 tests) - NOT YET VALID, four mistakes/findings, none are security results:
1. First attempt used `ros2 topic pub --no-daemon`; only `echo` accepts that flag, so the rogue/robot-publisher never started and "0 messages received" proved nothing (test whose attacker never ran).
2. `ros2 topic echo` as the legit robot was blocked by the guard: the CLI creates helper services (`rq/_ros2cli_*/get_type_descriptionRequest`, plus parameter services) that the least-privilege policy does not allow. Security log: "topic not found in allow rule". Lesson: the policy enforced exactly what it said; debug tools need their own rights.
3. Switched to a small real node, `sros2/tests/cmd_vel_node.py` (listen | send). Two script bugs of mine: `rclpy.create_node()` rejects extra options (use `Node(...)`), and I guessed an argument (`start_type_description_service`) that this rclpy does not have. Check the signature, do not guess.
4. Even a real rclpy node starts `rq/<node>/get_type_descriptionRequest` / `rr/.../Reply`, blocked by the policy -> node fails to start properly, robot received 0 (still NOT a valid security result).
User approved (2026-12-16): add only each node's own `get_type_description` service (`<services reply="ALLOW"><service>motor_driver/get_type_description</service>`, same for `operator`). Applied, read back: robot publish = rr/motor_driver/get_type_descriptionReply, parameter_events, rosout; subscribe = rq/motor_driver/get_type_descriptionRequest, cmd_vel. operator: publish cmd_vel, rosout, parameter_events + its own Reply; subscribe only its own Request. Default DENY; signatures verify.

### Build 20 RESULTS (final, valid)
Setup: `ROS_SECURITY_ENABLE=true ROS_SECURITY_STRATEGY=Enforce ROS_SECURITY_KEYSTORE=<repo>/sros2_keystore ROS_SECURITY_ENCLAVE_OVERRIDE=<enclave>`; robot = `sros2/tests/cmd_vel_node.py listen`; senders = `... send <x> <secs> [name]`.
| Test | Who | Result |
|---|---|---|
| 1 | operator badge sends, robot badge listens | WORKS: robot received 12 messages, 0 security errors |
| 2 | stranger, security OFF, sends 2.0 m/s (sender log shows it ran: "publisher created", "done") | BLOCKED: robot received 0 |
| 3 | robot badge (node `motor_driver`) tries to publish `cmd_vel` | BLOCKED: `[SECURITY Error] rt/cmd_vel topic not found in allow rule`, `create_publisher() could not create data writer`, exit code 3, robot received 0 |
Not tested: stolen/valid badge used by an attacker (the badge IS the credential, so keystore private keys must stay private), the Mac as attacker (ufw allows only port 22), wire encryption (needs sudo tcpdump to capture and confirm payload is unreadable).

### Debugging story for Build 20 (cause -> fix -> lesson)
- `create_permission` rejected empty `<services></services>`; old `rt/*` permissions stayed in force -> only a read-back showed it -> remove empty elements. Exit code alone is not proof.
- `ros2 topic pub --no-daemon` is not a valid flag (only `echo` has it); attacker never started, "0 received" meant nothing -> always check the attacker's own output.
- `ros2 topic echo` was blocked: CLI tools create helper services the tight policy does not allow -> use small real nodes instead of widening the policy for a debug tool.
- My test script: `rclpy.create_node()` takes no extra options (use `Node(...)`); I guessed an argument (`start_type_description_service`) this rclpy lacks -> check the signature, do not guess.
- Every rclpy node starts `get_type_description`; policy needs that one service per node (user approved).
- Test 3 first "passed" for the wrong reason: script always named the node `operator`, so with the robot badge it died on its helper service before trying to publish. A pass for the wrong reason is not a pass -> added a node-name argument, re-ran, got the real `rt/cmd_vel` denial.
- Scratchpad `sec.sh` was cleaned between sessions -> recreated (keep helpers in the repo if they matter).

### Theory (Build 20)
- Authentication = who are you (badge = certificate signed by keystore CA). Authorization = what may you do (signed permissions.xml). Test 2 shows the first, Test 3 shows the second: a node WITH a valid badge still cannot drive if its permissions do not say so.
- Least privilege applies to helper services too; the policy name must match the node name.
- Strategy: `Enforce` = refuse to run without valid security. The default `Permissive` falls back to unsecured when the enclave is not found (documented behaviour, not tested here), so use Enforce.
- The governance file (generated) already requires authentication, encrypts discovery and data, and signs RTPS; that is why the unauthenticated stranger was never even discovered by the robot.
- Same pattern as earlier builds: mTLS (CA + client cert) and mosquitto ACLs (per-user topic rights).
Theory: in ROS 2 every node also exposes introspection/helper services (type description, parameters); least-privilege access control must account for them. Roles: reply = serves requests, request = sends them.
Next (needs user OK): run the real tests with `ROS_SECURITY_ENABLE=true ROS_SECURITY_STRATEGY=Enforce` and enclave selection: (1) operator + robot work, (2) rogue with no credentials is blocked, (3) wrong-direction test (robot enclave tries to publish cmd_vel) is blocked.

## Next steps
1. Remaining optional hardening of Build 20 (needs the user): wire-encryption packet capture (sudo), Mac as attacker (needs a temporary ufw rule).
2. Re-run and record MQTT anonymous + ACL tests (user reported done, output not captured) and the live ARP test; fix the rogue_watch "trust after one alert" flaw.
2. Update threat model MQTT row to mitigated (user verified ACL), then assemble the final security report from `threat-model.md` + `lab-notes.md`.
3. Parked: BLE watcher, IPv6 NDP, rogue APs, MAC spoofing, multicast PC<->Mac, `nft`/`iptables` check for the earlier `-sS` filtered result.
