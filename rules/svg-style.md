# SVG Diagram Style — ShuttleSage

## Bilingual Convention

Every diagram exists in two versions:
- **English**: `{name}.svg` — font-family `Consolas, monospace`
- **Chinese**: `{name}_cn.svg` — font-family `'Microsoft YaHei', 'PingFang SC', 'Noto Sans SC', sans-serif`

Same layout, colors, geometry; only text content differs.
Font family set once on root `<svg>` element.

## Background & Border

```xml
<rect width="W" height="H" fill="#fafafa" rx="8"/>
```

First child after `<defs>`. No visible border stroke.

## Title / Subtitle

```xml
<text x="{centre}" y="35" text-anchor="middle"
      font-size="20" font-weight="bold" fill="#222">
  ShuttleSage - {Diagram Title}          <!-- EN -->
  羽灵拾者 - {图表标题}                   <!-- CN -->
</text>
<text x="{centre}" y="55" text-anchor="middle"
      font-size="13" fill="#666">
  {Subtitle / component list}
</text>
```

## Font Size System

| Element | Size | Weight |
|---------|------|--------|
| Main title | `20` | bold |
| Subtitle | `13` | regular |
| Section headings | `14`–`16` | bold |
| Component labels | `11` | bold |
| Secondary detail | `9`–`10` | regular |
| Tiny annotations | `7`–`8` | regular |
| Legend heading | `12`–`14` | bold |
| Legend items | `10`–`11` | regular |
| Legend detail | `9` | regular |
| Table header | `11` | bold, white |
| Table cells | `10` | regular |

## viewBox Sizing

- Width: `800`–`1200`, height: `650`–`920`, tailored per content
- Always starts at `0 0`
- Ensure height accommodates all content (tables + notes) with 20px+ margin

## Color Palette by Category

| Category | Fill (light) | Stroke / Text | Background tint |
|----------|-------------|---------------|-----------------|
| **Power / Battery** | `#ffcdd2` | `#c62828` / `#d32f2f` | `#fce4ec` |
| **Motor output** | `#fff9c4` | `#f57f17` | — |
| **Motor driver IC** | `#e3f2fd` | `#1565c0` | `#bbdefb` |
| **RPi / GPIO** | `#e8f5e9` / `#c8e6c9` | `#2e7d32` / `#1b5e20` | — |
| **Camera / Vision** | `#4caf50` fill | `#2e7d32` stroke | `#e8f5e9` |
| **Ultrasonic** | `#42a5f5` | `#1565c0` | `#e3f2fd` |
| **IR sensors** | `#ff5722` | `#d84315` | `#fff3e0` |
| **IMU / I2C** | `#9c27b0` | `#6a1b9a` | `#f3e5f5` |
| **3D-printed parts** | `#ff9800` | `#e65100` | `#ffe0b2` |
| **Standby/Enable** | — | `#e65100` | `#fff3e0` |
| **PWM signals** | — | `#1565c0` | `#e3f2fd` |
| **Chassis / Structural** | `#eceff1` / `#b0bec5` | `#90a4ae` / `#546e7a` | — |
| **Standoffs** | `#ffd54f` | `#f9a825` | — |
| **Connector / Cable** | `#d4a373` / `#8d6e63` | `#5d4037` | — |
| **Wiring (generic)** | — | `#555` | — |
| **Dimensions** | — | `#999` | — |
| **Notes** | — | `#555` | — |
| **Caution / Warning** | `#fce4ec` | `#c62828` | — |

## Arrow Markers

Standard signal arrow (7×5):
```xml
<marker id="arrow-{color}" markerWidth="7" markerHeight="5"
        refX="7" refY="2.5" orient="auto">
  <path d="M0,0 L7,2.5 L0,5 Z" fill="{hex}"/>
</marker>
```

