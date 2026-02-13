#!/usr/bin/env python3
"""draw.io 图表工具 — SVG 转换、双语同步、mxGraph XML 封装。

子命令:
  convert  SVG → drawio 可编辑格式（支持背景色、CSS class 解析）
  sync     双语 drawio.svg 同步（EN ↔ CN）
  wrap     mxGraph XML 片段 → drawio.svg / .drawio 封装
"""

import argparse
import base64
import html
import math
import re
import sys
import zlib
from pathlib import Path
from typing import Optional, List, Dict, Tuple, Any
from xml.etree import ElementTree as ET

DEFAULT_AGENT = "drawio-svg-skill"


# ---------------------------------------------------------------------------
# 依赖检查
# ---------------------------------------------------------------------------

def check_dependencies() -> bool:
    """检查并自动安装缺失的 Python 依赖。"""
    required = [('bs4', 'beautifulsoup4'), ('lxml', 'lxml')]
    missing = []
    for module, package in required:
        try:
            __import__(module)
        except ImportError:
            missing.append(package)

    if missing:
        print(f"Missing: {', '.join(missing)}")
        try:
            import subprocess
            subprocess.check_call([sys.executable, '-m', 'pip', 'install'] + missing)
            return True
        except Exception:
            return False
    return True


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------

def expand_color(color: str) -> str:
    """展开 CSS 简写颜色 #abc → #aabbcc。"""
    if not color or not color.startswith('#'):
        return color
    if len(color) == 4:
        r, g, b = color[1], color[2], color[3]
        return f"#{r}{r}{g}{g}{b}{b}"
    return color


def _safe_rx(value) -> float:
    """安全解析 rx/ry 属性值。处理多值写法如 '0 0 4 4'（SVG 2）。"""
    if not value:
        return 0.0
    s = str(value).strip()
    if ' ' in s:
        for part in s.split():
            try:
                v = float(part)
                if v > 0:
                    return v
            except ValueError:
                continue
        return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


def _resolve_bg_color(bg: str) -> str:
    """将 --bg 参数值解析为 mxGraphModel background 属性值。"""
    if bg == 'transparent':
        return 'none'
    if bg == 'white':
        return '#ffffff'
    if bg.startswith('#'):
        return expand_color(bg)
    return bg


# ---------------------------------------------------------------------------
# SVG 弧线 / 路径解析
# ---------------------------------------------------------------------------

