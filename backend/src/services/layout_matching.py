"""
Service for matching and comparing layout between Figma and HTML elements
"""
from typing import Dict, Any, List, Tuple, Optional
import numpy as np
from Levenshtein import distance as levenshtein_distance

def calculate_iou(box1: Dict[str, float], box2: Dict[str, float]) -> float:
    """
    Tính Intersection over Union (IoU) giữa 2 bounding boxes
    
    Args:
        box1, box2: Dict với keys: x, y, width, height
    
    Returns:
        IoU score (0 to 1)
    """
    # Convert to (x1, y1, x2, y2) format
    box1_x1 = box1['x']
    box1_y1 = box1['y']
    box1_x2 = box1['x'] + box1['width']
    box1_y2 = box1['y'] + box1['height']
    
    box2_x1 = box2['x']
    box2_y1 = box2['y']
    box2_x2 = box2['x'] + box2['width']
    box2_y2 = box2['y'] + box2['height']
    
    # Tính intersection
    inter_x1 = max(box1_x1, box2_x1)
    inter_y1 = max(box1_y1, box2_y1)
    inter_x2 = min(box1_x2, box2_x2)
    inter_y2 = min(box1_y2, box2_y2)
    
    inter_width = max(0, inter_x2 - inter_x1)
    inter_height = max(0, inter_y2 - inter_y1)
    intersection = inter_width * inter_height
    
    # Tính union
    box1_area = box1['width'] * box1['height']
    box2_area = box2['width'] * box2['height']
    union = box1_area + box2_area - intersection
    
    # Tránh chia cho 0
    if union == 0:
        return 0.0
    
    iou = intersection / union
    return iou


def calculate_centroid_distance(box1: Dict[str, float], box2: Dict[str, float]) -> float:
    """
    Tính khoảng cách Euclidean giữa 2 centroids
    """
    c1_x = box1['x'] + box1['width'] / 2
    c1_y = box1['y'] + box1['height'] / 2
    
    c2_x = box2['x'] + box2['width'] / 2
    c2_y = box2['y'] + box2['height'] / 2
    
    distance = np.sqrt((c1_x - c2_x)**2 + (c1_y - c2_y)**2)
    return distance


def calculate_size_similarity(box1: Dict[str, float], box2: Dict[str, float]) -> Dict[str, float]:
    """
    Tính tỷ lệ kích thước giữa 2 boxes
    """
    if box1['width'] == 0 or box1['height'] == 0:
        return {'width_ratio': 0, 'height_ratio': 0, 'area_ratio': 0}
    
    width_ratio = box2['width'] / box1['width']
    height_ratio = box2['height'] / box1['height']
    
    area1 = box1['width'] * box1['height']
    area2 = box2['width'] * box2['height']
    area_ratio = area2 / area1 if area1 > 0 else 0
    
    return {
        'width_ratio': width_ratio,
        'height_ratio': height_ratio,
        'area_ratio': area_ratio
    }


def calculate_text_similarity(text1: str, text2: str) -> Dict[str, Any]:
    """
    Tính độ tương đồng text sử dụng Levenshtein distance
    """
    # Normalize text
    t1 = text1.strip().lower()
    t2 = text2.strip().lower()
    
    if not t1 and not t2:
        return {
            'exact_match': True,
            'similarity': 1.0,
            'levenshtein_distance': 0,
            'normalized_distance': 0.0
        }
    
    if not t1 or not t2:
        return {
            'exact_match': False,
            'similarity': 0.0,
            'levenshtein_distance': max(len(t1), len(t2)),
            'normalized_distance': 1.0
        }
    
    lev_dist = levenshtein_distance(t1, t2)
    max_len = max(len(t1), len(t2))
    normalized_dist = lev_dist / max_len if max_len > 0 else 0
    similarity = 1 - normalized_dist
    
    return {
        'exact_match': t1 == t2,
        'similarity': similarity,
        'levenshtein_distance': lev_dist,
        'normalized_distance': normalized_dist
    }


