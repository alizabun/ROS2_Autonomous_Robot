import os
from os import pathsep
from pathlib import Path
from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, SetEnvironmentVariable
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution, PythonExpression
from launch.launch_description_sources import PythonLaunchDescriptionSource

from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    # --- 1. PACKAGE DIRECTORY ---
    my_bot_description = get_package_share_directory("my_bot_description")

    # --- 2. URDF / XACRO PATH ---
    model_arg = DeclareLaunchArgument(name="model", default_value=os.path.join(
                                        my_bot_description, "urdf", "my_bot.urdf.xacro"
                                        ),
                                      description="Absolute path to robot urdf file"
    )

    # --- 3. WORLD SELECTION ---
    # Default is "empty"; override at launch with world_name:=<name>.
    world_name_arg = DeclareLaunchArgument(name="world_name", default_value="empty", description="World name")

    # --- 4. WORLD FILE PATH ---
    # Resolves the .world file from the "worlds" directory inside the package.
    world_path = PathJoinSubstitution([
        my_bot_description, 
        "worlds",
        PythonExpression(expression=["'", LaunchConfiguration("world_name"), "'", " + '.world'"])
    ])

    # --- 5. GAZEBO MODEL PATH ---
    # Adds the package's "models" directory to GZ_SIM_RESOURCE_PATH so Gazebo
    # can locate meshes and textures used by world files.
    model_path = str(Path(my_bot_description).parent.resolve())
    model_path += pathsep + os.path.join(my_bot_description, "models")

    gazebo_resource_path = SetEnvironmentVariable(
        "GZ_SIM_RESOURCE_PATH", model_path
        )
    
    # --- 6. ROS DISTRO CHECK ---
    # Sets the "is_ignition" xacro arg based on the active ROS distribution.
    ros_distro = os.environ["ROS_DISTRO"]
    is_ignition = "True" if ros_distro == "humble" else "False"
    
    # --- 7. URDF PROCESSING ---
    # Processes the xacro file into a full URDF string.
    robot_description = ParameterValue(Command([
            "xacro ",
            LaunchConfiguration("model"),
            " is_ignition:=", 
            is_ignition
        ]),
        value_type=str
    )

    # --- 8. ROBOT STATE PUBLISHER ---
    # Publishes the robot's joint states and TF tree from the URDF.
    robot_state_publisher_node = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        parameters=[{"robot_description": robot_description,
                     "use_sim_time": True}]
    )

    # --- 9. GAZEBO LAUNCH ---
    # Starts the Gazebo simulator with the selected world, verbose logging (-v 4),
    # and immediate run mode (-r).
    gazebo = IncludeLaunchDescription(
                PythonLaunchDescriptionSource([os.path.join(
                    get_package_share_directory("ros_gz_sim"), "launch"), "/gz_sim.launch.py"]),
                launch_arguments={
                    "gz_args": PythonExpression(["'", world_path, " -v 4 -r'"])
                }.items()
             )

    # --- 10. SPAWN ROBOT ---
    # Spawns the robot model in Gazebo from the published robot_description topic.
    gz_spawn_entity = Node(
        package="ros_gz_sim",
        executable="create",
        output="screen",
        arguments=["-topic", "robot_description",
                   "-name", "my_bot"],
    )

    # --- 11. CLOCK BRIDGE ---
    # Bridges the Gazebo simulation clock to ROS 2 (/clock topic). Essential for sim time.
    gz_ros2_bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        arguments=[
            "/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock",
        ]
    )

    # --- 12. IMU & LIDAR BRIDGE ---
    # Bridges IMU and LaserScan data from Gazebo to ROS 2.
    # The /imu topic is remapped to /imu/out.
    gz_ros2_bridge_imu = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        arguments=[
            "/imu@sensor_msgs/msg/Imu[gz.msgs.IMU",
            "/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan",
        ],
        remappings=[
            ("/imu", "/imu/out"),
        ]

    )

    return LaunchDescription([
        model_arg,
        world_name_arg,
        gazebo_resource_path,
        robot_state_publisher_node,
        gazebo,
        gz_spawn_entity,
        gz_ros2_bridge,
        gz_ros2_bridge_imu,
    ])