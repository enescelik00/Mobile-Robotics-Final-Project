# SeraBot: Mapping, Localization and Navigation

BIMU4101 Introduction to Mobile Robotics, Final Project.

SeraBot maps a Gazebo greenhouse, localizes itself in the saved map and navigates
to goal poses with existing ROS 2 packages. Robot and world come from our
[midterm project](https://github.com/anilcay/Mobile-Robotics-Midterm-Project).

> Work in progress: only the simulation base is in place. `mapping.launch.py` and
> `navigation.launch.py` are not written yet.

| Package | Content |
|---|---|
| `serabot_description` | Robot model (URDF/Xacro, meshes, sensors) |
| `serabot_gazebo` | Greenhouse world and models |
| `serabot_bringup` | `simulation.launch.py` (world + robot + bridges), bridge configuration |
| `serabot_navigation` | Mapping, localization and navigation: launch files, parameters, saved map, RViz setups (skeleton for now) |

## Build and run

Ubuntu 26.04, ROS 2 Lyrical, Gazebo Jetty.

```bash
rosdep install --from-paths src --ignore-src -y
colcon build
source install/setup.bash
ros2 launch serabot_bringup simulation.launch.py
```
