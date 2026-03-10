# ROS 2 Differential-Drive Robot

<p align="center">
  <img src="https://img.shields.io/badge/ROS_2-Humble_|_Jazzy-22314E?logo=ros&logoColor=white" alt="ROS 2" />
  <img src="https://img.shields.io/badge/Simulator-Gazebo-F58113?logo=gazebo&logoColor=white" alt="Gazebo" />
  <img src="https://img.shields.io/badge/License-Apache_2.0-D22128" alt="License" />
</p>

A modular ROS 2 workspace for a differential-drive mobile robot featuring **SLAM-based mapping**, **AMCL localization**, and **keyboard teleoperation** within Gazebo simulation environments. The entire stack — from physics simulation to autonomous localization — is launched through a single, parameterized command.

---

## 📺 Quick Demo

<p align="center">
  <img src="./media/mapping_demo.gif" alt="SLAM Mapping Demo" width="720" />
</p>

<p align="center"><em>Real-time occupancy grid construction using SLAM Toolbox while teleoperating the robot through a furnished environment.</em></p>

---

## Table of Contents

- [Architecture](#architecture)
- [Technical Stack](#technical-stack)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [Robot Specifications](#robot-specifications)
- [License](#license)
- [Author](#author)

---

## Architecture

The workspace is organized into four decoupled ROS 2 packages, each responsible for a distinct functional layer:

| Package | Responsibility |
|---|---|
| **my_bot_description** | Xacro/URDF robot model, Gazebo world definitions, sensor bridges, and the top-level simulation launcher |
| **my_bot_controller** | ros2_control hardware interface configuration, differential-drive controller, and joint state broadcaster |
| **my_bot_mapping** | SLAM Toolbox integration for real-time occupancy grid generation with map persistence |
| **my_bot_localization** | Nav2 AMCL particle-filter localization on pre-built maps with lifecycle-managed nodes |

**Launch Hierarchy:**

```
simulated.launch.py  ← Single entry point
├── gazebo.launch.py ........... Gazebo sim + URDF spawn + sensor bridges (Clock, IMU, Lidar)
├── controller.launch.py ....... ros2_control: JointStateBroadcaster + DiffDriveController
├── slam.launch.py ............. [mode:=mapping]      SLAM Toolbox + Map Saver
└── global_localization.launch.py [mode:=localization] Nav2 Map Server + AMCL + Lifecycle Manager
```

---

## Technical Stack

| Layer | Technology |
|---|---|
| Simulation | **Gazebo** (Fortress on Humble / Harmonic on Jazzy) with GPU-accelerated ray-cast Lidar and IMU |
| Robot Model | **Xacro/URDF** with parameterized geometry, inertia macros, and multi-distro Gazebo plugin selection |
| Motor Control | **ros2_control** with `diff_drive_controller/DiffDriveController` publishing wheel odometry |
| Mapping | **SLAM Toolbox** (`async_slam_toolbox_node`) — graph-based SLAM with loop closure |
| Localization | **Nav2 AMCL** — Adaptive Monte Carlo Localization with likelihood-field laser model |
| Lifecycle | **Nav2 Lifecycle Manager** — deterministic Configure → Activate transitions for managed nodes |
| Sensor Bridge | **ros_gz_bridge** — Clock, IMU (`/imu/out`), and LaserScan (`/scan`) bridged to ROS 2 |

---

## Prerequisites

- **ROS 2** Humble Hawksbill or Jazzy Jalisco
- **Gazebo** Fortress (Humble) or Harmonic (Jazzy)

Install the required packages:

```bash
sudo apt update && sudo apt install -y \
  ros-${ROS_DISTRO}-ros-gz \
  ros-${ROS_DISTRO}-ros2-control \
  ros-${ROS_DISTRO}-ros2-controllers \
  ros-${ROS_DISTRO}-gz-ros2-control \
  ros-${ROS_DISTRO}-slam-toolbox \
  ros-${ROS_DISTRO}-navigation2 \
  ros-${ROS_DISTRO}-nav2-bringup \
  ros-${ROS_DISTRO}-key-teleop
```

> **Humble only:** `sudo apt install ros-humble-ign-ros2-control`

---

## Installation

```bash
# Clone the repository
mkdir -p ~/my_bot_ws/src && cd ~/my_bot_ws/src
git clone https://github.com/alizabun/my_bot_ws.git .

# Resolve dependencies
cd ~/my_bot_ws
rosdep install --from-paths src --ignore-src -r -y

# Build
colcon build --symlink-install

# Source the workspace
source install/setup.bash
```

---

## Usage

### Single-Command Launch

The entire simulation stack is controlled through **one launch file** with two parameters:

```bash
ros2 launch my_bot_description simulated.launch.py world_name:=<WORLD> mode:=<MODE>
```

| Parameter | Options | Default | Description |
|---|---|---|---|
| `world_name` | `empty`, `small_house`, `small_warehouse` | `empty` | Gazebo world file to load |
| `mode` | `none`, `mapping`, `localization` | `none` | Operational mode |

### Teleoperation

In a **separate terminal**, drive the robot using arrow keys:

```bash
ros2 run key_teleop key_teleop --ros-args -r key_vel:=/my_bot_controller/cmd_vel
```

### Mode 1 — Simulation Only

```bash
ros2 launch my_bot_description simulated.launch.py world_name:=small_house
```

Starts Gazebo with the robot spawned and controllers active. No SLAM or localization nodes are launched.

### Mode 2 — Mapping (SLAM)

```bash
ros2 launch my_bot_description simulated.launch.py world_name:=small_house mode:=mapping
```

Activates SLAM Toolbox alongside the simulation. Drive the robot to build an occupancy grid. RViz opens automatically for real-time visualization.

**Save the map** after exploration:

```bash
ros2 run nav2_map_server map_saver_cli -f ~/my_bot_ws/src/my_bot_localization/maps/<WORLD_NAME>
```

### Mode 3 — Localization (AMCL)

```bash
ros2 launch my_bot_description simulated.launch.py world_name:=small_house mode:=localization
```

Launches Nav2 AMCL with the pre-built map. RViz opens automatically — set the initial pose with the **2D Pose Estimate** tool if needed.

> [!IMPORTANT]
> The `world_name` parameter is passed to the localization stack as the **map file name**. When saving a map during the mapping phase, the file must be saved with the **exact same name** as the world (case-sensitive). For example, using `world_name:=small_warehouse` in localization mode will attempt to load `maps/small_warehouse.yaml`. If the map was saved under a different name, localization will fail.

---

## Project Structure

```
my_bot_ws/
└── src/
    ├── my_bot_description/
    │   ├── urdf/
    │   │   ├── my_bot.urdf.xacro         # Main URDF: chassis, wheels, Lidar link
    │   │   ├── my_bot_control.xacro       # ros2_control hardware interfaces
    │   │   └── my_bot_gazebo.xacro        # Gazebo plugins: physics, sensors, ros2_control
    │   ├── launch/
    │   │   ├── gazebo.launch.py           # Gazebo + robot spawn + sensor bridges
    │   │   └── simulated.launch.py        # Top-level orchestrator (entry point)
    │   ├── worlds/                        # .world files (empty, small_house, small_warehouse)
    │   └── models/                        # Gazebo visual assets and meshes
    │
    ├── my_bot_controller/
    │   ├── config/
    │   │   └── my_bot_controllers.yaml    # Controller parameters and velocity limits
    │   └── launch/
    │       └── controller.launch.py       # JointStateBroadcaster + DiffDriveController
    │
    ├── my_bot_mapping/
    │   ├── config/
    │   │   └── slam_toolbox.yaml          # SLAM solver, scan matching, loop closure params
    │   ├── launch/
    │   │   └── slam.launch.py             # SLAM Toolbox + Map Saver + Lifecycle Manager
    │   └── rviz/                          # Pre-configured RViz layout for mapping
    │
    └── my_bot_localization/
        ├── config/
        │   └── amcl.yaml                  # AMCL particle filter and laser model params
        ├── launch/
        │   └── global_localization.launch.py  # Map Server + AMCL + Lifecycle Manager
        ├── maps/                          # Saved occupancy grids (.pgm + .yaml)
        └── rviz/                          # Pre-configured RViz layout for localization
```

---

## Robot Specifications

### Physical Model

| Property | Value |
|---|---|
| Drive type | Differential drive (2 powered wheels + 2 passive casters) |
| Chassis dimensions | 0.50 × 0.35 × 0.15 m |
| Chassis mass | 8.0 kg |
| Wheel radius / separation | 0.075 m / 0.39 m |
| Lidar | 360° GPU ray sensor, 12 m range, 350 samples at 5 Hz |
| IMU | 6-axis (accelerometer + gyroscope) |

### Controller Limits

| Parameter | Value |
|---|---|
| Max linear velocity | 1.0 m/s (forward) / −0.5 m/s (reverse) |
| Max angular velocity | 1.7 rad/s |
| Linear acceleration | 0.8 m/s² |
| Control loop frequency | 100 Hz |

---

## License

This project is licensed under the **Apache License 2.0**. See [LICENSE](LICENSE) for details.

---

## Author

**Ali Zabun**  
📧 [alizabun5991@gmail.com](mailto:alizabun5991@gmail.com)  
🔗 [github.com/alizabun](https://github.com/alizabun)
