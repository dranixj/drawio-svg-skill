---
name: drawio
description: >-
  draw.io 图表统一工具：三模式创建（ASCII/描述/图像）+ 转换/同步/封装。
  领域预设：arch（架构图）、hw（硬件图）。
  输出 .drawio.svg 双语对，draw.io 可编辑 + 浏览器可渲染。
---

# draw.io 图表工具

统一的 draw.io 图表工具，集成三大能力：

1. **工具子命令** — convert / sync / wrap（SVG 转换、双语同步、XML 封装）
2. **图表创建** — 三种输入模式（ASCII / 描述 / 图像）→ `.drawio.svg` 双语对
3. **领域预设** — arch（架构图）/ hw（硬件图），未来可扩展

## 概览

```bash
TOOL=.opencode/skills/drawio/scripts/drawio_tool.py

# 工具: SVG → drawio.svg（向后兼容）
python $TOOL docs/diagrams/state_machine.svg

# 工具: convert + 透明背景
python $TOOL convert docs/diagrams/state_machine.svg --bg transparent

# 工具: 双语同步（EN 结构 → CN，保留 CN 文本）
python $TOOL sync en.drawio.svg cn.drawio.svg -l cn

# 工具: 创建翻译模板（目标不存在时）
python $TOOL sync en.drawio.svg ja.drawio.svg -l ja

# 工具: mxGraph XML 封装
python $TOOL wrap cells.xml -o diagram.drawio.svg --bg transparent
```

## 输入模式

| 模式 | 输入 | 说明 |
|------|------|------|
| **Mode A** — ASCII → drawio.svg | markdown 中的 ASCII 图 | 定位 ASCII 块 + 上下文，重新设计为 SVG |
| **Mode B** — Prompt → drawio.svg | 文字描述 | 分析需求，生成 SVG |
| **Mode C** — Image → drawio.svg | 现有图像 | 多模态读取，识别结构后重绘 |

## 领域预设

| 参数 | `arch`（架构图） | `hw`（硬件图） |
|------|-----------------|---------------|
| 输出目录 | `docs/diagrams/` | `hardware/diagrams/` |
| 追加规则 | — | `rules/hardware-params.md` |
| 内容范围 | FSM、管线、线程、协议、依赖、工作流 | 接线、引脚、电路、电源、传感器布局 |
| 样式参考 | `state_machine.svg`、`system_architecture.svg` | `motor_driver.svg`、`power_distribution.svg` |
| 特有约定 | — | 接线颜色、引脚表格式、FOV 可视化 |
| 详细规约 | `references/presets/arch.md` | `references/presets/hw.md` |

**扩展**：添加新预设只需创建 `references/presets/{name}.md` + 在上表加一行。

## 触发模式

当用户提到以下内容时激活此 SKILL：

- "把 [path].svg 转换成 draw.io 格式"
- "转换 [path].svg 为 drawio 可编辑版本"
- "批量转换 [folder]/*.svg"
- "同步 EN/CN 版本的 drawio 图"
- "从描述/XML 生成 drawio.svg"
- "封装 mxGraph XML 为 drawio"
- "[svg] 转成 diagrams.net 格式"
- "创建/画一个 [类型] 图"
- "把这张图转成 drawio 格式"
- "从这个截图重新画一个 SVG"

## 创建工作流（Quick Start）

1. **确定预设** → 加载 `references/presets/{preset}.md`
2. **分析输入** → 按 Mode A/B/C 处理
3. **生成纯 SVG**（EN 版本）
4. **drawio 管线** → convert → sync → 翻译 → 双层同步 → 验证

详细 12 步流程见 [references/workflow.md](references/workflow.md)。
drawio 管线 5 步详见 [references/drawio-pipeline.md](references/drawio-pipeline.md)。

## 工具子命令

### convert — SVG → drawio

```bash
python drawio_tool.py convert INPUT [-o OUT] [-f FORMAT] [--bg COLOR]
```

| 参数 | 说明 | 默认 |
|------|------|------|
| `INPUT` | SVG 文件路径（支持 glob `*.svg`） | — |
| `-o` | 输出文件路径 | `{input}.drawio.svg` |
| `-f` | 输出格式：`drawio` / `drawio.svg` | `drawio.svg` |
| `--bg` | 背景色：`transparent` / `white` / `#xxxxxx` | `white` |

