#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from builtin_interfaces.msg import Duration

class GripperMimicNode(Node):
    def __init__(self):
        super().__init__('gripper_mimic_node')
        self.subscription = self.create_subscription(
            JointState,
            '/joint_states',
            self.joint_state_callback,
            10
        )
        self.publisher = self.create_publisher(
            JointTrajectory,
            '/left_arm_controller/joint_trajectory',
            10
        )
        self.last_sent_pos = None
        self.deadband = 0.01  # 小于这个变化量就不发命令
        # 限制发布频率为 10Hz
        self.timer = self.create_timer(0.1, self.publish_command)
        self.target_pos = 0.0
        self.init_timer = self.create_timer(5.0, self.send_initial_pos)
        self.get_logger().info('Gripper mimic node started')
    def send_initial_pos(self):
        self.last_sent_pos = None
        self.target_pos = 0.0
        self.publish_command()
        self.init_timer.cancel()
        self.get_logger().info('Sent initial position 0.0 to left arm')
   
    def joint_state_callback(self, msg):
        if 'gripper_gripper' not in msg.name:
            return
        idx = msg.name.index('gripper_gripper')
        right_pos = msg.position[idx]
        self.target_pos = -right_pos

    def publish_command(self):
        if self.last_sent_pos is not None:
            if abs(self.target_pos - self.last_sent_pos) < self.deadband:
                return
        self.last_sent_pos = self.target_pos

        traj = JointTrajectory()
        traj.joint_names = ['gripper_base_link_to_left_arm']
        point = JointTrajectoryPoint()
        point.positions = [self.target_pos]
        point.velocities = [0.0]
        point.time_from_start = Duration(sec=0, nanosec=500000000)  # 0.5秒
        traj.points = [point]
        self.publisher.publish(traj)

def main(args=None):
    rclpy.init(args=args)
    node = GripperMimicNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
