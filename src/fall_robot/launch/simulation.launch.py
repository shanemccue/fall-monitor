import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import ExecuteProcess, Shutdown
from launch_ros.actions import Node


def generate_launch_description():
    folder = get_package_share_directory('fall_robot')
    world = os.path.join(folder, 'worlds', 'room.sdf')
    clock = [{'use_sim_time': True}]

    # [ sends Gazebo data to ROS. ] sends ROS commands to Gazebo.
    return LaunchDescription([
        ExecuteProcess(
            cmd=['gz', 'sim', '-r', world],
            output='screen',
            on_exit=Shutdown()
        ),
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            arguments=[
                '/world/room/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
                '/camera/image_raw@sensor_msgs/msg/Image[gz.msgs.Image',
                '/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry',
                '/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist',
                '/person/position@std_msgs/msg/Float64]gz.msgs.Double',
                '/person/lean@std_msgs/msg/Float64]gz.msgs.Double',
            ],
            remappings=[('/world/room/clock', '/clock')]
        ),
        Node(package='fall_robot', executable='person_node', parameters=clock, output='screen'),
        Node(package='fall_robot', executable='perception_node', parameters=clock, output='screen'),
        Node(package='fall_robot', executable='control_node', parameters=clock, output='screen'),
    ])
