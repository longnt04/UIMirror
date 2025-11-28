"""
Service for comparing colors between Figma and HTML elements
"""
from typing import Dict, Any, List, Optional, Tuple
import re


def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    """
    Convert hex color to RGB
    """
    hex_color = hex_color.lstrip('#')
    if len(hex_color) == 3:
        hex_color = ''.join([c*2 for c in hex_color])
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def rgb_to_lab(rgb: Tuple[int, int, int]) -> Tuple[float, float, float]:
    """
    Convert RGB to LAB color space for Delta E calculation
    """
    # Normalize RGB to 0-1
    r, g, b = [x / 255.0 for x in rgb]
    
    # Convert to linear RGB
    def to_linear(c):
        if c <= 0.04045:
            return c / 12.92
        return ((c + 0.055) / 1.055) ** 2.4
    
    r, g, b = to_linear(r), to_linear(g), to_linear(b)
    
    # Convert to XYZ
    x = r * 0.4124564 + g * 0.3575761 + b * 0.1804375
    y = r * 0.2126729 + g * 0.7151522 + b * 0.0721750
    z = r * 0.0193339 + g * 0.1191920 + b * 0.9503041
    
    # Normalize by D65 white point
    x /= 0.95047
    y /= 1.00000
    z /= 1.08883
    
    # Convert to LAB
    def f(t):
        if t > 0.008856:
            return t ** (1/3)
        return (903.3 * t + 16) / 116
    
    fx, fy, fz = f(x), f(y), f(z)
    
    L = 116 * fy - 16
    a = 500 * (fx - fy)
    b = 200 * (fy - fz)
    
    return (L, a, b)


def calculate_delta_e(color1: Tuple[int, int, int], color2: Tuple[int, int, int]) -> float:
    """
    Calculate Delta E (CIE76) between two RGB colors
    Delta E < 1: Not perceptible
    Delta E 1-2: Perceptible through close observation
    Delta E 2-10: Perceptible at a glance
    Delta E > 10: Colors are more different than similar
    """
    lab1 = rgb_to_lab(color1)
    lab2 = rgb_to_lab(color2)
    
    delta_e = ((lab1[0] - lab2[0])**2 + (lab1[1] - lab2[1])**2 + (lab1[2] - lab2[2])**2) ** 0.5
    
    return delta_e


