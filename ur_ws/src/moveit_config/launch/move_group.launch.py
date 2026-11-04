#!/usr/bin/env python3
import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, RegisterEventHandler, OpaqueFunction
from launch.conditions import IfCondition
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from moveit_configs_utils import MoveItConfigsBuilder


def generate_launch_description():
    use_sim_time = LaunchConfiguration("use_sim_time")
    use_rviz = LaunchConfiguration("use_rviz")
    rviz_config_file = LaunchConfiguration("rviz_config_file")
    rviz_config_package = LaunchConfiguration("rviz_config_package")
    robot_name = LaunchConfiguration("robot_name")
    ur_type = LaunchConfiguration("ur_type")
    gripper = LaunchConfiguration("gripper")
    tf_prefix = LaunchConfiguration("tf_prefix")
    table_height = LaunchConfiguration("table_height")
    with_wrist_cam = LaunchConfiguration("with_wrist_cam")

    package_name_moveit_config = "moveit_config"

    declare_robot_name_cmd = DeclareLaunchArgument(
        name="robot_name",
        default_value="ur",
        description="Name of the robot to use",
    )
    declare_ur_type_cmd = DeclareLaunchArgument(
        name="ur_type",
        default_value="ur3",
        description="Type/series of UR robot",
        choices=["ur3", "ur3e", "ur5", "ur5e", "ur10", "ur10e", "ur16e", "ur20", "ur30"],
    )
    declare_gripper_cmd = DeclareLaunchArgument(
        name="gripper",
        default_value=os.environ.get("UR_GRIPPER", "onrobot_rg2"),
        description="Gripper to attach to the robot",
        choices=["robotiq_2f_85", "robotiq_2f_140", "onrobot_rg2", "onrobot_rg6", "none"],
    )
    declare_tf_prefix_cmd = DeclareLaunchArgument(
        name="tf_prefix",
        default_value="",
        description="Prefix for joint and link names",
    )
    declare_table_height_cmd = DeclareLaunchArgument(
        name="table_height",
        default_value="0.0",
        description="Z height offset of the robot base",
    )
    declare_with_wrist_cam_cmd = DeclareLaunchArgument(
        name="with_wrist_cam",
        default_value="false",
        description="Mount D435 camera on tool0 wrist",
    )
    declare_use_sim_time_cmd = DeclareLaunchArgument(
        name="use_sim_time",
        default_value="true",
        description="Use simulation (Gazebo) clock if true",
    )
    declare_use_rviz_cmd = DeclareLaunchArgument(
        name="use_rviz",
        default_value="true",
        description="Whether to start RViz",
    )
    declare_use_move_group_cmd = DeclareLaunchArgument(
        name="use_move_group",
        default_value="true",
        description="Whether to start the move_group node",
    )
    declare_rviz_config_file_cmd = DeclareLaunchArgument(
        name="rviz_config_file",
        default_value="moveit.rviz",
        description="RViz configuration file",
    )
    declare_rviz_config_package_cmd = DeclareLaunchArgument(
        name="rviz_config_package",
        default_value=package_name_moveit_config,
        description="Package containing the RViz configuration file",
    )

    def configure_setup(context):
        robot_name_str = robot_name.perform(context)
        gripper_str = gripper.perform(context)
        with_wrist_cam_str = with_wrist_cam.perform(context)

        moveit_config_share = FindPackageShare(package=package_name_moveit_config).find(
            package_name_moveit_config
        )

        urdf_path_xacro = os.path.join(moveit_config_share, "config", "ur.urdf.xacro")
        if with_wrist_cam_str.lower() == "true":
            srdf_file_path = os.path.join(moveit_config_share, "config", "ur_wrist_cam.srdf.xacro")
        else:
            srdf_file_path = os.path.join(moveit_config_share, "config", "ur.srdf.xacro")

        joint_limits_file_path = os.path.join(moveit_config_share, "config", "joint_limits.yaml")
        kinematics_file_path = os.path.join(moveit_config_share, "config", "kinematics.yaml")
        pilz_cartesian_limits_file_path = os.path.join(
            moveit_config_share, "config", "pilz_cartesian_limits.yaml"
        )

        if gripper_str in ("onrobot_rg2", "onrobot_rg6"):
            moveit_controllers_file_path = os.path.join(
                moveit_config_share, "config", "moveit_controllers_onrobot.yaml"
            )
        elif gripper_str == "robotiq_2f_140":
            moveit_controllers_file_path = os.path.join(
                moveit_config_share, "config", "moveit_controllers_140.yaml"
            )
        else:
            moveit_controllers_file_path = os.path.join(
                moveit_config_share, "config", "moveit_controllers.yaml"
            )

        initial_positions_file_path = os.path.join(
            moveit_config_share, "config", "initial_positions.yaml"
        )

        moveit_config = (
            MoveItConfigsBuilder(robot_name_str, package_name=package_name_moveit_config)
            .trajectory_execution(file_path=moveit_controllers_file_path)
            .robot_description_semantic(
                file_path=srdf_file_path,
                mappings={"gripper": gripper, "prefix": tf_prefix},
            )
            .robot_description(
                file_path=urdf_path_xacro,
                mappings={
                    "ur_type": ur_type,
                    "gripper": gripper,
                    "tf_prefix": tf_prefix,
                    "table_height": table_height,
                    "with_wrist_cam": with_wrist_cam,
                },
            )
            .joint_limits(file_path=joint_limits_file_path)
            .robot_description_kinematics(file_path=kinematics_file_path)
            .planning_pipelines(
                pipelines=["ompl", "pilz_industrial_motion_planner"],
                default_planning_pipeline="ompl",
            )
            .planning_scene_monitor(
                publish_robot_description=False,
                publish_robot_description_semantic=True,
                publish_planning_scene=True,
            )
            .pilz_cartesian_limits(file_path=pilz_cartesian_limits_file_path)
            .to_moveit_configs()
        )

        move_group_capabilities = {
            "capabilities": "move_group/ExecuteTaskSolutionCapability"
        }

        start_move_group_node_cmd = Node(
            condition=IfCondition(LaunchConfiguration("use_move_group")),
            package="moveit_ros_move_group",
            executable="move_group",
            output="screen",
            parameters=[
                moveit_config.to_dict(),
                {"use_sim_time": use_sim_time},
                {"start_state": {"content": initial_positions_file_path}},
                move_group_capabilities,
            ],
        )

        start_rviz_node_cmd = Node(
            condition=IfCondition(use_rviz),
            package="rviz2",
            executable="rviz2",
            arguments=[
                "-d",
                [
                    FindPackageShare(rviz_config_package.perform(context)),
                    "/rviz/",
                    rviz_config_file.perform(context),
                ],
            ],
            output="screen",
            parameters=[
                moveit_config.robot_description,
                moveit_config.robot_description_semantic,
                moveit_config.planning_pipelines,
                moveit_config.robot_description_kinematics,
                moveit_config.joint_limits,
                {"use_sim_time": use_sim_time},
            ],
        )

        exit_event_handler = RegisterEventHandler(
            condition=IfCondition(use_rviz),
            event_handler=OnProcessExit(
                target_action=start_rviz_node_cmd,
                on_exit=EmitEvent(event=Shutdown(reason="RViz exited")),
            ),
        )

        return [start_move_group_node_cmd, start_rviz_node_cmd, exit_event_handler]

    ld = LaunchDescription()
    ld.add_action(declare_robot_name_cmd)
    ld.add_action(declare_ur_type_cmd)
    ld.add_action(declare_gripper_cmd)
    ld.add_action(declare_tf_prefix_cmd)
    ld.add_action(declare_table_height_cmd)
    ld.add_action(declare_with_wrist_cam_cmd)
    ld.add_action(declare_use_sim_time_cmd)
    ld.add_action(declare_use_rviz_cmd)
    ld.add_action(declare_use_move_group_cmd)
    ld.add_action(declare_rviz_config_file_cmd)
    ld.add_action(declare_rviz_config_package_cmd)
    ld.add_action(OpaqueFunction(function=configure_setup))

    return ld
