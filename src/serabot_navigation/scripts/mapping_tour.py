#!/usr/bin/env python3
"""Drive the fixed tour through both rooms that the final map was recorded on.

Usage (mapping.launch.py must be running, robot at its default start pose):
    ros2 run serabot_navigation mapping_tour.py

Follows a list of waypoints (about 58 m, 3.5 minutes of simulation time) and publishes
/cmd_vel. It steers with the true robot pose from Gazebo, not with /odom or the SLAM pose, so
the tour is the same every time and errors of the estimate cannot drive the robot into a
wall. This pose is only used for driving; slam_toolbox does not get it.

The script does not save the map; see the README for the map_saver_cli command. Ctrl+C stops
the robot. Exit code: 0 tour finished, 1 robot stuck, 130 interrupted.
"""

import math
import os
import signal
import sys
from threading import Event
import time

from geometry_msgs.msg import Twist
from gz.msgs.pose_v_pb2 import Pose_V
from gz.transport import Node as GzNode
from nav_msgs.msg import OccupancyGrid
import rclpy
from rclpy.qos import DurabilityPolicy, QoSProfile
from rclpy.signals import SignalHandlerOptions

POSE_TOPIC = '/world/greenhouse/dynamic_pose/info'
ROBOT_NAME = 'serabot'

# World coordinates [m]
WAYPOINTS = [
    # Upper corridor to the depot door
    (-1.5, 0.85), (-0.8, 0.70), (-0.2, 0.70), (0.6, 0.85), (3.2, 0.85), (4.0, 0.5), (5.0, 0.5),
    # Depot: around the crate, then the southern part behind the partition
    (6.0, 0.5), (6.1, 1.87), (7.2, 1.87), (8.4, 1.85), (8.35, 0.7), (8.0, 0.0), (7.2, 0.0),
    (5.9, 0.0), (5.9, -1.5), (7.3, -1.55), (8.4, -1.5), (7.3, -1.55), (5.9, -1.5), (5.9, 0.3),
    # Back to the greenhouse and along its southern edge
    (5.0, 0.5), (4.0, 0.5), (3.5, 0.0), (3.5, -0.875), (3.55, -2.5), (0.0, -2.5), (-3.3, -2.5),
    # Lower corridor
    (-3.5, -1.6), (-3.5, -0.875), (-2.4, -0.75), (-1.6, -0.70), (-0.8, -0.8), (0.2, -1.0),
    (1.0, -1.05), (1.8, -0.95), (3.4, -0.875),
    # Northern edge and back to the start, which closes the loop
    (3.6, 0.5), (3.6, 1.6), (3.5, 2.5), (0.0, 2.5), (-3.6, 2.5), (-4.1, 1.7), (-4.0, 0.875),
    (-3.2, 0.875),
]

REACHED = 0.12  # [m] distance at which the next waypoint is taken
MAX_LINEAR = 0.35  # [m/s]
MAX_ANGULAR = 0.6  # [rad/s] slow turns, so that consecutive scans overlap well
STUCK_TIME = 60.0  # [s] simulation time without getting closer to the waypoint


def velocity(pose: tuple, target: tuple) -> Twist:
    """Turn towards the target first, then drive and keep correcting the heading."""
    _, x, y, yaw = pose
    distance = math.hypot(target[0] - x, target[1] - y)
    error = math.atan2(target[1] - y, target[0] - x) - yaw
    error = math.atan2(math.sin(error), math.cos(error))
    cmd = Twist()
    cmd.angular.z = max(-MAX_ANGULAR, min(MAX_ANGULAR, 1.6 * error))
    if abs(error) < 0.3:
        cmd.linear.x = min(MAX_LINEAR, 0.1 + 0.8 * distance) * math.cos(error)
    return cmd


def main() -> int:
    stop = Event()
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    node = rclpy.create_node('mapping_tour')
    publisher = node.create_publisher(Twist, '/cmd_vel', 10)

    latest = {'pose': None, 'map': False}  # pose: simulation time, x, y, yaw

    def on_pose(msg: Pose_V) -> None:
        for pose in msg.pose:
            if pose.name == ROBOT_NAME:
                q = pose.orientation
                yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
                stamp = msg.header.stamp.sec + msg.header.stamp.nsec * 1e-9
                latest['pose'] = (stamp, pose.position.x, pose.position.y, yaw)

    gz_node = GzNode()
    gz_node.subscribe(Pose_V, POSE_TOPIC, on_pose)
    node.create_subscription(
        OccupancyGrid, '/map', lambda _: latest.update(map=True),
        QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))

    print('Waiting for Gazebo and the first map', flush=True)
    while not stop.is_set() and not (latest['pose'] and latest['map']):
        rclpy.spin_once(node, timeout_sec=0.1)

    result = 130
    if not stop.is_set():
        start = progress_time = last = latest['pose'][0]
        index, best = 0, math.inf
        while not stop.is_set():
            rclpy.spin_once(node, timeout_sec=0.02)
            pose = latest['pose']
            if pose[0] <= last:
                continue
            last = pose[0]
            target = WAYPOINTS[index]
            distance = math.hypot(target[0] - pose[1], target[1] - pose[2])
            if distance < REACHED:
                index, best, progress_time = index + 1, math.inf, last
                print(f'Waypoint {index}/{len(WAYPOINTS)} at {last - start:.0f} s', flush=True)
                if index == len(WAYPOINTS):
                    result = 0
                    break
                continue
            if distance < best - 0.02:
                best, progress_time = distance, last
            if last - progress_time > STUCK_TIME:
                print(f'STUCK before waypoint {index + 1} {target}', flush=True)
                result = 1
                break
            publisher.publish(velocity(pose, target))

    # The drive keeps the last command, so a lost stop message would leave the robot moving.
    for _ in range(10):
        publisher.publish(Twist())
        time.sleep(0.05)
    print({0: 'Tour finished, the map can be saved now', 1: 'Tour aborted'}.get(
        result, 'Interrupted'), flush=True)
    return result


if __name__ == '__main__':
    code = main()
    sys.stdout.flush()
    os._exit(code)  # gz-transport can crash in its destructor on a normal exit
