import os
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch.conditions import IfCondition

def generate_launch_description():
    
    # --- 1. PACKAGE DIRECTORIES ---
    my_bot_controller_pkg = get_package_share_directory("my_bot_controller")
    my_bot_description_pkg = get_package_share_directory("my_bot_description")
    my_bot_localization_pkg = get_package_share_directory("my_bot_localization")
    my_bot_mapping_pkg = get_package_share_directory("my_bot_mapping")

    world_name_arg = DeclareLaunchArgument(
        'world_name',
        default_value='empty',
        description='Gazebo world to load (also used as map name for localization)'
    )

    mode_arg = DeclareLaunchArgument(
        'mode',
        default_value='none',
        description='Operating mode: mapping, localization, or none'
    )

    selected_world = LaunchConfiguration('world_name')
    selected_mode = LaunchConfiguration('mode')

    # --- 2. GAZEBO SIMULATION ---
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                my_bot_description_pkg,
                "launch",
                "gazebo.launch.py"
            )
        ),
        launch_arguments={
            "world_name": selected_world,
        }.items(),
    )
    
    # --- 3. CONTROLLER ---
    # Launches the ros2_control hardware interface and diff-drive controller.
    controller = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                my_bot_controller_pkg,
                "launch",
                "controller.launch.py"
            )
        ),
        launch_arguments={
            "use_simple_controller": "False",
        }.items(),
    )

    # --- 4. LOCALIZATION ---
    # AMCL-based global localization on a pre-built map.
    localization = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                my_bot_localization_pkg,
                "launch",
                "global_localization.launch.py"
            )
        ),
        launch_arguments={
            "use_sim_time": "True",
            "map_name": selected_world,
        }.items(),
        condition=IfCondition(PythonExpression(["'", selected_mode, "' == 'localization'"])),
    )

    # --- 5. MAPPING ---
    # SLAM Toolbox for real-time map generation.
    mapping = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                my_bot_mapping_pkg,
                "launch",
                "slam.launch.py"
            )
        ),
        launch_arguments={
            "use_sim_time": "True",
        }.items(),
        condition=IfCondition(PythonExpression(["'", selected_mode, "' == 'mapping'"])),
    )


    # --- LAUNCH DESCRIPTION ---
    return LaunchDescription([
        world_name_arg,
        mode_arg,
        gazebo,
        controller,
        localization,
        mapping,
    ])