# ROS 2 and SROS2: a study guide for SENTINEL (Builds 18-21)

Written for review. Read top to bottom once, then use the replay lessons to re-run everything yourself.
Everything here was run on this PC (Ubuntu 26.04, ROS 2 Lyrical Luth). Results quoted are real, from `docs/plan.md` and `docs/lab-notes.md`.

---

## Part 1. The ideas

### 1.1 What ROS 2 is
A robot is many small programs (**nodes**): one reads the camera, one drives the motors, one decides. ROS 2 is the plumbing that lets them send each other messages.

Messages travel on named channels called **topics**. Think of radio channels:
- a node that **publishes** on a topic is talking on that channel;
- a node that **subscribes** is listening to it.

The important topic for us is `/cmd_vel` ("command velocity"). Whatever is published there tells the motors how fast to go (`linear.x` = forward speed in m/s, `angular.z` = spin).

### 1.2 How nodes find each other
Nodes use a protocol called **DDS** (Data Distribution Service). On start-up each node shouts on the local network by **UDP multicast**: "I'm here, I publish X, I listen to Y." Other nodes hear and connect. You saw its sockets on UDP ports 7400, 7412, 7413. You never configure addresses; discovery is automatic.

That convenience is the problem.

### 1.3 The problem (Build 19)
By default there is **no authentication and no authorization**. A program only needs to be on the same network, in the same *domain* (`ROS_DOMAIN_ID`, default 0), and use the right topic name and type. `ROS_DOMAIN_ID` only separates groups of nodes; it is not security.

Our demo: a stand-in robot listened on `/cmd_vel`; a legitimate operator sent 0.1 m/s at 1 message per second; a stranger sent 2.0 m/s plus a spin at 10 per second. Result: the robot received 8 legitimate and 28 rogue messages. Nobody asked the stranger who it was, and the louder publisher dominated.

### 1.4 The fix: SROS2 (Secure ROS 2)
It reuses ideas from your mTLS and MQTT builds. Two separate questions:

| Question | Name | Mechanism | Earlier build with the same idea |
|---|---|---|---|
| Who are you? | **Authentication** | a certificate ("badge") signed by one trusted CA | mutual TLS (Build 9) |
| What may you do? | **Authorization** | a signed `permissions.xml` listing allowed topics | mosquitto ACLs (Build 16) |

Plus **encryption/signing** of the traffic itself, set in a file called the *governance* file.

### 1.5 The words you'll meet
- **Keystore** (`sros2_keystore/`): a folder holding the CA and everyone's badges. Its private keys are the crown jewels; the folder is git-ignored.
- **CA** (`CN=sros2CA`): the trusted office that signs badges. Same concept as `Sentinel Lab CA 2`, but a separate CA used only for ROS.
- **Enclave**: one identity inside the keystore, e.g. `/sentinel/robot`. Each enclave has its own certificate, private key, and permissions. Roughly "one badge".
- **Governance** (`governance.xml`): the global rules: reject unauthenticated nodes, encrypt discovery, encrypt data, sign packets.
- **Permissions** (`permissions.xml` + `permissions.p7s`): per-enclave allow list. The `.p7s` is the same list signed by the CA, so it can't be edited quietly.
- **Policy file** (`*.policy.xml`, ours): the friendly, short version we write by hand. `ros2 security create_permission` converts it into the long `permissions.xml` and signs it.
- **`Enforce`**: if security can't be set up, the node refuses to run. The default (`Permissive`) quietly falls back to *no* security. We always use `Enforce`.

### 1.6 Topic names inside DDS
Our policy says `cmd_vel`; the generated permission says `rt/cmd_vel`. DDS adds a prefix: `rt/` = ordinary topic, `rq/` = service request, `rr/` = service reply. That's why you see `rq/motor_driver/get_type_descriptionRequest` in the generated file.

---

## Part 2. The files we wrote

Everything below is also in the repo.

### 2.1 Policy files (`sros2/policies/`)
No secrets in them, so they are tracked in git.

