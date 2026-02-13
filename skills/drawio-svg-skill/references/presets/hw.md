# 预设: hw — 硬件图

电机驱动接线、电源拓扑、分压电路、GPIO 引脚、车轮布局、
传感器位置、线缆路由、物理尺寸等硬件相关图表。

## 参数

| 参数 | 值 |
|------|-----|
| 输出目录 | `hardware/diagrams/`（由宿主项目配置覆盖） |
| 追加规则 | 宿主项目硬件参数文件（BCM 引脚、电压规格——必须精确引用） |
| 内容范围 | 见下方 |
| 详细工作流 | `references/workflow.md`（通用 12 步） |

## 内容范围

- 电机驱动接线（H 桥驱动 IC 等）
- 电源分配拓扑
- 分压 / 电平转换电路
- GPIO 引脚分配图
- 车轮布局 / 驱动方向
- 传感器放置 / FOV 覆盖
- 线缆路由路径（CSI、电源、信号）
- 元件物理尺寸
- 其他电气/物理硬件图表

## 样式参考映射

| 图表类型 | 参考文件 |
|---------|---------|
| 电机/驱动接线 | `{output_dir}/motor_driver.svg` |
| 电源拓扑 | `{output_dir}/power_distribution.svg` |
| 电压/电路 | `{output_dir}/voltage_divider.svg` |
| GPIO 映射 | `{output_dir}/gpio_pinout.svg` |
| 物理布局 | `{output_dir}/sensor_layout.svg` |
| 线缆路由 | `{output_dir}/cable_routing.svg` |

> 注：`{output_dir}` 由宿主项目配置，默认 `hardware/diagrams/`。

## 追加规则

创建硬件图前**必须**读取宿主项目的硬件参数文件（路径由项目配置指定，
如 `rules/hardware-params.md`）。所有引脚号、电压值、电流规格、
底盘尺寸均来自该文件，**绝不臆造**。

## 配色映射（hw 覆盖）

将硬件图领域概念映射到 `references/svg-style.md` 语义色板。
**始终以 `references/svg-style.md` 为权威来源**。

| 领域概念 | 语义类别 | fillColor | strokeColor |
|---------|---------|-----------|-------------|
| 主控 / GPIO | Primary | `#e8f5e9` | `#2e7d32` |
| 驱动 IC / 传感器 | Secondary | `#e3f2fd` | `#1565c0` |
| 执行器 / 输出 | Accent | `#fff9c4` | `#f57f17` |
| 电源 / 电池 | Warning | `#ffcdd2` | `#c62828` |
| I2C / SPI 总线 | Purple | `#f3e5f5` | `#6a1b9a` |
| 定制件 / 3D 打印 | Orange | `#ffe0b2` | `#e65100` |
| 底盘 / 结构 | Neutral | `#eceff1` | `#546e7a` |
| 连接器 / 线缆 | Connector | `#d4a373` | `#5d4037` |
| 尺寸标注 | Annotation | — | `#999` |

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
3. 从宿主项目硬件参数文件查找对应引脚和规格
4. 用项目标准样式重新绘制（非逐像素复制）

## 质量检查（hw 特有）

通用检查项见 `references/workflow.md` 末尾，以下为硬件图补充：

- [ ] 所有引脚号与宿主项目硬件参数文件完全一致
- [ ] 所有电压/电流规格与宿主项目硬件参数文件一致
- [ ] 接线颜色遵循类别配色（`references/svg-style.md`）
- [ ] 分压/电平转换电路标注电阻值和转换比
- [ ] 元件框使用正确的类别填充 + 描边
- [ ] 引脚表有深色表头 + 分类着色行
- [ ] 尺寸标注使用 `arrow-dim` marker 和 `#999` 颜色
- [ ] 电源路径标注电压和预估电流