**背景色行为**：

| `--bg` 值 | mxGraphModel background | 源 SVG 背景 rect |
|------------|------------------------|-------------------|
| `transparent` | `none` | 自动检测并跳过 |
| `white` | `#ffffff` | 保留 |
| `#xxxxxx` | 对应颜色 | 保留 |

**背景 rect 检测**：第一个 `<rect>`，宽高匹配 viewBox（±5%），无 stroke → 跳过。

**CSS class 解析**：自动解析 `<style>` 中的 CSS 规则（`.cls-N`、`.st0` 等），
四层优先级：继承 → CSS class → SVG 属性 → inline style。

**向后兼容**：无子命令 + `.svg` 输入 → 自动 convert。

### sync — 结构同步 / 翻译模板生成

```bash
python drawio_tool.py sync SOURCE TARGET [-o OUT] [-l LANG] [--threshold N]
```

| 参数 | 说明 | 默认 |
|------|------|------|
| `SOURCE` | 源文件（提供结构/布局） | — |
| `TARGET` | 目标文件（提供文本；不存在则创建翻译模板） | — |
| `-o` | 输出路径 | 覆盖 TARGET |
| `-l` | 目标语言：`en` / `cn` / `ja` / `ko` | `cn` |
| `--threshold` | 结构相似度阈值 % | `30` |

**双模式**：

| TARGET 状态 | 行为 |
|-------------|------|
| 存在 | **结构同步**：保留 TARGET 文本，更新位置/样式/连线为 SOURCE 结构 |
| 不存在 | **创建模板**：复制 SOURCE，所有文本标 `[TODO:lang]` 待 AI 翻译 |

**Phase 1（纯 Python，sync 命令执行）**：
1. 按 cell ID 匹配 SOURCE 和 TARGET
2. 匹配的 cell：SOURCE 结构 + TARGET 文本
3. 新增 cell（SOURCE 有、TARGET 无）→ 文本加 `[TODO:lang]` 前缀
4. 删除 cell（SOURCE 无、TARGET 有）→ 移除，报告
5. 相似度 < 阈值 → 报错退出
6. fontFamily 按目标语言自动替换

**Phase 2（AI 辅助翻译，见下方工作流）**：
- `[TODO:lang]` 标记的文本由 Claude 翻译

**支持语言 → 字体映射**：

| 语言 | fontFamily |
|------|-----------|
| `en` | `Consolas` |
| `cn` | `Microsoft YaHei` |
| `ja` | `Noto Sans JP` |
| `ko` | `Noto Sans KR` |

### wrap — mxGraph XML 封装

```bash
python drawio_tool.py wrap INPUT [-o OUT] [-f FORMAT] [--bg COLOR] [--width W] [--height H]
```

| 参数 | 说明 | 默认 |
|------|------|------|
| `INPUT` | XML 文件路径 | — |
| `-o` | 输出文件路径 | `{input}.drawio.svg` |
| `-f` | 输出格式 | `drawio.svg` |
| `--bg` | 背景色 | `white` |
| `--width` | 画布宽度 | `800` |
| `--height` | 画布高度 | `600` |

**输入自适应**：
- 完整 `<mxfile>` → 直接使用
- `<mxGraphModel>` → 包裹 `<mxfile>`
- 裸 `<mxCell>` 片段 → 包裹完整结构（含 root cells）

## 双语翻译工作流（AI 辅助）

sync 命令完成结构同步（Phase 1）后，Claude 执行翻译（Phase 2）。

### 场景 A：目标文件已存在，需要同步更新

```bash
# 1. Phase 1: 结构同步（Python）
python drawio_tool.py sync en.drawio.svg cn.drawio.svg -l cn

# 输出示例:
#   matched: 78, new: 3, deleted: 1
#   [TODO:cn] 待翻译:
#     [42] New Feature
#     [43] Configuration
#     [44] Settings Panel
```

