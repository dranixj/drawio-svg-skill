# 预设: arch — 架构图

软件架构、状态机、管线、线程模型、协议、依赖、工作流等系统级图表。

## 参数

| 参数 | 值 |
|------|-----|
| 输出目录 | `docs/diagrams/`（由宿主项目配置覆盖） |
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

## 样式参考映射

创建新图表时，选择最接近的现有 SVG 作为参考模板：

| 图表类型 | 参考文件 |
|---------|---------|
| 状态机 / 流程图 | `{output_dir}/state_machine.svg` |
| 系统概览 / 架构图 | `{output_dir}/system_architecture.svg` |
| 物理布局 | `{output_dir}/layout.svg` |

> 注：`{output_dir}` 由宿主项目配置，默认 `docs/diagrams/`。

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

## 配色映射（arch 建议）

将架构图领域概念映射到 `references/svg-style.md` 语义色板：

| 领域概念 | 语义类别 | fillColor | strokeColor |
|---------|---------|-----------|-------------|
| 核心模块 / 主进程 | Primary | `#e8f5e9` | `#2e7d32` |
| 服务 / 后端 | Secondary | `#e3f2fd` | `#1565c0` |
| UI / 外部接口 | Accent | `#fff9c4` | `#f57f17` |
| 错误 / 异常 | Warning | `#ffcdd2` | `#c62828` |
| 协议 / 总线 | Purple | `#f3e5f5` | `#6a1b9a` |
| 基础设施 / 框架 | Neutral | `#eceff1` | `#546e7a` |

## 质量检查（arch 特有）

通用检查项见 `references/workflow.md` 末尾，以下为架构图补充：

- [ ] 状态机：所有状态名与宿主项目对应源文件一致
- [ ] 线程模型：与宿主项目线程/并发文档一致
- [ ] 模块依赖：与宿主项目实际包结构一致
- [ ] 协议图：消息格式与宿主项目通信代码一致
