# drawio-svg-skill

draw.io SVG 图表工具 — AI coding assistant 的 skill 插件。

## 功能

- **创建** `.drawio.svg` 图表（ASCII / 描述 / 图像三种模式）
- **转换** 普通 SVG 为 draw.io 可编辑格式
- **同步** 已有 `.drawio.svg` 的双语结构
- **封装** mxGraph XML 为 draw.io 格式

## 安装

```bash
make install
```

## 使用

```bash
python skills/drawio-svg-skill/scripts/drawio_tool.py --help
python skills/drawio-svg-skill/scripts/drawio_tool.py convert input.svg -o output.drawio.svg
```

## 项目结构

```
├── skills/drawio-svg-skill/       # skill 本体
│   ├── SKILL.md                   # Skill 主文档
│   ├── scripts/drawio_tool.py     # 核心工具脚本
│   └── references/                # 参考文档与预设
│       ├── workflow.md
│       ├── drawio-pipeline.md
│       ├── drawio-format.md
│       ├── mxgraph_templates.md
│       ├── svg-style.md
│       └── presets/
├── tests/fixtures/                # 测试用 SVG 文件
└── examples/                      # 示例输出
```