Phase 2（Claude 操作）：
1. 读取输出文件，搜索 `[TODO:cn]` 标记
2. 翻译每条标记文本，替换为目标语言内容
3. 移除 `[TODO:cn]` 前缀
4. **同步 SVG body**（见下方「双层同步」）

### 场景 B：目标文件不存在，从源文件生成

```bash
# 1. Phase 1: 生成翻译模板
python drawio_tool.py sync en.drawio.svg ja.drawio.svg -l ja

# 输出示例:
#   Created: ja.drawio.svg
#   [TODO:ja] 待翻译: 45 条
```

Phase 2（Claude 操作）：
1. 读取生成的模板文件
2. 提取所有 `[TODO:ja]` 标记
3. 逐条翻译为日文，替换原文
4. 移除 `[TODO:ja]` 前缀
5. **同步 SVG body**（见下方「双层同步」）

### Phase 2 双层同步（必须）

`.drawio.svg` 含两层内容（参见「双层结构」章节）。
翻译替换 `[TODO:lang]` 只更新了 **① mxfile XML**，
**② SVG body 的 `<text>` 元素仍为旧文本**。

必须额外执行 SVG body 文本替换，否则浏览器直接查看时仍显示原语言。

**操作步骤**：

1. 以 `<title>` 标签为分界，将文件分为 header（含 `content` 属性）和 body（SVG 元素）
2. 在 body 部分，用 `>原文<` → `>译文<` 模式替换所有 `<text>` 内容
3. 同步 `<title>` 元素文本

**注意事项**：

- **长字符串优先替换**：如存在 `person` 和 `person left`，
  必须先替换 `person left`，否则 `person` 会吃掉前缀导致 `人物 left` 残留
- 替换范围限定在 SVG body，不要误改 `content` 属性中的 HTML 转义内容
- 状态名双语换行：mxfile 中用 `&#xa;`（`IDLE&#xa;空闲`），
  SVG body 中 `<text>` 需用 `\n` 或拆为多个 `<tspan>`

### Claude 翻译指南

- 翻译需保持技术术语准确性
- 缩写词（GPIO, PWM, I2C）保留英文
- 状态名称保持英文大写（IDLE, RUNNING）+ 翻译注解
- mxfile 层使用 `&#xa;` 实现双语换行：`IDLE&#xa;空闲`
- SVG body 层对应使用 `\n` 或 `<tspan>` 换行

## 从描述生成图表工作流

当用户要求从文字描述生成 draw.io 图表时：

1. **理解需求**：分析用户描述，确定图表类型（流程图/状态机/时序图等）
2. **生成 mxGraph XML**：参考 `references/mxgraph_templates.md` 中的模板，
   生成 `<mxCell>` XML 片段，写入临时文件
3. **封装**：调用 `wrap` 子命令封装为 drawio.svg
4. **输出**：将文件放置到目标路径

```bash
# 示例：生成后封装
python drawio_tool.py wrap /tmp/cells.xml -o docs/diagrams/new_diagram.drawio.svg --bg transparent
```

## mxGraph 样式速查

### Vertex 常用属性

| 属性 | 值 | 说明 |
|------|----|------|
| `rounded=1` | 0/1 | 圆角矩形 |
| `arcSize=N` | 1-50 | 圆角半径百分比 |
| `fillColor=#hex` | 颜色 | 填充色 |
| `strokeColor=#hex` | 颜色 | 边框色 |
| `strokeWidth=N` | 数字 | 边框粗细 |
| `fontFamily=name` | 字体名 | 字体 |
| `fontSize=N` | 数字 | 字号 |
| `fontColor=#hex` | 颜色 | 文字颜色 |
| `fontStyle=N` | 0/1/2/3 | 0正常 1粗体 2斜体 3粗斜 |
| `opacity=N` | 0-100 | 不透明度 |
| `dashed=1` | 0/1 | 虚线边框 |
| `shadow=1` | 0/1 | 阴影 |

### Edge 常用属性

| 属性 | 值 | 说明 |
|------|----|------|
| `edgeStyle=orthogonalEdgeStyle` | — | 正交折线 |
| `curved=1` | 0/1 | 曲线 |
| `startArrow=classic` | classic/none | 起点箭头 |
| `endArrow=classic` | classic/none | 终点箭头 |
| `startFill=1` | 0/1 | 起点箭头填充 |
| `endFill=1` | 0/1 | 终点箭头填充 |

