# fa-s2r-description

ROS 2 包：`fiveages_s2r_description`（目录名 `s2r_description`）。

复用 S2 的公共立柱、躯干和头部，机械臂使用 `ar5_ccs_description` 的
`AR5_CCS_V2`，双臂相对 `arm_base` 的安装位姿采用 W2R 配置。
模型引用现有组件和网格，不复制资源。

## 构型与安装

- `variant:=v0`（默认）：`lift_joint` 固定。
- `variant:=`：`lift_joint` 为移动关节，沿用 S2 升降范围。
- 左/右臂相对 `arm_base`：XYZ 为 `0 ±0.062 0`，RPY 为 `∓π/2 π/2 0`。
- 立柱与躯干连接暂用 S2 位姿，可通过 `torso_mount_xyz`、`torso_mount_rpy` 调整。
- 双臂安装可通过 `left_arm_mount_xyz/rpy`、`right_arm_mount_xyz/rpy` 调整。

安装尺寸、外观及碰撞模型仍需按 S2R 实际装配校准，当前不是经过机械确认的模型。
保留 S2 的躯干与头部；复用 W2R 的是双臂相对安装位姿。

## 构建与生成 URDF

在已有依赖的 ROS 2 工作区中：

```bash
colcon build --packages-select fiveages_s2r_description
source install/setup.bash
xacro "$(ros2 pkg prefix --share fiveages_s2r_description)/xacro/robot.xacro" variant:=v0 > /tmp/s2r-v0.urdf
xacro "$(ros2 pkg prefix --share fiveages_s2r_description)/xacro/robot.xacro" variant:= > /tmp/s2r-lift.urdf
check_urdf /tmp/s2r-v0.urdf
check_urdf /tmp/s2r-lift.urdf
```

支持与珞石组件一致的 `type`、`left_type`、`right_type`、`eef_fixed_joints`，
以及左右 `tcp_offset_xyz/rpy` 参数；碰撞参数 `collider` 默认 `simple`。

DH-3-7 使用 `type:=dh_3_7`，或分别设置 `left_type` / `right_type`。真机末端仅支持 `usb` / `usb_rs485`，串口和从站号配置见 [DH-3-7 配置说明](../../../robot-descriptions-common/gripper/dh_description/README.md#5-robot-integration)。

## ros2_control 硬件描述

入口为 `xacro/ros2_control/robot.xacro`，默认使用 `mock_components`。

- 模拟模式：双臂各 7 个关节，身体和头部各 2 个关节；空 variant 额外启用升降，共 19 个，v0 共 18 个。
- `real`：左右臂分别使用珞石硬件，身体/头部使用 S2 的 Juxie CAN 硬件。
- `body_can_interface` 默认 `can0`，电机顺序沿用 S2 的 `1,2,3,4`。
- **真机模式的升降关节仍为 mock**，沿用 S2 行为；不代表已接入真实升降驱动。
- 左右臂 IP、本机 IP、负载、滤波与末端驱动参数沿用 WCE3。
- `isaac`、`gz` 复用公共硬件插件声明；本包尚未提供仿真启动与 Gazebo 插件配置。

```bash
xacro "$(ros2 pkg prefix --share fiveages_s2r_description)/xacro/ros2_control/robot.xacro" \
  ros2_control_hardware_type:=mock_components variant:=v0 > /tmp/s2r-control.urdf
```

部署预设与 robot.local.yaml 参数传递在后续接入。
硬件描述可展开不代表真机驱动已完成联调。
包维护者和许可证声明沿用现有包占位信息，发布前需核实。

## OCS2 控制配置

- `ocs2_arm_controller`：14 个 AR5 关节，`robot_name: ar5_ccs`、`info_file_name: task`，直接复用 `ar5_ccs_description/config/ocs2/task.info`。
- `ocs2_wbc_controller`：任务 `fixed_base.info`，19 个关节，顺序为升降、身体 2、左臂 7、右臂 7、头部 2。
- 固定立柱须合并 `v0.yaml`，切换至 `fixed_base_v0.info`，18 个关节并关闭升降。
- 全身任务对应的 `_tcp.info` 使用 `left_tcp_offset`、`right_tcp_offset`。
- 双臂初始姿态参考 WCE3 AR5 配置；全身任务的立柱、头部、锁定与耦合配置沿用 S2。

仅维护固定底座的四份全身配置，不提供 `mobile_base`：可升降款为 `fixed_base` / `fixed_base_tcp`（19 维），默认固定立柱 `v0` 为 `fixed_base_v0` / `fixed_base_v0_tcp`（18 维）。手臂参数分别以 W2R 的精定位 / TCP 档为基准：R scaling 为 0.05 / 0.001，预测时域为 1.0 / 0.4 s，末端过程权重为位置/姿态 `100/50` / `10/5`，终端权重为 `200/100` / `20/10`。精定位臂软限速 ±1.07 rad/s；TCP 档 J1–J4 为 ±2.07、J5–J7 为 ±2.57 rad/s。

R 为正对角矩阵，每臂对角值 `[0.5, 0.5, 0.5, 0.5, 0.1, 0.1, 0.1]`；升降对角值 1.0、腰偏航 2.0、腰俯仰 3.0、头部各 0.1。升降/腰部速度沿用本机设置，头部软限速按 URDF 调整为 ±1.0 rad/s。四份配置均启用 `bodyTrackingEE` 与 `headTrackingEE`（头部位置/姿态权重 `5/5`），因此身体模式「跟随」与头部模式「追踪」（`HEAD_TRACKING`，目标为 `model_information.headFrame`）都可在运行时选择；默认头部模式仍为精定位档 `HEAD_DISABLE`、TCP 档 `HEAD_GAZE`，垂直注视权重仍为 0。身体模式保留 `HM_DUAL_RELATIVE_FIXED_BASE`，保留立柱专用锁定、俯仰偏置和现有约束集合，不引入 M6 腕部耦合。

配置加载顺序：`common.yaml` → `ros2_controllers.yaml` → variant 覆盖。
模型默认 v0，固定立柱必须加载 `v0.yaml`。
规划 URDF 需通过 Xacro 生成，并向控制器传入 `planning_urdf_variant: xacro`
及 `planning_urdf_path`；规划模型的末端关节应使用 `eef_fixed_joints:=true`。

分体模式启用 OCS2 双臂、身体和头部控制器；全身模式启用 WBC。
两组会占用相同命令接口，不能同时激活。

当前配置引用检查通过，双臂任务由珞石包提供，S2R 只维护四份全身任务。
此前 mock 激活验证使用的是 S2R 本地双臂任务，不能视为切换后的运行验证。
当前共享任务方案尚未进行完整 split-body 启动与运动跟踪验证。

通用 split-body launch 会根据双臂控制器的 `robot_name` 选择规划包，
因此该配置也会选择 `ar5_ccs_description` 的规划模型；S2R 整机 Xacro 本身未改动。
部署接入时需传递 `arms:=ar5_ccs_v2`，并核对规划模型与整机的安装位姿、碰撞几何。
珞石 `task.info` 使用 `left_eef/right_eef`，`task_tcp.info` 使用 `left_tcp/right_tcp`，
均不能直接视为偏移 TCP 任务。
