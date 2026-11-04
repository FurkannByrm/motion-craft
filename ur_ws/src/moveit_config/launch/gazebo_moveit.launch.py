#!/usr/bin/env python3
import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    AppendEnvironmentVariable,
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    OpaqueFunction,
    RegisterEventHandler,
)
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, FindExecutable, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def launch_setup(context, *args, **kwargs):
    ur_type = LaunchConfiguration("ur_type")
    gripper = LaunchConfiguration("gripper")
    tf_prefix = LaunchConfiguration("tf_prefix")
    table_height = LaunchConfiguration("table_height")
    with_wrist_cam = LaunchConfiguration("with_wrist_cam")
    use_sim_time = LaunchConfiguration("use_sim_time")
    use_move_group = LaunchConfiguration("use_move_group")
    use_rviz = LaunchConfiguration("use_rviz")

    gripper_str = gripper.perform(context)

    moveit_config_share = get_package_share_directory("moveit_config")
    ur_description_share = get_package_share_directory("ur_description")
    ur_gripper_share = get_package_share_directory("ur_gripper")

    # Paketlerin ust (share) dizinlerini hem Ignition hem GZ Sim icin otomatik tanimla
    resource_paths = (
        f"{os.path.dirname(ur_description_share)}:"
        f"{os.path.dirname(ur_gripper_share)}:"
        f"{os.path.dirname(moveit_config_share)}"
    )

    set_ign_resource = AppendEnvironmentVariable(
        name="IGN_GAZEBO_RESOURCE_PATH", value=resource_paths
    )
    set_gz_resource = AppendEnvironmentVariable(
        name="GZ_SIM_RESOURCE_PATH", value=resource_paths
    )

    urdf_xacro_path = os.path.join(moveit_config_share, "config", "ur.urdf.xacro")

    robot_description_content = Command(
        [
            PathJoinSubstitution([FindExecutable(name="xacro")]),
            " ",
            urdf_xacro_path,
            " ur_type:=", ur_type,
            " tf_prefix:=", tf_prefix,
            " gripper:=", gripper,
            " table_height:=", table_height,
            " with_wrist_cam:=", with_wrist_cam,
            " use_gazebo:=true",
            " force_abs_paths:=true",
        ]
    )
    robot_description = {
        "robot_description": ParameterValue(robot_description_content, value_type=str)
    }

    robot_state_publisher_node = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        output="both",
        parameters=[robot_description, {"use_sim_time": use_sim_time}],
    )

    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution(
                [FindPackageShare("ros_gz_sim"), "launch", "gz_sim.launch.py"]
            )
        ),
        launch_arguments={"gz_args": "-r empty.sdf"}.items(),
    )

    gz_clock_bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        arguments=["/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock"],
        output="screen",
    )

    # Tekil robot spawn dugumu (-allow_renaming KAPALI, boylece ust uste robot binmez)
    gz_spawn_entity = Node(
        package="ros_gz_sim",
        executable="create",
        output="screen",
        arguments=[
            "-topic", "robot_description",
            "-name", "ur",
        ],
    )

    joint_state_broadcaster_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["joint_state_broadcaster", "--controller-manager", "/controller_manager"],
        output="screen",
    )

    arm_controller_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["arm_controller", "--controller-manager", "/controller_manager"],
        output="screen",
    )

    gripper_controller_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["gripper_controller", "--controller-manager", "/controller_manager"],
        output="screen",
    )

    move_group_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(moveit_config_share, "launch", "move_group.launch.py")
        ),
        launch_arguments={
            "ur_type": ur_type,
            "gripper": gripper,
            "tf_prefix": tf_prefix,
            "table_height": table_height,
            "with_wrist_cam": with_wrist_cam,
            "use_sim_time": use_sim_time,
            "use_move_group": use_move_group,
            "use_rviz": use_rviz,
        }.items(),
    )

    # SIRALI ZINCIRLEME BASLATMA (Yaris durumunu ve cokmeleri %100 onler):
    # 1. Robot Gazebo'da olusturulduktan sonra -> joint_state_broadcaster baslat
    delay_jsb_after_spawn = RegisterEventHandler(
        event_handler=OnProcessExit(
            target_action=gz_spawn_entity,
            on_exit=[joint_state_broadcaster_spawner],
        )
    )

    # 2. joint_state_broadcaster aktif olduktan sonra -> arm_controller baslat
    delay_arm_after_jsb = RegisterEventHandler(
        event_handler=OnProcessExit(
            target_action=joint_state_broadcaster_spawner,
            on_exit=[arm_controller_spawner],
        )
    )

    actions = [
        set_ign_resource,
        set_gz_resource,
        robot_state_publisher_node,
        gz_sim,
        gz_clock_bridge,
        gz_spawn_entity,
        delay_jsb_after_spawn,
        delay_arm_after_jsb,
    ]

    # 3. arm_controller aktif olduktan sonra -> gripper_controller ve MoveIt baslat
    if gripper_str != "none":
        delay_gripper_and_moveit = RegisterEventHandler(
            event_handler=OnProcessExit(
                target_action=arm_controller_spawner,
                on_exit=[gripper_controller_spawner, move_group_launch],
            )
        )
    else:
        delay_gripper_and_moveit = RegisterEventHandler(
            event_handler=OnProcessExit(
                target_action=arm_controller_spawner,
                on_exit=[move_group_launch],
            )
        )

    actions.append(delay_gripper_and_moveit)
    return actions


def generate_launch_description():
    declared_arguments = [
        DeclareLaunchArgument(
            "ur_type",
            default_value="ur5e",
            description="UR robot modeli secimi",
            choices=["ur3", "ur3e", "ur5", "ur5e", "ur10", "ur10e", "ur16e", "ur20", "ur30"],
        ),
        DeclareLaunchArgument(
            "gripper",
            default_value="robotiq_2f_85",
            description="Takilacak gripper modeli",
            choices=["robotiq_2f_85", "robotiq_2f_140", "onrobot_rg2", "onrobot_rg6", "none"],
        ),
        DeclareLaunchArgument("tf_prefix", default_value=""),
        DeclareLaunchArgument("table_height", default_value="0.0"),
        DeclareLaunchArgument("with_wrist_cam", default_value="false"),
        DeclareLaunchArgument("use_sim_time", default_value="true"),
        DeclareLaunchArgument("use_move_group", default_value="true"),
        DeclareLaunchArgument("use_rviz", default_value="true"),
    ]

    return LaunchDescription(declared_arguments + [OpaqueFunction(function=launch_setup)])