def parse_figma_color(fills: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """
    Parse Figma fills to get primary color
    """
    if not fills or len(fills) == 0:
        return None
    
    # Get first visible fill
    for fill in fills:
        if fill.get('visible', True) and fill.get('type') == 'SOLID':
            color = fill.get('color', {})
            r = int(color.get('r', 0) * 255)
            g = int(color.get('g', 0) * 255)
            b = int(color.get('b', 0) * 255)
            a = color.get('a', 1.0)
            
            return {
                'rgb': (r, g, b),
                'hex': f'#{r:02x}{g:02x}{b:02x}',
                'alpha': a
            }
    
    return None


def parse_html_color(color_string: str) -> Optional[Dict[str, Any]]:
    """
    Parse HTML color (hex, rgb, rgba, named colors)
    """
    if not color_string or color_string in ['transparent', 'none', '']:
        return None
    
    # Handle hex colors
    if color_string.startswith('#'):
        try:
            rgb = hex_to_rgb(color_string)
            return {
                'rgb': rgb,
                'hex': color_string,
                'alpha': 1.0
            }
        except:
            return None
    
    # Handle rgb/rgba
    rgb_match = re.match(r'rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([0-9.]+))?\)', color_string)
    if rgb_match:
        r, g, b = int(rgb_match.group(1)), int(rgb_match.group(2)), int(rgb_match.group(3))
        a = float(rgb_match.group(4)) if rgb_match.group(4) else 1.0
        return {
            'rgb': (r, g, b),
            'hex': f'#{r:02x}{g:02x}{b:02x}',
            'alpha': a
        }
    
    # Named colors (basic set)
    named_colors = {
        'white': (255, 255, 255),
        'black': (0, 0, 0),
        'red': (255, 0, 0),
        'green': (0, 128, 0),
        'blue': (0, 0, 255),
        'yellow': (255, 255, 0),
        'cyan': (0, 255, 255),
        'magenta': (255, 0, 255),
        'gray': (128, 128, 128),
        'grey': (128, 128, 128),
    }
    
    if color_string.lower() in named_colors:
        rgb = named_colors[color_string.lower()]
        return {
            'rgb': rgb,
            'hex': f'#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}',
            'alpha': 1.0
        }
    
    return None


def compare_colors(figma_color: Optional[Dict], html_color: Optional[Dict]) -> Dict[str, Any]:
    """
    Compare two colors and return similarity metrics
    """
    # Both empty
    if not figma_color and not html_color:
        return {
            'match': True,
            'delta_e': 0,
            'score': 1.0,
            'description': 'Cả hai đều không có màu',
            'severity': 'none'
        }
    
    # One missing
    if not figma_color:
        return {
            'match': False,
            'figma_color': None,
            'html_color': html_color,
            'delta_e': None,
            'score': 0.0,
            'description': 'HTML có màu nhưng Figma không có',
            'severity': 'low'
        }
    
    if not html_color:
        return {
            'match': False,
            'figma_color': figma_color,
            'html_color': None,
            'delta_e': None,
            'score': 0.0,
            'description': 'Figma có màu nhưng HTML không có',
            'severity': 'high'
        }
    
    # Both have colors - calculate Delta E
    delta_e = calculate_delta_e(figma_color['rgb'], html_color['rgb'])
    
    # Score based on Delta E
    if delta_e < 1:
        score = 1.0
        severity = 'none'
        description = 'Màu khớp hoàn hảo (không phân biệt được)'
    elif delta_e < 2:
        score = 0.95
        severity = 'none'
        description = 'Màu gần như giống hệt (chỉ thấy khi quan sát kỹ)'
    elif delta_e < 5:
        score = 0.85
        severity = 'low'
        description = 'Màu hơi khác biệt (nhìn thấy được)'
    elif delta_e < 10:
        score = 0.6
        severity = 'medium'
        description = 'Màu khác biệt rõ ràng'
    else:
        score = 0.3
        severity = 'high'
        description = 'Màu hoàn toàn khác nhau'
    
    return {
        'match': delta_e < 2,
        'figma_color': figma_color,
        'html_color': html_color,
        'delta_e': delta_e,
        'score': score,
        'description': description,
        'severity': severity
    }


def analyze_element_colors(figma_elem: Dict[str, Any], html_elem: Dict[str, Any]) -> Dict[str, Any]:
    """
    Analyze all color properties of an element
    """
    results = {}
    
    # Background/Fill color
    figma_fill = parse_figma_color(figma_elem.get('fills', []))
    html_bg = parse_html_color(html_elem.get('styles', {}).get('backgroundColor', ''))
    results['background'] = compare_colors(figma_fill, html_bg)
    
    # Text color (if element has text)
    figma_text_color = None
    if figma_elem.get('type') == 'TEXT' and figma_elem.get('fills'):
        figma_text_color = parse_figma_color(figma_elem.get('fills', []))
    
    html_text_color = parse_html_color(html_elem.get('styles', {}).get('color', ''))
    
    if figma_text_color or html_text_color:
        results['text_color'] = compare_colors(figma_text_color, html_text_color)
    
    # Border color
    figma_strokes = figma_elem.get('strokes', [])
    figma_border_color = parse_figma_color(figma_strokes) if figma_strokes else None
    html_border_color = parse_html_color(html_elem.get('styles', {}).get('borderColor', ''))
    
    if figma_border_color or html_border_color:
        results['border'] = compare_colors(figma_border_color, html_border_color)
    
    # Calculate overall color score
    scores = [result['score'] for result in results.values()]
    overall_score = sum(scores) / len(scores) if scores else 1.0
    
    # Find issues
    issues = []
    for prop, result in results.items():
        if result['severity'] in ['medium', 'high']:
            issues.append({
                'property': prop,
                'severity': result['severity'],
                'description': result['description'],
                'figma': result.get('figma_color', {}).get('hex', 'None'),
                'html': result.get('html_color', {}).get('hex', 'None'),
                'delta_e': result.get('delta_e')
            })
    
    return {
        'details': results,
        'overall_score': overall_score,
        'issues': issues,
        'has_issues': len(issues) > 0
    }
