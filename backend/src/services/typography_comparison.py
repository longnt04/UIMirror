"""
Service for comparing typography between Figma and HTML elements
"""
from typing import Dict, Any, List, Optional


def parse_font_weight(weight: Any) -> int:
    """
    Parse font weight to numeric value
    """
    if isinstance(weight, int):
        return weight
    
    if isinstance(weight, str):
        weight_map = {
            'thin': 100,
            'extralight': 200,
            'light': 300,
            'normal': 400,
            'regular': 400,
            'medium': 500,
            'semibold': 600,
            'bold': 700,
            'extrabold': 800,
            'black': 900,
        }
        return weight_map.get(weight.lower(), 400)
    
    return 400


def compare_font_family(figma_family: str, html_family: str) -> Dict[str, Any]:
    """
    Compare font families
    """
    if not figma_family or not html_family:
        if not figma_family and not html_family:
            return {'match': True, 'score': 1.0, 'severity': 'none'}
        return {
            'match': False,
            'score': 0.0,
            'severity': 'high',
            'description': 'Thiếu font family'
        }
    
    # Normalize
    figma_norm = figma_family.lower().strip().replace('"', '').replace("'", '')
    html_norm = html_family.lower().strip().replace('"', '').replace("'", '')
    
    # Extract first font from HTML font stack
    html_first = html_norm.split(',')[0].strip()
    
    # Exact match
    if figma_norm == html_first or figma_norm in html_norm:
        return {
            'match': True,
            'score': 1.0,
            'severity': 'none',
            'description': 'Font family khớp'
        }
    
    # Generic family match (sans-serif, serif, monospace)
    generic_families = ['sans-serif', 'serif', 'monospace', 'cursive', 'fantasy']
    figma_generic = None
    html_generic = None
    
    for generic in generic_families:
        if generic in figma_norm:
            figma_generic = generic
        if generic in html_norm:
            html_generic = generic
    
    if figma_generic and html_generic and figma_generic == html_generic:
        return {
            'match': False,
            'score': 0.7,
            'severity': 'low',
            'description': f'Font family khác nhau nhưng cùng loại {figma_generic}'
        }
    
    return {
        'match': False,
        'score': 0.3,
        'severity': 'high',
        'description': 'Font family hoàn toàn khác',
        'figma': figma_family,
        'html': html_first
    }


def compare_font_size(figma_size: float, html_size: float) -> Dict[str, Any]:
    """
    Compare font sizes
    """
    if not figma_size or not html_size:
        return {
            'match': False,
            'score': 0.0,
            'severity': 'high',
            'description': 'Thiếu font size'
        }
    
    # Calculate difference percentage
    diff = abs(figma_size - html_size)
    diff_percent = (diff / figma_size) * 100 if figma_size > 0 else 100
    
    if diff_percent < 5:
        return {
            'match': True,
            'score': 1.0,
            'severity': 'none',
            'description': 'Font size khớp',
            'diff': diff,
            'diff_percent': diff_percent
        }
    elif diff_percent < 10:
        return {
            'match': False,
            'score': 0.8,
            'severity': 'low',
            'description': f'Font size hơi khác (±{diff_percent:.1f}%)',
            'diff': diff,
            'diff_percent': diff_percent
        }
    elif diff_percent < 20:
        return {
            'match': False,
            'score': 0.6,
            'severity': 'medium',
            'description': f'Font size khác biệt ({diff_percent:.1f}%)',
            'diff': diff,
            'diff_percent': diff_percent
        }
    else:
        return {
            'match': False,
            'score': 0.3,
            'severity': 'high',
            'description': f'Font size hoàn toàn khác ({diff_percent:.1f}%)',
            'diff': diff,
            'diff_percent': diff_percent
        }


def compare_font_weight(figma_weight: Any, html_weight: Any) -> Dict[str, Any]:
    """
    Compare font weights
    """
    figma_numeric = parse_font_weight(figma_weight)
    html_numeric = parse_font_weight(html_weight)
    
    diff = abs(figma_numeric - html_numeric)
    
    if diff == 0:
        return {
            'match': True,
            'score': 1.0,
            'severity': 'none',
            'description': 'Font weight khớp'
        }
    elif diff <= 100:
        return {
            'match': False,
            'score': 0.8,
            'severity': 'low',
            'description': f'Font weight hơi khác ({figma_numeric} vs {html_numeric})'
        }
    elif diff <= 200:
        return {
            'match': False,
            'score': 0.6,
            'severity': 'medium',
            'description': f'Font weight khác biệt ({figma_numeric} vs {html_numeric})'
        }
    else:
        return {
            'match': False,
            'score': 0.3,
            'severity': 'high',
            'description': f'Font weight hoàn toàn khác ({figma_numeric} vs {html_numeric})'
        }


