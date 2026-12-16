"""Tiny SROS2 test node. Usage: cmd_vel_node.py listen|send [x] [seconds]
listen = stand-in motor driver (subscribes /cmd_vel); send = publishes Twist at 5 Hz.
Parameter services are disabled so the node needs only the topics in its policy."""
import sys, time, rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist

mode = sys.argv[1]
x = float(sys.argv[2]) if len(sys.argv) > 2 else 0.1
secs = float(sys.argv[3]) if len(sys.argv) > 3 else 6.0
# 4th arg = node name. It must match the name in the badge's policy, or the node
# is refused its helper service before it can even try to publish.
name = sys.argv[4] if len(sys.argv) > 4 else ("motor_driver" if mode == "listen" else "operator")

rclpy.init()
node = Node(name, start_parameter_services=False)
try:
    if mode == "listen":
        node.create_subscription(Twist, "/cmd_vel",
                                 lambda m: print(f"RECEIVED linear.x={m.linear.x}", flush=True), 10)
    else:
        pub = node.create_publisher(Twist, "/cmd_vel", 10)
        print("publisher created", flush=True)
        msg = Twist(); msg.linear.x = x
except Exception as e:
    print(f"DENIED at creation: {type(e).__name__}: {e}", flush=True); sys.exit(3)

end = time.time() + secs
while time.time() < end:
    rclpy.spin_once(node, timeout_sec=0.2)
    if mode == "send":
        pub.publish(msg); time.sleep(0.2)
print("done", flush=True)
