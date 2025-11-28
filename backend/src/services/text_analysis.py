"""
Service for analyzing text content differences between Figma and HTML
"""
from typing import Dict, Any, List, Optional
from Levenshtein import distance as levenshtein_distance
import re


def normalize_text(text: str) -> str:
    """
    Chuẩn hóa text để so sánh
    """
    if not text:
        return ""
    
    # Lowercase
    text = text.lower()
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text


def categorize_text_difference(figma_text: str, html_text: str) -> Dict[str, Any]:
    """
    Phân loại sự khác biệt giữa 2 đoạn văn bản
    """
    figma_norm = normalize_text(figma_text)
    html_norm = normalize_text(html_text)
    
    # Case 1: Cả 2 đều rỗng
    if not figma_norm and not html_norm:
        return {
            'category': 'both_empty',
            'severity': 'none',
            'description': 'Cả 2 đều không có văn bản'
        }
    
    # Case 2: Figma có text, HTML rỗng
    if figma_norm and not html_norm:
        return {
            'category': 'html_missing_text',
            'severity': 'high',
            'description': f'Thiếu văn bản: "{figma_text}"',
            'expected': figma_text,
            'actual': ''
        }
    
    # Case 3: HTML có text, Figma rỗng (element thừa hoặc text động)
    if not figma_norm and html_norm:
        return {
            'category': 'html_extra_text',
            'severity': 'low',
            'description': f'HTML có thêm văn bản: "{html_text}"',
            'expected': '',
            'actual': html_text
        }
    
    # Case 4: Exact match
    if figma_norm == html_norm:
        return {
            'category': 'exact_match',
            'severity': 'none',
            'description': 'Văn bản khớp hoàn toàn'
        }
    
    # Case 5: Khác biệt
    lev_dist = levenshtein_distance(figma_norm, html_norm)
    max_len = max(len(figma_norm), len(html_norm))
    similarity = 1 - (lev_dist / max_len) if max_len > 0 else 0
    
    # Phân loại severity
    if similarity >= 0.8:
        severity = 'low'
        desc_prefix = 'Văn bản gần giống'
    elif similarity >= 0.5:
        severity = 'medium'
        desc_prefix = 'Văn bản khác biệt đáng kể'
    else:
        severity = 'high'
        desc_prefix = 'Văn bản hoàn toàn khác'
    
    return {
        'category': 'text_mismatch',
        'severity': severity,
        'similarity': similarity,
        'description': f'{desc_prefix} (độ tương đồng: {similarity*100:.0f}%)',
        'expected': figma_text,
        'actual': html_text,
        'levenshtein_distance': lev_dist
    }


