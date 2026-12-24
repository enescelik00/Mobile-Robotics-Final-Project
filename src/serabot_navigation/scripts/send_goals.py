#!/usr/bin/env python3
"""Send the goals of config/goals.yaml to Nav2 one after another.

Usage (navigation.launch.py must be running):
    ros2 run serabot_navigation send_goals.py

Prints the result and the duration (simulation time) of every goal. Stops at the first
goal that fails and exits with code 1. Ctrl+C cancels the active goal (exit code 130).
"""

import math
from pathlib import Path
import signal
import sys
from threading import Event

from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
import rclpy
from rclpy.parameter import Parameter
from rclpy.signals import SignalHandlerOptions
import yaml


def make_pose(navigator: BasicNavigator, goal: dict) -> PoseStamped:
    pose = PoseStamped()
    pose.header.frame_id = 'map'
    pose.header.stamp = navigator.get_clock().now().to_msg()
    pose.pose.position.x = float(goal['x'])
    pose.pose.position.y = float(goal['y'])
    half_yaw = math.radians(goal['yaw']) / 2.0
    pose.pose.orientation.z = math.sin(half_yaw)
    pose.pose.orientation.w = math.cos(half_yaw)
    return pose


def run_goal(navigator: BasicNavigator, goal: dict, stop: Event) -> bool:
    """Drive to one goal, print the outcome and return True if it succeeded."""
    print(f"{goal['name']}: going to x={goal['x']} y={goal['y']} yaw={goal['yaw']} deg",
          flush=True)
    if navigator.goToPose(make_pose(navigator, goal)) is None:
        print(f"{goal['name']}: REJECTED", flush=True)
        return False
    cancelled = False
    seconds = 0.0
    while not navigator.isTaskComplete():  # spins the node for up to 0.1 s
        feedback = navigator.getFeedback()
        if feedback is not None:
            seconds = feedback.navigation_time.sec + feedback.navigation_time.nanosec * 1e-9
        if stop.is_set() and not cancelled:
            navigator.cancelTask()
            cancelled = True

    result = navigator.getResult()
    line = f"{goal['name']}: {result.name} in {seconds:.1f} s"
    if result == TaskResult.FAILED:
        code, message = navigator.getTaskError()
        line += f' (error {code}: {message})'
    print(line, flush=True)
    return result == TaskResult.SUCCEEDED


def main() -> int:
    goals_file = Path(get_package_share_directory('serabot_navigation')) / 'config/goals.yaml'
    goals = yaml.safe_load(goals_file.read_text())['goals']

    # The rclpy signal handler would shut the context down on Ctrl+C, and then the active
    # goal could not be cancelled any more.
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    navigator = BasicNavigator('send_goals')
    navigator.set_parameters([Parameter('use_sim_time', value=True)])
    # With the default localizer='amcl' this call publishes an initial pose of (0, 0, 0) and
    # breaks the localization of a robot that has already moved. This value skips AMCL and
    # only waits for bt_navigator.
    navigator.waitUntilNav2Active(localizer='robot_localization')

    # Ctrl+C only sets a flag from here on: a KeyboardInterrupt inside a rclpy callback can
    # turn into another exception, and the robot would keep driving.
    stop = Event()
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    reached = 0
    for goal in goals:
        if stop.is_set() or not run_goal(navigator, goal, stop):
            break
        reached += 1

    navigator.destroy_node()
    rclpy.shutdown()
    if reached == len(goals):
        print(f'All {len(goals)} goals reached')
        return 0
    if stop.is_set():
        print(f'Interrupted: {reached} of {len(goals)} goals reached')
        return 130
    print(f"FAILED at {goals[reached]['name']}: {reached} of {len(goals)} goals reached")
    return 1


if __name__ == '__main__':
    sys.exit(main())
