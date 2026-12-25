"""Mapping mode: simulation, slam_toolbox and RViz.

1. serabot_bringup/simulation.launch.py: Gazebo, SeraBot and the bridges (no RViz).
2. slam_toolbox/online_async_launch.py with config/slam.yaml: /map and map -> odom.
3. Optional RViz with rviz/mapping.rviz (fixed frame map).

The robot is driven from a second terminal:
    ros2 run teleop_twist_keyboard teleop_twist_keyboard
and the finished map is saved from there as well (run it in the repository root):
    ros2 run nav2_map_server map_saver_cli -f src/serabot_navigation/maps/greenhouse \
        --ros-args -p use_sim_time:=true -p save_map_timeout:=20.0
(the default timeout of 2 s is too short when the simulation runs slowly).

SLAM puts the map origin at the pose where it starts, which is the spawn point. The
navigation mode relies on that, so there are no x, y and yaw arguments here.
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node, SetParameter
from launch_ros.substitutions import FindPackageShare


def _include(package: str, launch_file: str, arguments: dict) -> GroupAction:
    """Include a launch file in its own scope, so its arguments do not overwrite ours."""
    return GroupAction([
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(PathJoinSubstitution(
                [FindPackageShare(package), 'launch', launch_file])),
            launch_arguments=arguments.items(),
        ),
    ], scoped=True, forwarding=True)


def generate_launch_description() -> LaunchDescription:
    nav_share = FindPackageShare('serabot_navigation')

    return LaunchDescription([
        DeclareLaunchArgument(
            'world', default_value='greenhouse.sdf',
            description='World file under serabot_gazebo/worlds'),
        DeclareLaunchArgument(
            'headless', default_value='false',
            description='Run Gazebo without its GUI (server only)'),
        DeclareLaunchArgument('rviz', default_value='true', description='Start RViz2'),

        # Every node of the included files runs on simulation time.
        SetParameter('use_sim_time', True),

        _include('serabot_bringup', 'simulation.launch.py', {
            'world': LaunchConfiguration('world'),
            'headless': LaunchConfiguration('headless'),
            'rviz': 'false',  # RViz is started below with the mapping view
        }),
        _include('slam_toolbox', 'online_async_launch.py', {
            'slam_params_file': PathJoinSubstitution([nav_share, 'config', 'slam.yaml']),
            'use_sim_time': 'true',
        }),
        Node(
            package='rviz2',
            executable='rviz2',
            arguments=['-d', PathJoinSubstitution([nav_share, 'rviz', 'mapping.rviz'])],
            condition=IfCondition(LaunchConfiguration('rviz')),
        ),
    ])
