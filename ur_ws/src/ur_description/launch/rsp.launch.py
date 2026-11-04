import os
import yaml
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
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

    ur_type = LaunchConfiguration("ur_type")
    safety_limits = LaunchConfiguration("safety_limits")
    safety_pos_margin = LaunchConfiguration("safety_pos_margin")
    safety_k_position = LaunchConfiguration("safety_k_position")
    tf_prefix = LaunchConfiguration("tf_prefix")
    use_sim_time = LaunchConfiguration("use_sim_time")
    use_gazebo = LaunchConfiguration("use_gazebo")
    use_fake_hardware = LaunchConfiguration("use_fake_hardware")
    gripper = LaunchConfiguration("gripper")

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
            " use_gazebo:=", use_gazebo,
            " use_fake_hardware:=", use_fake_hardware,
            " gripper:=", gripper,
        ]
    )
    robot_description = {
        "robot_description": ParameterValue(robot_description_content, value_type=str)
    }

    with open(initial_positions_file, "r") as f:
        yaml_content = yaml.safe_load(f)
    raw_positions = yaml_content.get("initial_positions", {})
    initial_joint_positions = {f"{prefix_str}{k}": v for k, v in raw_positions.items()}

    joint_state_publisher_node = Node(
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

    return [joint_state_publisher_node, robot_state_publisher_node]


def generate_launch_description():
    declared_arguments = [
        DeclareLaunchArgument(
            "ur_type",
            default_value="ur3",
            description="Type/series of UR robot",
            choices=["ur3", "ur3e", "ur5", "ur5e", "ur10", "ur10e", "ur16e", "ur20", "ur30"],
        ),
        DeclareLaunchArgument(
            "safety_limits",
            default_value="true",
            description="Enable safety limits controller",
        ),
        DeclareLaunchArgument(
            "safety_pos_margin",
            default_value="0.15",
            description="Safety controller position margin",
        ),
        DeclareLaunchArgument(
            "safety_k_position",
            default_value="20",
            description="Safety controller k-position factor",
        ),
        DeclareLaunchArgument(
            "tf_prefix",
            default_value="",
            description="Prefix for joint and link names",
        ),
        DeclareLaunchArgument(
            "use_sim_time",
            default_value="false",
            description="Use simulation clock",
        ),
        DeclareLaunchArgument(
            "use_gazebo",
            default_value="false",
            description="Enable Gazebo ros2_control plugin",
        ),
        DeclareLaunchArgument(
            "use_fake_hardware",
            default_value="true",
            description="Use mock hardware interface",
        ),
        DeclareLaunchArgument(
            "gripper",
            default_value=os.environ.get("UR_GRIPPER", "onrobot_rg2"),
            description="Gripper to attach to the robot",
            choices=["robotiq_2f_85", "robotiq_2f_140", "onrobot_rg2", "onrobot_rg6", "none"],
        ),
    ]

    return LaunchDescription(declared_arguments + [OpaqueFunction(function=launch_setup)])
