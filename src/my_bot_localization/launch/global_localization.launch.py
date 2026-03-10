import os
from launch import LaunchDescription
from ament_index_python.packages import get_package_share_directory
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch.actions import TimerAction


def generate_launch_description():

    # =========================================================================
    # 1. LAUNCH CONFIGURATIONS (External Parameters)
    # Captures parameters passed from the command line (e.g., map_name:="my_map").
    # =========================================================================
    map_name = LaunchConfiguration("map_name")
    use_sim_time = LaunchConfiguration("use_sim_time")
    amcl_config = LaunchConfiguration("amcl_config")
    
    # Nav2 nodes are Lifecycle-managed: they require explicit Configure → Activate
    # transitions. This list tells the lifecycle manager which nodes to manage.
    lifecycle_nodes = ["map_server", "amcl"]


    # =========================================================================
    # 2. ARGUMENT DECLARATIONS (Default Values)
    # =========================================================================
    
    # Default map name. Change this when using your own saved map.
    map_name_arg = DeclareLaunchArgument(
        "map_name",
        default_value="small_house" 
    )

    # Set to "true" for simulation, "false" for a real robot.
    use_sim_time_arg = DeclareLaunchArgument(
        "use_sim_time",
        default_value="true"
    )

    # Path to the AMCL parameter file.
    amcl_config_arg = DeclareLaunchArgument(
        "amcl_config",
        default_value=os.path.join(
            get_package_share_directory("my_bot_localization"),
            "config",
            "amcl.yaml"
        ),
        description="Full path to amcl yaml file to load"
    )

    # Dynamically construct the full path to the map .yaml file.
    map_path = PathJoinSubstitution([
        get_package_share_directory("my_bot_localization"), # Installed package share directory.
        "maps",                                           # Maps subdirectory inside the package.
        [map_name, ".yaml"]                               # Concatenates map_name + ".yaml".
    ])
    
    # =========================================================================
    # 3. NODES
    # =========================================================================

    # -------------------------------------------------------------------------
    # NODE 1: MAP SERVER
    # Loads a pre-built occupancy grid (.yaml + .pgm) and publishes it
    # on the /map topic for other nodes to consume.
    # -------------------------------------------------------------------------
    nav2_map_server = Node(
        package="nav2_map_server",
        executable="map_server",
        name="map_server",
        output="screen",
        parameters=[
            {"yaml_filename": map_path},   # Path to the map descriptor file.
            {"use_sim_time": use_sim_time}
        ],
    )

    # -------------------------------------------------------------------------
    # NODE 2: AMCL (Adaptive Monte Carlo Localization)
    # Fuses laser scans and odometry against the known map to estimate
    # the robot's precise pose (x, y, yaw). Required for autonomous navigation.
    # -------------------------------------------------------------------------
    nav2_amcl = Node(
        package="nav2_amcl",
        executable="amcl",
        name="amcl",
        output="screen",
        emulate_tty=True, # Enables colored terminal output.
        parameters=[
            amcl_config,                   # AMCL tuning parameters.
            {"use_sim_time": use_sim_time},
        ],
    )

    # -------------------------------------------------------------------------
    # NODE 3: LIFECYCLE MANAGER
    # Drives map_server and amcl through the Configure → Activate lifecycle
    # transitions. Nav2 nodes will not process data until activated.
    # -------------------------------------------------------------------------
    nav2_lifecycle_manager = Node(
        package="nav2_lifecycle_manager",
        executable="lifecycle_manager",
        name="lifecycle_manager_localization",
        output="screen",
        parameters=[
            {"node_names": lifecycle_nodes},
            {"use_sim_time": use_sim_time},
            {"autostart": True},
            {"bond_timeout": 8.0},          # Timeout (s) waiting for a node heartbeat.
            {"attempt_respawn_reconnection": True} # Reconnect instead of crashing on bond failure.
        ],
    )

    # -------------------------------------------------------------------------
    # DELAYED START (TimerAction)
    # Waits 5 s for Gazebo and sim clock to initialize before spawning nodes.
    # -------------------------------------------------------------------------
    delayed_localization_nodes = TimerAction(
        period=10.0,  # 10-second startup delay.
        actions=[
            nav2_map_server,
            nav2_amcl,
            nav2_lifecycle_manager
        ]
    )

    rviz_node = Node(
        package="rviz2",
        executable="rviz2",
        arguments=["-d", os.path.join(
            get_package_share_directory("my_bot_localization"),
            "rviz", "rviz2.rviz"
        )],
        parameters=[{"use_sim_time": use_sim_time}],
    )


    # =========================================================================
    # 4. LAUNCH DESCRIPTION (Return)
    # =========================================================================
    return LaunchDescription([
        map_name_arg,
        use_sim_time_arg,
        amcl_config_arg,
        rviz_node,
        delayed_localization_nodes,
    ])