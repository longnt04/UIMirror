"""
Controller for layout comparison between Figma and HTML
"""
from fastapi import HTTPException
from typing import Dict, Any
import requests
import base64
from src.services.figma_analysis import analyze_figma_node
from src.services.html_renderer_new import render_html_and_extract_elements
from src.services.layout_matching import match_elements, calculate_layout_metrics
from src.services.visualization import draw_bounding_boxes
from src.services.text_analysis import analyze_text_issues, generate_comprehensive_summary
from src.services.text_visualization import create_text_issue_screenshots
from src.services.color_comparison import analyze_element_colors
from src.services.typography_comparison import analyze_element_typography
from src.services.comprehensive_report import create_comparison_report

class LayoutComparisonController:
    @staticmethod
    async def compare_layout(figma_node_data: Dict[str, Any], html: str, css: str, figma_screenshot_url: str = None) -> Dict[str, Any]:
        """
        So sánh layout giữa Figma node và HTML/CSS
        
        Args:
            figma_node_data: Data từ Figma API
            html: HTML code
            css: CSS code
            figma_screenshot_url: URL to Figma screenshot (optional)
            
        Returns:
            Kết quả so sánh chi tiết với matches và metrics
        """
        try:
            # 1. Phân tích Figma node để lấy elements với bounding boxes
            figma_analysis = analyze_figma_node(figma_node_data)
            figma_elements = figma_analysis['hierarchy']
            
            # Lọc chỉ lấy các elements có bounding box hợp lệ
            figma_elements = [
                elem for elem in figma_elements 
                if elem['bounds']['width'] > 0 and elem['bounds']['height'] > 0 and elem['visible']
            ]
            
            # 2. Render HTML và extract DOM elements - ASYNC call in executor
            html_data = await render_html_and_extract_elements(html, css)
            html_elements = html_data['elements']
            
            # 3. Match elements
            matches = match_elements(figma_elements, html_elements, threshold=0.4)
            
            # 4. Tính metrics
            metrics = calculate_layout_metrics(matches)
            
            # 5. Phân tích text issues
            text_analysis = analyze_text_issues(matches)
            
            # 5a. Fetch Figma screenshot từ URL nếu có
            figma_screenshot_base64 = None
            if figma_screenshot_url:
                try:
                    print(f"Fetching Figma screenshot from URL: {figma_screenshot_url}")
                    response = requests.get(figma_screenshot_url, timeout=10)
                    if response.status_code == 200:
                        figma_screenshot_base64 = base64.b64encode(response.content).decode('utf-8')
                        print(f"Figma screenshot fetched successfully, size: {len(figma_screenshot_base64)}")
                    else:
                        print(f"Failed to fetch Figma screenshot: HTTP {response.status_code}")
                except Exception as e:
                    print(f"Error fetching Figma screenshot: {e}")
            
            # 5b. Tạo cropped screenshots cho text issues
            if text_analysis.get('text_issues') and len(text_analysis['text_issues']) > 0:
                print(f"Creating cropped screenshots for {len(text_analysis['text_issues'])} text issues...")
                text_issues_with_screenshots = create_text_issue_screenshots(
                    html_data['screenshot'],
                    text_analysis['text_issues'],
                    figma_screenshot_base64
                )
                text_analysis['text_issues'] = text_issues_with_screenshots
                print(f"Cropped screenshots created successfully")
            
            # 6. Phân tích color cho tất cả matched elements
            color_results = []
            for match in matches:
                if match['status'] == 'matched':
                    color_analysis = analyze_element_colors(match['figma_element'], match['html_element'])
                    color_results.append({
                        'figma_id': match['figma_element'].get('id'),
                        'element_name': match['figma_element'].get('name', 'Unknown'),
                        **color_analysis
                    })
            
            # Tính overall color score
            color_scores = [r['overall_score'] for r in color_results if 'overall_score' in r]
            color_overall_score = sum(color_scores) / len(color_scores) if color_scores else 1.0
            color_analysis_summary = {
                'overall_score': color_overall_score,
                'elements': color_results,
                'total_issues': sum(1 for r in color_results if r.get('has_issues', False))
            }
            
            # 7. Phân tích typography cho tất cả matched elements
            typography_results = []
            for match in matches:
                if match['status'] == 'matched':
                    typo_analysis = analyze_element_typography(match['figma_element'], match['html_element'])
                    if typo_analysis['applicable']:
                        typography_results.append({
                            'figma_id': match['figma_element'].get('id'),
                            'element_name': match['figma_element'].get('name', 'Unknown'),
                            **typo_analysis
                        })
            
            # Tính overall typography score
            typo_scores = [r['overall_score'] for r in typography_results if 'overall_score' in r]
            typography_overall_score = sum(typo_scores) / len(typo_scores) if typo_scores else 1.0
            typography_analysis_summary = {
                'overall_score': typography_overall_score,
                'elements': typography_results,
                'total_issues': sum(1 for r in typography_results if r.get('has_issues', False))
            }
            
            # 8. Tạo comprehensive report (bảng tổng hợp)
            comprehensive_report = create_comparison_report(
                matches,
                metrics,
                text_analysis,
                color_analysis_summary,
                typography_analysis_summary
            )
            
            # 9. Tạo báo cáo summary cũ (giữ lại cho backward compatibility)
            comprehensive_summary = generate_comprehensive_summary(metrics, text_analysis, matches)
            
            # 10. Phân loại matches theo status
            matched_pairs = [m for m in matches if m['status'] == 'matched']
            missing_in_html = [m for m in matches if m['status'] == 'figma_missing_in_html']
            extra_in_html = [m for m in matches if m['status'] == 'html_extra']
            
            # 11. Top mismatches (matched nhưng score thấp)
            matched_pairs_sorted = sorted(matched_pairs, key=lambda x: x['scores']['overall_score'])
            top_mismatches = matched_pairs_sorted[:10]  # 10 cặp có score thấp nhất
            
            # 12. Vẽ bounding boxes lên screenshot
            annotated_screenshot = draw_bounding_boxes(
                html_data['screenshot'], 
                matches,
                threshold_good=0.7,
                threshold_ok=0.4
            )
            
            return {
                "success": True,
                "data": {
                    "figma_info": {
                        "node_name": figma_analysis['node_name'],
                        "node_type": figma_analysis['node_type'],
                        "total_elements": len(figma_elements)
                    },
                    "html_info": {
                        "total_elements": len(html_elements),
                        "screenshot": html_data['screenshot'],
                        "annotated_screenshot": annotated_screenshot  # Screenshot có boxes
                    },
                    "metrics": metrics,
                    "text_analysis": text_analysis,
                    "color_analysis": color_analysis_summary,
                    "typography_analysis": typography_analysis_summary,
                    "comprehensive_summary": comprehensive_summary,
                    "comprehensive_report": comprehensive_report,
                    "matches": {
                        "matched_pairs": matched_pairs,
                        "missing_in_html": missing_in_html,
                        "extra_in_html": extra_in_html
                    },
                    "top_mismatches": top_mismatches
                }
            }
            
        except Exception as e:
            import traceback
            error_detail = f"{str(e)}\n\nTraceback:\n{traceback.format_exc()}"
            print(f"Layout comparison error: {error_detail}")
            raise HTTPException(status_code=500, detail=f"Layout comparison failed: {error_detail}")
    
    @staticmethod
    async def redraw_screenshot(screenshot: str, matches: list, 
                                show_matched: bool = True, show_missing: bool = True, 
                                show_extra: bool = True) -> Dict[str, Any]:
        """
        Vẽ lại screenshot với filter options
        """
        try:
            annotated_screenshot = draw_bounding_boxes(
                screenshot,
                matches,
                threshold_good=0.7,
                threshold_ok=0.4,
                show_matched=show_matched,
                show_missing=show_missing,
                show_extra=show_extra
            )
            
            return {
                "success": True,
                "data": {
                    "annotated_screenshot": annotated_screenshot
                }
            }
        except Exception as e:
            import traceback
            error_detail = f"{str(e)}\n\nTraceback:\n{traceback.format_exc()}"
            print(f"Redraw screenshot error: {error_detail}")
            raise HTTPException(status_code=500, detail=f"Redraw failed: {error_detail}")
