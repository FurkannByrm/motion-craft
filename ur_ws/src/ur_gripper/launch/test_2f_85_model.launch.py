import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    pkg_share = get_package_share_directory("ur_gripper")

    urdf_file = os.path.join(
        pkg_share,
        "urdf",
        "robotiq_arg2f_85_model.xacro",
    )

    robot_description = ParameterValue(
        Command(["xacro ", urdf_file]),
        value_type=str
    )

    rviz_config_file = os.path.join(
        pkg_share,
        "rviz",
        "visualize_robotiq.rviz",
    )

    return LaunchDescription([
        DeclareLaunchArgument("rviz_config_file", default_value=rviz_config_file, description="Path to RViz config file"),

        # Publish robot description
        Node(
            package="robot_state_publisher",
            executable="robot_state_publisher",
            name="robot_state_publisher",
            output="both",
            parameters=[{"robot_description": robot_description}],
        ),

        Node(
            package="joint_state_publisher_gui",
            executable="joint_state_publisher_gui",
            name="joint_state_publisher_gui",
            output="screen",
        ),

        # RViz
        Node(
            package="rviz2",
            executable="rviz2",
            name="rviz",
            arguments=["-d", LaunchConfiguration("rviz_config_file")],
            output="screen",
        ),
    ])
