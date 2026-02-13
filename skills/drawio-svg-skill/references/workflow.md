# 图表创建工作流 — 通用 12 步

适用于所有预设（arch / hw / 未来扩展）的统一创建流程。
领域特有内容由预设文件（`references/presets/{preset}.md`）提供。

## Step 1: 选择预设

根据图表内容确定预设，加载对应配置：

```
→ 读取 references/presets/{preset}.md
→ 获取：输出目录、追加规则、内容范围、样式参考、特有约定
```

| 预设 | 判断依据 |
|------|---------|
| `arch` | FSM、管线、线程、协议、依赖、工作流、系统架构 |
| `hw` | 接线、引脚、电路、电源、传感器布局、物理尺寸 |

## Step 2: 分析输入

按输入模式分别处理：

### Mode A — ASCII 图

1. 定位源 markdown 中的 ASCII 块（通常在 ```` ``` ```` 或缩进块内）
2. 读取 20-30 行上下文，理解图表语义
3. 识别：图表类型、关键实体、关系、数据流方向

### Mode B — 文字描述

1. 明确用户需求：图表目的、包含哪些组件
2. 确定图表类型（流程图 / 状态机 / 时序图 / 架构图 / 接线图等）
3. 列出关键实体和连接关系

### Mode C — 现有图像

1. 使用多模态能力读取图像
2. 分析：结构布局、文字内容、连线关系、颜色用途
3. 识别元件类型 → 映射到项目配色类别（参见预设特有约定）

## Step 3: 加载规范

```
→ 读取 references/svg-style.md — 通用视觉规范
→ 读取预设追加规则（如 hw 预设需额外读取 rules/hardware-params.md）
```

从 `references/svg-style.md` 提取：
- 双语约定（EN: Consolas / CN: Microsoft YaHei）
- 分类配色表（填充色、描边色、文字色）
- 箭头 marker 定义（信号 7×5 / 尺寸标注 8×6）
- 字号体系（标题 20 / 节标题 14-16 / 标签 11 / 细节 9-10）
- viewBox 尺寸范围（宽 800-1200, 高 650-920）
- 图例框模板、表格格式、注释格式

## Step 4: 读参考模板

从预设的**样式参考映射表**中选择与当前图表类型最接近的现有 SVG。
读取该文件，提取结构模式：组件绘制方式、连线风格、表格排版、图例位置。

## Step 5: 设计布局

关键原则：
- **非 ASCII 直译** — 利用 SVG 能力重新设计，而非逐字符转写
- 使用分类配色区分不同类别组件
- 正交折线 + 圆弧转角（r=8-12px），避免斜线直连
- 充足留白（边距 20px+），`<g>` 分组 + 注释分节
- 圆角矩形（`rx="6"`），背景 `fill="#fafafa" rx="8"`

## Step 6: 生成纯 SVG（EN）

```xml
<svg xmlns="http://www.w3.org/2000/svg"
     viewBox="0 0 {W} {H}"
     font-family="Consolas, monospace">
  <defs>
    <!-- 箭头 markers -->
  </defs>
  <rect width="{W}" height="{H}" fill="#fafafa" rx="8"/>
  <text x="{W/2}" y="35" text-anchor="middle"
        font-size="20" font-weight="bold" fill="#222">
    ShuttleSage - {English Title}
  </text>
  <!-- ==================== Section Name ==================== -->
  <g><!-- Section content --></g>
  <!-- ==================== Legend ==================== -->
</svg>
```

输出到预设指定目录：`{output_dir}/{name}.svg`

## Step 7: XML 校验

```bash
python3 -c "import xml.etree.ElementTree as ET; ET.parse('{output_dir}/{name}.svg')"
```

必须通过，否则修复后重新校验。

## Step 8: drawio 管线

执行 `references/drawio-pipeline.md` 中的 5 步流程：

1. `convert` → EN drawio.svg
2. `sync` → CN 翻译模板
3. AI 翻译 `[TODO:cn]`
4. SVG body 双层同步
5. 验证（XML + draw.io + 浏览器）

## Step 9: 最终验证

- [ ] EN / CN drawio.svg 均通过 XML 校验
- [ ] draw.io 中打开可编辑
- [ ] 浏览器直接打开渲染正确
- [ ] EN / CN 版本布局几何完全一致，仅文本不同
- [ ] 通用质量检查（见下方）
- [ ] 预设特有质量检查（见预设文件末尾）

## Step 10: 更新 markdown（仅 Mode A）

1. 在源 markdown 中，替换 ASCII 块为 SVG 引用（使用 `_cn` 版本）：
   ```markdown
   ![{中文图表名}](diagrams/{name}_cn.drawio.svg)
   ```
2. 删除 ASCII 块（含围栏标记）
3. 确认 markdown 删除后仍通顺

## Step 11: 整理

- 纯 SVG 中间文件：可保留（向后兼容）或删除
- `.drawio.svg` 为最终交付物
- 更新预设文件中的「已有图表清单」（如适用）

---

## 连线质量检查（通用，完成后必做）

- [ ] marker 尺寸：信号 7×5，尺寸标注 8×6
- [ ] 每条箭头线终点 = 目标框边缘（无间隙）
- [ ] 折线转角使用圆弧过渡（A 命令，r=8-12）
- [ ] 流程/状态图使用正交折线，避免斜线直连
- [ ] 线不穿入框内部，无视觉重叠
- [ ] 圆弧 sweep-flag 方向正确（参见 `references/svg-style.md` 转角速查表）
- [ ] 连线不穿越其他元素框体
- [ ] 多箭头指向同一元素时入口点等距分布

## Quality Checklist（通用）

- [ ] viewBox 高度足够容纳全部内容（底部留白 20px+）
- [ ] 标题居中，font-size="20"，font-weight="bold"
- [ ] 配色与 `references/svg-style.md` 分类一致
- [ ] 箭头 markers 在 `<defs>` 中定义且正确引用
- [ ] 图例框存在，不与内容重叠
- [ ] 分节注释格式 `<!-- ===== Section ===== -->`
- [ ] EN / CN 版本几何布局完全一致
- [ ] 双版本均通过 XML 校验
- [ ] 无被 viewBox 裁切的文本
- [ ] 预设特有检查项（见 `references/presets/{preset}.md`）
