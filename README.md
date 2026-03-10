# 🤖 My Bot — ROS 2 Differential-Drive Robot

A modular ROS 2 workspace for simulating a differential-drive mobile robot with **SLAM**, **localization**, and **teleoperation** capabilities. Built with Gazebo (Fortress / Harmonic), ros2_control, Nav2, and SLAM Toolbox.

<p align="center">
  <img src="https://img.shields.io/badge/ROS_2-Humble_|_Iron_|_Jazzy-blue?logo=ros" alt="ROS 2" />
  <img src="https://img.shields.io/badge/Simulator-Gazebo-orange?logo=gazebo" alt="Gazebo" />
  <img src="https://img.shields.io/badge/License-Apache_2.0-green" alt="License" />
</p>

---

## 📋 Table of Contents

- [Features](#-features)
- [Architecture](#-architecture)
- [Prerequisites](#-prerequisites)
- [Installation](#-installation)
- [Quick Start](#-quick-start)
- [Usage](#-usage)
- [Project Structure](#-project-structure)
- [Configuration](#-configuration)
- [License](#-license)

---

## ✨ Features

- **Differential-drive robot** with two powered wheels and two passive casters
- **Xacro-based URDF** with parameterized dimensions, inertia macros, and modular includes
- **Multi-distro support** — automatic detection of Humble (Ignition) vs. Iron+ (Gazebo)
- **Single launch command** to start Gazebo + controllers + SLAM or localization
- **SLAM Toolbox** integration for real-time map building
- **Nav2 AMCL** localization on pre-built maps
- **Lidar & IMU** sensors bridged from Gazebo to ROS 2
- **Configurable worlds** — switch between environments at launch time

---

## 🏗 Architecture

The workspace is split into four focused packages:

| Package | Responsibility |
|---|---|
| `my_bot_description` | URDF/Xacro model, Gazebo worlds, simulation launch |
| `my_bot_controller` | ros2_control config, diff-drive and velocity controllers |
| `my_bot_mapping` | SLAM Toolbox configuration and launch |
| `my_bot_localization` | AMCL localization, pre-built maps, Nav2 lifecycle setup |

```
                  simulated.launch.py
                 ┌────────┴────────┐
                 │                 │
          gazebo.launch.py   controller.launch.py
          (Gazebo + URDF +     (ros2_control +
           gz_bridge)         diff_drive_controller)
                 │
        ┌────────┴────────┐
        │                 │
  slam.launch.py   global_localization.launch.py
  (SLAM Toolbox)        (Nav2 AMCL)
```

---

## 📦 Prerequisites

- **ROS 2** — Humble, Iron, or Jazzy
- **Gazebo** — Fortress (Humble) or Harmonic (Iron+)
- Required ROS 2 packages:

```bash
sudo apt install \
  ros-${ROS_DISTRO}-ros-gz \
  ros-${ROS_DISTRO}-ros2-control \
  ros-${ROS_DISTRO}-ros2-controllers \
  ros-${ROS_DISTRO}-gz-ros2-control \
  ros-${ROS_DISTRO}-slam-toolbox \
  ros-${ROS_DISTRO}-navigation2 \
  ros-${ROS_DISTRO}-nav2-bringup \
  ros-${ROS_DISTRO}-key-teleop
```

> **Humble only:** Also install `ros-humble-ign-ros2-control`

---

## 🔧 Installation

```bash
# 1. Clone the repository
mkdir -p ~/my_bot_ws/src
cd ~/my_bot_ws/src
git clone https://github.com/<your-username>/my_bot_ws.git .

# 2. Install dependencies
cd ~/my_bot_ws
rosdep install --from-paths src --ignore-src -r -y

# 3. Build
colcon build --symlink-install

# 4. Source the workspace
source install/setup.bash
```

---

## 🚀 Quick Start

Launch the full simulation with a **single command**:

```bash
ros2 launch my_bot_description simulated.launch.py world_name:=small_house mode:=mapping
```

Then, in a **new terminal**, drive the robot:

```bash
ros2 run key_teleop key_teleop --ros-args -r key_vel:=/my_bot_controller/cmd_vel
```

Use `↑ ↓ ← →` keys to move. The robot will build a real-time map as you drive.

---

## 📖 Usage

### Launch Parameters

The `simulated.launch.py` file is the **single entry point** for the entire system. It accepts two key parameters:

| Parameter | Values | Default | Description |
|---|---|---|---|
| `world_name` | `empty`, `small_house`, `small_warehouse` | `empty` | Gazebo world to load |
| `mode` | `none`, `mapping`, `localization` | `none` | Operating mode |

### Operating Modes

#### 1️⃣ Simulation Only (No SLAM / Localization)

```bash
ros2 launch my_bot_description simulated.launch.py world_name:=small_house
```

Starts Gazebo, spawns the robot, and activates controllers. Useful for testing URDF and basic teleoperation.

#### 2️⃣ Mapping Mode — Build a Map with SLAM

```bash
ros2 launch my_bot_description simulated.launch.py world_name:=small_house mode:=mapping
```

Launches **SLAM Toolbox** alongside the simulation. Drive the robot around to build an occupancy grid map. RViz opens automatically to visualize the map in real time.

**Save the map** when complete:

```bash
ros2 run nav2_map_server map_saver_cli -f ~/my_bot_ws/src/my_bot_localization/maps/my_map
```

#### 3️⃣ Localization Mode — Use a Pre-Built Map

```bash
ros2 launch my_bot_description simulated.launch.py world_name:=small_house mode:=localization
```

Launches **Nav2 AMCL** with the saved map. The robot localizes itself on the known map using Lidar scans. RViz opens automatically — you can set the initial pose with the **2D Pose Estimate** tool.

### Driving the Robot

In a separate terminal:

```bash
ros2 run key_teleop key_teleop --ros-args -r key_vel:=/my_bot_controller/cmd_vel
```

| Key | Action |
|---|---|
| `↑` | Move forward |
| `↓` | Move backward |
| `←` | Turn left |
| `→` | Turn right |
| `Space` | Stop |

---

## 📁 Project Structure

```
my_bot_ws/
└── src/
    ├── my_bot_description/          # Robot model & simulation
    │   ├── urdf/
    │   │   ├── my_bot.urdf.xacro    # Main URDF (chassis, wheels, Lidar)
    │   │   ├── my_bot_control.xacro # ros2_control hardware interfaces
    │   │   └── my_bot_gazebo.xacro  # Gazebo plugins (physics, sensors)
    │   ├── launch/
    │   │   ├── gazebo.launch.py     # Gazebo + robot spawn + bridges
    │   │   └── simulated.launch.py  # Full system launcher (entry point)
    │   ├── worlds/                  # Gazebo .world files
    │   └── models/                  # Gazebo model assets
    │
    ├── my_bot_controller/           # Motor & joint control
    │   ├── config/
    │   │   └── my_bot_controllers.yaml  # Controller params
    │   └── launch/
    │       └── controller.launch.py     # Spawns ros2_control nodes
    │
    ├── my_bot_mapping/              # SLAM
    │   ├── config/
    │   │   └── slam_toolbox.yaml    # SLAM Toolbox params
    │   ├── launch/
    │   │   └── slam.launch.py       # SLAM + map saver + lifecycle
    │   └── rviz/
    │
    └── my_bot_localization/         # Localization
        ├── config/
        │   └── amcl.yaml            # AMCL params
        ├── launch/
        │   └── global_localization.launch.py
        ├── maps/                    # Pre-built map files (.pgm + .yaml)
        └── rviz/
```

---

## ⚙ Configuration

### Robot Physical Parameters

Defined in `my_bot_description/urdf/my_bot.urdf.xacro`:

| Parameter | Value |
|---|---|
| Chassis size | 0.50 × 0.35 × 0.15 m |
| Chassis mass | 8.0 kg |
| Wheel radius | 0.075 m |
| Wheel separation | 0.39 m |
| Caster radius | 0.0375 m |
| Lidar | 360° GPU ray, 12 m range, 350 samples |

### Controller Limits

Defined in `my_bot_controller/config/my_bot_controllers.yaml`:

| Parameter | Value |
|---|---|
| Max linear velocity | 1.0 m/s |
| Max angular velocity | 1.7 rad/s |
| Control loop rate | 100 Hz |
| cmd_vel timeout | 0.5 s |

---

## 📄 License

This project is licensed under the **Apache License 2.0** — see the [LICENSE](LICENSE) file for details.

---

## 👤 Author

**Ali Zabun** — [alizabun5991@gmail.com](mailto:alizabun5991@gmail.com)