`robot.policy.xml` (the motor driver):
```xml
<policy version="0.2.0" ...>
  <enclaves>
    <enclave path="/sentinel/robot">            <!-- which badge this applies to -->
      <profiles>
        <profile ns="/" node="motor_driver">    <!-- the node name is part of its helper-service names -->
          <topics subscribe="ALLOW">
            <topic>cmd_vel</topic>              <!-- may LISTEN to driving commands -->
          </topics>
          <topics publish="ALLOW">
            <topic>rosout</topic>               <!-- log messages -->
            <topic>parameter_events</topic>     <!-- ROS housekeeping -->
          </topics>
          <services reply="ALLOW">
            <service>motor_driver/get_type_description</service>   <!-- own helper service -->
          </services>
        </profile>
      </profiles>
    </enclave>
  </enclaves>
</policy>
```
- It allows **subscribe** to `cmd_vel` and nothing else. The robot can never *send* driving commands.
- Anything not listed is denied (the generated file ends with `<default>DENY</default>`).

`operator.policy.xml`: the mirror image. It may **publish** `cmd_vel` (plus rosout and parameter_events) and may not listen to it.

`camera.policy.xml`: may publish `camera/image_raw` (plus rosout and parameter_events). It has **no** right to touch `cmd_vel` in either direction. It exists to test the hardest case: a *valid* badge that must still be refused.

All three need the node's own `get_type_description` service. Every ROS 2 node starts this helper ("what does this message look like?"). Our first policies forgot it, so nodes failed to start; see the bug list.

### 2.2 The test node (`sros2/tests/cmd_vel_node.py`)
```
python3 cmd_vel_node.py listen|send  [speed]  [seconds]  [node-name]
```
- `listen`: acts like the motor driver. Subscribes to `/cmd_vel` and prints `RECEIVED linear.x=...` for every message.
- `send`: acts like an operator. Publishes a Twist with `linear.x = speed`, five times a second.
- It builds a `Node(name, start_parameter_services=False)`. We switch off the parameter services so the node needs only what the policy lists.
- If creating the subscription or publisher raises an error, it prints `DENIED at creation: ...` and **exits with code 3**. That is how we see "the guard said no".
- The node name defaults to `motor_driver` for listen and `operator` for send. For the camera and robot tests we pass the name explicitly because the node's own helper service is named after it (observed: a mismatched name made the node fail at that service). Whether the name also affects topic rights was not tested.

### 2.3 The switch helper (`sros2/tests/sec.sh`)
Load it with `source sros2/tests/sec.sh`. It defines:
- `secure <enclave>`: sets four environment variables:
  - `ROS_SECURITY_ENABLE=true` (turn the guard on)
  - `ROS_SECURITY_STRATEGY=Enforce`
  - `ROS_SECURITY_KEYSTORE=<path>` (where the badges are)
  - `ROS_SECURITY_ENCLAVE_OVERRIDE=<enclave>` (which badge to present)
- `insecure`: unsets them. This is what a stranger looks like.
- `robot_listen <secs> <logfile>`: starts the robot in the background with the robot badge.

An environment variable only affects the program started *after* it is set, which is why each test runs its sender inside `( secure ...; python3 ... )`: a throw-away sub-shell, so the setting doesn't leak into the next test.

### 2.4 Commands that built the keystore
```
ros2 security create_keystore sros2_keystore            # CA + governance
ros2 security create_enclave  sros2_keystore /sentinel/robot     # a badge (key + cert)
ros2 security create_permission sros2_keystore /sentinel/robot sros2/policies/robot.policy.xml
```
`create_enclave` generates the badge with *wide-open* permissions (`rt/*` = every topic). `create_permission` then replaces them with ours. Always read the result back.

---

## Part 3. The tests and what they prove

| # | Who | What happens | Result |
|---|---|---|---|
| 1 | operator badge sends, robot badge listens | authenticated and allowed | robot received 12 of 12, 0 security errors |
| 2 | stranger, security off, sends 2.0 m/s | not authenticated | robot received 0 (sender confirmed it ran) |
| 3 | robot badge tries to *publish* `cmd_vel` | authenticated but not allowed | `rt/cmd_vel topic not found in allow rule`, exit 3 |
| 4 | camera badge (valid) tries to publish `cmd_vel` | authenticated but not allowed | same error, exit 3, robot received 0 |

Tests 2 and 3-4 prove different things. Test 2 is about **identity**. Tests 3-4 are about **permission**: a genuine badge is not a licence to drive.

Test 2 deserves a note: the stranger's own program reported success ("publisher created", "done"), yet the robot received nothing. **Verified (2026-12-29):** a robot node counted the publishers it could see on `/cmd_vel` -- 1 while the badge-holding operator ran, **0** while the badgeless stranger ran. The guard stops the connection at discovery: the robot never learns the stranger exists, and the stranger gets no error telling it why. (Check script: a node calling `count_publishers("/cmd_vel")`.)

