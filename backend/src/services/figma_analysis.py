"""
Service for analyzing Figma node structure and elements
"""
from typing import Dict, Any, List, Tuple

def count_elements_recursive(node: Dict[str, Any]) -> Dict[str, int]:
    """
    Đệ quy đếm các phần tử trong node Figma
    """
    counts = {
        'total': 0,
        'FRAME': 0,
        'GROUP': 0,
        'RECTANGLE': 0,
        'TEXT': 0,
        'VECTOR': 0,
        'ELLIPSE': 0,
        'LINE': 0,
        'INSTANCE': 0,
        'COMPONENT': 0,
        'BOOLEAN_OPERATION': 0,
        'OTHER': 0
    }
    
    def traverse(node: Dict[str, Any]):
        node_type = node.get('type', 'UNKNOWN')
        counts['total'] += 1
        
        if node_type in counts:
            counts[node_type] += 1
        else:
            counts['OTHER'] += 1
        
        # Đệ quy vào children
        if 'children' in node:
            for child in node['children']:
                traverse(child)
    
    traverse(node)
    return counts

def get_node_hierarchy(node: Dict[str, Any], depth: int = 0, max_depth: int = 10, offset_x: float = None, offset_y: float = None) -> List[Dict[str, Any]]:
    """
    Lấy cấu trúc phân cấp của node với bounding boxes đầy đủ
    Normalize tọa độ về gốc (0,0) để match với HTML viewport
    
    Args:
        offset_x, offset_y: Offset để normalize (lần đầu sẽ tự động tính từ root node)
    """
    if depth > max_depth:
        return []
    
    hierarchy = []
    
    # Lấy bounding box
    abs_bbox = node.get('absoluteBoundingBox', {})
    
    # Lần đầu (root node): tính offset để normalize về (0,0)
    if offset_x is None:
        offset_x = abs_bbox.get('x', 0)
    if offset_y is None:
        offset_y = abs_bbox.get('y', 0)
    
    # Lấy thông tin fills/colors
    fills = node.get('fills', [])
    
    # Lấy thông tin strokes (borders)
    strokes = node.get('strokes', [])
    
    # Lấy thông tin text
    characters = node.get('characters', '')
    style = node.get('style', {})
    
    # Effects (shadows, blurs)
    effects = node.get('effects', [])
    
    # Normalize tọa độ về gốc (0,0) giống HTML viewport
    node_info = {
        'id': node.get('id', ''),
        'name': node.get('name', ''),
        'type': node.get('type', ''),
        'depth': depth,
        'visible': node.get('visible', True),
        'bounds': {
            'x': abs_bbox.get('x', 0) - offset_x,  # Normalize
            'y': abs_bbox.get('y', 0) - offset_y,  # Normalize
            'width': abs_bbox.get('width', 0),
            'height': abs_bbox.get('height', 0),
        },
        'fills': fills,
        'strokes': strokes,
        'strokeWeight': node.get('strokeWeight', 0),
        'cornerRadius': node.get('cornerRadius', 0),
        'effects': effects,
        'text': characters,
        'style': {
            'fontFamily': style.get('fontFamily', ''),
            'fontSize': style.get('fontSize', 0),
            'fontWeight': style.get('fontWeight', 0),
            'lineHeight': style.get('lineHeightPx', style.get('lineHeightPercentFontSize', {})),
            'letterSpacing': style.get('letterSpacing', 0),
            'textAlignHorizontal': style.get('textAlignHorizontal', ''),
        },
    }
    
    hierarchy.append(node_info)
    
    # Đệ quy vào children (truyền offset xuống)
    if 'children' in node:
        for child in node['children']:
            hierarchy.extend(get_node_hierarchy(child, depth + 1, max_depth, offset_x, offset_y))
    
    return hierarchy

