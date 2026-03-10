import os
from launch import LaunchDescription
from ament_index_python.packages import get_package_share_directory
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch.actions import TimerAction


def generate_launch_description():

    # =========================================================================
    # 1. LAUNCH CONFIGURATIONS (External Parameters)
    # =========================================================================
    use_sim_time = LaunchConfiguration("use_sim_time")
    slam_config = LaunchConfiguration("slam_config")

    # =========================================================================
    # 2. ROS_DISTRO VERSION CHECK 🧠
    # In Humble, slam_toolbox runs as a regular node.
    # In later distros (Iron, Jazzy, …) it became a Lifecycle node,
    # so it must be managed by the lifecycle manager.
    # =========================================================================
    ros_distro = os.environ["ROS_DISTRO"]
    lifecycle_nodes = ["map_saver_server"] # map_saver is always lifecycle-managed.
    if ros_distro != "humble":
        lifecycle_nodes.append("slam_toolbox") # Add slam_toolbox for post-Humble distros.


    # =========================================================================
    # 3. ARGUMENT DECLARATIONS (Default Values)
    # =========================================================================
    
    # Set to "true" for simulation, "false" for a real robot.
    use_sim_time_arg = DeclareLaunchArgument(
        "use_sim_time",
        default_value="true"
    )

    # Path to the SLAM parameter file.
    slam_config_arg = DeclareLaunchArgument(
        "slam_config",
        default_value=os.path.join(
            get_package_share_directory("my_bot_mapping"),
            "config",
            "slam_toolbox.yaml"
        ),
        description="Full path to slam yaml file to load"
    )
    
    # =========================================================================
    # 4. NODES
    # =========================================================================

    # -------------------------------------------------------------------------
    # NODE 1: MAP SAVER SERVER 📸
    # Waits in the background and saves the current occupancy grid
    # as .yaml + .pgm when a save-map service call is issued.
    # -------------------------------------------------------------------------
    nav2_map_saver = Node(
        package="nav2_map_server",
        executable="map_saver_server",
        name="map_saver_server",
        output="screen",
        parameters=[
            {"save_map_timeout": 5.0},          # Timeout (s) for the save operation.
            {"use_sim_time": use_sim_time},
            {"free_thresh_default": 0.196},     # Probability threshold for free space.
            {"occupied_thresh_default": 0.65},  # Probability threshold for occupied space.
        ],
    )

    # -------------------------------------------------------------------------
    # NODE 2: SLAM TOOLBOX (Async Graph-SLAM) 🕸️
    # Consumes laser scans and odometry to build the occupancy grid
    # in real time. The async variant keeps responding to lifecycle
    # heartbeats while processing scans.
    # -------------------------------------------------------------------------
    slam_toolbox = Node(
        package="slam_toolbox",
        executable="async_slam_toolbox_node",
        name="slam_toolbox",
        output="screen",
        parameters=[
            slam_config,                   # SLAM parameter file.
            {"use_sim_time": use_sim_time},
        ],
    )

    # -------------------------------------------------------------------------
    # NODE 3: LIFECYCLE MANAGER 🕴️
    # Configures and activates map_saver (and slam_toolbox on post-Humble
    # distros) through the managed-node lifecycle.
    # -------------------------------------------------------------------------
    nav2_lifecycle_manager = Node(
        package="nav2_lifecycle_manager",
        executable="lifecycle_manager",
        name="lifecycle_manager_slam",
        output="screen",
        parameters=[
            {"node_names": lifecycle_nodes},
            {"use_sim_time": use_sim_time},
            {"autostart": True},
            # slam_toolbox inherits rclcpp_lifecycle::LifecycleNode directly
            # (not nav2_util::LifecycleNode), so it does not call createBond().
            # Setting bond_timeout to 0 disables heartbeat monitoring while
            # still allowing configure/activate transitions.
            {"bond_timeout": 0.0},
        ],
    )

    delayed_nodes = TimerAction(
        period=5.0,  # 5-second startup delay.
        actions=[
            nav2_map_saver,
            slam_toolbox,            
            nav2_lifecycle_manager
        ]
    )

    rviz_node = Node(
        package="rviz2",
        executable="rviz2",
        arguments=["-d", os.path.join(
            get_package_share_directory("my_bot_mapping"),
            "rviz", "rviz2.rviz"
        )],
        parameters=[{"use_sim_time": use_sim_time}],
    )

    # =========================================================================
    # 5. LAUNCH DESCRIPTION (Return)
    # =========================================================================
    return LaunchDescription([
        use_sim_time_arg,
        slam_config_arg,
        delayed_nodes,
        rviz_node,
    ])