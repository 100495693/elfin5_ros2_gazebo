#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from builtin_interfaces.msg import Duration
import time

class GoToPickPose(Node):
    def __init__(self):
        super().__init__('go_to_pick_pose')
        self.arm_pub = self.create_publisher(
            JointTrajectory, '/arm_controller/joint_trajectory', 10)
        self.gripper_pub = self.create_publisher(
            JointTrajectory, '/gripper_controller/joint_trajectory', 10)

    def send_arm(self, positions, duration_sec=3.0):
        traj = JointTrajectory()
        traj.joint_names = [
            'elfin_joint1', 'elfin_joint2', 'elfin_joint3',
            'elfin_joint4', 'elfin_joint5', 'elfin_joint6'
        ]
        pt = JointTrajectoryPoint()
        pt.positions = positions
        pt.velocities = [0.0] * 6
        pt.time_from_start = Duration(
            sec=int(duration_sec),
            nanosec=int((duration_sec % 1) * 1e9)
        )
        traj.points = [pt]
        self.arm_pub.publish(traj)

    def send_gripper(self, position, duration_sec=2.0):
        traj = JointTrajectory()
        traj.joint_names = ['gripper_gripper']
        pt = JointTrajectoryPoint()
        pt.positions = [position]
        pt.velocities = [0.0]
        pt.time_from_start = Duration(
            sec=int(duration_sec),
            nanosec=int((duration_sec % 1) * 1e9)
        )
        traj.points = [pt]
        self.gripper_pub.publish(traj)

def main():
    rclpy.init()
    node = GoToPickPose()

    # 你保存的"抓取姿态"——6个机械臂关节角度
    pick_pose = [0.1, -0.4, 1.9, -0.0983, 1.0, 0.4]

    print("移动到抓取姿态...")
    node.send_arm(pick_pose, duration_sec=3.0)
    time.sleep(3.5)

    print("张开夹爪...")
    node.send_gripper(0.0, duration_sec=1.5)
    time.sleep(2.0)

    print("完成!")
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
