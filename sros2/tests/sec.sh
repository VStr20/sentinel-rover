# Helper for the SROS2 tests. Load it with:  source sros2/tests/sec.sh
source /opt/ros/lyrical/setup.bash

# Work out where the repo is, so this works from any folder.
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

# Where the badges and the trusted office (CA) live. Override it to use a practice keystore.
export ROS_SECURITY_KEYSTORE="${ROS_SECURITY_KEYSTORE:-$REPO/sros2_keystore}"

# The small test program
N="$REPO/sros2/tests/cmd_vel_node.py"

# secure <enclave>: turn the guard ON and present that badge. "Enforce" = no badge/permission, no entry.
secure()   { export ROS_SECURITY_ENABLE=true ROS_SECURITY_STRATEGY=Enforce ROS_SECURITY_ENCLAVE_OVERRIDE=$1; }

# insecure: turn the guard OFF (this is what a stranger's program looks like).
insecure() { unset ROS_SECURITY_ENABLE ROS_SECURITY_STRATEGY ROS_SECURITY_ENCLAVE_OVERRIDE; }

# robot_listen <seconds> <logfile>: start the robot (with the robot badge) in the background.
robot_listen() { ( secure /sentinel/robot; python3 "$N" listen 0 "$1" > "$2" 2>&1 ) & }
