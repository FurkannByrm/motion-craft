cmake_minimum_required(VERSION 3.8)
project(moveit_config)

find_package(ament_cmake REQUIRED)

if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/launch")
  install(
    DIRECTORY launch
    DESTINATION share/${PROJECT_NAME}
    PATTERN "setup_assistant.launch" EXCLUDE)
endif()

install(DIRECTORY config rviz DESTINATION share/${PROJECT_NAME})

ament_package()
