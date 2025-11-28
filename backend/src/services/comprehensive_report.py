"""
Service for creating comprehensive comparison report with all metrics
"""
from typing import Dict, Any, List


def create_comparison_report(
    matches: List[Dict[str, Any]],
    layout_metrics: Dict[str, Any],
    text_analysis: Dict[str, Any],
    color_analysis: Dict[str, Any],
    typography_analysis: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Create comprehensive comparison report with consolidated table
    
    Returns:
        {
            'summary': {...},  # Overall summary
            'category_scores': {...},  # Scores by category
            'element_table': [...],  # Detailed table for each element
            'issues_by_severity': {...}
        }
    """
    
    # Calculate category scores
    category_scores = {
        'layout': {
            'score': layout_metrics.get('average_overall_score', 0),
            'weight': 0.35,
            'description': 'Vị trí và kích thước'
        },
        'text': {
            'score': text_analysis.get('text_accuracy', 0),
            'weight': 0.25,
            'description': 'Nội dung văn bản'
        },
        'color': {
            'score': color_analysis.get('overall_score', 0),
            'weight': 0.25,
            'description': 'Màu sắc'
        },
        'typography': {
            'score': typography_analysis.get('overall_score', 0),
            'weight': 0.15,
            'description': 'Kiểu chữ'
        }
    }
    
    # Calculate overall score (weighted average)
    overall_score = sum(
        cat['score'] * cat['weight'] 
        for cat in category_scores.values()
    )
    
    # Overall grade
    if overall_score >= 0.9:
        overall_grade = "Xuất sắc"
        overall_color = "green"
        overall_icon = "🌟"
    elif overall_score >= 0.8:
        overall_grade = "Tốt"
        overall_color = "blue"
        overall_icon = "✅"
    elif overall_score >= 0.7:
        overall_grade = "Khá"
        overall_color = "yellow"
        overall_icon = "⚠️"
    elif overall_score >= 0.6:
        overall_grade = "Trung bình"
        overall_color = "orange"
        overall_icon = "⚡"
    else:
        overall_grade = "Cần cải thiện"
        overall_color = "red"
        overall_icon = "🔧"
    
    # Build element table
    element_table = []
    all_issues = []
    
    for match in matches:
        if match['status'] != 'matched':
            continue
        
        figma_elem = match['figma_element']
        html_elem = match['html_element']
        elem_id = figma_elem.get('id', 'unknown')
        
        # Get scores from analysis
        layout_score = match['scores']['overall_score']
        
        # Text score
        text_score = 1.0  # Default
        text_issues = []
        for text_issue in text_analysis.get('text_issues', []):
            if text_issue['figma_element']['id'] == elem_id:
                text_score = text_issue.get('similarity', 1.0) if 'similarity' in text_issue.get('difference', {}) else 0.7
                if text_issue['difference']['severity'] != 'none':
                    text_issues.append(text_issue['difference']['description'])
        
        # Color score
        color_score = 1.0
        color_issues = []
        for color_elem in color_analysis.get('elements', []):
            if color_elem['figma_id'] == elem_id:
                color_score = color_elem['overall_score']
                color_issues = [issue['description'] for issue in color_elem.get('issues', [])]
        
        # Typography score
        typography_score = 1.0
        typography_issues = []
        for typo_elem in typography_analysis.get('elements', []):
            if typo_elem['figma_id'] == elem_id:
                typography_score = typo_elem['overall_score']
                typography_issues = [issue['description'] for issue in typo_elem.get('issues', [])]
        
        # Calculate element overall score
        element_overall = (
            layout_score * 0.35 +
            text_score * 0.25 +
            color_score * 0.25 +
            typography_score * 0.15
        )
        
        # Status
        if element_overall >= 0.9:
            status = "excellent"
            status_text = "Hoàn hảo"
            status_icon = "🌟"
        elif element_overall >= 0.8:
            status = "good"
            status_text = "Tốt"
            status_icon = "✅"
        elif element_overall >= 0.7:
            status = "fair"
            status_text = "Khá"
            status_icon = "⚠️"
        else:
            status = "poor"
            status_text = "Cần sửa"
            status_icon = "❌"
        
        # Collect all issues
        all_element_issues = []
        if layout_score < 0.7:
            all_element_issues.append(f"Layout: IoU thấp ({layout_score*100:.0f}%)")
        all_element_issues.extend([f"Text: {issue}" for issue in text_issues])
        all_element_issues.extend([f"Color: {issue}" for issue in color_issues])
        all_element_issues.extend([f"Typography: {issue}" for issue in typography_issues])
        
        element_table.append({
            'figma_id': elem_id,
            'element_name': figma_elem.get('name', 'Unknown'),
            'figma_type': figma_elem.get('type', 'Unknown'),
            'html_tag': html_elem.get('tagName', 'Unknown'),
            'scores': {
                'layout': layout_score,
                'text': text_score,
                'color': color_score,
                'typography': typography_score,
                'overall': element_overall
            },
            'status': status,
            'status_text': status_text,
            'status_icon': status_icon,
            'issues': all_element_issues,
            'has_issues': len(all_element_issues) > 0
        })
        
        # Add to all_issues for summary
        if all_element_issues:
            all_issues.append({
                'element': figma_elem.get('name', 'Unknown'),
                'severity': 'high' if element_overall < 0.6 else 'medium' if element_overall < 0.8 else 'low',
                'issues': all_element_issues
            })
    
    # Sort table by overall score (worst first)
    element_table.sort(key=lambda x: x['scores']['overall'])
    
    # Group issues by severity
    issues_by_severity = {
        'high': [issue for issue in all_issues if issue['severity'] == 'high'],
        'medium': [issue for issue in all_issues if issue['severity'] == 'medium'],
        'low': [issue for issue in all_issues if issue['severity'] == 'low']
    }
    
    # Generate summary recommendations
    recommendations = []
    
    if category_scores['layout']['score'] < 0.7:
        recommendations.append({
            'category': 'Layout',
            'priority': 'high',
            'message': 'Cần điều chỉnh vị trí và kích thước các phần tử cho khớp với thiết kế.'
        })
    
    if category_scores['text']['score'] < 0.8:
        recommendations.append({
            'category': 'Text',
            'priority': 'high',
            'message': 'Kiểm tra và sửa lại nội dung văn bản cho đúng với Figma.'
        })
    
    if category_scores['color']['score'] < 0.7:
        recommendations.append({
            'category': 'Color',
            'priority': 'medium',
            'message': 'Điều chỉnh màu sắc (background, text color, border) cho khớp với thiết kế.'
        })
    
    if category_scores['typography']['score'] < 0.8:
        recommendations.append({
            'category': 'Typography',
            'priority': 'medium',
            'message': 'Kiểm tra font family, size, weight, line-height cho đúng với Figma.'
        })
    
    if not recommendations:
        recommendations.append({
            'category': 'General',
            'priority': 'low',
            'message': '🎉 Tuyệt vời! Code của bạn đã khớp rất tốt với thiết kế Figma.'
        })
    
    return {
        'summary': {
            'overall_score': overall_score,
            'overall_grade': overall_grade,
            'overall_color': overall_color,
            'overall_icon': overall_icon,
            'total_elements': len(element_table),
            'excellent_count': len([e for e in element_table if e['status'] == 'excellent']),
            'good_count': len([e for e in element_table if e['status'] == 'good']),
            'fair_count': len([e for e in element_table if e['status'] == 'fair']),
            'poor_count': len([e for e in element_table if e['status'] == 'poor'])
        },
        'category_scores': category_scores,
        'element_table': element_table,
        'issues_by_severity': issues_by_severity,
        'recommendations': recommendations
    }