---

## Part 4. Every bug, cause to lesson

1. **Empty `<services></services>` in a policy.** `create_permission` printed a schema error but the old open `rt/*` permissions stayed in force. Only reading the generated file back showed it. *Lesson: an exit code is not proof; read back what was generated.*
2. **`ros2 topic pub --no-daemon`.** Not a valid option for `pub`. The attacker never started, so "robot received 0" proved nothing. *Lesson: make the attacker prove it ran.*
3. **`ros2 topic echo` blocked as the robot.** The CLI tool starts helper services the tight policy didn't allow. *Lesson: the policy did exactly what it said; debug tools need their own rights, so use small real nodes in tests.*
4. **`rclpy.create_node(..., extra_option)`.** That helper doesn't take node options; use `Node(...)`. Then I guessed an option (`start_type_description_service`) that doesn't exist in this rclpy. *Lesson: check the real signature, don't guess.*
5. **Missing `get_type_description`.** Every rclpy node starts it. Added per node, nothing else widened.
6. **A pass for the wrong reason (Test 3, first try).** The script always named the node `operator`; with the robot badge it died on its helper service before trying to publish. It looked "blocked" but had never tested the real rule. Added the name argument and re-ran to get the genuine `rt/cmd_vel` denial. *Lesson: ask why it was blocked.*
7. **`sec.sh` vanished** (the scratch area is cleaned between sessions). Now lives in the repo.
8. **Wrong platform assumption.** The plan said Ubuntu 24.04 / Jazzy; the PC is 26.04, so we used Lyrical.

---

## Part 5. What is still unproven
- A thief who copies a badge: the badge *is* the credential, so `sros2_keystore/` must never leave this PC or enter git.
- The Mac as an attacker (the firewall allows only port 22, so RTPS from the Mac would be dropped).
- A packet capture proving the payload is encrypted (needs `sudo tcpdump`).

## Part 5b. Replay results (2026-12-29, with the user)
- Lesson 1-2: talker/listener; hijack demo (user ran it; numbers from the original run: 8 legit vs 28 rogue).
- Lesson 3: practice keystore at `~/sros2_practice` (CA key and robot key are the two secrets).
- Lesson 4: default generated permissions contain `rt/*`, every service and every action: wide open. User noticed the action rules.
- Lesson 5: first attempt failed because the policy file did not exist (I showed the XML but never created it); the tool failed and the old permissions stayed. After writing a minimal policy (only `cmd_vel`), a node could not start: `[SECURITY Error] rt/rosout topic not found in allow rule`. Adding `rosout`, `parameter_events` and the node's own `get_type_description` fixed it (exit 0). Three allowances are the minimum for any node to start.
- Lesson 6: user predicted works / blocked / works; actual works / blocked / **blocked**. Test 3: valid badge, no permission to publish.

## Part 5c. Three claims tested on 2026-12-30
- **Enforce vs Permissive:** with a missing badge, `Enforce` exits with `SECURITY ERROR: directory ... does not exist`; `Permissive` starts anyway with no security. Always use `Enforce`.
- **Node name vs rights:** in one policy file, a node profile `beta` without `cmd_vel` could still publish `cmd_vel` because the generated list is merged per badge. **Permissions belong to the badge, not to the node name.** To separate components, use separate enclaves.
- **Camera badge:** cannot publish or subscribe `cmd_vel` (confirmed). It could not publish `camera/image_raw` either, because an `Image` publisher also uses a hidden topic `camera/image_raw/_buf_cpu` that the policy did not list. A policy bug, **fixed 2026-12-30** by allowing `camera/image_raw/_buf_cpu`; re-test: publish images ALLOWED, `cmd_vel` publish and subscribe DENIED.

## Part 6. Self-check questions
1. What does a node need, by default, to publish on `/cmd_vel`?
2. Which test shows authentication, and which shows authorization?
3. Why did the robot receive 0 messages in Test 2 even though the stranger's program ran?
4. What does `Enforce` change compared with the default?
5. What is the node name in the policy actually used for, and what decides a node's rights on a topic? (see Part 5c)
6. Why did the first Test 3 prove nothing?
7. What would you do if the camera were compromised? What can the attacker still do with its badge?
