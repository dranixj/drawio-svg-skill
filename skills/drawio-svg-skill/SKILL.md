---
name: drawio-svg-skill
description: >-
  draw.io 图表统一工具：三模式创建（ASCII/描述/图像）+ 转换/同步/封装。
  领域预设：arch（架构图）、hw（硬件图）。
  输出 .drawio.svg 双语对，draw.io 可编辑 + 浏览器可渲染。
  触发词：转换 SVG 为 draw.io / drawio 格式、批量转换、同步 EN/CN drawio 图、
  封装 mxGraph XML、创建/画图表、从截图重绘 SVG。
---

# draw.io 图表工具

统一的 draw.io 图表工具，集成三大能力：

1. **工具子命令** — convert / sync / wrap（SVG 转换、双语同步、XML 封装）
2. **图表创建** — 三种输入模式（ASCII / 描述 / 图像）→ `.drawio.svg` 双语对
3. **领域预设** — arch（架构图）/ hw（硬件图），未来可扩展

## 概览

```bash
TOOL=${SKILL_DIR}/scripts/drawio_tool.py

# 工具: SVG → drawio.svg（向后兼容）
python $TOOL input.svg

# 工具: convert + 透明背景
python $TOOL convert input.svg --bg transparent

# 工具: 双语同步（EN 结构 → CN，保留 CN 文本）
python $TOOL sync en.drawio.svg cn.drawio.svg -l cn

# 工具: 创建翻译模板（目标不存在时）
python $TOOL sync en.drawio.svg ja.drawio.svg -l ja

# 工具: mxGraph XML 封装
python $TOOL wrap cells.xml -o diagram.drawio.svg --bg transparent
```

## 项目上下文配置

宿主项目可在 `CLAUDE.md` 中提供配置，覆盖 skill 内置默认值：

```yaml
drawio_skill:
  project_name: "MyProject"        # 图表标题前缀 + mxfile agent 属性
  output_dirs:
    arch: "docs/diagrams/"         # 架构图输出目录
    hw: "hardware/diagrams/"       # 硬件图输出目录
  rules_files:
    hw: "rules/hardware-params.md" # 硬件参数文件路径
```

**读取优先级**：宿主项目配置 > 预设默认值 > skill 内置默认值。

未提供配置时，skill 使用内置默认值正常工作。

## 输入模式

| 模式 | 输入 | 说明 |
|------|------|------|
| **Mode A** — ASCII → drawio.svg | markdown 中的 ASCII 图 | 定位 ASCII 块 + 上下文，重新设计为 SVG |
| **Mode B** — Prompt → drawio.svg | 文字描述 | 分析需求，生成 SVG |
| **Mode C** — Image → drawio.svg | 现有图像 | 多模态读取，识别结构后重绘 |

## 领域预设

| 参数 | `arch`（架构图） | `hw`（硬件图） |
|------|-----------------|---------------|
| 输出目录 | 由宿主项目配置（默认 `docs/diagrams/`） | 由宿主项目配置（默认 `hardware/diagrams/`） |
| 追加规则 | — | 宿主项目硬件参数文件 |
| 内容范围 | FSM、管线、线程、协议、依赖、工作流 | 接线、引脚、电路、电源、传感器布局 |
| 样式参考 | 宿主项目中已有架构图 | 宿主项目中已有硬件图 |
| 特有约定 | — | 接线颜色、引脚表格式、FOV 可视化 |
| 详细规约 | `references/presets/arch.md` | `references/presets/hw.md` |

**扩展**：添加新预设只需创建 `references/presets/{name}.md` + 在上表加一行。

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
python drawio_tool.py convert INPUT [-o OUT] [-f FORMAT] [--bg COLOR] [--agent NAME]
```

| 参数 | 说明 | 默认 |
|------|------|------|
| `INPUT` | SVG 文件路径（支持 glob `*.svg`） | — |
| `-o` | 输出文件路径 | `{input}.drawio.svg` |
| `-f` | 输出格式：`drawio` / `drawio.svg` | `drawio.svg` |
| `--bg` | 背景色：`transparent` / `white` / `#xxxxxx` | `white` |
| `--agent` | mxfile agent 属性（项目名） | `drawio-svg-skill` |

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

**Phase 2（AI 辅助翻译）**：`[TODO:lang]` 标记的文本由 Claude 翻译。
详见 [references/drawio-pipeline.md](references/drawio-pipeline.md) Step 3-4。

**支持语言 → 字体映射**：

| 语言 | fontFamily |
|------|-----------|
| `en` | `Consolas` |
| `cn` | `Microsoft YaHei` |
| `ja` | `Noto Sans JP` |
| `ko` | `Noto Sans KR` |

### wrap — mxGraph XML 封装

```bash
python drawio_tool.py wrap INPUT [-o OUT] [-f FORMAT] [--bg COLOR] [--width W] [--height H] [--agent NAME]
```

| 参数 | 说明 | 默认 |
|------|------|------|
| `INPUT` | XML 文件路径 | — |
| `-o` | 输出文件路径 | `{input}.drawio.svg` |
| `-f` | 输出格式 | `drawio.svg` |
| `--bg` | 背景色 | `white` |
| `--width` | 画布宽度 | `800` |
| `--height` | 画布高度 | `600` |
| `--agent` | mxfile agent 属性（项目名） | `drawio-svg-skill` |

**输入自适应**：
- 完整 `<mxfile>` → 直接使用
- `<mxGraphModel>` → 包裹 `<mxfile>`
- 裸 `<mxCell>` 片段 → 包裹完整结构（含 root cells）

## 双语翻译工作流（AI 辅助）

sync 命令完成结构同步（Phase 1）后，Claude 执行翻译（Phase 2）。
完整流程见 [references/drawio-pipeline.md](references/drawio-pipeline.md) Step 3-5。

### Phase 2 双层同步（必须）

`.drawio.svg` 含两层内容（详见 [references/drawio-format.md](references/drawio-format.md)）。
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
2. **生成 mxGraph XML**：参考 [references/mxgraph_templates.md](references/mxgraph_templates.md) 中的模板和样式属性，
   生成 `<mxCell>` XML 片段，写入临时文件
3. **封装**：调用 `wrap` 子命令封装为 drawio.svg
4. **输出**：将文件放置到目标路径

```bash
# 示例：生成后封装
python drawio_tool.py wrap /tmp/cells.xml -o output/new_diagram.drawio.svg --bg transparent
```

## 限制事项

- 复杂 `<path>` 形状使用近似包围盒
- SVG filter 效果不完全转换
- 文本定位可能需在 draw.io 中微调
- 渐变转为 draw.io 原生渐变（两色端点）
- sync 依赖 cell ID 匹配：convert 生成的序号 ID 在不同 SVG 间可能碰巧重复
- 图表创建依赖预设文件中的样式参考——若参考 SVG 不存在则需手动指定

## 脚本位置

**主脚本**: `${SKILL_DIR}/scripts/drawio_tool.py`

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
| [references/drawio-format.md](references/drawio-format.md) | `.drawio.svg` 双层结构详解 |
| [references/mxgraph_templates.md](references/mxgraph_templates.md) | mxGraph XML 模板 + 样式属性 + 配色映射 |
| [references/svg-style.md](references/svg-style.md) | 配色/字体/箭头（运行时引用） |
| [references/presets/arch.md](references/presets/arch.md) | 架构图预设 |
| [references/presets/hw.md](references/presets/hw.md) | 硬件图预设 |
| 宿主项目硬件参数文件 | GPIO/规格（仅 hw 预设，路径由项目配置指定） |
