"""Simulation base: greenhouse world, SeraBot and the ROS-Gazebo bridges.

Shared by every mode; it starts no SLAM, localization or navigation node.
1. Gazebo with serabot_gazebo/worlds/<world> (server only with headless:=true).
2. robot_state_publisher with the default xacro (RViz mesh colours).
3. Spawn from a separate xacro run with gazebo_mesh_colors:=true.
4. One parameter_bridge per config/bridge/*.yaml.
5. Optional RViz with rviz/serabot.rviz (fixed frame odom).
"""

import os
from pathlib import Path
import tempfile
from typing import List

from ament_index_python.packages import get_package_share_directory
from launch import LaunchContext, LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import (Command, LaunchConfiguration, PathJoinSubstitution,
                                  PythonExpression)
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare
import xacro

ROBOT_NAME = 'serabot'
SIM_TIME = {'use_sim_time': True}


def _xacro_path() -> str:
    return os.path.join(get_package_share_directory('serabot_description'),
                        'urdf', 'serabot.urdf.xacro')


def _spawn(context: LaunchContext) -> List:
    """Write the Gazebo-colour URDF to a temp file and spawn it from there."""
    urdf = xacro.process_file(_xacro_path(),
                              mappings={'gazebo_mesh_colors': 'true'}).toxml()
    with tempfile.NamedTemporaryFile('w', prefix='serabot_gazebo_', suffix='.urdf',
                                     delete=False) as f:
        f.write(urdf)
    return [Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-name', ROBOT_NAME,
            '-file', f.name,
            '-x', LaunchConfiguration('x').perform(context),
            '-y', LaunchConfiguration('y').perform(context),
            '-Y', LaunchConfiguration('yaw').perform(context),
        ],
        parameters=[SIM_TIME],
        output='screen',
    )]


def _bridges() -> List[Node]:
    bridge_dir = Path(get_package_share_directory('serabot_bringup')) / 'config' / 'bridge'
    return [Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name=f'bridge_{path.stem}',
        parameters=[{'config_file': str(path)}, SIM_TIME],
        output='screen',
    ) for path in sorted(bridge_dir.glob('*.yaml'))]


def generate_launch_description() -> LaunchDescription:
    world_path = PathJoinSubstitution(
        [FindPackageShare('serabot_gazebo'), 'worlds', LaunchConfiguration('world')])
    server_only = PythonExpression(
        ["'-s ' if '", LaunchConfiguration('headless'), "'.lower() == 'true' else ''"])
    robot_description = ParameterValue(Command(['xacro ', _xacro_path()]), value_type=str)

    return LaunchDescription([
        DeclareLaunchArgument(
            'world', default_value='greenhouse.sdf',
            description='World file under serabot_gazebo/worlds'),
        DeclareLaunchArgument('rviz', default_value='true', description='Start RViz2'),
        DeclareLaunchArgument(
            'headless', default_value='false',
            description='Run Gazebo without its GUI (server only)'),
        # Default spawn: west turning area, at the entry of the y = +0.875 corridor.
        DeclareLaunchArgument('x', default_value='-4.0', description='Spawn x [m]'),
        DeclareLaunchArgument('y', default_value='0.875', description='Spawn y [m]'),
        DeclareLaunchArgument('yaw', default_value='0.0', description='Spawn yaw [rad]'),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(PathJoinSubstitution(
                [FindPackageShare('ros_gz_sim'), 'launch', 'gz_sim.launch.py'])),
            launch_arguments={'gz_args': ['-r ', server_only, world_path],
                              'on_exit_shutdown': 'true'}.items(),
        ),
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            parameters=[{'robot_description': robot_description}, SIM_TIME],
            output='screen',
        ),
        OpaqueFunction(function=_spawn),
        *_bridges(),
        Node(
            package='rviz2',
            executable='rviz2',
            arguments=['-d', PathJoinSubstitution(
                [FindPackageShare('serabot_bringup'), 'rviz', 'serabot.rviz'])],
            parameters=[SIM_TIME],
            condition=IfCondition(LaunchConfiguration('rviz')),
        ),
    ])