def match_element_type(figma_type: str, html_tag: str) -> float:
    """
    Tính điểm khớp giữa Figma element type và HTML tag
    Returns score từ 0 to 1
    """
    # Mapping rules
    type_mappings = {
        'TEXT': ['p', 'span', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'label', 'a'],
        'RECTANGLE': ['div', 'section', 'article', 'aside', 'main', 'header', 'footer'],
        'FRAME': ['div', 'section', 'article', 'main'],
        'IMAGE': ['img', 'figure'],
        'VECTOR': ['svg', 'path', 'i'],
        'ELLIPSE': ['svg', 'circle', 'div'],
        'LINE': ['hr', 'div'],
        'INSTANCE': ['div', 'section'],
        'COMPONENT': ['div', 'section'],
        'GROUP': ['div'],
    }
    
    figma_type_upper = figma_type.upper()
    html_tag_lower = html_tag.lower()
    
    if figma_type_upper in type_mappings:
        if html_tag_lower in type_mappings[figma_type_upper]:
            return 1.0
        else:
            return 0.3  # Partial match
    
    return 0.5  # Unknown type


def calculate_matching_score(figma_elem: Dict[str, Any], html_elem: Dict[str, Any]) -> Dict[str, Any]:
    """
    Tính tổng hợp điểm khớp giữa 1 phần tử Figma và 1 phần tử HTML
    
    Returns:
        Dict chứa các metrics và overall score
    """
    # IoU score (weight: 0.4)
    iou = calculate_iou(figma_elem['bounds'], html_elem['bounds'])
    
    # Position distance (weight: 0.2)
    centroid_dist = calculate_centroid_distance(figma_elem['bounds'], html_elem['bounds'])
    # Normalize distance (càng gần = điểm càng cao)
    max_distance = 1000  # px
    position_score = max(0, 1 - (centroid_dist / max_distance))
    
    # Size similarity (weight: 0.15)
    size_sim = calculate_size_similarity(figma_elem['bounds'], html_elem['bounds'])
    # Average của width, height ratio (gần 1 = tốt)
    avg_size_ratio = (size_sim['width_ratio'] + size_sim['height_ratio']) / 2
    size_score = 1 - min(1, abs(1 - avg_size_ratio))
    
    # Type matching (weight: 0.15)
    type_score = match_element_type(figma_elem['type'], html_elem['tagName'])
    
    # Text similarity (weight: 0.1) - chỉ áp dụng nếu cả 2 đều có text
    figma_text = figma_elem.get('text', '')
    html_text = html_elem.get('text', '')
    text_sim = calculate_text_similarity(figma_text, html_text)
    text_score = text_sim['similarity'] if figma_text or html_text else 1.0
    
    # Tính overall score (weighted sum)
    overall_score = (
        0.4 * iou +
        0.2 * position_score +
        0.15 * size_score +
        0.15 * type_score +
        0.1 * text_score
    )
    
    return {
        'overall_score': overall_score,
        'iou': iou,
        'centroid_distance': centroid_dist,
        'position_score': position_score,
        'size_ratios': size_sim,
        'size_score': size_score,
        'type_score': type_score,
        'text_similarity': text_sim,
        'text_score': text_score
    }


