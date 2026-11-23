# FiveAges S2R Description

S2R 立柱人形机器人的模型、ros2_control 和 OCS2 配置包，ROS 2 包名为 `fiveages_s2r_description`。
身体网格由 [w2_common_description](../../common/w2_common_description/README.md) 提供，
双臂与末端复用 [ar5_ccs_description](../../arms/rokae/ar5_ccs_description/README.md) 的 AR5 CCS V2。

## 1. 构建与启动

```bash
colcon build --packages-up-to fiveages_s2r_description --symlink-install
source install/setup.bash

# 整机可视化
ros2 launch robot_common_launch humanoid.launch.py robot:=fiveages_s2r variant:=v2

# 全身控制（默认 mock）
ros2 launch ocs2_arm_controller full_body.launch.py robot:=fiveages_s2r variant:=v2

# 分体控制：双臂、腰部、头部各自控制
ros2 launch ocs2_arm_controller split_body.launch.py robot:=fiveages_s2r variant:=v2 arms:=ar5_ccs_v2
```

省略 `variant` 时默认使用 `v0`。末端可通过 `type:=rg75` 对称配置，
或通过 `left_type:=rg75 right_type:=linkerhand_o7` 分侧配置。
Isaac 仿真使用 `hardware:=isaac`。

## 2. 平台子款（variant）

| variant | 身体模型 | 升降范围 | 可动关节数（不含末端） | 控制配置 |
|---------|----------|----------|------------------------|----------|
| `v0`（默认） | 旧款 | 固定 | 18 | `v0.yaml`、`fixed_base_v0.info` |
| 空字符串 | 旧款 | 0～0.29 m | 19 | `common.yaml`、`fixed_base.info` |
| `v2` | lizhu2.0 | 0～0.3 m | 19 | `v2.yaml`、`fixed_base.info` |

可用 launch 参数 `variant:=v2`，或通过 `robot.local.yaml` 持久化：

```yaml
platform:
  variant: v2
```

旧款可升降模型通过 profile 中的 `platform.variant: ""` 选择。
CLI 空值可能回落到默认 `v0`，请使用 profile 显式设置。
旧款 `sinopec`、`white` 切换躯干外观并启用升降，头部限位和双臂皮肤保持不变。

## 3. 模型与关节

| 部位 | 旧款 | v2 |
|------|------|----|
| 身体模型 | 公共 `stand.xacro`、`torso.xacro`、`head.xacro` | 本包 `xacro/body_v2.xacro` |
| 身体网格 | 公共包 `meshes/stand/`、`torso/`、`head/` | 公共包 `meshes/stand/v2/`、`torso/v2/`、`head/v2/`、`sensors/v2/` |
| 腰偏航 | −Z，±π rad | −Z，±1.57 rad |
| 腰俯仰 | +Y，−0.785～1.57 rad | +Y，−45°～85° |
| 双臂安装位置（相对 `arm_base`） | `0 ±0.062 0` m | `0 ±0.068 0` m |

头偏航沿 +Z，范围 ±1.3963 rad；头俯仰沿 +Y，范围 −0.4014～0.5236 rad。
升降沿 +Z，q=0 为最低点。`v0` 固定在旧款升降 q=0.19 m 的位置。
左右臂安装 RPY 分别为 `−π/2 π/2 0`、`π/2 π/2 0`，使用 `skin:=fiveages`。

v2 的躯干安装位置为 `0 0 0.0879039332087239` m，肩部参考帧相对躯干
Z=0.45759606678865 m。安装标定可通过 `torso_mount_xyz/rpy`、
`left_arm_mount_xyz/rpy`、`right_arm_mount_xyz/rpy` 覆盖。
两处躯干相机共用 `body_camera.glb` 和相同惯性参数，各自安装位置与朝向独立。

`collider:=simple` 使用简化碰撞体；`collider:=convex` 使用网格，该名称不表示已完成凸分解。
现有 v2 头偏航件仍使用旧版几何，质量与惯性采用新版 CAD 参数。

