from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction
from launch_ros.actions import Node
from launch.substitutions import LaunchConfiguration
from launch.conditions import UnlessCondition, IfCondition


def generate_launch_description():
    
    # --- 1. LAUNCH ARGUMENTS ---
    
    # Use simulation clock (must be True when running with Gazebo).
    use_sim_time_arg = DeclareLaunchArgument(
        "use_sim_time",
        default_value="True",
    )
    
    # Select between the custom simple velocity controller (True)
    # and the standard ROS 2 diff-drive controller (False).
    use_simple_controller_arg = DeclareLaunchArgument(
        "use_simple_controller",
        default_value="True",
    )
    
    # --- 2. RESOLVE CONFIGURATIONS ---
    use_sim_time = LaunchConfiguration("use_sim_time")
    use_simple_controller = LaunchConfiguration("use_simple_controller")

    # --- 3. NODE DEFINITIONS ---

    # Joint State Broadcaster:
    # Reads joint positions/velocities and publishes them on /joint_states.
    # Required for robot_state_publisher to compute and broadcast TFs.
    joint_state_broadcaster_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "joint_state_broadcaster",
            "--controller-manager",
            "/controller_manager",
        ],
    )

    # Diff-Drive Controller (standard ROS 2 controller):
    # Spawned only when use_simple_controller is False.
    # The name must match the entry in the controllers YAML.
    wheel_controller_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["my_bot_controller",
                   "--controller-manager", 
                   "/controller_manager"
        ],
        condition=UnlessCondition(use_simple_controller),
    )

    # --- 4. SIMPLE CONTROLLER GROUP ---
    # Active only when use_simple_controller is True.
    simple_controller = GroupAction(
        condition=IfCondition(use_simple_controller),
        actions=[
            # Spawns the low-level joint velocity interface.
            # Controller name must match the controllers YAML config.
            Node(
                package="controller_manager",
                executable="spawner",
                arguments=["simple_velocity_controller", 
                           "--controller-manager", 
                           "/controller_manager"
                ]
            )
        ]
    )

    # --- 5. LAUNCH DESCRIPTION ---
    return LaunchDescription(
        [
            use_sim_time_arg,
            use_simple_controller_arg,
            joint_state_broadcaster_spawner,
            wheel_controller_spawner,
            simple_controller,
        ]
    )