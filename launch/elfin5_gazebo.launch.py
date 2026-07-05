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
   
    elfin_desc_path = get_package_share_directory('elfin_description')
    elfin5_gazebo_path = get_package_share_directory('elfin5_ros2_gazebo')
    ros_gz_sim_path = get_package_share_directory('ros_gz_sim')

   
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

   
    xacro_file = os.path.join(elfin5_gazebo_path, 'urdf', 'elfin5.urdf.xacro')
    robot_description_config = Command(
        [FindExecutable(name='xacro'), ' ', xacro_file,
         ' use_fake_hardware:=false',
         ' use_real_hardware:=false']
    )
    robot_description = {'robot_description': robot_description_config}

    
    node_robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[robot_description]
    )

   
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

    
    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=['/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'],
        output='screen'
    )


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
    # 启动20秒后发初始命令给夹爪
    init_gripper = ExecuteProcess(
        cmd=['ros2', 'topic', 'pub', '--once',
             '/gripper_controller/joint_trajectory',
             'trajectory_msgs/msg/JointTrajectory',
             '{"joint_names": ["gripper_gripper"], "points": [{"positions": [0.0], "time_from_start": {"sec": 1}}]}'],
        output='screen'
    )

    init_gripper_timer = TimerAction(
        period=20.0,
        actions=[init_gripper]
    )
    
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
