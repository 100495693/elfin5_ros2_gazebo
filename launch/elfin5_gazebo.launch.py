#!/usr/bin/python3

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import ExecuteProcess, IncludeLaunchDescription, RegisterEventHandler, TimerAction, AppendEnvironmentVariable
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, FindExecutable

def generate_launch_description():
    # 1. 获取路径
    elfin_desc_path = get_package_share_directory('elfin_description')
    elfin5_gazebo_path = get_package_share_directory('elfin5_ros2_gazebo')
    ros_gz_sim_path = get_package_share_directory('ros_gz_sim')

    # 2. 核心修复：动态追加资源路径，解决 Gazebo 找不到 mesh 的问题
    # 这样既保留了系统原有的路径，又把你的模型路径加了进去
    append_resource_path = AppendEnvironmentVariable(
        name='GZ_SIM_RESOURCE_PATH',
        value=os.path.join(elfin_desc_path, '..') + os.pathsep + os.path.join(elfin5_gazebo_path, '..')
    )

    # 3. 启动 Gazebo
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ros_gz_sim_path, 'launch', 'gz_sim.launch.py')
        ),
launch_arguments={'gz_args': '-r ' + os.path.join(elfin5_gazebo_path, 'worlds', 'pick_test.world')}.items(),
    )

    # 4. 机器人描述
    xacro_file = os.path.join(elfin5_gazebo_path, 'urdf', 'elfin5.urdf.xacro')
    robot_description_config = Command(
        [FindExecutable(name='xacro'), ' ', xacro_file,
         ' use_fake_hardware:=false',
         ' use_real_hardware:=false']
    )
    robot_description = {'robot_description': robot_description_config}

    # 5. Robot State Publisher
    node_robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[robot_description]
    )

    # 6. 在 Gazebo 中生成机器人
    spawn_entity = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-name', 'elfin5',
            '-topic', 'robot_description',
            '-x', '0.0', '-y', '0.0', '-z', '0.1'
        ],
        output='screen'
    )

    # 7. GZ 与 ROS 2 的桥接
    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=['/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'],
        output='screen'
    )

# 8. 控制器加载逻辑 - 串行加载避免冲突
    load_joint_state_broadcaster = ExecuteProcess(
        cmd=['ros2', 'control', 'load_controller', '--set-state', 'active', 'joint_state_broadcaster'],
        output='screen'
    )
    load_arm_controller = ExecuteProcess(
        cmd=['ros2', 'control', 'load_controller', '--set-state', 'active', 'arm_controller'],
        output='screen'
    )
    load_gripper_controller = ExecuteProcess(
        cmd=['ros2', 'control', 'load_controller', '--set-state', 'active', 'gripper_controller'],
        output='screen'
    )
    load_left_arm_controller = ExecuteProcess(
        cmd=['ros2', 'control', 'load_controller', '--set-state', 'active', 'left_arm_controller'],
        output='screen'
    )
    load_left_arm_after_gripper = RegisterEventHandler(
        event_handler=OnProcessExit(
            target_action=load_gripper_controller,
            on_exit=[load_left_arm_controller]
        )
    )
    mimic_node = Node(
        package='elfin5_ros2_gazebo',
        executable='gripper_mimic_node.py',
        output='screen'
    )
    # 串行：jsb 先，arm 第二，gripper 最后
    load_arm_after_jsb = RegisterEventHandler(
        event_handler=OnProcessExit(
            target_action=load_joint_state_broadcaster,
            on_exit=[load_arm_controller]
        )
    )
    load_gripper_after_arm = RegisterEventHandler(
        event_handler=OnProcessExit(
            target_action=load_arm_controller,
            on_exit=[load_gripper_controller]
        )
    )
    delayed_load_controllers = TimerAction(
        period=10.0,  # 给 Gazebo 更多启动时间
        actions=[load_joint_state_broadcaster]
    )
    load_controllers_event = RegisterEventHandler(
        event_handler=OnProcessExit(
            target_action=spawn_entity,
            on_exit=[delayed_load_controllers],
        )
    )
    return LaunchDescription([
        append_resource_path,
        gazebo,
        node_robot_state_publisher,
        spawn_entity,
        bridge,
        load_controllers_event,
        load_arm_after_jsb,
        load_gripper_after_arm,
        load_left_arm_after_gripper,        
        mimic_node,
    ])