def analyze_text_issues(matches: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Phân tích các vấn đề về văn bản từ kết quả matching
    
    Args:
        matches: List of matched pairs from layout_matching
    
    Returns:
        Dict chứa phân tích chi tiết về text issues
    """
    text_issues = []
    
    for match in matches:
        status = match['status']
        
        # Chỉ phân tích matched elements
        if status == 'matched':
            figma_elem = match['figma_element']
            html_elem = match['html_element']
            
            figma_text = figma_elem.get('text', '')
            html_text = html_elem.get('text', '')
            
            # Phân loại sự khác biệt
            diff = categorize_text_difference(figma_text, html_text)
            
            # Chỉ thêm vào issues nếu có vấn đề
            if diff['severity'] != 'none':
                text_issues.append({
                    'figma_element': {
                        'id': figma_elem.get('id'),
                        'name': figma_elem.get('name', 'Unknown'),
                        'type': figma_elem.get('type'),
                        'text': figma_text
                    },
                    'html_element': {
                        'tagName': html_elem.get('tagName'),
                        'id': html_elem.get('id', ''),
                        'className': html_elem.get('className', ''),
                        'text': html_text,
                        'bounds': html_elem.get('bounds', {})  # Thêm bounds để crop screenshot
                    },
                    'difference': diff,
                    'layout_score': match['scores']['overall_score'] if match.get('scores') else 0
                })
    

    severity_order = {'high': 0, 'medium': 1, 'low': 2}
    text_issues.sort(key=lambda x: (
        severity_order.get(x['difference']['severity'], 3),
        -x['layout_score'] 
    ))
    
    total_issues = len(text_issues)
    high_severity = sum(1 for issue in text_issues if issue['difference']['severity'] == 'high')
    medium_severity = sum(1 for issue in text_issues if issue['difference']['severity'] == 'medium')
    low_severity = sum(1 for issue in text_issues if issue['difference']['severity'] == 'low')
    
    # Tính overall text accuracy
    total_matched = len([m for m in matches if m['status'] == 'matched'])
    if total_matched > 0:
        text_accuracy = 1 - (total_issues / total_matched)
    else:
        text_accuracy = 0
    
    return {
        'text_issues': text_issues, 
        'total_issues': total_issues,
        'high_severity_count': high_severity,
        'medium_severity_count': medium_severity,
        'low_severity_count': low_severity,
        'text_accuracy': text_accuracy,
        'text_accuracy_percentage': text_accuracy * 100
    }


def generate_comprehensive_summary(
    layout_metrics: Dict[str, Any],
    text_analysis: Dict[str, Any],
    matches: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Tạo báo cáo tổng hợp dễ hiểu cho người dùng
    
    Args:
        layout_metrics: Kết quả từ calculate_layout_metrics()
        text_analysis: Kết quả từ analyze_text_issues()
        matches: List of all matches
    
    Returns:
        Comprehensive summary với đánh giá tổng quan và gợi ý cụ thể
    """
    # Tính điểm tổng hợp (layout 70% + text 30%)
    layout_score = layout_metrics.get('average_overall_score', 0)
    text_score = text_analysis.get('text_accuracy', 0)
    overall_score = 0.7 * layout_score + 0.3 * text_score
    
    # Đánh giá tổng quan
    if overall_score >= 0.85:
        overall_grade = "Xuất sắc"
        overall_color = "green"
        overall_message = "Code HTML của bạn khớp rất tốt với thiết kế Figma!"
    elif overall_score >= 0.70:
        overall_grade = "Tốt"
        overall_color = "blue"
        overall_message = "Code HTML khớp tốt với thiết kế, chỉ cần điều chỉnh nhỏ."
    elif overall_score >= 0.55:
        overall_grade = "Trung bình"
        overall_color = "yellow"
        overall_message = "Code HTML cần cải thiện về layout và nội dung."
    else:
        overall_grade = "Cần cải thiện"
        overall_color = "red"
        overall_message = "Code HTML có nhiều điểm khác biệt với thiết kế Figma."
    
    # Tạo danh sách issues ưu tiên
    priority_issues = []
    
    # 1. Layout issues (missing/extra elements)
    missing_count = layout_metrics.get('missing_in_html', 0)
    extra_count = layout_metrics.get('extra_in_html', 0)
    
    if missing_count > 0:
        priority_issues.append({
            'type': 'layout',
            'severity': 'high',
            'title': f'Thiếu {missing_count} phần tử thiết kế',
            'description': f'Có {missing_count} phần tử trong Figma chưa được implement trong HTML.',
            'suggestion': 'Kiểm tra lại các phần tử bị thiếu và thêm vào code HTML.'
        })
    
    if extra_count > 0:
        priority_issues.append({
            'type': 'layout',
            'severity': 'low',
            'title': f'Thừa {extra_count} phần tử HTML',
            'description': f'Có {extra_count} phần tử HTML không có trong thiết kế Figma.',
            'suggestion': 'Xem xét loại bỏ các phần tử thừa hoặc kiểm tra xem có phải phần tử động không.'
        })
    
    # 2. Text issues
    high_text_issues = text_analysis.get('high_severity_count', 0)
    medium_text_issues = text_analysis.get('medium_severity_count', 0)
    
    if high_text_issues > 0:
        priority_issues.append({
            'type': 'text',
            'severity': 'high',
            'title': f'{high_text_issues} vấn đề văn bản nghiêm trọng',
            'description': 'Có văn bản bị thiếu hoặc hoàn toàn khác với thiết kế.',
            'suggestion': 'Kiểm tra và sửa lại nội dung văn bản cho khớp với Figma.'
        })
    
    if medium_text_issues > 0:
        priority_issues.append({
            'type': 'text',
            'severity': 'medium',
            'title': f'{medium_text_issues} văn bản khác biệt đáng kể',
            'description': 'Có văn bản gần giống nhưng chưa chính xác hoàn toàn.',
            'suggestion': 'Rà soát lại chính tả và nội dung văn bản.'
        })
    
    # 3. Position/Size issues
    avg_iou = layout_metrics.get('average_iou', 0)
    if avg_iou < 0.7:
        priority_issues.append({
            'type': 'layout',
            'severity': 'medium',
            'title': 'Vị trí và kích thước chưa chính xác',
            'description': f'IoU trung bình chỉ đạt {avg_iou*100:.0f}%, cho thấy vị trí/kích thước còn lệch.',
            'suggestion': 'Điều chỉnh CSS để căn chỉnh vị trí và kích thước phần tử.'
        })
    
    # Thống kê chi tiết
    detailed_stats = {
        'layout': {
            'total_figma': layout_metrics.get('total_figma_elements', 0),
            'total_html': layout_metrics.get('total_html_elements', 0),
            'matched': layout_metrics.get('matched_count', 0),
            'missing': missing_count,
            'extra': extra_count,
            'precision': layout_metrics.get('precision', 0),
            'recall': layout_metrics.get('recall', 0),
            'f1_score': layout_metrics.get('f1_score', 0),
            'average_iou': avg_iou
        },
        'text': {
            'total_issues': text_analysis.get('total_issues', 0),
            'high_severity': high_text_issues,
            'medium_severity': medium_text_issues,
            'low_severity': text_analysis.get('low_severity_count', 0),
            'accuracy': text_score,
            'accuracy_percentage': text_analysis.get('text_accuracy_percentage', 0)
        }
    }
    
    return {
        'overall_score': overall_score,
        'overall_grade': overall_grade,
        'overall_color': overall_color,
        'overall_message': overall_message,
        'priority_issues': priority_issues,
        'detailed_stats': detailed_stats,
        'layout_grade': layout_metrics.get('grade'),
        'text_issues_detail': text_analysis.get('text_issues', []),
        'recommendations': generate_recommendations(layout_metrics, text_analysis)
    }


def generate_recommendations(
    layout_metrics: Dict[str, Any],
    text_analysis: Dict[str, Any]
) -> List[str]:
    """
    Tạo danh sách gợi ý cải thiện
    """
    recommendations = []
    
    # Layout recommendations
    precision = layout_metrics.get('precision', 0)
    recall = layout_metrics.get('recall', 0)
    avg_iou = layout_metrics.get('average_iou', 0)
    
    if recall < 0.8:
        recommendations.append("Thêm các phần tử còn thiếu từ thiết kế Figma vào code HTML.")
    
    if precision < 0.8:
        recommendations.append("Loại bỏ hoặc kiểm tra lại các phần tử HTML không có trong thiết kế.")
    
    if avg_iou < 0.7:
        recommendations.append("Điều chỉnh vị trí và kích thước các phần tử bằng CSS (margin, padding, width, height).")
    
    # Text recommendations
    text_accuracy = text_analysis.get('text_accuracy', 0)
    high_issues = text_analysis.get('high_severity_count', 0)
    
    if text_accuracy < 0.8:
        recommendations.append("Rà soát và sửa lại nội dung văn bản cho khớp với thiết kế Figma.")
    
    if high_issues > 0:
        recommendations.append("Kiểm tra các phần tử bị thiếu văn bản hoặc văn bản hoàn toàn sai.")
    
    # General recommendations
    if not recommendations:
        recommendations.append("Tuyệt vời! Code của bạn đã khớp rất tốt với thiết kế Figma.")
    
    return recommendations