def match_elements(figma_elements: List[Dict[str, Any]], html_elements: List[Dict[str, Any]], threshold: float = 0.5) -> List[Dict[str, Any]]:
    """
    Ghép các phần tử Figma với HTML elements sử dụng thuật toán greedy matching
    
    Args:
        figma_elements: List of Figma elements với bounds
        html_elements: List of HTML elements với bounds
        threshold: Ngưỡng score tối thiểu để coi là match
    
    Returns:
        List of matches: [
            {
                'figma_element': {...},
                'html_element': {...},
                'scores': {...},
                'status': 'matched' | 'figma_missing' | 'html_extra'
            }
        ]
    """
    matches = []
    matched_html_indices = set()
    matched_figma_indices = set()
    
    # Tính score matrix
    score_matrix = []
    for i, figma_elem in enumerate(figma_elements):
        for j, html_elem in enumerate(html_elements):
            scores = calculate_matching_score(figma_elem, html_elem)
            score_matrix.append({
                'figma_idx': i,
                'html_idx': j,
                'scores': scores,
                'overall_score': scores['overall_score']
            })
    
    # Sort by overall score (descending)
    score_matrix.sort(key=lambda x: x['overall_score'], reverse=True)
    
    # Greedy matching
    for entry in score_matrix:
        figma_idx = entry['figma_idx']
        html_idx = entry['html_idx']
        
        # Bỏ qua nếu đã match
        if figma_idx in matched_figma_indices or html_idx in matched_html_indices:
            continue
        
        # Chỉ match nếu vượt ngưỡng
        if entry['overall_score'] >= threshold:
            matches.append({
                'figma_element': figma_elements[figma_idx],
                'html_element': html_elements[html_idx],
                'scores': entry['scores'],
                'status': 'matched'
            })
            matched_figma_indices.add(figma_idx)
            matched_html_indices.add(html_idx)
    
    # Thêm unmatched Figma elements
    for i, figma_elem in enumerate(figma_elements):
        if i not in matched_figma_indices:
            matches.append({
                'figma_element': figma_elem,
                'html_element': None,
                'scores': None,
                'status': 'figma_missing_in_html'
            })
    
    # Thêm extra HTML elements
    for j, html_elem in enumerate(html_elements):
        if j not in matched_html_indices:
            matches.append({
                'figma_element': None,
                'html_element': html_elem,
                'scores': None,
                'status': 'html_extra'
            })
    
    return matches


def calculate_layout_metrics(matches: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Tính các metrics tổng hợp từ kết quả matching
    """
    total_figma = sum(1 for m in matches if m['figma_element'] is not None)
    total_html = sum(1 for m in matches if m['html_element'] is not None)
    matched_count = sum(1 for m in matches if m['status'] == 'matched')
    missing_in_html = sum(1 for m in matches if m['status'] == 'figma_missing_in_html')
    extra_in_html = sum(1 for m in matches if m['status'] == 'html_extra')
    
    # Tính average scores cho matched elements
    matched_elements = [m for m in matches if m['status'] == 'matched']
    
    if matched_elements:
        avg_iou = np.mean([m['scores']['iou'] for m in matched_elements])
        avg_position_score = np.mean([m['scores']['position_score'] for m in matched_elements])
        avg_size_score = np.mean([m['scores']['size_score'] for m in matched_elements])
        avg_type_score = np.mean([m['scores']['type_score'] for m in matched_elements])
        avg_text_score = np.mean([m['scores']['text_score'] for m in matched_elements])
        avg_overall_score = np.mean([m['scores']['overall_score'] for m in matched_elements])
    else:
        avg_iou = avg_position_score = avg_size_score = avg_type_score = avg_text_score = avg_overall_score = 0
    
    # Tính precision & recall
    precision = matched_count / total_html if total_html > 0 else 0
    recall = matched_count / total_figma if total_figma > 0 else 0
    f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
    
    # Grade
    if avg_overall_score >= 0.8:
        grade = "Excellent"
        recommendation = "Layout implementation rất chính xác! Hầu hết các phần tử được đặt đúng vị trí và kích thước."
    elif avg_overall_score >= 0.65:
        grade = "Good"
        recommendation = "Layout implementation tốt. Một số phần tử có thể cần điều chỉnh nhẹ về vị trí hoặc kích thước."
    elif avg_overall_score >= 0.5:
        grade = "Fair"
        recommendation = "Layout cần cải thiện. Có khá nhiều phần tử chưa khớp về vị trí hoặc kích thước."
    else:
        grade = "Poor"
        recommendation = "Layout có nhiều vấn đề. Cần xem xét lại cấu trúc và positioning."
    
    return {
        'total_figma_elements': total_figma,
        'total_html_elements': total_html,
        'matched_count': matched_count,
        'missing_in_html': missing_in_html,
        'extra_in_html': extra_in_html,
        'precision': precision,
        'recall': recall,
        'f1_score': f1_score,
        'average_iou': avg_iou,
        'average_position_score': avg_position_score,
        'average_size_score': avg_size_score,
        'average_type_score': avg_type_score,
        'average_text_score': avg_text_score,
        'average_overall_score': avg_overall_score,
        'grade': grade,
        'recommendation': recommendation
    }
