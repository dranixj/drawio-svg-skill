# mxGraph XML 参考模板

Claude 生成 draw.io 图表时的 XML 参考。生成后用 `drawio_tool.py wrap` 封装。

## 基本结构

### mxCell vertex（节点）

```xml
<mxCell id="2" value="节点文本" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#e8f5e9;strokeColor=#2e7d32;fontFamily=Consolas;fontSize=12;" vertex="1" parent="1">
  <mxGeometry x="100" y="100" width="160" height="40" as="geometry" />
</mxCell>
```

### mxCell edge（连线）

```xml
<mxCell id="10" value="" style="edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#546e7a;strokeWidth=2;endArrow=classic;endFill=1;" edge="1" source="2" target="3" parent="1">
  <mxGeometry relative="1" as="geometry" />
</mxCell>
```

### 带标签的 edge

```xml
<mxCell id="11" value="事件名" style="edgeStyle=orthogonalEdgeStyle;rounded=1;strokeColor=#546e7a;strokeWidth=2;endArrow=classic;endFill=1;fontFamily=Consolas;fontSize=10;" edge="1" source="2" target="3" parent="1">
  <mxGeometry relative="1" as="geometry" />
</mxCell>
```

### 浮动连接的 edge（无 source/target）

```xml
<mxCell id="12" value="" style="strokeColor=#546e7a;strokeWidth=2;endArrow=classic;endFill=1;" edge="1" parent="1">
  <mxGeometry relative="1" as="geometry">
    <mxPoint x="200" y="120" as="sourcePoint" />
    <mxPoint x="400" y="120" as="targetPoint" />
  </mxGeometry>
</mxCell>
```

## 常用 style 属性

### Vertex

| 属性 | 值示例 | 说明 |
|------|--------|------|
| `rounded=1` | `0` / `1` | 圆角矩形 |
| `arcSize=15` | `1`-`50` | 圆角半径% |
| `fillColor=#e8f5e9` | 任意 hex | 填充色 |
| `strokeColor=#2e7d32` | 任意 hex | 边框色 |
| `strokeWidth=2` | 数字 | 边框粗细 |
| `fontFamily=Consolas` | 字体名 | 字体 |
| `fontSize=12` | 数字 | 字号 |
| `fontColor=#333333` | 任意 hex | 文字色 |
| `fontStyle=1` | `0`/`1`/`2`/`3` | 0=正常 1=粗 2=斜 3=粗斜 |
| `opacity=80` | `0`-`100` | 不透明度 |
| `dashed=1` | `0` / `1` | 虚线 |
| `shadow=1` | `0` / `1` | 阴影 |
| `shape=ellipse` | `ellipse` | 椭圆 |
| `shape=rhombus` | `rhombus` | 菱形 |
| `shape=hexagon` | `hexagon` | 六边形 |
| `shape=parallelogram` | `parallelogram` | 平行四边形 |
| `shape=cylinder3` | `cylinder3` | 圆柱体/数据库 |
| `shape=cloud` | `cloud` | 云形 |
| `shape=process` | `process` | 流程步骤（双竖线） |
| `shape=document` | `document` | 文档形 |
| `shape=mxgraph.flowchart.start_2` | — | 流程图开始/结束 |

### Edge

| 属性 | 值示例 | 说明 |
|------|--------|------|
| `edgeStyle=orthogonalEdgeStyle` | — | 正交折线 |
| `edgeStyle=elbowEdgeStyle` | — | L 形折线 |
| `curved=1` | `0` / `1` | 曲线 |
| `startArrow=classic` | `classic`/`none`/`block`/`open`/`diamond` | 起点箭头 |
| `endArrow=classic` | 同上 | 终点箭头 |
| `startFill=1` | `0` / `1` | 起点箭头填充 |
| `endFill=1` | `0` / `1` | 终点箭头填充 |
| `rounded=1` | `0` / `1` | 折线转角圆角 |
| `jettySize=auto` | `auto` / 数字 | 连线出口长度 |
| `exitX=0.5;exitY=1` | `0`-`1` | 出口相对位置 |
| `entryX=0.5;entryY=0` | `0`-`1` | 入口相对位置 |

## 项目配色映射

引用 `references/svg-style.md` 色板，以下为 mxGraph style 形式：

### 功能模块

| 模块 | fillColor | strokeColor | fontColor |
|------|-----------|-------------|-----------|
| RPi / GPIO | `#e8f5e9` | `#2e7d32` | `#1b5e20` |
| Motor driver | `#e3f2fd` | `#1565c0` | `#1565c0` |
| Motor output | `#fff9c4` | `#f57f17` | `#f57f17` |
| Power / Battery | `#ffcdd2` | `#c62828` | `#c62828` |
| Camera / Vision | `#e8f5e9` | `#2e7d32` | `#2e7d32` |
| Ultrasonic | `#e3f2fd` | `#1565c0` | `#1565c0` |
| IR sensors | `#fff3e0` | `#d84315` | `#d84315` |
| IMU / I2C | `#f3e5f5` | `#6a1b9a` | `#6a1b9a` |
| Chassis | `#eceff1` | `#546e7a` | `#546e7a` |
| Warning | `#fce4ec` | `#c62828` | `#c62828` |

### 连线颜色

| 用途 | strokeColor |
|------|-------------|
| 通用连线 | `#546e7a` |
| 电源线 | `#c62828` |
| 信号线 | `#1565c0` |
| 数据线 | `#2e7d32` |
| IMU/I2C | `#6a1b9a` |
| 警告 | `#e65100` |

