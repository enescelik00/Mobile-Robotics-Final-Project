# SeraBot: Mapping, Localization and Navigation

BIMU4101 Introduction to Mobile Robotics, Final Project.
Enes Çelik (1306220032), Ahmet Anıl Çay (1306220017)

SeraBot maps a Gazebo greenhouse, localizes itself in the saved map and drives to goal poses
while avoiding obstacles. The algorithms come from existing ROS 2 packages; this repository
integrates and configures them for our own robot from the
[midterm project](https://github.com/anilcay/Mobile-Robotics-Midterm-Project).

![Greenhouse and depot in Gazebo](docs/report/world_gazebo.png)

| Step | Package | Configuration |
|---|---|---|
| Mapping | `slam_toolbox` | [`slam.yaml`](src/serabot_navigation/config/slam.yaml) |
| Localization | `nav2_amcl` | [`nav2.yaml`](src/serabot_navigation/config/nav2.yaml) |
| Global planning | Nav2 NavFn | [`nav2.yaml`](src/serabot_navigation/config/nav2.yaml) |
| Local planning | Nav2 MPPI controller | [`nav2.yaml`](src/serabot_navigation/config/nav2.yaml) |

Every important value that differs from the package default has a comment with the reason.

## Packages in this repository

| Package | Content |
|---|---|
| `serabot_navigation` | `mapping.launch.py`, `navigation.launch.py`, parameters, saved map, RViz setups, `mapping_tour.py`, `send_goals.py` |
| `serabot_bringup` | `simulation.launch.py` (world + robot + ROS-Gazebo bridges), used by both modes |
| `serabot_gazebo` | World with greenhouse and depot, models, `spawn_obstacle.launch.py` |
| `serabot_description` | Robot model (URDF/Xacro, meshes, sensors) |

## Installation

Ubuntu 26.04, ROS 2 Lyrical, Gazebo Jetty. In the repository root:

```bash
source /opt/ros/lyrical/setup.bash
rosdep install --from-paths src --ignore-src -y
colcon build
source install/setup.bash
```

Source both setup files in every new terminal.

On another system, use the Docker image instead. The repository is mounted at `/ws`:

```bash
docker/run.sh build
docker/run.sh shell     # opens a shell in the container; run colcon build there
```

## Running

Run one mode at a time, and wait until the first one has closed before starting the other.
Both modes accept `headless:=true` (no Gazebo window, faster) and `rviz:=false`.

### 1. Mapping

```bash
ros2 launch serabot_navigation mapping.launch.py
```

Drive the robot from a second terminal and watch the map grow in RViz:

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

Or let a script drive the tour of the final map (about 6 minutes with both windows open). It
steers with the true pose from Gazebo, which `slam_toolbox` does not get:

```bash
ros2 run serabot_navigation mapping_tour.py
```

Save the map from a third terminal, in the repository root. This overwrites the final map
that is already in the repository; use another file name to only try it out.

```bash
ros2 run nav2_map_server map_saver_cli -f src/serabot_navigation/maps/greenhouse \
    --ros-args -p use_sim_time:=true -p save_map_timeout:=20.0
```

### 2. Localization and navigation

```bash
ros2 launch serabot_navigation navigation.launch.py
```

This loads `maps/greenhouse.yaml` (`map:=<path>` selects another map). The map origin is the
spawn point of the robot, so AMCL starts at the correct pose (0, 0, 0).

Wait until the **Navigation 2** panel in RViz shows navigation and localization as active. If it
does not within about a minute, Nav2 got stuck while starting (we saw this once): stop the launch
with Ctrl+C, wait until it has closed and start it again.

Send the goals of [`goals.yaml`](src/serabot_navigation/config/goals.yaml) in sequence:

```bash
ros2 run serabot_navigation send_goals.py
```

Ctrl+C cancels the active goal. A single goal can also be set with **Nav2 Goal** in RViz.

### 3. Wrong initial pose

Give a wrong pose with **2D Pose Estimate** in RViz, then drive the robot with
`teleop_twist_keyboard` and watch the particle cloud. Do not send goals while the estimate is
wrong. Compare the laser points with the walls: a small particle cloud alone does not prove
that the pose is right.

If the estimate does not converge, set the correct pose with **2D Pose Estimate**; this worked
every time in our tests. AMCL can also spread its particles over the whole map. That is less
reliable: turning in a corridor rarely found the pose, because the corridors look alike, and
driving on into the depot found it only in some of the runs:

```bash
ros2 service call /reinitialize_global_localization std_srvs/srv/Empty
```

### 4. Obstacle that is not in the map

While the navigation mode is running, add a crate and send the goals again:

```bash
ros2 launch serabot_gazebo spawn_obstacle.launch.py
```

`x:=` and `y:=` are Gazebo world coordinates; map = world - (-4.0, 0.875).

## Topics and frames

| Topic | Type | Direction |
|---|---|---|
| `/scan` | `sensor_msgs/msg/LaserScan` | from Gazebo, 10 Hz, 0.25 to 8 m, frame `lidar_link` |
| `/odom` | `nav_msgs/msg/Odometry` | from Gazebo (DiffDrive) |
| `/cmd_vel` | `geometry_msgs/msg/Twist` | to Gazebo, from Nav2 or teleop |
| `/tf` | `tf2_msgs/msg/TFMessage` | `odom` to `base_footprint` from Gazebo |
| `/joint_states` | `sensor_msgs/msg/JointState` | from Gazebo |
| `/imu` | `sensor_msgs/msg/Imu` | from Gazebo, not used by the navigation |
| `/clock` | `rosgraph_msgs/msg/Clock` | from Gazebo; every node uses simulation time |

```
map -> odom -> base_footprint -> base_link -> lidar_link, imu_link, wheels, camera mast
```

`map -> odom` comes from `slam_toolbox` in the mapping mode and from AMCL in the navigation
mode, `odom -> base_footprint` from Gazebo and the rest from `robot_state_publisher`.

```bash
ros2 run rqt_tf_tree rqt_tf_tree     # show the TF tree
```