## `.drawio.svg` 双层结构（重要）

`.drawio.svg` 文件包含**两层独立的内容表示**，修改时必须同步更新：

```
┌─ .drawio.svg ─────────────────────────────────────┐
│                                                     │
│  <svg content="&lt;mxfile&gt;...&lt;/mxfile&gt;">  │
│  │                                                  │
│  │  ① mxfile XML（content 属性）                    │
│  │     draw.io 编辑时读取/保存的数据                │
│  │     包含 <mxCell> 的 value、style、geometry      │
│  │                                                  │
│  │  ② SVG body（<text>、<rect>、<path> 等元素）     │
│  │     浏览器 / GitLab 直接渲染的可视内容           │
│  │                                                  │
│  </svg>                                             │
└─────────────────────────────────────────────────────┘
```

| 层 | 读取方 | 用途 |
|----|--------|------|
| ① mxfile XML（`content` 属性） | draw.io 编辑器 | 编辑、保存、导出 |
| ② SVG body（`<text>` 等） | 浏览器、GitLab、图片查看器 | 直接渲染预览 |

**关键影响**：翻译、文本修改等操作如果**只更新 ① 不更新 ②**，
draw.io 中显示正确但浏览器直接打开仍为旧内容。

### draw.io 编辑后的压缩格式

draw.io 保存文件时会将 `<diagram>` 内容压缩为 **deflate + base64** 编码：

```
原始 XML → URL-encode → deflate → base64
```

工具已自动处理：`_decode_diagram_blob()` 解码、`_expand_mxfile()` 展开。
因此 **draw.io 编辑过的文件可以直接作为 sync 的输入**。

## 输出格式对比

| 特性 | `.drawio.svg` | `.drawio` |
|------|--------------|-----------|
| 浏览器直接渲染 | 是（② SVG body） | 否 |
| GitLab Markdown 嵌入 | `![](x.drawio.svg)` | 需链接 |
| draw.io 编辑 | 是（① mxfile XML） | 是 |
| 文件大小 | 较大（含 ① + ②） | 较小 |
| 推荐场景 | 文档图表 | 纯编辑用途 |

## 限制事项

- 复杂 `<path>` 形状使用近似包围盒
- SVG filter 效果不完全转换
- 文本定位可能需在 draw.io 中微调
- 渐变转为 draw.io 原生渐变（两色端点）
- sync 依赖 cell ID 匹配：convert 生成的序号 ID 在不同 SVG 间可能碰巧重复
- sync 的 `[TODO:lang]` 标记需 AI 完成翻译（Phase 2）
- sync Phase 2 翻译后必须同步 SVG body，否则浏览器直接查看仍显示原语言（见「双层同步」）
- 图表创建依赖预设文件中的样式参考——若参考 SVG 不存在则需手动指定

## 脚本位置

**主脚本**: `.opencode/skills/drawio/scripts/drawio_tool.py`

**关键类**：
- `StyleExtractor` — CSS class 解析 + 四层样式合并
- `SVGParser` — SVG 元素解析（支持背景 rect 检测）
- `MXGraphBuilder` — mxGraphModel XML 构建
- `BilingualSyncer` — 双语 drawio.svg 同步

**依赖**: `beautifulsoup4`, `lxml`（自动安装）

## 参考文档

| 文档 | 用途 |
|------|------|
| [references/workflow.md](references/workflow.md) | 通用 12 步图表创建流程 |
| [references/drawio-pipeline.md](references/drawio-pipeline.md) | convert+sync 管线（5 步） |
| [references/mxgraph_templates.md](references/mxgraph_templates.md) | mxGraph XML 模板 |
| [references/presets/arch.md](references/presets/arch.md) | 架构图预设 |
| [references/presets/hw.md](references/presets/hw.md) | 硬件图预设 |
| `rules/svg-style.md` | 配色/字体/箭头（运行时引用） |
| `rules/hardware-params.md` | GPIO/规格（仅 hw 预设，运行时引用） |
