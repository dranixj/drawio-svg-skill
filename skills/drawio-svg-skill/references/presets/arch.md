# 预设: arch — 架构图

软件架构、状态机、管线、线程模型、协议、依赖、工作流等系统级图表。

## 参数

| 参数 | 值 |
|------|-----|
| 输出目录 | `docs/diagrams/` |
| 追加规则 | — |
| 内容范围 | 见下方 |
| 详细工作流 | `references/workflow.md`（通用 12 步） |

## 内容范围

- 系统架构概览
- 有限状态机（FSM）
- 视觉/推理管线
- 线程/并发模型
- WebSocket / 通信协议
- 软件模块依赖图
- 开发时间线
- 安全层级图
- 应急响应流程图
- 采集工作流状态机
- 其他非硬件电路的概念性图表

## 已有图表清单

| 图表 | 文件名 | 位置 |
|------|--------|------|
| 三层系统架构 | `system_architecture` + `_cn` | `docs/diagrams/` |
| 10 状态 FSM | `state_machine` + `_cn` | `docs/diagrams/` |
| 顶视物理布局 | `robot_top_view` + `_cn` | `docs/diagrams/` |
| 侧视物理布局 | `robot_side_view` + `_cn` | `docs/diagrams/` |
| 硬件系统概览 | `hardware_overview` + `_cn` | `docs/diagrams/` |
| 采集流程状态机 | `collection_flow` + `_cn` | `hardware/diagrams/` |

### Backlog（待创建）

**Tier 2（高优先级）**：
- `vision_pipeline` — 视觉处理管线
- `threading_architecture` — 多线程模型
- `websocket_protocol` — WebSocket 通信协议
- `inference_fallback` — 双推理降级机制
- `software_dependencies` — 模块依赖图
- `development_timeline` — 6 阶段路线图
- `safety_layers` — 4 层安全防护
- `emergency_response` — 应急处理流程
- `dual_inference` — 本地 + 远程推理

**Tier 3（中优先级）**：
- 扫描路径模式、目标管理器流程、难度热力图等
- 实施时细化

## 样式参考映射

创建新图表时，选择最接近的现有 SVG 作为参考模板：

| 图表类型 | 参考文件 |
|---------|---------|
| 状态机 / 流程图 | `docs/diagrams/state_machine.svg` |
| 系统概览 / 架构图 | `docs/diagrams/system_architecture.svg` |
| 物理布局 | `docs/diagrams/robot_top_view.svg` |

## Mode A 特有操作

ASCII 图转换（来自 `docs/` 中的 markdown 文件）：

1. 定位 markdown 中的 ASCII 块及上下文
2. 转换完成后，在源 markdown 中：
   - 插入 SVG 引用（使用 `_cn` 版本）
   - 删除原 ASCII 块
   - 确认文档阅读通顺

引用格式：
```markdown
![{中文图表名}](diagrams/{name}_cn.drawio.svg)
```

## 质量检查（arch 特有）

通用检查项见 `references/workflow.md` 末尾，以下为架构图补充：

- [ ] 状态机：所有状态名与 `software/main/state_machine.py` 一致
- [ ] 线程模型：与 `AGENTS.md` 中的线程表一致
- [ ] 模块依赖：与 `software/` 实际包结构一致
- [ ] 协议图：消息格式与 `software/communication/` 代码一致
