"""Add a crate that is not in the saved map to the running greenhouse world.

    ros2 launch serabot_gazebo spawn_obstacle.launch.py [x:=4.0] [y:=0.7] [name:=obstacle]

x and y are Gazebo world coordinates, not map coordinates: the map origin is the spawn point,
so map = world - (-4.0, 0.875). The default stands between the north-middle corridor and the
depot door. Use another name for every further crate.
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription([
        DeclareLaunchArgument('x', default_value='4.0', description='World x [m]'),
        DeclareLaunchArgument('y', default_value='0.7', description='World y [m]'),
        DeclareLaunchArgument('yaw', default_value='0.0', description='World yaw [rad]'),
        DeclareLaunchArgument('name', default_value='obstacle', description='Model name'),
        Node(
            package='ros_gz_sim',
            executable='create',
            arguments=[
                '-world', 'greenhouse',
                '-name', LaunchConfiguration('name'),
                '-file', PathJoinSubstitution([
                    FindPackageShare('serabot_gazebo'), 'models', 'obstacle_crate', 'model.sdf']),
                '-x', LaunchConfiguration('x'),
                '-y', LaunchConfiguration('y'),
                '-Y', LaunchConfiguration('yaw'),
            ],
            parameters=[{'use_sim_time': True}],
            output='screen',
        ),
    ])