def compare_line_height(figma_line_height: Any, html_line_height: Any, font_size: float) -> Dict[str, Any]:
    """
    Compare line heights
    """
    # Convert to numeric values
    figma_numeric = None
    html_numeric = None
    
    # Figma line height
    if isinstance(figma_line_height, dict):
        if figma_line_height.get('unit') == 'PIXELS':
            figma_numeric = figma_line_height.get('value', 0)
        elif figma_line_height.get('unit') == 'PERCENT':
            figma_numeric = (figma_line_height.get('value', 100) / 100) * font_size
    elif isinstance(figma_line_height, (int, float)):
        figma_numeric = figma_line_height
    
    # HTML line height
    if isinstance(html_line_height, str):
        if html_line_height.endswith('px'):
            html_numeric = float(html_line_height.replace('px', ''))
        elif html_line_height == 'normal':
            html_numeric = font_size * 1.2  # Default normal is ~1.2
        else:
            try:
                # Unitless line-height (multiplier)
                html_numeric = float(html_line_height) * font_size
            except:
                pass
    elif isinstance(html_line_height, (int, float)):
        html_numeric = html_line_height
    
    if not figma_numeric or not html_numeric:
        return {
            'match': True,
            'score': 1.0,
            'severity': 'none',
            'description': 'Line height không so sánh được'
        }
    
    # Calculate difference
    diff = abs(figma_numeric - html_numeric)
    diff_percent = (diff / figma_numeric) * 100 if figma_numeric > 0 else 0
    
    if diff_percent < 10:
        return {
            'match': True,
            'score': 1.0,
            'severity': 'none',
            'description': 'Line height khớp'
        }
    elif diff_percent < 20:
        return {
            'match': False,
            'score': 0.7,
            'severity': 'low',
            'description': f'Line height hơi khác (±{diff_percent:.1f}%)'
        }
    else:
        return {
            'match': False,
            'score': 0.4,
            'severity': 'medium',
            'description': f'Line height khác biệt ({diff_percent:.1f}%)'
        }


def analyze_element_typography(figma_elem: Dict[str, Any], html_elem: Dict[str, Any]) -> Dict[str, Any]:
    """
    Analyze typography properties of an element
    """
    # Skip if not text element
    if figma_elem.get('type') != 'TEXT':
        return {
            'applicable': False,
            'overall_score': 1.0,
            'issues': []
        }
    
    results = {}
    
    # Get Figma style
    figma_style = figma_elem.get('style', {})
    html_styles = html_elem.get('styles', {})
    
    # Font family
    figma_family = figma_style.get('fontFamily', '')
    html_family = html_styles.get('fontFamily', '')
    results['font_family'] = compare_font_family(figma_family, html_family)
    
    # Font size
    figma_size = figma_style.get('fontSize', 0)
    html_size_str = html_styles.get('fontSize', '0px')
    html_size = float(html_size_str.replace('px', '')) if isinstance(html_size_str, str) else html_size_str
    results['font_size'] = compare_font_size(figma_size, html_size)
    
    # Font weight
    figma_weight = figma_style.get('fontWeight', 400)
    html_weight = html_styles.get('fontWeight', '400')
    results['font_weight'] = compare_font_weight(figma_weight, html_weight)
    
    # Line height
    figma_line_height = figma_style.get('lineHeight', {})
    html_line_height = html_styles.get('lineHeight', 'normal')
    results['line_height'] = compare_line_height(figma_line_height, html_line_height, figma_size)
    
    # Calculate overall score
    scores = [result['score'] for result in results.values()]
    overall_score = sum(scores) / len(scores) if scores else 1.0
    
    # Find issues
    issues = []
    for prop, result in results.items():
        if result['severity'] in ['medium', 'high']:
            issues.append({
                'property': prop,
                'severity': result['severity'],
                'description': result['description']
            })
    
    return {
        'applicable': True,
        'details': results,
        'overall_score': overall_score,
        'issues': issues,
        'has_issues': len(issues) > 0
    }
