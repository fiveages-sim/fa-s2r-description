# FiveAges S2R Description

立柱固定底座人形 S2R 的 URDF / ros2_control 描述包。模型在 **`xacro/`**；`variant:=v2` 使用本包 `body_v2.xacro`，网格统一引用 `fiveages_w2_common_description/meshes/` 中的 lizhu2.0 v2 资源；旧款立柱 / 躯干 / 头部在 [`fiveages_w2_common_description`](../fiveages_w2_common_description/README.md)；双臂与末端复用 [`ar5_ccs_description`](../../../../manipulator/Rokae/ar5_ccs_description/README.md)（`AR5_CCS_V2` 臂、`eefs.xacro`、共享 ros2_control 宏）。旧款双臂相对 `arm_base` 的安装位姿与 [W2R](../fiveages_w2r_description/README.md) 一致；v2 安装位置为 `0 ±0.068 0`，朝向沿用旧款。

```bash
cd ~/ros2_ws && colcon build --packages-up-to fiveages_s2r_description --symlink-install
source install/setup.bash
```

## 1. 可视化与 Launch

| 场景 | 入口 | 示例 |
|------|------|------|
| 全身 RViz | `humanoid.launch.py` | `… robot:=fiveages_s2r collider:=simple` |
| 带末端 | 同上 + `type:=<key>` | `… type:=rg75`（键名见 [ar5_ccs §2](../../../../manipulator/Rokae/ar5_ccs_description/README.md#2-末端执行器)） |
| 左右不同末端 | `left_type` / `right_type` | `left_type:=rg75 right_type:=linkerhand_o7` |
| 部件调试 | `component.launch.py` | `… robot:=fiveages_s2r`（双臂）；立柱 / 躯干 / 头见 [w2_common](../fiveages_w2_common_description/README.md) |
| 平台子款 | 各 launch + `variant:=<key>` | 默认 `v0` 固定立柱；见 [§2](#2-平台子款variant) |
| 全身 WBC（mock） | `ocs2_arm_controller full_body.launch.py` | 默认 `hardware:=mock_components` |
| 分体控制（mock） | `split_body.launch.py` | 腰 / 头 / 臂独立控制器 |
| 仅腰体 | `basic_joint_controller demo.launch.py` | `robot:=fiveages_s2r` |
| Isaac | 上述 launch + `hardware:=isaac` | Topic 桥接仿真 |

```bash
ros2 launch robot_common_launch humanoid.launch.py robot:=fiveages_s2r collider:=simple type:=rg75
ros2 launch ocs2_arm_controller full_body.launch.py robot:=fiveages_s2r type:=rg75
ros2 launch ocs2_arm_controller split_body.launch.py robot:=fiveages_s2r type:=rg75
ros2 launch ocs2_arm_controller full_body.launch.py robot:=fiveages_s2r type:=linkerhand_o7
```

## 2. 平台子款（variant）

Launch 参数 `variant:=<key>`（或 `robot.local.yaml` 中 `platform.variant`）选择立柱与控制配置子款。与 W2 / S2 共用同一参数名，但 **S2R 特有** 的键如下：

| variant | 立柱 URDF | 腰关节（WBC / split body） | OCS2 / 控制器 |
|---------|-----------|----------------------------|---------------|
| **`v0`（默认）** | `lift_joint` **fixed**，高度锁定 | 仅 `body_joint1~2`；禁用腰升降话题 | 叠加 `config/ros2_control/v0.yaml` → `fixed_base_v0.info`（18 DOF） |
| `""`（可升降） | `lift_joint` 棱柱，可升降 | `lift_joint` [m] + `body_joint1~2` [rad]；`waist_lifting_enabled: true` | `config/ocs2/fixed_base.info`（19 DOF） |
| **`v2`** | lizhu2.0 全新身体/头部 GLB，升降 0～0.3 m | 升降 + 身体 2 + 双臂 14 + 头部 2 | 叠加 `v2.yaml`；复用 `fixed_base.info`（19 DOF） |

**说明：**

- **`v0` 为默认子款**（xacro / 未写 profile 时）：适用于无升降机构的固定立柱；URDF 将 `lift_joint` 改为 fixed，ros2_control 不暴露其命令接口，WBC / `body_joint_controller` 关节列表与 home 位姿均去掉升降维。
- S2R 整机头部统一采用与 `stand` 相同的关节限位（偏航 ±1.3963 rad 等），**不**随 launch `variant` 改变；部件预览见 [w2_common §2.3](../fiveages_w2_common_description/README.md#23-head)。
- 旧款 `variant:=sinopec` 等 OEM 外观键会传入公共躯干 `torso.xacro`；`v2` 单独选择本包的完整新身体/头部，不走 OEM 外观分支。双臂固定 `skin:=fiveages`。

```bash
# 固定立柱（默认，可不传 variant）
ros2 launch ocs2_arm_controller full_body.launch.py robot:=fiveages_s2r
ros2 launch ocs2_arm_controller full_body.launch.py robot:=fiveages_s2r type:=rg75

# 可升降立柱（显式指定）
ros2 launch ocs2_arm_controller full_body.launch.py robot:=fiveages_s2r variant:=""
```

```yaml
# robot.local.yaml 持久化
platform:
  variant: v0
```

### v2（lizhu2.0）

```bash
ros2 launch robot_common_launch humanoid.launch.py robot:=fiveages_s2r variant:=v2
ros2 launch ocs2_arm_controller full_body.launch.py robot:=fiveages_s2r variant:=v2
# 分体逻辑保持原有 AR5 独立规划；按原部署方式指定 arms:=ar5_ccs_v2。
ros2 launch ocs2_arm_controller split_body.launch.py robot:=fiveages_s2r variant:=v2 arms:=ar5_ccs_v2
```

也可在机器配置中设置 `platform.variant: v2`。默认仍为 `v0`，不提供新的 v2 固定款。

- **整体外观**：立柱、腰部、躯干、头部及相机使用共享包 `fiveages_w2_common_description/meshes/`
  下 `stand/v2/`、`torso/v2/`、`head/v2/`、`sensors/v2/` 的 9 个 GLB，
  保留 lizhu 几何并参考原 S2R 的橙色/黑色材质上色。双臂继续引用 AR5 CCS V2。
- **升降**：`lift_joint` 沿 +Z，最低点 q=0、最高点 q=0.3 m；原点相对底座
  Z=0.1033150884871 m。`body_base` 位于最低位置的柱原点。
- **新腰部限位**：`body_joint1` 绕 −Z，[-1.57, 1.57] rad；
  `body_joint2` 绕 +Y，−45°～85°（[-0.7853981634, 1.4835298642] rad）。头偏航 +Z、±1.3963 rad，
  头俯仰 +Y、[-0.4014, 0.5236] rad。
- **安装**：躯干相对腰俯仰连杆 `0 0 0.0879039332087239` m；肩部原点
  相对躯干 Z=0.45759606678865 m，左右相对 `arm_base` 为 `0 ±0.068 0`。
  `torso_mount_*`、`left/right_arm_mount_*` 可覆盖默认值。
- **躯干相机**：`body_camera1`、`body_camera2` 共用 `body_camera.glb`，
  并统一采用 body_camera1 的质量、质心和质心惯性；各自安装位置与朝向保留。
- **动力学**：采用提供者确认的原 URDF 坐标和关于坐标原点的 CAD 惯性，
  单位换算后移至质心。身体与头部共 151.51525296 kg，不含双臂/末端。
- **控制**：`v2.yaml` 将全身与腰部控制器的高度映射更新为
  `height = q + 0.5716849115129`，复用 19 维 HOME 和全身 OCS2 任务。
  全身位置限位由 v2 规划 URDF 读取，无需复制一套限位到 `.info`。
- **分体保留原逻辑**：`ocs2_arm_controller.robot_name` 仍为 `ar5_ccs`，继续使用
  AR5 独立规划模型与共享 `task.info`；本包不提供 `topology:=dual` 或独立双臂任务。
  独立 AR5 模型的默认肩距仍为 ±62 mm，整机 v2 为 ±68 mm；本次按要求保留分体路径，
  不代表该安装差异已在分体规划中消除。

现有 link6.5 仍使用旧版几何，质量/惯性已采用新版 0.43318494 kg 数据。
`simple` 为身体包围盒碰撞，`convex` 引用完整 GLB（未做凸分解）。
真机 CAN 零点、传动符号、额定 effort/velocity 和新装配仍需联调；升降真机驱动仍为 mock。

源码校验（需 xacro、PyYAML、numpy）：

```bash
python3 -m unittest discover -s tests -v
```

## 3. 末端执行器

`type` / `left_type` / `right_type` 与 ar5_ccs **完全相同**（解析：`ar5_ccs_description/xacro/eef_type_resolver.xacro`）。

真机驱动方式、支持矩阵、CAN 限制等详见 **[ar5_ccs README §2](../../../../manipulator/Rokae/ar5_ccs_description/README.md#2-末端执行器)**，此处不重复。

S2R 特有：`hardware:=real` 时臂走 Rokae / INEX（`arm_hardware_driver:=rokae|inex`）+ `juxie_body`（腰头 CAN）；外接 `usb` / `usb_can` 末端逻辑与 ar5_ccs 共用 `external_ee_systems`。升降关节在真机下仍为 mock（`stand_lift`）。

## 4. 平台与模型

下表为旧款；v2 的身体/头部、安装尺寸与资源位置见上方「v2（lizhu2.0）」说明。

| 层级 | 包 / xacro | 说明 |
|------|------------|------|
| 立柱 | `fiveages_w2_common` `stand.xacro` | `lift_joint` [0, 0.29] m（增大往上）+ `body_joint1~2` [rad]；子款见 [§2](#2-平台子款variant) |
| 躯干 / 头 | `fiveages_w2_common` `torso.xacro` / `head.xacro` | 头固定 `stand` 限位；躯干可接 OEM `variant`；立柱—躯干安装暂用 S2 位姿（`torso_mount_*`） |
| 双臂 | `ar5_ccs` `AR5_CCS_V2` | `skin:=fiveages`；相对 `arm_base` 安装 XYZ `0 ±0.062 0`、RPY `∓π/2 π/2 0`（同 W2R，可调 `left/right_arm_mount_*`） |
| 末端 | `ar5_ccs` `eefs.xacro` | 与 ar5_ccs 一致 |

安装尺寸、外观及碰撞模型仍需按 S2R 实际装配校准。

OCS2 全身规划保留固定底座配置，不提供 `mobile_base`。可升降立柱使用 `fixed_base.info` / `fixed_base_tcp.info`（19 DOF）；默认 `v0` 使用 `fixed_base_v0.info` / `fixed_base_v0_tcp.info`（18 DOF）。普通档跟踪 `left_eef/right_eef`，TCP 档跟踪 `left_tcp/right_tcp`。分体臂 MPC 使用 `ar5_ccs` 的 `task.info`（`ocs2_arm_controller.robot_name: ar5_ccs`）。

手臂参数分别以 W2R 的 `fixed_base` / `fixed_base_tcp` 为基准：精定位档 R scaling 为 0.05、预测时域 1.0 s、末端过程权重为位置/姿态 `100/50`、终端权重为 `200/100`、臂软限速 ±1.07 rad/s；TCP 档分别为 0.001、0.4 s、`10/5`、`20/10`，J1–J4 软限速 ±2.07、J5–J7 ±2.57 rad/s。R 为正对角矩阵，每臂对角值 `[0.5, 0.5, 0.5, 0.5, 0.1, 0.1, 0.1]`；升降对角值 1.0、腰偏航 2.0、腰俯仰 3.0、头部各 0.1。升降/腰部速度沿用本机设置，头部软限速按 URDF 调整为 ±1.0 rad/s。

WBC 与 W2 一样配置了 **`homeJointReference`**：未排除的关节会被软拉向控制器 HOME（`mu` 与关节限位同量级）。可升降款排除 `lift_joint`；`v0` 不排除腰关节。四份配置均启用 `bodyTrackingEE` 与 `headTrackingEE`（头部位置/姿态权重 `5/5`），因此身体模式「跟随」与头部模式「追踪」（`HEAD_TRACKING`，目标为 `model_information.headFrame`）都可在运行时选择。默认头部模式仍为：精定位档关闭 HOME 参考、使用 `HEAD_DISABLE`；两份 TCP 档打开 HOME 参考、使用 `HEAD_GAZE`。身体模式保留 `HM_DUAL_RELATIVE_FIXED_BASE`，立柱的锁定索引、俯仰偏置和现有约束集合保持不变；不引入 M6 腕部耦合，也不照搬 W2 四腰关节布局。头部垂直注视权重保留本机的 0。

旧款立柱网格：将 SolidWorks STL 放入 `fiveages_w2_common_description/meshes/stand/`（见该包 `meshes/stand/README.md`）。

## 5. ros2_control 架构

真机拆为 **多个 system**；仿真合并为一个：

| 模式 | System | 硬件插件 |
|------|--------|----------|
| 真机 | `ar5_left_system` / `ar5_right_system` | `rokae_ros2_control` 或 `inex_ros2_control`（双臂；末端可挂 `rokae_rs485` / `inex_*`） |
| 真机 | `juxie_body` | `juxie_ros2_control`（`body_joint1~2`、`head_joint1~2`；`body_can_interface` 默认 `can0`，电机 `1,2,3,4`） |
| 真机 | `stand_lift`（仅可升降款） | mock（`lift_joint`；驱动待接入） |
| 真机 | 外接末端 *\_system | `modbus_ros2_control` / `can_ros2_control`（按 drive type） |
| 仿真 | `fiveages_s2r_system` | mock / gz / isaac（[`robot_common_launch` simulation_hardware](../../../../common/robot_common_launch/xacro/ros2_control/simulation_hardware.xacro)） |

手臂侧宏均来自 [ar5_ccs §5](../../../../manipulator/Rokae/ar5_ccs_description/README.md#5-ros2_control-共享宏)：`dual_arm_ee_block`、`arm_side_hardware_block`、`external_ee_systems` 等。本包 `xacro/ros2_control/robot.xacro` 仅为薄封装。

控制器配置：`config/ros2_control/common.yaml`（`ocs2_wbc_controller` 全身、`ocs2_arm_controller` 双臂、`body_joint_controller` / `head_joint_controller` 等）。**默认 `v0`** 时自动叠加 `config/ros2_control/v0.yaml`，详见 [§2](#2-平台子款variant)。末端控制器由 launch 时 `control_compose` 合成，无本包 per-type yaml。

## 6. 真机部署

升降驱动尚未集成；臂与末端部署方式与 W2R / ar5_ccs 相同：

```bash
colcon build --packages-up-to rokae_ros2_control inex_ros2_control juxie_ros2_control modbus_ros2_control can_ros2_control --symlink-install
source install/setup.bash

# 仅腰体（juxie CAN；无臂）
ros2 launch basic_joint_controller demo.launch.py robot:=fiveages_s2r hardware:=real enable_head:=false

# 全身真机 + 末端（示例）
ros2 launch ocs2_arm_controller full_body.launch.py robot:=fiveages_s2r hardware:=real type:=rg75
ros2 launch ocs2_arm_controller full_body.launch.py robot:=fiveages_s2r hardware:=real type:=ag2f90_d
ros2 launch ocs2_arm_controller split_body.launch.py robot:=fiveages_s2r hardware:=real \
  arm_hardware_driver:=inex type:=linkerhand_o7 \
  left_ee_drive_type:=usb right_ee_drive_type:=usb
```

`robot.local.yaml` 片段（规则同 [W2 README §5](../fiveages_w2_description/README.md#5-真机部署)，硬件字段对齐 ar5 / W2R）：

```yaml
defaults:
  end_effectors:
    type: rg75
  tcp_offset:
    xyz: "0 0 0"
    rpy: "0 0 0"              # radians; e.g. "0 0 ${PI/2}"
hardware:
  arm_hardware_driver: rokae
  arm_ctrl_mode: position
  left_arm_ip: 192.168.1.160
  left_local_ip: 192.168.1.233
  right_arm_ip: 192.168.0.160
  right_local_ip: 192.168.0.233
  body_can_interface: can0
  usb_left_port: /dev/ttyUSB0
  usb_right_port: /dev/ttyUSB2
  usb_baudrate: 115200
  left_ee_can_interface: can0
  right_ee_can_interface: can1
  left_read_tactile: "false"
  right_read_tactile: "false"
  left_ee_drive_type: none
  right_ee_drive_type: none
```

Launch 可覆盖：`tcp_offset_rpy:=…`、`hardware_arm_hardware_driver:=inex`、`hardware_left_arm_ip:=…`、`hardware_body_can_interface:=…`、`hardware_usb_left_port:=…`、`hardware_left_ee_drive_type:=usb` 等（规则同 ar5_ccs）。

TCP 偏移支持对称的 `xyz` / `rpy`，也支持 `left_xyz`、`left_rpy`、`right_xyz`、`right_rpy` 分侧配置。

### 分体控制常用话题（`split_body`）

```bash
# 头
ros2 topic pub /head_joint_controller/target_joint_position std_msgs/msg/Float64MultiArray "{data: [0.0, 0.5]}"
# 腰（仅 split_body）：默认 `v0` 为 2 维 body_joint1~2 [rad]；可升降款（variant:=""）为 3 维 lift_joint [m] + body_joint1~2 [rad]
ros2 topic pub /body_joint_controller/target_joint_position std_msgs/msg/Float64MultiArray \
  "{data: [0.145, 0.0, 0.0]}"
# 腰升降 / 转向（默认款；v0 无升降，仅转向有效）
ros2 topic pub /body_joint_controller/waist_lifting_command std_msgs/msg/Float64 "data: 0.5"
ros2 topic pub /body_joint_controller/waist_turning_command std_msgs/msg/Float64 "data: -0.3"
# 双臂（14 维）
ros2 topic pub /ocs2_arm_controller/target_joint_position std_msgs/msg/Float64MultiArray \
  "{data: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]}"

# HOME 关节软参考（加载 ar5_ccs task.info；HOLD 预置，进 OCS2 生效）
ros2 param set /ocs2_arm_controller home_joint_reference_id 1
```
