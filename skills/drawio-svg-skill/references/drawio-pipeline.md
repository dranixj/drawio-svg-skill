# drawio 管线 — SVG → 双语 `.drawio.svg`

纯 SVG 转换为 draw.io 可编辑 + 浏览器可渲染的双语对的 5 步标准流程。
两个预设（arch / hw）共享此管线。

## 前置条件

- 已生成纯 SVG（EN 版本），通过 XML 校验
- `drawio_tool.py` 可用：`${SKILL_DIR}/scripts/drawio_tool.py`

```bash
TOOL=${SKILL_DIR}/scripts/drawio_tool.py
AGENT="${PROJECT_NAME:-drawio-svg-skill}"  # 由宿主项目配置提供
```

## 5 步管线

### Step 1: convert — SVG → EN drawio.svg

```bash
python $TOOL convert {name}.svg --bg transparent --agent "$AGENT"
# 输出: {name}.drawio.svg
```

- 默认透明背景（`--bg transparent`）
- 自动检测并跳过 SVG 背景 rect
- CSS class 样式自动解析合并

### Step 2: sync — EN → CN 翻译模板

```bash
python $TOOL sync {name}.drawio.svg {name}_cn.drawio.svg -l cn
# 输出: {name}_cn.drawio.svg（所有文本标记 [TODO:cn]）
```

- 目标文件不存在时自动创建翻译模板
- fontFamily 自动替换为 `Microsoft YaHei`
- 输出报告待翻译条目数

### Step 3: AI 翻译 `[TODO:cn]`

1. 读取 `{name}_cn.drawio.svg`
2. 搜索所有 `[TODO:cn]` 标记
3. 逐条翻译为中文，移除 `[TODO:cn]` 前缀

**翻译指南**：
- 缩写词（GPIO, PWM, I2C, FSM）保留英文
- 状态名保持英文大写 + 中文注解：`IDLE&#xa;空闲`
- mxfile 层使用 `&#xa;` 实现双语换行
- 技术术语保持准确性

### Step 4: SVG body 双层同步

`.drawio.svg` 含两层（详见 SKILL.md「双层结构」）：
- ① mxfile XML（`content` 属性）— draw.io 编辑器读取
- ② SVG body（`<text>` 元素）— 浏览器渲染

Step 3 只更新了 ①，必须同步 ②：

1. 以 `<title>` 标签为分界，区分 header 和 body
2. 在 body 部分，用 `>原文<` → `>译文<` 替换所有 `<text>` 内容
3. 同步 `<title>` 元素文本
4. 替换 body 中的 `font-family` 属性

**注意事项**：
- **长字符串优先替换**：`person left` 必须先于 `person`，否则产生 `人物 left`
- 替换范围限定在 SVG body，不要误改 `content` 属性中的 HTML 转义内容
- SVG body 中 `<text>` 用 `\n` 或 `<tspan>` 换行（非 `&#xa;`）

### Step 5: 验证

```bash
# XML 校验
python3 -c "import xml.etree.ElementTree as ET; ET.parse('{name}.drawio.svg')"
python3 -c "import xml.etree.ElementTree as ET; ET.parse('{name}_cn.drawio.svg')"
```

- 在 draw.io 中打开确认编辑功能正常
- 在浏览器中直接打开确认渲染正确
- 确认 EN/CN 双版本文本各自正确

## draw.io 编辑后 re-sync 流程

用户在 draw.io 中编辑 EN 版本后，需要同步 CN 版本：

```bash
# draw.io 会将 diagram 内容压缩（deflate + base64），工具自动解码
python $TOOL sync {name}.drawio.svg {name}_cn.drawio.svg -l cn

# 输出报告:
#   matched: N, new: M, deleted: K
#   [TODO:cn] 待翻译: M 条（仅新增/变更的 cell）
```

然后执行 Step 3-5 处理新增的 `[TODO:cn]` 标记。

## 目录约定（建议，可由宿主项目覆盖）

| 预设 | 默认输出目录 |
|------|------------|
| `arch` | `docs/diagrams/` |
| `hw` | `hardware/diagrams/` |

> 宿主项目可通过项目配置（见 SKILL.md「项目上下文配置」）覆盖上述目录。

文件命名：`{name}.drawio.svg`（EN）、`{name}_cn.drawio.svg`（CN）。
纯 SVG 中间文件可保留或删除，`.drawio.svg` 为最终交付物。