Common IDs: `arrow-blue` (#1565c0), `arrow-red` (#c62828), `arrow-green` (#2e7d32), `arrow-purple` (#6a1b9a), `arrow-orange` (#e65100)

Dimension arrows (8×6, unchanged):
```xml
<marker id="arrow-dim" markerWidth="8" markerHeight="6"
        refX="0" refY="3" orient="auto">
  <path d="M8,0 L0,3 L8,6 Z" fill="#999"/>
</marker>
<marker id="arrow-dim-end" markerWidth="8" markerHeight="6"
        refX="8" refY="3" orient="auto">
  <path d="M0,0 L8,3 L0,6 Z" fill="#999"/>
</marker>
```

## Line Endpoint Rules

1. **箭尖触边**：带 marker-end 的线，终点 = 目标框边缘
   （refX 将箭尖对齐端点，箭身向线内延伸，无需人工偏移）
2. **起点同理**：带 marker-start 的线，起点 = 源框边缘
3. **避免溢出**：线不穿入框内部；stroke-width ≥ 2.5 时端点可外偏 1px
4. **path 终点**：折线/曲线路径最后一段终点同样触及目标框边缘

## Line Routing Rules

1. **正交优先**：流程图、状态机、架构图中连线使用水平+垂直折线，
   避免斜线直连（斜线仅用于空间紧凑或强调特殊关系时）
2. **转角圆弧**：折线转角使用圆弧过渡（半径 8-12px），避免 90° 直角
   ```xml
   <!-- 直角（旧） -->
   <path d="M595,440 L480,440 L480,188" .../>

   <!-- 圆弧（新，r=10） -->
   <path d="M595,440 H490 A10,10 0 0,1 480,430 V188" .../>
   ```
3. **最小间距**：平行线间距 ≥ 8px，线与框边距 ≥ 5px
4. **避免交叉**：路由应绕过其他元素，必须交叉时用间断或跳线表示
5. **圆弧转角 sweep-flag 速查表**（`A r,r 0 0,{sweep}` — large-arc-flag=0, r=10）：

   | 转向 | sweep | 终点偏移 |
   |------|-------|---------|
   | RIGHT→DOWN | 1 | (+r, +r) |
   | RIGHT→UP   | 0 | (+r, -r) |
   | LEFT→DOWN  | 0 | (-r, +r) |
   | LEFT→UP    | 1 | (-r, -r) |
   | DOWN→RIGHT | 0 | (+r, +r) |
   | DOWN→LEFT  | 1 | (-r, +r) |
   | UP→RIGHT   | 1 | (+r, -r) |
   | UP→LEFT    | 0 | (-r, -r) |

6. **禁止穿越**：连线路由不得穿越其他元素框体；如被遮挡，应增加弯折绕行
7. **多入口分布**：多条连线指向同一元素时，入口点沿目标边缘等距分布
   （间距 ≥ 10px）；同一线型且同方向的连线可合并为一条

## Legend Box

```xml
<rect x="..." y="..." width="220" height="..."
      rx="6" fill="#fff" stroke="#ddd" stroke-width="1"/>
<text ... font-size="14" font-weight="bold" fill="#333">Legend</text>
<!-- Swatch (circle/rect) + label font-size="11" fill="#333" -->
<!-- Sub-label font-size="9" fill="#888" -->
```

## Table Formatting

- Header row: `fill="#37474f"` (dark blue-gray), white bold text `font-size="11"`
- Data rows: category-tinted bg or `#fff`, alternating
- Cell text: `font-size="10"`, fill `#333`; pin values bold with category color

## Section Comments

```xml
<!-- ==================== Section Title ==================== -->
```

Padded with `=` to ~60 chars width.

## Cable / Wiring Paths

- Thick dashed: `stroke-width="4"–"5"`, `stroke-dasharray="6,3"` or `"8,4"`
- `stroke-linecap="round"`

## FOV / Range Visualization

Use `radialGradient` or `linearGradient` with category color fading to near-transparent.

## Validation

All SVGs must pass XML validation:
```bash
python3 -c "import xml.etree.ElementTree as ET; ET.parse('file.svg')"
```