## 布局模板

### 流程图（纵向）

```xml
<!-- 开始 -->
<mxCell id="2" value="开始" style="shape=mxgraph.flowchart.start_2;fillColor=#e8f5e9;strokeColor=#2e7d32;fontFamily=Consolas;fontSize=12;fontStyle=1;" vertex="1" parent="1">
  <mxGeometry x="320" y="40" width="160" height="40" as="geometry" />
</mxCell>

<!-- 步骤 -->
<mxCell id="3" value="处理步骤" style="rounded=1;arcSize=15;whiteSpace=wrap;html=1;fillColor=#e3f2fd;strokeColor=#1565c0;fontFamily=Consolas;fontSize=12;" vertex="1" parent="1">
  <mxGeometry x="320" y="120" width="160" height="40" as="geometry" />
</mxCell>

<!-- 判断 -->
<mxCell id="4" value="条件?" style="shape=rhombus;whiteSpace=wrap;html=1;fillColor=#fff9c4;strokeColor=#f57f17;fontFamily=Consolas;fontSize=12;" vertex="1" parent="1">
  <mxGeometry x="340" y="200" width="120" height="80" as="geometry" />
</mxCell>

<!-- 连线 -->
<mxCell id="10" style="edgeStyle=orthogonalEdgeStyle;rounded=1;strokeColor=#546e7a;strokeWidth=2;endArrow=classic;endFill=1;" edge="1" source="2" target="3" parent="1" />
<mxCell id="11" style="edgeStyle=orthogonalEdgeStyle;rounded=1;strokeColor=#546e7a;strokeWidth=2;endArrow=classic;endFill=1;" edge="1" source="3" target="4" parent="1" />
```

### 状态机

```xml
<!-- 状态节点 -->
<mxCell id="2" value="IDLE&#xa;空闲" style="rounded=1;arcSize=20;whiteSpace=wrap;html=1;fillColor=#e8f5e9;strokeColor=#2e7d32;fontFamily=Consolas;fontSize=12;fontStyle=1;" vertex="1" parent="1">
  <mxGeometry x="100" y="100" width="140" height="50" as="geometry" />
</mxCell>
<mxCell id="3" value="RUNNING&#xa;运行" style="rounded=1;arcSize=20;whiteSpace=wrap;html=1;fillColor=#e3f2fd;strokeColor=#1565c0;fontFamily=Consolas;fontSize=12;fontStyle=1;" vertex="1" parent="1">
  <mxGeometry x="340" y="100" width="140" height="50" as="geometry" />
</mxCell>

<!-- 状态转换（带事件标签） -->
<mxCell id="10" value="start()" style="edgeStyle=orthogonalEdgeStyle;rounded=1;strokeColor=#546e7a;strokeWidth=2;endArrow=classic;endFill=1;fontFamily=Consolas;fontSize=10;fontColor=#546e7a;" edge="1" source="2" target="3" parent="1">
  <mxGeometry relative="1" as="geometry" />
</mxCell>
```

### 时序图（简化）

```xml
<!-- 参与者（竖条） -->
<mxCell id="2" value="Main" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#e8f5e9;strokeColor=#2e7d32;fontFamily=Consolas;fontSize=12;fontStyle=1;" vertex="1" parent="1">
  <mxGeometry x="100" y="40" width="100" height="40" as="geometry" />
</mxCell>
<mxCell id="3" value="Sensor" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#e3f2fd;strokeColor=#1565c0;fontFamily=Consolas;fontSize=12;fontStyle=1;" vertex="1" parent="1">
  <mxGeometry x="340" y="40" width="100" height="40" as="geometry" />
</mxCell>

<!-- 生命线 -->
<mxCell id="4" style="strokeColor=#999;strokeWidth=1;dashed=1;endArrow=none;" edge="1" parent="1">
  <mxGeometry relative="1" as="geometry">
    <mxPoint x="150" y="80" as="sourcePoint" />
    <mxPoint x="150" y="400" as="targetPoint" />
  </mxGeometry>
</mxCell>

<!-- 消息 -->
<mxCell id="10" value="read()" style="strokeColor=#546e7a;strokeWidth=2;endArrow=classic;endFill=1;fontFamily=Consolas;fontSize=10;" edge="1" parent="1">
  <mxGeometry relative="1" as="geometry">
    <mxPoint x="150" y="120" as="sourcePoint" />
    <mxPoint x="390" y="120" as="targetPoint" />
  </mxGeometry>
</mxCell>
```

## 双语 font-family

| 语言 | fontFamily |
|------|-----------|
| EN | `Consolas` |
| CN | `Microsoft YaHei` |

在 mxCell style 中使用：

```
fontFamily=Consolas       # 英文版
fontFamily=Microsoft YaHei # 中文版
```

双语文本换行使用 `&#xa;`（XML 换行符）：

```xml
<mxCell value="IDLE&#xa;空闲" ... />
```

## 完整 mxfile 骨架

```xml
<mxfile host="app.diagrams.net" agent="ShuttleSage" version="24.7.0" type="device">
  <diagram name="Page-1" id="diagram-id">
    <mxGraphModel dx="800" dy="600" grid="1" gridSize="10" guides="1"
      tooltips="1" connect="1" arrows="1" fold="1" page="0"
      pageScale="1" pageWidth="800" pageHeight="600"
      math="0" shadow="1" background="none">
      <root>
        <mxCell id="0" />
        <mxCell id="1" parent="0" />
        <!-- 在此添加 vertex 和 edge cells -->
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```