## 4. 控制配置

| 配置 | 用途 |
|------|------|
| `config/ros2_control/common.yaml` | 控制器、关节列表与 HOME |
| `config/ros2_control/v0.yaml` | 固定升降柱，移除升降控制接口 |
| `config/ros2_control/v2.yaml` | 新立柱高度映射 |
| `config/ocs2/fixed_base*.info` | 全身 OCS2 任务 |

全身关节顺序为：升降（可动款）、腰部 2、左臂 7、右臂 7、头部 2。
v2 腰俯仰轴相对 `body_base` 的高度映射为 `height = q + 0.5716849115129` m。
位置限位从规划 URDF 读取。

全身普通档使用 `fixed_base.info`，TCP 档使用 `fixed_base_tcp.info`；
`v0` 对应 `fixed_base_v0.info`、`fixed_base_v0_tcp.info`。
普通档末端帧为 `left_eef/right_eef`，TCP 档为 `left_tcp/right_tcp`。
偏移工具帧可使用 `left/right_tcp_offset_xyz/rpy` 配置，并在任务中选择相应末端帧。

分体双臂继续使用 `ar5_ccs` 独立规划模型和共享 `task.info`，本包仅提供整机模型。
独立 AR5 模型的默认肩部位置为 ±62 mm，整机 v2 为 ±68 mm，使用分体规划时需核对安装位姿。
分体和全身控制器占用相同命令接口，不能同时激活。

末端驱动和 profile 参数规则见 [AR5 配置说明](../../arms/rokae/ar5_ccs_description/README.md)
与 [公共启动说明](../../../robot-descriptions-common/robot_common_launch/README.md)。

## 5. 真机部署

| System | 硬件 |
|--------|------|
| `ar5_left_system` / `ar5_right_system` | Rokae 或 INEX 双臂驱动 |
| `juxie_body` | Juxie CAN，腰部与头部电机顺序为 `1,2,3,4`，默认 `can0` |
| `stand_lift` | 可升降款的 mock 升降接口，尚未接入真实驱动 |
| 外接末端 system | 按末端驱动类型加载 Modbus / CAN 等插件 |

```bash
ros2 launch ocs2_arm_controller full_body.launch.py robot:=fiveages_s2r variant:=v2 \
  hardware:=real type:=rg75
```

机器配置示例：

```yaml
platform:
  variant: v2
defaults:
  end_effectors:
    type: rg75
hardware:
  arm_hardware_driver: rokae
  left_arm_ip: 192.168.1.160
  left_local_ip: 192.168.1.233
  right_arm_ip: 192.168.0.160
  right_local_ip: 192.168.0.233
  body_can_interface: can0
```

臂与末端的串口、CAN、负载和驱动方式详见 [AR5 配置说明](../../arms/rokae/ar5_ccs_description/README.md)。
真机使用前需完成安装标定、电机零点、方向和运行限值核对；模型配置不代表已完成硬件联调。

## 6. 分体控制话题

| 控制器 | `target_joint_position` 数据顺序 |
|--------|--------------------------------|
| `head_joint_controller` | `[head_joint1, head_joint2]`，rad |
| `body_joint_controller`（v0） | `[body_joint1, body_joint2]`，rad |
| `body_joint_controller`（可升降款） | `[lift_joint, body_joint1, body_joint2]`，m / rad / rad |
| `ocs2_arm_controller` | `[left_joint1~7, right_joint1~7]`，rad |

```bash
ros2 topic pub /head_joint_controller/target_joint_position std_msgs/msg/Float64MultiArray \
  "{data: [0.0, 0.5]}"
ros2 topic pub /body_joint_controller/target_joint_position std_msgs/msg/Float64MultiArray \
  "{data: [0.19, 0.0, 0.0]}"
```

腰部还支持 `waist_lifting_command`、`waist_turning_command`（`std_msgs/msg/Float64`）；
`v0` 仅支持转向。HOME 使用各控制器的 `home_1` / `home_2` 配置。
