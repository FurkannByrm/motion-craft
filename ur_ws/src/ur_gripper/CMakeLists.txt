cmake_minimum_required(VERSION 3.5)
project(ur_gripper)

find_package(ament_cmake REQUIRED)

install(DIRECTORY
  launch
  config
  meshes
  rviz
  urdf
  world
  DESTINATION share/${PROJECT_NAME}
)

ament_package()
