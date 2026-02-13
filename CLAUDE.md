# CLAUDE.md — drawio-svg-skill

## 项目结构

```
skills/drawio-svg-skill/   # skill 本体（SKILL.md + scripts/ + references/）
tests/fixtures/            # 测试用 SVG 文件
examples/                  # 示例输出（后续添加）
```

- Skill 文档入口：`skills/drawio-svg-skill/SKILL.md`
- 核心脚本：`skills/drawio-svg-skill/scripts/drawio_tool.py`
- 工程文件（README.md、Makefile、pyproject.toml）留在根目录

## 开发约定

- Python ≥ 3.10，依赖：beautifulsoup4、lxml
- Lint/Format：`ruff`（配置见 pyproject.toml）
- 测试：`pytest`，fixture 在 `tests/fixtures/`
- Skill 文档内脚本路径使用 `${SKILL_DIR}/scripts/drawio_tool.py`
- `rules/hardware-params.md` 是宿主项目的外部依赖，不在本仓库中

## 常用命令

```bash
make install          # 安装依赖（含 dev）
make test             # 运行测试
make lint             # ruff check
make fmt              # ruff format
python skills/drawio-svg-skill/scripts/drawio_tool.py --help
```
