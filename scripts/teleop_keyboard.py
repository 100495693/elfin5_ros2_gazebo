#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from builtin_interfaces.msg import Duration
from sensor_msgs.msg import JointState
import sys
import tty
import termios


MSG = """
Elfin5 keyboard control

joint control :
  1/q : joint1 +/-
  2/w : joint2 +/-
  3/e : joint3 +/-
  4/r : joint4 +/-
  5/t : joint5 +/-
  6/y : joint6 +/-
gripper control:
  o : abre
  p : cierra
  x : original

CTRL+C exit
"""

JOINT_NAMES = [
    'elfin_joint1', 'elfin_joint2', 'elfin_joint3',
    'elfin_joint4', 'elfin_joint5', 'elfin_joint6'
]

STEP = 0.1  # velocidad radial

KEY_BINDINGS = {
    '1': (0, +1), 'q': (0, -1),
    '2': (1, +1), 'w': (1, -1),
    '3': (2, +1), 'e': (2, -1),
    '4': (3, +1), 'r': (3, -1),
    '5': (4, +1), 't': (4, -1),
    '6': (5, +1), 'y': (5, -1),
}

JOINT_LIMITS = [
    (-3.14, 3.14),
    (-2.35, 2.35),
    (-2.61, 2.61),
    (-3.14, 3.14),
    (-2.56, 2.56),
    (-3.14, 3.14),
]

def get_key():
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        return sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)

class TeleopKeyboard(Node):
    def __init__(self):
        super().__init__('teleop_keyboard')
        self.arm_pub = self.create_publisher(
            JointTrajectory, '/arm_controller/joint_trajectory', 10)
        self.gripper_pub = self.create_publisher(
            JointTrajectory, '/gripper_controller/joint_trajectory', 10)
        self.positions = [0.0] * 6
        self.gripper_pos = 0.0
        from sensor_msgs.msg import JointState
        self.create_subscription(
            JointState, '/joint_states', self.init_callback, 10)

    def init_callback(self, msg):
        if self.initialized:
            return
        joint_map = dict(zip(msg.name, msg.position))
        if 'gripper_gripper' in joint_map:
            self.gripper_pos = joint_map['gripper_gripper']
            print(f'inicialposition: {self.gripper_pos:.3f}')
            self.initialized = True
    def send_arm(self):
        traj = JointTrajectory()
        traj.joint_names = JOINT_NAMES
        pt = JointTrajectoryPoint()
        pt.positions = self.positions[:]
        pt.velocities = [0.0] * 6
        pt.time_from_start = Duration(sec=0, nanosec=500000000)
        traj.points = [pt]
        self.arm_pub.publish(traj)

    def send_gripper(self):
        traj = JointTrajectory()
        traj.joint_names = ['gripper_gripper']
        pt = JointTrajectoryPoint()
        pt.positions = [self.gripper_pos]
        pt.velocities = [0.0]
        pt.time_from_start = Duration(sec=0, nanosec=500000000)
        traj.points = [pt]
        self.gripper_pub.publish(traj)

def main():
    rclpy.init()
    node = TeleopKeyboard()
    print(MSG)
    try:
        while rclpy.ok():
            key = get_key()
            if key == '\x03':  # CTRL+C
                break
            elif key in KEY_BINDINGS:
                idx, direction = KEY_BINDINGS[key]
                new_pos = node.positions[idx] + direction * STEP
                lo, hi = JOINT_LIMITS[idx]
                node.positions[idx] = max(lo, min(hi, new_pos))
                print(f'joint{idx+1}: {node.positions[idx]:.2f} rad')
                node.send_arm()
            elif key == 'o':
                # abrir: hacia -1.22
                if node.gripper_pos <= -1.22:
                    print('gripper ya está totalmente abierto')
                else:
                    node.gripper_pos = max(-1.22, node.gripper_pos - 0.2)
                    print(f'gripper abriendo: {node.gripper_pos:.2f}')
                    node.send_gripper()
            elif key == 'p':
                # cerrar: hacia 0
                if node.gripper_pos >= 0.0:
                    print('gripper ya está totalmente cerrado')
                else:
                    node.gripper_pos = min(0.0, node.gripper_pos + 0.2)
                    print(f'gripper cerrando: {node.gripper_pos:.2f}')
                    node.send_gripper()
            elif key == 'x':
                node.positions = [0.0] * 6
                node.gripper_pos = 0.0
                print('original')
                node.send_arm()
                node.send_gripper()
    except Exception as e:
        print(e)
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
