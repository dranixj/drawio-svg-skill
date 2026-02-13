# 预设: hw — 硬件图

电机驱动接线、电源拓扑、分压电路、GPIO 引脚、麦轮布局、
传感器位置、线缆路由、物理尺寸等硬件相关图表。

## 参数

| 参数 | 值 |
|------|-----|
| 输出目录 | `hardware/diagrams/` |
| 追加规则 | `rules/hardware-params.md`（BCM 引脚、电压规格——必须精确引用） |
| 内容范围 | 见下方 |
| 详细工作流 | `references/workflow.md`（通用 12 步） |

## 内容范围

- 电机驱动接线（TB6612FNG）
- 电源分配拓扑
- 分压电路（5V → 3.3V）
- GPIO 引脚分配图
- 麦克纳姆轮布局 / 驱动方向
- 传感器放置 / FOV 覆盖
- 线缆路由路径（CSI、电源、信号）
- 元件物理尺寸
- 其他电气/物理硬件图表

## 已有图表清单

| 图表 | 文件名 | 描述 |
|------|--------|------|
| 电机驱动 | `motor_driver` + `_cn` | TB6612 双 H 桥接线 |
| 电源分配 | `power_distribution` + `_cn` | 电池 → LM2596 → 负载 |
| 分压电路 | `voltage_divider` + `_cn` | HC-SR04 ECHO 5V→3.3V |
| GPIO 引脚 | `gpio_pinout` + `_cn` | RPi 5 GPIO 功能分配 |
| 麦轮布局 | `mecanum_layout` + `_cn` | 4 轮 X 型 + 旋转方向 |
| 传感器布局 | `sensor_layout` + `_cn` | 俯视传感器位置 + FOV 锥 |
| 线缆路由 | `cable_routing` + `_cn` | CSI 排线穿越底盘路径 |

## 样式参考映射

| 图表类型 | 参考文件 |
|---------|---------|
| 电机/驱动接线 | `hardware/diagrams/motor_driver.svg` |
| 电源拓扑 | `hardware/diagrams/power_distribution.svg` |
| 电压/电路 | `hardware/diagrams/voltage_divider.svg` |
| GPIO 映射 | `hardware/diagrams/gpio_pinout.svg` |
| 物理布局 | `hardware/diagrams/sensor_layout.svg` |
| 线缆路由 | `hardware/diagrams/cable_routing.svg` |

## 追加规则: `rules/hardware-params.md`

创建硬件图前**必须**读取此文件。所有引脚号、电压值、电流规格、
底盘尺寸均来自该文件，**绝不臆造**。

## 接线颜色快查表

提取自 `references/svg-style.md`，方便接线图创建时快速参考。
**始终以 `references/svg-style.md` 为权威来源**。

| 类别 | Fill (浅) | Stroke / Text |
|------|----------|---------------|
| 电源 / 电池 | `#ffcdd2` | `#c62828` |
| 电机输出 | `#fff9c4` | `#f57f17` |
| 电机驱动 IC | `#e3f2fd` | `#1565c0` |
| RPi / GPIO | `#e8f5e9` | `#2e7d32` |
| 摄像头 / 视觉 | `#e8f5e9` | `#2e7d32` |
| 超声波 | `#e3f2fd` | `#1565c0` |
| IR 传感器 | `#fff3e0` | `#d84315` |
| IMU / I2C | `#f3e5f5` | `#6a1b9a` |
| 3D 打印件 | `#ffe0b2` | `#e65100` |
| 底盘 / 结构 | `#eceff1` | `#546e7a` |
| 通用连线 | — | `#555` |
| 尺寸标注 | — | `#999` |

## 接线约定

| 线型 | stroke-width | 样式 | 颜色规则 |
|------|-------------|------|---------|
| 信号线 | `2` | 实线 | 按类别配色 |
| 电力线 | `4-5` | 虚线 `stroke-dasharray="6,3"` `stroke-linecap="round"` | 红/黑 |
| 地线 | `2` | 虚线 `stroke-dasharray="4,2"` | `#333` |
| 数据总线（I2C/SPI） | `2` | 实线 | 按类别配色 |

- **接线节点**：`<circle r="3" fill="{wire-color}"/>` 标记交叉点
- **元件引脚**：小矩形或圆形标签标注连接点

## 引脚表格式

```xml
<!-- 表头 -->
<rect x="..." y="..." width="..." height="24" fill="#37474f"/>
<text ... font-size="11" font-weight="bold" fill="#fff">Signal</text>
<text ... font-size="11" font-weight="bold" fill="#fff">BCM Pin</text>

<!-- 数据行：白色 / 类别浅色交替 -->
<rect ... fill="#fff"/>  <!-- 或类别浅色填充 -->
<text ... font-size="10" fill="#333">AIN1</text>
<text ... font-size="10" font-weight="bold" fill="{category-color}">17</text>
```

## FOV / 范围可视化

传感器检测范围使用渐变淡出：

```xml
<radialGradient id="fov-{sensor}">
  <stop offset="0%" stop-color="{category-color}" stop-opacity="0.3"/>
  <stop offset="100%" stop-color="{category-color}" stop-opacity="0.05"/>
</radialGradient>
```

## Mode C 特有操作

从图像重新绘制硬件图时：

1. 识别硬件元件（IC、连接器、传感器、电源模块等）
2. 将元件映射到项目配色类别（参见上方颜色快查表）
3. 从 `rules/hardware-params.md` 查找对应引脚和规格
4. 用项目标准样式重新绘制（非逐像素复制）

## 质量检查（hw 特有）

通用检查项见 `references/workflow.md` 末尾，以下为硬件图补充：

- [ ] 所有引脚号与 `rules/hardware-params.md` 完全一致
- [ ] 所有电压/电流规格与 `rules/hardware-params.md` 一致
- [ ] 接线颜色遵循类别配色（`references/svg-style.md`）
- [ ] 分压器标注 5V → 3.3V 的电阻值和分压比
- [ ] 元件框使用正确的类别填充 + 描边
- [ ] 引脚表有深色表头 + 分类着色行
- [ ] 尺寸标注使用 `arrow-dim` marker 和 `#999` 颜色
- [ ] 电源路径标注电压和预估电流