def _svg_arc_to_points(x1: float, y1: float,
                       rx: float, ry: float,
                       phi: float, fa: int, fs: int,
                       x2: float, y2: float,
                       n: int = 8) -> List[Tuple[float, float]]:
    """SVG 弧线端点参数化 → 采样 n 个中间点（不含起终点）。

    实现 SVG spec 的 endpoint→center 转换算法。
    """
    if rx == 0 or ry == 0:
        return []
    rx, ry = abs(rx), abs(ry)
    phi_rad = math.radians(phi)
    cos_phi, sin_phi = math.cos(phi_rad), math.sin(phi_rad)

    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p = cos_phi * dx + sin_phi * dy
    y1p = -sin_phi * dx + cos_phi * dy

    lam = (x1p ** 2) / (rx ** 2) + (y1p ** 2) / (ry ** 2)
    if lam > 1:
        s = math.sqrt(lam)
        rx, ry = rx * s, ry * s

    num = max(rx ** 2 * ry ** 2 - rx ** 2 * y1p ** 2 - ry ** 2 * x1p ** 2, 0)
    den = rx ** 2 * y1p ** 2 + ry ** 2 * x1p ** 2
    sq = math.sqrt(num / den) if den > 0 else 0
    if fa == fs:
        sq = -sq
    cxp = sq * rx * y1p / ry
    cyp = -sq * ry * x1p / rx

    cx = cos_phi * cxp - sin_phi * cyp + (x1 + x2) / 2
    cy = sin_phi * cxp + cos_phi * cyp + (y1 + y2) / 2

    def angle(ux, uy, vx, vy):
        dot = ux * vx + uy * vy
        cross = ux * vy - uy * vx
        return math.atan2(cross, dot)

    theta1 = angle(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dtheta = angle(
        (x1p - cxp) / rx, (y1p - cyp) / ry,
        (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if fs == 0 and dtheta > 0:
        dtheta -= 2 * math.pi
    elif fs == 1 and dtheta < 0:
        dtheta += 2 * math.pi

    pts = []
    for i in range(1, n + 1):
        t = theta1 + dtheta * i / (n + 1)
        px = cos_phi * rx * math.cos(t) - sin_phi * ry * math.sin(t) + cx
        py = sin_phi * rx * math.cos(t) + cos_phi * ry * math.sin(t) + cy
        pts.append((px, py))
    return pts


def _parse_path_all_points(d: str) -> List[Tuple[float, float]]:
    """解析 SVG path d 属性，提取所有经过的坐标点。

    支持 M, H, V, L, A, Q, C, S, T 等绝对坐标命令（含负数坐标）。
    弧线 (A) 命令会采样中间点以保留曲率。
    """
    points: List[Tuple[float, float]] = []
    m = re.match(r'M(-?[\d.]+)[,\s](-?[\d.]+)', d)
    if not m:
        return points
    cur_x, cur_y = float(m.group(1)), float(m.group(2))
    points.append((cur_x, cur_y))

    for cmd, args in re.findall(r'([MHVLAQCST])([^MHVLAQCSTZ]+)', d):
        nums = [float(n) for n in re.findall(r'-?[\d.]+', args)]
        if cmd == 'M' and len(nums) >= 2:
            cur_x, cur_y = nums[0], nums[1]
        elif cmd == 'H' and len(nums) >= 1:
            cur_x = nums[0]
        elif cmd == 'V' and len(nums) >= 1:
            cur_y = nums[0]
        elif cmd == 'A' and len(nums) >= 7:
            arc_rx, arc_ry = nums[0], nums[1]
            x_rot = nums[2]
            large_arc = int(nums[3])
            sweep = int(nums[4])
            end_x, end_y = nums[5], nums[6]
            arc_pts = _svg_arc_to_points(
                cur_x, cur_y, arc_rx, arc_ry,
                x_rot, large_arc, sweep, end_x, end_y)
            points.extend(arc_pts)
            cur_x, cur_y = end_x, end_y
        elif cmd in ('L', 'T') and len(nums) >= 2:
            cur_x, cur_y = nums[-2], nums[-1]
        elif cmd in ('Q', 'S') and len(nums) >= 4:
            for i in range(0, len(nums) - 1, 2):
                points.append((nums[i], nums[i + 1]))
            cur_x, cur_y = nums[-2], nums[-1]
        elif cmd == 'C' and len(nums) >= 6:
            for i in range(0, len(nums) - 1, 2):
                points.append((nums[i], nums[i + 1]))
            cur_x, cur_y = nums[-2], nums[-1]
        points.append((cur_x, cur_y))

    return points


def _parse_path_endpoints(d: str) -> Optional[Tuple[float, float, float, float]]:
    """提取 path 起点和终点坐标。返回 (x1, y1, x2, y2) 或 None。"""
    pts = _parse_path_all_points(d)
    if len(pts) < 2:
        return None
    return (pts[0][0], pts[0][1], pts[-1][0], pts[-1][1])


def _parse_path_bbox(d: str) -> Optional[Tuple[float, float, float, float]]:
    """提取 path 包围盒。返回 (x, y, width, height) 或 None。"""
    pts = _parse_path_all_points(d)
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    return (min_x, min_y, max_x - min_x, max_y - min_y)


# ---------------------------------------------------------------------------
# StyleExtractor — CSS class 解析 + 样式继承
# ---------------------------------------------------------------------------

class StyleExtractor:
    """从 SVG 内容中解析 CSS 规则，合并继承/class/属性/inline 四层样式。"""

    def __init__(self, svg_content: str):
        self.css_styles: Dict[str, Dict[str, str]] = {}
        self._parse_css(svg_content)

    def _parse_css(self, svg_content: str):
        """解析 <style> 元素中的 CSS 规则。

        支持 Inkscape (.cls-N) 和 Illustrator (.st0) 导出格式。
        """
        # 提取所有 <style>...</style> 内容
        for style_block in re.findall(r'<style[^>]*>(.*?)</style>', svg_content, re.DOTALL):
            # 匹配 .class-name { prop: val; ... } 模式
            for match in re.finditer(
                r'\.([a-zA-Z_][\w-]*)\s*\{([^}]+)\}', style_block
            ):
                class_name = match.group(1)
                props = {}
                for decl in match.group(2).split(';'):
                    decl = decl.strip()
                    if ':' in decl:
                        prop, val = decl.split(':', 1)
                        props[prop.strip()] = val.strip()
                self.css_styles[class_name] = props

    def get_inline_style(self, element,
                         inherited: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        """合并四层样式：继承 → CSS class → SVG 属性 → inline style。"""
        # 1. 继承样式
        styles = dict(inherited) if inherited else {}

        # 2. CSS class 样式
        class_attr = element.get('class', '')
        if class_attr:
            for cls in class_attr.split():
                if cls in self.css_styles:
                    styles.update(self.css_styles[cls])

        # 3. 元素自身 SVG 属性覆盖
        svg_attrs = ['fill', 'stroke', 'stroke-width', 'opacity',
                     'font-family', 'font-size', 'font-weight', 'font-style',
                     'text-anchor', 'rx', 'ry', 'stroke-dasharray',
                     'marker-start', 'marker-end']
        for attr in svg_attrs:
            val = element.get(attr)
            if val is not None:
                styles[attr] = val

        # 4. inline style 优先级最高
        style_attr = element.get('style', '')
        if style_attr:
            for decl in style_attr.split(';'):
                if ':' in decl:
                    prop, val = decl.split(':', 1)
                    styles[prop.strip()] = val.strip()

        return styles


# ---------------------------------------------------------------------------
# SVGParser — 解析 SVG 元素为中间表示
# ---------------------------------------------------------------------------

class SVGParser:
    """解析 SVG 文件，提取所有可视元素为 dict 列表。"""

    def __init__(self, svg_path: Path, bg: str = 'white'):
        from bs4 import BeautifulSoup
        self.svg_content = svg_path.read_text(encoding='utf-8')
        self.soup = BeautifulSoup(self.svg_content, 'lxml-xml')
        self.style_extractor = StyleExtractor(self.svg_content)
        self.elements: List[Dict[str, Any]] = []
        self.default_font_family = ''
        self.gradients: Dict[str, Any] = {}
        self.bg = bg
        self.viewbox: Tuple[float, float, float, float] = (0, 0, 900, 450)
        self._bg_rect_skipped = False

    def _parse_gradients(self, svg):
        """解析 <defs> 中的渐变定义，提取主色、末色、透明度和类型。"""
        for grad in svg.find_all(['radialGradient', 'linearGradient']):
            gid = grad.get('id', '')
            if not gid:
                continue
            stops = grad.find_all('stop')
            if stops:
                color = stops[0].get('stop-color', '#cccccc')
                try:
                    opacity = float(stops[0].get('stop-opacity', '1'))
                except ValueError:
                    opacity = 1.0
                end_color = '#FFFFFF'
                if len(stops) >= 2:
                    end_color = stops[-1].get('stop-color', '#FFFFFF')
                    try:
                        end_opacity = float(stops[-1].get('stop-opacity', '1'))
                    except ValueError:
                        end_opacity = 1.0
                    if end_opacity < 0.1:
                        end_color = '#FFFFFF'
                self.gradients[gid] = {
                    'color': color,
                    'opacity': opacity,
                    'end_color': end_color,
                    'type': 'radial' if grad.name == 'radialGradient' else 'linear',
                }

    def _is_background_rect(self, rect) -> bool:
        """检测是否为全画布背景 rect。

        条件：第一个 <rect>，宽高匹配 viewBox（±5%），无 stroke。
        """
        if self._bg_rect_skipped:
            return False
        try:
            w = float(rect.get('width', 0))
            h = float(rect.get('height', 0))
        except (ValueError, TypeError):
            return False

        vb_w, vb_h = self.viewbox[2], self.viewbox[3]
        if vb_w <= 0 or vb_h <= 0:
            return False

        w_ratio = abs(w - vb_w) / vb_w
        h_ratio = abs(h - vb_h) / vb_h
        if w_ratio > 0.05 or h_ratio > 0.05:
            return False

        # 检查无 stroke
        stroke = rect.get('stroke', 'none')
        style_attr = rect.get('style', '')
        if stroke != 'none' and stroke:
            return False
        if 'stroke' in style_attr:
            for decl in style_attr.split(';'):
                if decl.strip().startswith('stroke:'):
                    val = decl.split(':', 1)[1].strip()
                    if val != 'none' and val:
                        return False

        return True

    def parse(self) -> List[Dict[str, Any]]:
        """解析 SVG 并返回元素列表。"""
        svg = self.soup.find('svg')
        if not svg:
            return []

        self.default_font_family = svg.get('font-family', '')

        # 解析 viewBox
        vb = svg.get('viewBox', '')
        if vb:
            parts = vb.split()
            if len(parts) == 4:
                self.viewbox = tuple(float(p) for p in parts)

        self._parse_gradients(svg)

        for child in svg.children:
            if hasattr(child, 'name') and child.name:
                self._process_element(child, {'x': 0, 'y': 0})

        return self.elements

    def _parse_transform(self, transform: str) -> Dict[str, float]:
        result = {'x': 0.0, 'y': 0.0, 'rotate': 0.0}
        if not transform:
            return result

        translate_match = re.search(r'translate\(([^)]+)\)', transform)
        if translate_match:
            coords = translate_match.group(1).split(',')
            result['x'] = float(coords[0].strip())
            if len(coords) > 1:
                result['y'] = float(coords[1].strip())

        rotate_match = re.search(r'rotate\(([^)]+)\)', transform)
        if rotate_match:
            result['rotate'] = float(rotate_match.group(1).split(',')[0].strip())

        return result

    _INHERITABLE_ATTRS = frozenset([
        'fill', 'stroke', 'stroke-width', 'opacity',
        'font-family', 'font-size', 'font-weight', 'font-style',
    ])

    def _process_element(self, element, parent_transform: Dict[str, float],
                         inherited_styles: Optional[Dict[str, str]] = None):
        """处理 SVG 元素，支持 g/rect/text/path/circle/ellipse/line/polygon。"""
        tag = element.name
        if not tag:
            return
        if inherited_styles is None:
            inherited_styles = {}

        transform_str = element.get('transform', '')
        transform = self._parse_transform(transform_str)

        combined = {
            'x': parent_transform['x'] + transform['x'],
            'y': parent_transform['y'] + transform['y'],
            'rotate': parent_transform.get('rotate', 0) + transform.get('rotate', 0),
        }

        rot = combined.get('rotate', 0)
        if rot:
            inherited_styles = dict(inherited_styles)
            inherited_styles['_rotation'] = str(rot)

        if tag == 'g':
            self._process_group(element, combined, inherited_styles)
        elif tag == 'rect':
            self._process_rect(element, combined, inherited_styles)
        elif tag == 'text':
            self._process_text(element, combined, inherited_styles)
        elif tag == 'path':
            self._process_path(element, combined, inherited_styles)
        elif tag == 'circle':
            self._process_circle(element, combined, inherited_styles)
        elif tag == 'ellipse':
            self._process_ellipse(element, combined, inherited_styles)
        elif tag == 'line':
            self._process_line(element, combined, inherited_styles)
        elif tag == 'polygon':
            self._process_polygon(element, combined, inherited_styles)

    def _process_group(self, g_element, transform: Dict[str, float],
                       inherited_styles: Dict[str, str]):
        """遍历 <g> 的所有直接子元素，传递继承样式。"""
        merged = dict(inherited_styles)
        for attr in self._INHERITABLE_ATTRS:
            val = g_element.get(attr)
            if val is not None:
                merged[attr] = val
        for child in g_element.children:
            if hasattr(child, 'name') and child.name:
                self._process_element(child, transform, merged)

    def _process_rect(self, rect, transform: Dict[str, float],
                      inherited_styles: Optional[Dict[str, str]] = None):
        x = float(rect.get('x', 0)) + transform['x']
        y = float(rect.get('y', 0)) + transform['y']
        width = float(rect.get('width', 0))
        height = float(rect.get('height', 0))
        rx = _safe_rx(rect.get('rx', rect.get('ry', 0)))

        if width <= 0 or height <= 0:
            return

        # 背景 rect 跳过检测（--bg transparent 时）
        if self.bg == 'transparent' and not self._bg_rect_skipped:
            if self._is_background_rect(rect):
                self._bg_rect_skipped = True
                return

        styles = self.style_extractor.get_inline_style(rect, inherited_styles)
        self._resolve_fill(styles)

        self.elements.append({
            'type': 'rounded' if rx > 0 else 'rect',
            'x': x, 'y': y,
            'width': width, 'height': height,
            'rx': rx,
            'value': '',
            'styles': styles
        })

    def _process_text(self, text, transform: Dict[str, float],
                      inherited_styles: Optional[Dict[str, str]] = None):
        x = float(text.get('x', 0)) + transform['x']
        y = float(text.get('y', 0)) + transform['y']
        text_str = text.get_text(strip=True)

        if not text_str:
            return

        styles = self.style_extractor.get_inline_style(text, inherited_styles)

        if 'fill' in styles:
            styles['fontColor'] = expand_color(styles['fill'])

        if 'font-family' not in styles and self.default_font_family:
            styles['font-family'] = self.default_font_family

        font_size_str = styles.get('font-size', '12').replace('px', '')
        try:
            font_size = float(font_size_str)
        except ValueError:
            font_size = 12.0
        y_offset = font_size * 1.15
        text_height = max(int(font_size * 1.3), 12)

        estimated_width = max(24, int(len(text_str) * font_size * 0.6))

        text_anchor = styles.get('text-anchor', 'start')
        if text_anchor == 'middle':
            x = x - estimated_width / 2
        elif text_anchor == 'end':
            x = x - estimated_width

        self.elements.append({
            'type': 'text',
            'x': x,
            'y': y - y_offset,
            'width': estimated_width,
            'height': text_height,
            'value': text_str,
            'styles': styles
        })

    def _process_path(self, element, transform: Dict[str, float],
                      inherited_styles: Optional[Dict[str, str]] = None):
        """处理 <path> 元素：带 marker → edge，stroke-only → edge，filled → polygon vertex。"""
        d = element.get('d', '')
        if not d:
            return

        styles = self.style_extractor.get_inline_style(element, inherited_styles)
        self._resolve_fill(styles)
        marker_end = styles.get('marker-end', '')
        marker_start = styles.get('marker-start', '')
        has_marker = 'url(' in marker_end or 'url(' in marker_start

        if has_marker:
            pts = _parse_path_all_points(d)
            if len(pts) < 2:
                return
            tx, ty = transform['x'], transform['y']

            dash_array = styles.get('stroke-dasharray', '')
            if dash_array:
                styles['_dashed'] = f'dashed=1;dashPattern={dash_array.replace(",", " ")}'
            if 'url(' in marker_start:
                styles['_startArrow'] = True
            if 'url(' in marker_end:
                styles['_endArrow'] = True
            if 'A' in d:
                styles['_curved'] = True
            styles['_noRouting'] = True
            waypoints = [(p[0] + tx, p[1] + ty) for p in pts[1:-1]]

            self.elements.append({
                'type': 'edge',
                'source_point': (pts[0][0] + tx, pts[0][1] + ty),
                'target_point': (pts[-1][0] + tx, pts[-1][1] + ty),
                'waypoints': waypoints,
                'value': '',
                'styles': styles
            })
        else:
            pts = _parse_path_all_points(d)
            if len(pts) < 2:
                return

            fill = styles.get('fill', 'none')
            stroke = styles.get('stroke', 'none')
            if fill == 'none' and stroke == 'none':
                return

            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            bx, by = min(xs), min(ys)
            bw, bh = max(xs) - bx, max(ys) - by

            if bw < 10 and bh < 10:
                return

            if fill == 'none':
                tx, ty = transform['x'], transform['y']
                dash_array = styles.get('stroke-dasharray', '')
                if dash_array:
                    styles['_dashed'] = (
                        f'dashed=1;dashPattern={dash_array.replace(",", " ")}')
                styles['_noRouting'] = True
                if 'A' in d:
                    styles['_curved'] = True
                waypoints = [(p[0] + tx, p[1] + ty) for p in pts[1:-1]]
                self.elements.append({
                    'type': 'edge',
                    'source_point': (pts[0][0] + tx, pts[0][1] + ty),
                    'target_point': (pts[-1][0] + tx, pts[-1][1] + ty),
                    'waypoints': waypoints,
                    'value': '',
                    'styles': styles
                })
            else:
                safe_w = max(bw, 1)
                safe_h = max(bh, 1)
                norm_pts = []
                for px, py in pts:
                    nx = round((px - bx) / safe_w, 4)
                    ny = round((py - by) / safe_h, 4)
                    norm_pts.append(f'{nx} {ny}')
                styles['_polygon_points'] = ' '.join(norm_pts)

                self.elements.append({
                    'type': 'polygon',
                    'x': bx + transform['x'],
                    'y': by + transform['y'],
                    'width': safe_w,
                    'height': safe_h,
                    'value': '',
                    'styles': styles
                })

    def _resolve_fill(self, styles: Dict[str, str]):
        """将 url(#gradient-id) 填充解析为 draw.io 原生渐变样式。"""
        fill = styles.get('fill', '')
        if fill.startswith('url(#'):
            gid = fill[5:].rstrip(')')
            info = self.gradients.get(gid)
            if info:
                styles['fill'] = info['color']
                styles['_gradientColor'] = info.get('end_color', '#FFFFFF')
                if info['type'] == 'radial':
                    styles['_gradientDirection'] = 'radial'
                else:
                    styles['_gradientDirection'] = 'south'
                stop_op = info.get('opacity', 1.0)
                elem_op = float(styles.get('opacity', '1'))
                combined = stop_op * elem_op
                styles['opacity'] = str(round(combined, 2))
            else:
                styles['fill'] = 'none'

    def _process_circle(self, circle, transform: Dict[str, float],
                        inherited_styles: Optional[Dict[str, str]] = None):
        """处理 <circle> 元素。"""
        cx = float(circle.get('cx', 0)) + transform['x']
        cy = float(circle.get('cy', 0)) + transform['y']
        r = float(circle.get('r', 0))

        if r <= 0:
            return

        circle_styles = self.style_extractor.get_inline_style(circle, inherited_styles)
        self._resolve_fill(circle_styles)
        self.elements.append({
            'type': 'ellipse',
            'x': cx - r, 'y': cy - r,
            'width': r * 2, 'height': r * 2,
            'value': '',
            'styles': circle_styles
        })

    def _process_ellipse(self, ellipse, transform: Dict[str, float],
                         inherited_styles: Optional[Dict[str, str]] = None):
        """处理 <ellipse> 元素。"""
        cx = float(ellipse.get('cx', 0)) + transform['x']
        cy = float(ellipse.get('cy', 0)) + transform['y']
        rx = float(ellipse.get('rx', 0))
        ry = float(ellipse.get('ry', 0))

        if rx <= 0 or ry <= 0:
            return

        styles = self.style_extractor.get_inline_style(ellipse, inherited_styles)
        self._resolve_fill(styles)
        self.elements.append({
            'type': 'ellipse',
            'x': cx - rx, 'y': cy - ry,
            'width': rx * 2, 'height': ry * 2,
            'value': '',
            'styles': styles
        })

    def _process_polygon(self, polygon, transform: Dict[str, float],
                         inherited_styles: Optional[Dict[str, str]] = None):
        """处理 <polygon> 元素 → stencil vertex。"""
        points_str = polygon.get('points', '')
        if not points_str:
            return

        styles = self.style_extractor.get_inline_style(polygon, inherited_styles)
        self._resolve_fill(styles)

        coords = []
        for pair in points_str.strip().split():
            parts = pair.split(',')
            if len(parts) == 2:
                coords.append((float(parts[0]), float(parts[1])))
        if len(coords) < 3:
            return

        xs = [c[0] for c in coords]
        ys = [c[1] for c in coords]
        bx, by = min(xs), min(ys)
        bw, bh = max(xs) - bx, max(ys) - by
        safe_w = max(bw, 1)
        safe_h = max(bh, 1)

        norm_pts = []
        for px, py in coords:
            nx = round((px - bx) / safe_w, 4)
            ny = round((py - by) / safe_h, 4)
            norm_pts.append(f'{nx} {ny}')
        styles['_polygon_points'] = ' '.join(norm_pts)

        self.elements.append({
            'type': 'polygon',
            'x': bx + transform['x'],
            'y': by + transform['y'],
            'width': safe_w,
            'height': safe_h,
            'value': '',
            'styles': styles
        })

    def _process_line(self, line, transform: Dict[str, float],
                      inherited_styles: Optional[Dict[str, str]] = None):
        """处理 <line> 元素。统一转为 edge（直连、无路由）。"""
        x1 = float(line.get('x1', 0)) + transform['x']
        y1 = float(line.get('y1', 0)) + transform['y']
        x2 = float(line.get('x2', 0)) + transform['x']
        y2 = float(line.get('y2', 0)) + transform['y']

        line_styles = self.style_extractor.get_inline_style(line, inherited_styles)

        marker_start = line_styles.get('marker-start', '')
        marker_end = line_styles.get('marker-end', '')
        if 'url(' in marker_start:
            line_styles['_startArrow'] = True
        if 'url(' in marker_end:
            line_styles['_endArrow'] = True

        dash_array = line_styles.get('stroke-dasharray', '')
        if dash_array:
            line_styles['_dashed'] = (
                f'dashed=1;dashPattern={dash_array.replace(",", " ")}')

        line_styles['_noRouting'] = True

        self.elements.append({
            'type': 'edge',
            'source_point': (x1, y1),
            'target_point': (x2, y2),
            'value': '',
            'styles': line_styles
        })


# ---------------------------------------------------------------------------
# MXGraphBuilder — 构建 mxGraphModel XML
# ---------------------------------------------------------------------------

class MXGraphBuilder:
    """将解析后的元素列表转换为 mxfile XML。"""

    def __init__(self, viewbox: Tuple[float, float, float, float],
                 bg: str = 'white', agent: str = DEFAULT_AGENT):
        self.viewbox = viewbox
        self.cell_id = 1
        self.bg = bg
        self.agent = agent

    def _get_id(self) -> str:
        self.cell_id += 1
        return str(self.cell_id)

    def build(self, elements: List[Dict[str, Any]]) -> str:
        """构建完整 mxfile XML。"""
        cells = ['<mxCell id="0" />', '<mxCell id="1" parent="0" />']

        for elem in elements:
            cell_xml = self._create_cell(elem)
            if cell_xml:
                cells.append(cell_xml)

        dx = int(self.viewbox[2])
        dy = int(self.viewbox[3])
        bg_attr = _resolve_bg_color(self.bg)

        return (
            f'<mxfile host="app.diagrams.net" modified="2026-02-10T00:00:00.000Z"'
            f' agent="{self.agent}" version="24.7.0" etag="svg-converted" type="device">\n'
            f'  <diagram name="Page-1" id="svg-diagram">\n'
            f'    <mxGraphModel dx="{dx}" dy="{dy}" grid="1" gridSize="10"'
            f' guides="1" tooltips="1" connect="1" arrows="1" fold="1"'
            f' page="0" pageScale="1" pageWidth="{dx}" pageHeight="{dy}"'
            f' math="0" shadow="1" background="{bg_attr}">\n'
            f'      <root>\n'
            f'        {chr(10).join(cells)}\n'
            f'      </root>\n'
            f'    </mxGraphModel>\n'
            f'  </diagram>\n'
            f'</mxfile>'
        )

    def _create_cell(self, elem: Dict[str, Any]) -> Optional[str]:
        elem_type = elem.get('type', 'rect')
        styles = elem.get('styles', {})

        if elem_type == 'edge':
            return self._create_edge_cell(elem)

        mx_styles = []

        if elem_type == 'text':
            mx_styles.append("text;html=1;strokeColor=none;fillColor=none")
        elif elem_type == 'ellipse':
            mx_styles.append("shape=ellipse")
        elif elem_type == 'polygon':
            poly_pts = styles.pop('_polygon_points', '')
            stencil = self._build_polygon_stencil(poly_pts)
            mx_styles.append(f"shape=stencil({stencil})")
        elif elem_type in ('step_box', 'rounded'):
            rx = float(elem.get('rx', 0))
            width = float(elem.get('width', 100))
            height = float(elem.get('height', 40))
            if rx > 0:
                arc_size = int(rx / min(width, height) * 100)
                arc_size = max(1, min(arc_size, 50))
                mx_styles.append(f"rounded=1;arcSize={arc_size};whiteSpace=wrap;html=1")
            else:
                mx_styles.append("rounded=1;whiteSpace=wrap;html=1")
        else:
            mx_styles.append("whiteSpace=wrap;html=1")

        # Colors
        is_line = elem.get('is_line', False)
        if elem_type != 'text':
            fill_val = styles.get('fill', '')
            if is_line or fill_val == 'none':
                mx_styles.append("fillColor=none")
            elif fill_val:
                mx_styles.append(f"fillColor={expand_color(fill_val)}")
                gc = styles.pop('_gradientColor', '')
                gd = styles.pop('_gradientDirection', '')
                if gc:
                    mx_styles.append(f"gradientColor={gc}")
                if gd:
                    mx_styles.append(f"gradientDirection={gd}")

        if elem_type != 'text':
            if 'stroke' in styles and styles['stroke'] != 'none':
                mx_styles.append(f"strokeColor={expand_color(styles['stroke'])}")
            else:
                mx_styles.append("strokeColor=none")

        if 'stroke-width' in styles:
            mx_styles.append(f"strokeWidth={styles['stroke-width'].replace('px', '')}")

        if elem_type != 'text':
            dash_array = styles.get('stroke-dasharray', '')
            if dash_array:
                mx_styles.append(
                    f"dashed=1;dashPattern={dash_array.replace(',', ' ')}")

        if 'opacity' in styles:
            mx_styles.append(f"opacity={int(float(styles['opacity']) * 100)}")

        rot_str = styles.pop('_rotation', '')
        if rot_str:
            rot = float(rot_str)
            if abs(rot) > 0.1:
                mx_styles.append(f"rotation={int(rot)}")

        if 'font-family' in styles:
            font = styles['font-family'].split(',')[0].strip('"\'')
            mx_styles.append(f"fontFamily={font}")

        if 'fontSize' in styles:
            mx_styles.append(f"fontSize={styles['fontSize']}")
        elif 'font-size' in styles:
            mx_styles.append(f"fontSize={styles['font-size'].replace('px', '')}")

        if 'fontColor' in styles:
            mx_styles.append(f"fontColor={expand_color(styles['fontColor'])}")

        if 'font-weight' in styles and styles['font-weight'] in ('bold', '700'):
            mx_styles.append("fontStyle=1")

        if 'text-anchor' in styles:
            if styles['text-anchor'] == 'middle':
                mx_styles.append("align=center")
            elif styles['text-anchor'] == 'end':
                mx_styles.append("align=right")
            else:
                mx_styles.append("align=left")

        if elem_type == 'text':
            mx_styles.append("verticalAlign=middle")

        style_str = ';'.join(filter(None, mx_styles))

        x = int(elem.get('x', 0))
        y = int(elem.get('y', 0))
        width = int(elem.get('width', 100))
        height = int(elem.get('height', 40))

        value = elem.get('value', '')
        value_escaped = html.escape(value) if value else ''

        cell_id = self._get_id()

        return (
            f'<mxCell id="{cell_id}" value="{value_escaped}" '
            f'style="{style_str}" vertex="1" parent="1">\n'
            f'          <mxGeometry x="{x}" y="{y}" '
            f'width="{width}" height="{height}" as="geometry" />\n'
            f'        </mxCell>'
        )

    @staticmethod
    def _build_polygon_stencil(points_str: str) -> str:
        """将归一化坐标列表构建为 draw.io stencil XML 并 base64 编码。"""
        pairs = points_str.strip().split()
        coords = []
        for i in range(0, len(pairs) - 1, 2):
            coords.append((float(pairs[i]), float(pairs[i + 1])))
        if len(coords) < 2:
            return ''
        if len(coords) > 2 and coords[0] == coords[1]:
            coords = coords[1:]
        lines = ['<shape w="100" h="100" aspect="variable" strokewidth="inherit">',
                 '<background>',
                 '<path>',
                 f'<move x="{round(coords[0][0] * 100)}" '
                 f'y="{round(coords[0][1] * 100)}" />']
        for cx, cy in coords[1:]:
            lines.append(f'<line x="{round(cx * 100)}" '
                         f'y="{round(cy * 100)}" />')
        lines.append('<close />')
        lines.append('</path>')
        lines.append('</background>')
        lines.append('<foreground>')
        lines.append('<fillstroke />')
        lines.append('</foreground>')
        lines.append('</shape>')
        xml = '\n'.join(lines)
        raw_deflated = zlib.compress(xml.encode('utf-8'), 9)[2:-4]
        return base64.b64encode(raw_deflated).decode('ascii')

    def _create_edge_cell(self, elem: Dict[str, Any]) -> str:
        """生成 edge 类型的 mxCell（支持 waypoints 和无路由模式）。"""
        styles = elem.get('styles', {})
        sx, sy = elem['source_point']
        tx, ty = elem['target_point']
        waypoints = elem.get('waypoints', [])

        stroke = expand_color(styles.get('stroke', '#78909c'))
        stroke_width = styles.get('stroke-width', '2').replace('px', '')

        if styles.get('_noRouting'):
            if styles.get('_curved'):
                mx_parts = ['curved=1']
            else:
                mx_parts = []
        else:
            mx_parts = [
                'edgeStyle=orthogonalEdgeStyle',
                'rounded=1',
                'orthogonalLoop=1',
                'jettySize=auto',
                'html=1',
            ]

        mx_parts.append(f'strokeColor={stroke}')
        mx_parts.append(f'strokeWidth={stroke_width}')

        dashed_info = styles.get('_dashed', '')
        if dashed_info:
            mx_parts.append(dashed_info)

        if styles.get('_startArrow'):
            mx_parts.append('startArrow=classic;startFill=1')
        else:
            mx_parts.append('startArrow=none')

        if styles.get('_endArrow') or 'url(' in styles.get('marker-end', ''):
            mx_parts.append('endArrow=classic;endFill=1')
        else:
            mx_parts.append('endArrow=none')

        style_str = ';'.join(mx_parts)
        cell_id = self._get_id()

        wp_xml = ''
        if waypoints:
            wp_lines = ['            <Array as="points">']
            for wx, wy in waypoints:
                wp_lines.append(
                    f'              <mxPoint x="{int(wx)}" y="{int(wy)}" />')
            wp_lines.append('            </Array>')
            wp_xml = '\n' + '\n'.join(wp_lines) + '\n'

        return (
            f'<mxCell id="{cell_id}" value="" '
            f'style="{style_str}" edge="1" parent="1">\n'
            f'          <mxGeometry relative="1" as="geometry">\n'
            f'            <mxPoint x="{int(sx)}" y="{int(sy)}" as="sourcePoint" />\n'
            f'            <mxPoint x="{int(tx)}" y="{int(ty)}" as="targetPoint" />'
            f'{wp_xml}'
            f'\n          </mxGeometry>\n'
            f'        </mxCell>'
        )


# ---------------------------------------------------------------------------
# convert 子命令
# ---------------------------------------------------------------------------

def convert_file(input_path: Path, output_path: Optional[Path] = None,
                 fmt: str = 'drawio.svg', bg: str = 'white',
                 agent: str = DEFAULT_AGENT):
    """将 SVG 文件转换为 draw.io 可编辑格式。"""
    from bs4 import BeautifulSoup

    if output_path is None:
        if fmt == 'drawio':
            output_path = input_path.with_suffix('.drawio')
        else:
            output_path = input_path.with_suffix('.drawio.svg')

    print(f"Converting: {input_path} -> {output_path}")

    svg_content = input_path.read_text(encoding='utf-8')

    parser = SVGParser(input_path, bg=bg)
    elements = parser.parse()
    viewbox = parser.viewbox

    builder = MXGraphBuilder(viewbox, bg=bg, agent=agent)
    mxgraph = builder.build(elements)

    edge_count = sum(1 for e in elements if e.get('type') == 'edge')
    vertex_count = len(elements) - edge_count

    if fmt == 'drawio':
        output_path.write_text(mxgraph, encoding='utf-8')
    else:
        encoded = html.escape(mxgraph)
        idx = svg_content.find('<svg')
        if idx == -1:
            output_path.write_text(svg_content, encoding='utf-8')
        else:
            close = svg_content.find('>', idx)
            result = (svg_content[:close]
                      + f' content="{encoded}"'
                      + svg_content[close:])
            output_path.write_text(result, encoding='utf-8')

    print(f"  Success: {vertex_count} vertices + {edge_count} edges")
    return output_path


# ---------------------------------------------------------------------------
# 语言 → 字体映射
# ---------------------------------------------------------------------------

LANG_FONTS: Dict[str, str] = {
    'en': 'Consolas',
    'cn': 'Microsoft YaHei',
    'ja': 'Noto Sans JP',
    'ko': 'Noto Sans KR',
}

LANG_SVG_FONTS: Dict[str, str] = {
    'en': 'Consolas, monospace',
    'cn': "'Microsoft YaHei', 'PingFang SC', 'Noto Sans SC', sans-serif",
    'ja': "'Noto Sans JP', 'Meiryo', sans-serif",
    'ko': "'Noto Sans KR', 'Malgun Gothic', sans-serif",
}


# ---------------------------------------------------------------------------
# BilingualSyncer — 结构同步 + 翻译模板生成
# ---------------------------------------------------------------------------

class BilingualSyncer:
    """drawio.svg 双语同步工具。

    Phase 1（纯 Python）：同步图形结构（位置、样式、连线），保留目标文本。
    Phase 2（AI 辅助）：[TODO:lang] 标记由 AI 翻译。

    使用场景:
    A) target 存在：结构同步，保留 target 文本，新增元素标 [TODO]
    B) target 不存在：从 source 生成翻译模板，所有文本标 [TODO]
    """

    def __init__(self, target_lang: str = 'cn', threshold: int = 30):
        self.target_lang = target_lang
        self.threshold = threshold / 100  # 百分比 → 比率

    def sync(self, source_path: Path, target_path: Path,
             output_path: Optional[Path] = None) -> Path:
        """根据 target 是否存在，自动选择同步或创建模式。"""
        if output_path is None:
            output_path = target_path

        source_svg = source_path.read_text(encoding='utf-8')
        source_model = self._extract_mxgraph_model(source_svg)
        if not source_model:
            print(f"  错误: 无法从 {source_path} 提取 mxGraphModel")
            sys.exit(1)

        if target_path.exists():
            return self._sync_existing(
                source_svg, source_model, target_path, output_path)
        else:
            return self._create_new(source_svg, source_model, output_path)

    # ------------------------------------------------------------------
    # Phase 1: 结构同步（target 存在）
    # ------------------------------------------------------------------

    def _sync_existing(self, source_svg: str, source_model: str,
                       target_path: Path, output_path: Path) -> Path:
        """同步 source 结构到已有 target，保留 target 文本内容。"""
        target_svg = target_path.read_text(encoding='utf-8')
        target_model = self._extract_mxgraph_model(target_svg)
        if not target_model:
            print(f"  错误: 无法从 {target_path} 提取 mxGraphModel")
            sys.exit(1)

        source_root = ET.fromstring(source_model)
        target_root = ET.fromstring(target_model)

        # 构建 target 文本映射 {cell_id → value}
        target_text: Dict[str, str] = {}
        target_ids: set = set()
        for cell in target_root.iter('mxCell'):
            cid = cell.get('id', '')
            target_ids.add(cid)
            val = cell.get('value', '')
            if cid not in ('0', '1') and val:
                target_text[cid] = val

        # 遍历 source，保留 target 文本 / 标记新增
        source_ids: set = set()
        new_texts: Dict[str, str] = {}
        for cell in source_root.iter('mxCell'):
            cid = cell.get('id', '')
            source_ids.add(cid)
            if cid in ('0', '1'):
                continue
            val = cell.get('value', '')
            if cid in target_text:
                # 已有翻译 → 保留 target 文本
                cell.set('value', target_text[cid])
            elif val:
                # 新增元素 → 标记待翻译
                cell.set('value', f'[TODO:{self.target_lang}] {val}')
                new_texts[cid] = val

        # 相似度检查
        content_source = source_ids - {'0', '1'}
        content_target = target_ids - {'0', '1'}
        matched = content_source & content_target

        similarity = len(matched) / max(len(content_source), 1)
        if similarity < self.threshold:
            print(f"  错误: 结构差异过大 "
                  f"(相似度 {similarity:.0%} < 阈值 {self.threshold:.0%})")
            print(f"    source: {len(content_source)} cells, "
                  f"target: {len(content_target)} cells, "
                  f"matched: {len(matched)}")
            sys.exit(1)

        # 字体替换 + 嵌入 SVG
        merged_xml = ET.tostring(
            source_root, encoding='unicode', xml_declaration=False)
        merged_xml = self._replace_fonts(merged_xml)
        result_svg = self._embed_in_svg(source_svg, merged_xml)
        output_path.write_text(result_svg, encoding='utf-8')

        # 报告
        deleted_ids = content_target - content_source
        print(f"  Synced: {output_path}")
        print(f"    matched: {len(matched)}, "
              f"new: {len(new_texts)}, "
              f"deleted: {len(deleted_ids)}")
        if new_texts:
            print(f"    [TODO:{self.target_lang}] 待翻译:")
            for cid in sorted(new_texts):
                print(f"      [{cid}] {new_texts[cid]}")
        if deleted_ids:
            print(f"    已删除:")
            for cid in sorted(deleted_ids):
                txt = target_text.get(cid, '')
                label = f' {txt}' if txt else ''
                print(f"      [{cid}]{label}")

        return output_path

    # ------------------------------------------------------------------
    # Phase 1b: 翻译模板生成（target 不存在）
    # ------------------------------------------------------------------

    def _create_new(self, source_svg: str, source_model: str,
                    output_path: Path) -> Path:
        """从 source 生成翻译模板，所有文本标 [TODO:lang]。"""
        root = ET.fromstring(source_model)

        text_count = 0
        for cell in root.iter('mxCell'):
            cid = cell.get('id', '')
            if cid in ('0', '1'):
                continue
            val = cell.get('value', '')
            if val:
                cell.set('value', f'[TODO:{self.target_lang}] {val}')
                text_count += 1

        merged_xml = ET.tostring(
            root, encoding='unicode', xml_declaration=False)
        merged_xml = self._replace_fonts(merged_xml)
        result_svg = self._embed_in_svg(source_svg, merged_xml)
        output_path.write_text(result_svg, encoding='utf-8')

        print(f"  Created: {output_path}")
        print(f"    [TODO:{self.target_lang}] 待翻译: {text_count} 条")

        return output_path

    # ------------------------------------------------------------------
    # 内部工具
    # ------------------------------------------------------------------

    @staticmethod
    def _decode_diagram_blob(blob: str) -> Optional[str]:
        """解码 draw.io <diagram> 内的 deflate+base64 压缩内容。

        draw.io 编码流程: XML → URL-encode → deflate → base64
        解码流程: base64 → inflate → URL-decode → XML
        """
        from urllib.parse import unquote
        blob = blob.strip()
        if not blob or blob.startswith('<'):
            return None
        try:
            raw = base64.b64decode(blob)
            inflated = zlib.decompress(raw, -zlib.MAX_WBITS)
            xml_str = unquote(inflated.decode('utf-8'))
            if '<mxGraphModel' in xml_str:
                return xml_str
        except Exception:
            pass
        return None

    @staticmethod
    def _expand_mxfile(mxfile_xml: str) -> str:
        """将 mxfile XML 中压缩的 <diagram> blob 展开为内联 XML。

        draw.io 编辑后保存时，<diagram> 内容变为 deflate+base64。
        本方法将其解码还原为内联 <mxGraphModel> XML，
        使 ElementTree 可直接遍历 mxCell。
        """
        try:
            root = ET.fromstring(mxfile_xml)
        except ET.ParseError:
            return mxfile_xml

        changed = False
        for diagram in root.iter('diagram'):
            blob = (diagram.text or '').strip()
            if not blob or blob.startswith('<'):
                continue
            decoded = BilingualSyncer._decode_diagram_blob(blob)
            if decoded:
                # 将解码后的 mxGraphModel XML 设为 diagram 的子元素
                diagram.text = None
                model_elem = ET.fromstring(decoded)
                diagram.append(model_elem)
                changed = True

        if changed:
            return ET.tostring(root, encoding='unicode', xml_declaration=False)
        return mxfile_xml

    @staticmethod
    def _extract_mxgraph_model(svg_content: str) -> Optional[str]:
        """从 drawio.svg 提取 mxGraphModel XML。

        支持三种编码格式:
        1. HTML 转义的内联 XML（本工具生成）
        2. deflate+base64 压缩的 content 属性
        3. <diagram> 内 deflate+base64 blob（draw.io 编辑保存后）
        """
        match = re.search(r'content="([^"]+)"', svg_content)
        if match:
            encoded = match.group(1)
            if '&lt;' in encoded:
                mxfile = html.unescape(encoded)
            else:
                try:
                    raw = base64.b64decode(encoded)
                    xml_bytes = zlib.decompress(raw, -zlib.MAX_WBITS)
                    mxfile = xml_bytes.decode('utf-8')
                except Exception:
                    mxfile = html.unescape(encoded)
            # 展开 <diagram> 内的压缩 blob
            return BilingualSyncer._expand_mxfile(mxfile)

        for tag in ['<mxfile', '<mxGraphModel']:
            idx = svg_content.find(tag)
            if idx >= 0:
                end_tag = tag.split('<')[1].split()[0]
                end_idx = svg_content.find(f'</{end_tag}>', idx)
                if end_idx >= 0:
                    raw_xml = svg_content[idx:end_idx + len(f'</{end_tag}>')]
                    return BilingualSyncer._expand_mxfile(raw_xml)

        return None

    def _replace_fonts(self, model_xml: str) -> str:
        """将 mxGraphModel 中所有已知语言字体替换为 target 语言字体。"""
        target_font = LANG_FONTS.get(self.target_lang, '')
        if not target_font:
            return model_xml
        for lang, font in LANG_FONTS.items():
            if lang != self.target_lang and font != target_font:
                model_xml = model_xml.replace(
                    f'fontFamily={font}', f'fontFamily={target_font}')
        return model_xml

    def _embed_in_svg(self, source_svg: str, model_xml: str) -> str:
        """将 mxGraphModel 嵌入 SVG，替换 font-family 和 content 属性。"""
        encoded = html.escape(model_xml)
        svg = source_svg

        # 替换 SVG 根元素 font-family
        target_svg_font = LANG_SVG_FONTS.get(self.target_lang)
        if target_svg_font:
            for lang, svg_font in LANG_SVG_FONTS.items():
                if lang != self.target_lang:
                    svg = svg.replace(
                        f"font-family='{svg_font}'",
                        f"font-family='{target_svg_font}'")
                    svg = svg.replace(
                        f'font-family="{svg_font}"',
                        f'font-family="{target_svg_font}"')

        # 替换或插入 content 属性
        if 'content="' in svg:
            svg = re.sub(
                r'content="[^"]*"', f'content="{encoded}"', svg, count=1)
        else:
            idx = svg.find('<svg')
            if idx >= 0:
                close = svg.find('>', idx)
                svg = svg[:close] + f' content="{encoded}"' + svg[close:]

        return svg


# ---------------------------------------------------------------------------
# wrap 子命令 — mxGraph XML 封装
# ---------------------------------------------------------------------------

def wrap_mxgraph(input_path: Path, output_path: Optional[Path] = None,
                 fmt: str = 'drawio.svg', bg: str = 'white',
                 width: int = 800, height: int = 600,
                 agent: str = DEFAULT_AGENT) -> Path:
    """将 mxGraph XML 片段封装为 drawio.svg 或 .drawio 文件。

    输入自适应：
    - 完整 <mxfile> → 直接使用
    - <mxGraphModel> → 包裹 <mxfile>
    - 裸 <mxCell> 片段 → 包裹完整结构
    """
    content = input_path.read_text(encoding='utf-8').strip()

    if output_path is None:
        if fmt == 'drawio':
            output_path = input_path.with_suffix('.drawio')
        else:
            output_path = input_path.with_suffix('.drawio.svg')

    bg_attr = _resolve_bg_color(bg)

    # 自适应输入格式
    if content.startswith('<mxfile'):
        mxfile_xml = content
    elif content.startswith('<mxGraphModel'):
        mxfile_xml = (
            f'<mxfile host="app.diagrams.net" agent="{agent}"'
            ' version="24.7.0" type="device">\n'
            '  <diagram name="Page-1" id="wrapped-diagram">\n'
            f'    {content}\n'
            '  </diagram>\n'
            '</mxfile>'
        )
    elif '<mxCell' in content:
        # 裸 mxCell 片段 → 包裹完整结构
        mxfile_xml = (
            f'<mxfile host="app.diagrams.net" agent="{agent}"'
            ' version="24.7.0" type="device">\n'
            '  <diagram name="Page-1" id="wrapped-diagram">\n'
            f'    <mxGraphModel dx="{width}" dy="{height}" grid="1"'
            f' gridSize="10" guides="1" tooltips="1" connect="1"'
            f' arrows="1" fold="1" page="0" pageScale="1"'
            f' pageWidth="{width}" pageHeight="{height}"'
            f' math="0" shadow="1" background="{bg_attr}">\n'
            '      <root>\n'
            '        <mxCell id="0" />\n'
            '        <mxCell id="1" parent="0" />\n'
            f'        {content}\n'
            '      </root>\n'
            '    </mxGraphModel>\n'
            '  </diagram>\n'
            '</mxfile>'
        )
    else:
        print(f"  错误: 无法识别输入格式: {input_path}")
        sys.exit(1)

    if fmt == 'drawio':
        output_path.write_text(mxfile_xml, encoding='utf-8')
    else:
        # 生成最小 SVG 壳 + content 属性
        encoded = html.escape(mxfile_xml)
        svg = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN"'
            ' "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">\n'
            f'<svg xmlns="http://www.w3.org/2000/svg"'
            f' xmlns:xlink="http://www.w3.org/1999/xlink"'
            f' width="{width}" height="{height}"'
            f' viewBox="0 0 {width} {height}"'
            f' content="{encoded}">\n'
            f'  <rect width="{width}" height="{height}"'
            f' fill="{bg_attr if bg_attr != "none" else "#ffffff"}"'
            f' rx="0" />\n'
            '  <text x="50%" y="50%" text-anchor="middle"'
            ' dominant-baseline="middle"'
            ' font-family="Consolas, monospace" font-size="14"'
            ' fill="#666">'
            'Open in draw.io to edit</text>\n'
            '</svg>\n'
        )
        output_path.write_text(svg, encoding='utf-8')

    print(f"  Wrapped: {input_path} -> {output_path}")
    return output_path


# ---------------------------------------------------------------------------
# CLI — argparse 子命令架构
# ---------------------------------------------------------------------------

_SUBCOMMANDS = {'convert', 'sync', 'wrap'}


def _build_parser() -> argparse.ArgumentParser:
    """构建 CLI 参数解析器。"""
    parser = argparse.ArgumentParser(
        prog='drawio_tool',
        description='draw.io 图表工具：SVG 转换、双语同步、mxGraph XML 封装')

    subparsers = parser.add_subparsers(dest='command')

    # --- convert ---
    p_convert = subparsers.add_parser(
        'convert', help='SVG → drawio 可编辑格式')
    p_convert.add_argument('input', help='输入 SVG 文件路径（支持 glob 通配符）')
    p_convert.add_argument('-o', '--output', help='输出文件路径')
    p_convert.add_argument('-f', '--format',
                           choices=['drawio', 'drawio.svg'],
                           default='drawio.svg',
                           help='输出格式 (默认: drawio.svg)')
    p_convert.add_argument('--bg', default='white',
                           help='背景色: transparent / white / #xxxxxx (默认: white)')
    p_convert.add_argument('--agent', default=DEFAULT_AGENT,
                           help=f'mxfile agent 属性 (默认: {DEFAULT_AGENT})')

    # --- sync ---
    p_sync = subparsers.add_parser(
        'sync', help='双语 drawio.svg 结构同步 / 翻译模板生成')
    p_sync.add_argument('source', help='源文件 (提供结构/布局)')
    p_sync.add_argument('target',
                        help='目标文件 (提供文本；不存在则创建翻译模板)')
    p_sync.add_argument('-o', '--output',
                        help='输出路径 (默认: 覆盖 target)')
    p_sync.add_argument('-l', '--lang', default='cn',
                        help='目标语言: en/cn/ja/ko (默认: cn)')
    p_sync.add_argument('--threshold', type=int, default=30,
                        help='结构相似度阈值 %% (默认: 30)')

    # --- wrap ---
    p_wrap = subparsers.add_parser(
        'wrap', help='mxGraph XML → drawio.svg / .drawio 封装')
    p_wrap.add_argument('input', help='输入 XML 文件路径')
    p_wrap.add_argument('-o', '--output', help='输出文件路径')
    p_wrap.add_argument('-f', '--format',
                        choices=['drawio', 'drawio.svg'],
                        default='drawio.svg',
                        help='输出格式 (默认: drawio.svg)')
    p_wrap.add_argument('--bg', default='white',
                        help='背景色: transparent / white / #xxxxxx (默认: white)')
    p_wrap.add_argument('--width', type=int, default=800,
                        help='画布宽度 (默认: 800)')
    p_wrap.add_argument('--height', type=int, default=600,
                        help='画布高度 (默认: 600)')
    p_wrap.add_argument('--agent', default=DEFAULT_AGENT,
                        help=f'mxfile agent 属性 (默认: {DEFAULT_AGENT})')

    return parser


def main():
    """入口函数。支持子命令和向后兼容模式。

    向后兼容：第一个非 -flag 参数不是子命令名时，自动插入 'convert'。
    """
    if not check_dependencies():
        sys.exit(1)

    # 向后兼容预处理：找到第一个非 -flag 参数
    argv = sys.argv[1:]
    for arg in argv:
        if arg.startswith('-'):
            continue
        # 第一个位置参数不是子命令 → 插入 'convert'
        if arg not in _SUBCOMMANDS:
            argv = ['convert'] + argv
        break

    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == 'convert':
        _cmd_convert(args)
    elif args.command == 'sync':
        _cmd_sync(args)
    elif args.command == 'wrap':
        _cmd_wrap(args)
    else:
        parser.print_help()
        sys.exit(1)


def _cmd_convert(args):
    """处理 convert 子命令。"""
    input_str = args.input
    if '*' in input_str:
        import glob
        for f in glob.glob(input_str):
            if f.endswith('.svg') and not f.endswith('.drawio.svg'):
                convert_file(Path(f), fmt=args.format, bg=args.bg,
                             agent=args.agent)
    else:
        input_path = Path(input_str)
        if not input_path.exists():
            print(f"File not found: {input_str}")
            sys.exit(1)
        output_path = Path(args.output) if args.output else None
        convert_file(input_path, output_path, fmt=args.format, bg=args.bg,
                     agent=args.agent)


def _cmd_sync(args):
    """处理 sync 子命令。"""
    source_path = Path(args.source)
    target_path = Path(args.target)

    if not source_path.exists():
        print(f"File not found: {args.source}")
        sys.exit(1)

    output_path = Path(args.output) if args.output else None
    syncer = BilingualSyncer(
        target_lang=args.lang, threshold=args.threshold)
    syncer.sync(source_path, target_path, output_path)


def _cmd_wrap(args):
    """处理 wrap 子命令。"""
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"File not found: {args.input}")
        sys.exit(1)

    output_path = Path(args.output) if args.output else None
    wrap_mxgraph(
        input_path, output_path,
        fmt=args.format, bg=args.bg,
        width=args.width, height=args.height,
        agent=args.agent)


if __name__ == '__main__':
    main()
