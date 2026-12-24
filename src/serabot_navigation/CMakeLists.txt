cmake_minimum_required(VERSION 3.16)
project(serabot_navigation)

find_package(ament_cmake REQUIRED)

install(
  DIRECTORY launch config maps rviz
  DESTINATION share/${PROJECT_NAME}
  PATTERN ".gitkeep" EXCLUDE
)

# Executable scripts, started with `ros2 run serabot_navigation <name>.py`.
install(
  DIRECTORY scripts/
  DESTINATION lib/${PROJECT_NAME}
  USE_SOURCE_PERMISSIONS
  PATTERN ".gitkeep" EXCLUDE
)

ament_package()
