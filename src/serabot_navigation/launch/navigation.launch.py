"""Navigation mode: simulation, saved map, AMCL, Nav2 and RViz.

1. serabot_bringup/simulation.launch.py: Gazebo, SeraBot and the bridges (no RViz).
2. nav2_bringup/bringup_launch.py with config/nav2.yaml: map_server, AMCL and Nav2.
3. Optional RViz with rviz/navigation.rviz (fixed frame map).

The map origin is the spawn point, so AMCL starts at (0, 0, 0) (config/nav2.yaml).
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import SetParameter
from launch_ros.substitutions import FindPackageShare


def _include(package: str, launch_file: str, arguments: dict,
             condition: IfCondition = None) -> GroupAction:
    """Include a launch file in its own scope.

    Without the scope, rviz:=false for the simulation would also overwrite our own
    rviz argument, because launch configurations are global.
    """
    return GroupAction([
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(PathJoinSubstitution(
                [FindPackageShare(package), 'launch', launch_file])),
            launch_arguments=arguments.items(),
        ),
    ], scoped=True, forwarding=True, condition=condition)


def generate_launch_description() -> LaunchDescription:
    nav_share = FindPackageShare('serabot_navigation')

    return LaunchDescription([
        DeclareLaunchArgument(
            'map', default_value=PathJoinSubstitution([nav_share, 'maps', 'greenhouse.yaml']),
            description='Full path to the map yaml file'),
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
            'rviz': 'false',  # RViz is started below with the navigation view
        }),
        _include('nav2_bringup', 'bringup_launch.py', {
            'map': LaunchConfiguration('map'),
            'params_file': PathJoinSubstitution([nav_share, 'config', 'nav2.yaml']),
            'use_sim_time': 'true',
            # One process per node: in a single container /odom and /scan messages were
            # dropped continuously (hundreds of warnings a minute), here none.
            'use_composition': 'False',
            'use_keepout_zones': 'False',  # not required by the project
            'use_speed_zones': 'False',
        }),
        _include('nav2_bringup', 'rviz_launch.py', {
            'namespace': '',  # the default is "navigation", our topics have no namespace
            'use_sim_time': 'true',
            'rviz_config': PathJoinSubstitution([nav_share, 'rviz', 'navigation.rviz']),
        }, condition=IfCondition(LaunchConfiguration('rviz'))),
    ])
