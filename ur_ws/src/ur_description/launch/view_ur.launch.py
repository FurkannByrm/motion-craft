import os
import yaml
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.conditions import IfCondition
from launch.substitutions import (
    Command,
    FindExecutable,
    LaunchConfiguration,
    PathJoinSubstitution,
)
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from launch_ros.parameter_descriptions import ParameterValue


def launch_setup(context, *args, **kwargs):
    ur_description_pkg = "ur_description"
    ur_description_share = FindPackageShare(package=ur_description_pkg).find(ur_description_pkg)

    urdf_xacro_path = os.path.join(ur_description_share, "urdf", "ur.urdf.xacro")
    initial_positions_file = os.path.join(ur_description_share, "config", "initial_positions.yaml")
    default_rviz_config = os.path.join(ur_description_share, "rviz", "view_robot.rviz")

    ur_type = LaunchConfiguration("ur_type")
    safety_limits = LaunchConfiguration("safety_limits")
    safety_pos_margin = LaunchConfiguration("safety_pos_margin")
    safety_k_position = LaunchConfiguration("safety_k_position")
    tf_prefix = LaunchConfiguration("tf_prefix")
    use_sim_time = LaunchConfiguration("use_sim_time")
    gripper = LaunchConfiguration("gripper")
    jsp_gui = LaunchConfiguration("jsp_gui")
    use_rviz = LaunchConfiguration("use_rviz")

    prefix_str = tf_prefix.perform(context)

    robot_description_content = Command(
        [
            PathJoinSubstitution([FindExecutable(name="xacro")]),
            " ",
            urdf_xacro_path,
            " safety_limits:=", safety_limits,
            " safety_pos_margin:=", safety_pos_margin,
            " safety_k_position:=", safety_k_position,
            " name:=ur",
            " ur_type:=", ur_type,
            " tf_prefix:=", tf_prefix,
            " use_gazebo:=false",
            " use_fake_hardware:=true",
            " include_ros2_control:=false",
            " gripper:=", gripper,
        ]
    )
    robot_description = {
        "robot_description": ParameterValue(robot_description_content, value_type=str)
    }

    initial_joint_positions = {}
    if os.path.exists(initial_positions_file):
        with open(initial_positions_file, "r") as f:
            yaml_content = yaml.safe_load(f) or {}
        raw_positions = yaml_content.get("initial_positions", {})
        initial_joint_positions = {f"{prefix_str}{k}": v for k, v in raw_positions.items()}

    joint_state_publisher_gui_node = Node(
        condition=IfCondition(jsp_gui),
        package="joint_state_publisher_gui",
        executable="joint_state_publisher_gui",
        parameters=[
            {
                "zeros": initial_joint_positions,
                "use_sim_time": use_sim_time,
            }
        ],
    )

    robot_state_publisher_node = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        output="both",
        parameters=[robot_description, {"use_sim_time": use_sim_time}],
    )

    rviz_args = ["-d", default_rviz_config] if os.path.exists(default_rviz_config) else []
    rviz_node = Node(
        condition=IfCondition(use_rviz),
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        output="log",
        arguments=rviz_args,
        parameters=[{"use_sim_time": use_sim_time}],
    )

    return [joint_state_publisher_gui_node, robot_state_publisher_node, rviz_node]


def generate_launch_description():
    declared_arguments = [
        DeclareLaunchArgument(
            "ur_type",
            default_value="ur3",
            description="UR robot modeli secimi",
            choices=["ur3", "ur3e", "ur5", "ur5e", "ur10", "ur10e", "ur16e", "ur20", "ur30"],
        ),
        DeclareLaunchArgument(
            "gripper",
            default_value=os.environ.get("UR_GRIPPER", "onrobot_rg2"),
            description="Takilacak gripper modeli",
            choices=["robotiq_2f_85", "robotiq_2f_140", "onrobot_rg2", "onrobot_rg6", "none"],
        ),
        DeclareLaunchArgument(
            "safety_limits",
            default_value="true",
            description="Guvenlik limitlerini aktif et",
        ),
        DeclareLaunchArgument(
            "safety_pos_margin",
            default_value="0.15",
            description="Guvenlik kontrolcusu pozisyon marji",
        ),
        DeclareLaunchArgument(
            "safety_k_position",
            default_value="20",
            description="Guvenlik kontrolcusu k-pozisyon faktoru",
        ),
        DeclareLaunchArgument(
            "tf_prefix",
            default_value="",
            description="Eklem ve link isimleri icin onek",
        ),
        DeclareLaunchArgument(
            "use_sim_time",
            default_value="false",
            description="Simulasyon saatini kullan",
        ),
        DeclareLaunchArgument(
            "jsp_gui",
            default_value="true",
            description="joint_state_publisher_gui baslat",
        ),
        DeclareLaunchArgument(
            "use_rviz",
            default_value="true",
            description="RViz2 baslat",
        ),
    ]

    return LaunchDescription(declared_arguments + [OpaqueFunction(function=launch_setup)])
