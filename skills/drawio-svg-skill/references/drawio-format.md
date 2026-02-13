# `.drawio.svg` 文件格式详解

## 双层结构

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

## draw.io 编辑后的压缩格式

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