def analyze_figma_node(node_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Phân tích chi tiết node Figma
    """
    # Lấy node đầu tiên từ response
    nodes = node_data.get('nodes', {})
    if not nodes:
        raise ValueError("No nodes found in response")
    
    # Lấy node đầu tiên (thường là node được request)
    first_node_id = list(nodes.keys())[0]
    node = nodes[first_node_id].get('document', {})
    
    # Đếm các phần tử
    element_counts = count_elements_recursive(node)
    
    # Lấy cấu trúc phân cấp
    hierarchy = get_node_hierarchy(node)
    
    # Thống kê cơ bản
    analysis = {
        'node_id': first_node_id,
        'node_name': node.get('name', ''),
        'node_type': node.get('type', ''),
        'element_counts': element_counts,
        'hierarchy': hierarchy,
        'hierarchy_depth': max([h['depth'] for h in hierarchy]) if hierarchy else 0,
        'total_elements': element_counts['total'],
        'bounds': {
            'x': node.get('absoluteBoundingBox', {}).get('x', 0),
            'y': node.get('absoluteBoundingBox', {}).get('y', 0),
            'width': node.get('absoluteBoundingBox', {}).get('width', 0),
            'height': node.get('absoluteBoundingBox', {}).get('height', 0),
        }
    }
    
    return analysis

def count_html_elements(html: str) -> Dict[str, Any]:
    """
    Đếm các phần tử HTML
    """
    from bs4 import BeautifulSoup
    
    soup = BeautifulSoup(html, 'html.parser')
    
    # Đếm tất cả các tags
    all_tags = soup.find_all(True)
    
    tag_counts = {}
    for tag in all_tags:
        tag_name = tag.name.upper()
        tag_counts[tag_name] = tag_counts.get(tag_name, 0) + 1
    
    # Đếm các loại phần tử phổ biến
    element_types = {
        'total': len(all_tags),
        'DIV': tag_counts.get('DIV', 0),
        'SPAN': tag_counts.get('SPAN', 0),
        'P': tag_counts.get('P', 0),
        'H1': tag_counts.get('H1', 0),
        'H2': tag_counts.get('H2', 0),
        'H3': tag_counts.get('H3', 0),
        'H4': tag_counts.get('H4', 0),
        'H5': tag_counts.get('H5', 0),
        'H6': tag_counts.get('H6', 0),
        'A': tag_counts.get('A', 0),
        'IMG': tag_counts.get('IMG', 0),
        'BUTTON': tag_counts.get('BUTTON', 0),
        'INPUT': tag_counts.get('INPUT', 0),
        'FORM': tag_counts.get('FORM', 0),
        'UL': tag_counts.get('UL', 0),
        'OL': tag_counts.get('OL', 0),
        'LI': tag_counts.get('LI', 0),
        'TABLE': tag_counts.get('TABLE', 0),
        'SVG': tag_counts.get('SVG', 0),
        'OTHER': len([t for t in tag_counts if t not in [
            'DIV', 'SPAN', 'P', 'H1', 'H2', 'H3', 'H4', 'H5', 'H6',
            'A', 'IMG', 'BUTTON', 'INPUT', 'FORM', 'UL', 'OL', 'LI', 'TABLE', 'SVG'
        ]])
    }
    
    return {
        'element_counts': element_types,
        'all_tags': tag_counts,
        'total_elements': len(all_tags)
    }

def compare_element_counts(figma_analysis: Dict[str, Any], html_analysis: Dict[str, Any]) -> Dict[str, Any]:
    """
    So sánh số lượng phần tử giữa Figma và HTML
    """
    figma_total = figma_analysis['total_elements']
    html_total = html_analysis['total_elements']
    
    difference = abs(figma_total - html_total)
    difference_percentage = (difference / max(figma_total, html_total)) * 100 if max(figma_total, html_total) > 0 else 0
    
    # So sánh chi tiết theo loại
    comparison = {
        'figma_total': figma_total,
        'html_total': html_total,
        'difference': difference,
        'difference_percentage': round(difference_percentage, 2),
        'similarity_score': round(100 - difference_percentage, 2),
        'is_similar': difference_percentage < 20,  # Coi là tương đồng nếu chênh lệch < 20%
        'figma_breakdown': figma_analysis['element_counts'],
        'html_breakdown': html_analysis['element_counts'],
        'analysis': {
            'figma_has_more': figma_total > html_total,
            'html_has_more': html_total > figma_total,
            'equal': figma_total == html_total,
        }
    }
    
    # Tạo recommendation
    if difference_percentage < 10:
        comparison['grade'] = 'Excellent'
        comparison['recommendation'] = 'Số lượng phần tử rất tương đồng! HTML implementation khá chính xác.'
    elif difference_percentage < 20:
        comparison['grade'] = 'Good'
        comparison['recommendation'] = 'Số lượng phần tử tương đối tương đồng, có thể cần điều chỉnh nhẹ.'
    elif difference_percentage < 40:
        comparison['grade'] = 'Fair'
        comparison['recommendation'] = 'Có sự chênh lệch đáng kể về số lượng phần tử, cần xem xét lại cấu trúc.'
    else:
        comparison['grade'] = 'Poor'
        comparison['recommendation'] = 'Chênh lệch lớn về số lượng phần tử, HTML implementation cần được xem xét kỹ.'
    
    return comparison
