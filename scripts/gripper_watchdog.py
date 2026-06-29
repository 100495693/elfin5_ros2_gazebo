#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from controller_manager_msgs.srv import SwitchController, ListControllers
import time

class GripperWatchdog(Node):
    def __init__(self):
        super().__init__('gripper_watchdog')
        self.list_cli = self.create_client(
            ListControllers, '/controller_manager/list_controllers')
        self.switch_cli = self.create_client(
            SwitchController, '/controller_manager/switch_controller')
        self.list_cli.wait_for_service()
        self.switch_cli.wait_for_service()
        self.get_logger().info('Gripper watchdog started')
        self.timer = self.create_timer(1.0, self.check)

    def check(self):
        req = ListControllers.Request()
        future = self.list_cli.call_async(req)
        future.add_done_callback(self.on_list_result)

    def on_list_result(self, future):
        try:
            result = future.result()
            for c in result.controller:
                if c.name == 'gripper_controller' and c.state != 'active':
                    self.get_logger().warn(
                        f'gripper_controller is {c.state}, reactivating...')
                    req = SwitchController.Request()
                    req.activate_controllers = ['gripper_controller']
                    req.deactivate_controllers = []
                    req.strictness = 1
                    self.switch_cli.call_async(req)
        except Exception as e:
            self.get_logger().error(str(e))

def main():
    rclpy.init()
    node = GripperWatchdog()
    rclpy.spin(node)

if __name__ == '__main__':
    main()
