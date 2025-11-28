"""
Routes cho Advanced Comparison API - FastAPI version
"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional, Dict, Any
import json
import cv2
import numpy as np
from src.services.advanced_comparison import AdvancedComparison

router = APIRouter(prefix="/api/v1/advanced", tags=["Advanced Comparison"])

# Khởi tạo service với MS-SSIM enabled
advanced_comparison = AdvancedComparison(ssim_threshold=0.95)


@router.post("/compare")
async def compare_complete(
    figma_image: UploadFile = File(...),
    html_image: UploadFile = File(...),
    figma_tokens: Optional[str] = Form(None),
    html_css: Optional[str] = Form(None)
):
    """
    So sánh toàn diện Figma vs HTML với tất cả metrics
    
    Form-data:
    - figma_image: File ảnh từ Figma
    - html_image: File ảnh render từ HTML
    - figma_tokens (optional): JSON string design tokens
    - html_css (optional): JSON string CSS properties
    
    Returns:
    {
        "success": true,
        "data": {
            "visual": { SSIM metrics + images },
            "layout": { Layout similarity + element counts },
            "colors": { Color distribution analysis },
            "structure": { Edge & corner detection },
            "design_tokens": { Token matching scores },
            "overall_score": { Final score + grade + recommendation }
        }
    }
    """
    try:
        # Validate file types
        if not figma_image.content_type.startswith('image/'):
            raise HTTPException(400, "figma_image phải là file ảnh")
        if not html_image.content_type.startswith('image/'):
            raise HTTPException(400, "html_image phải là file ảnh")
        
        # Đọc ảnh
        figma_bytes = await figma_image.read()
        html_bytes = await html_image.read()
        
        figma_array = np.frombuffer(figma_bytes, np.uint8)
        html_array = np.frombuffer(html_bytes, np.uint8)
        
        figma_img = cv2.imdecode(figma_array, cv2.IMREAD_COLOR)
        html_img = cv2.imdecode(html_array, cv2.IMREAD_COLOR)
        
        if figma_img is None or html_img is None:
            raise HTTPException(400, "Không thể đọc ảnh. Vui lòng kiểm tra định dạng file.")
        
        # Parse tokens nếu có
        parsed_figma_tokens = None
        parsed_html_css = None
        
        if figma_tokens:
            try:
                parsed_figma_tokens = json.loads(figma_tokens)
            except json.JSONDecodeError:
                raise HTTPException(400, "figma_tokens không phải JSON hợp lệ")
        
        if html_css:
            try:
                parsed_html_css = json.loads(html_css)
            except json.JSONDecodeError:
                raise HTTPException(400, "html_css không phải JSON hợp lệ")
        
        # So sánh toàn diện
        result = advanced_comparison.compare_complete(
            figma_img,
            html_img,
            parsed_figma_tokens,
            parsed_html_css
        )
        
        # Encode các ảnh trong visual comparison
        if 'visual' in result:
            visual = result['visual']
            visual['diff_image'] = _encode_image(visual['diff_image'])
            visual['diff_colored'] = _encode_image(visual['diff_colored'])
            visual['html_original'] = _encode_image(visual['html_original'])
            visual['highlighted_diff'] = _encode_image(visual['highlighted_diff'])
        
        # Encode các ảnh trong layout comparison
        if 'layout' in result:
            layout = result['layout']
            if 'layout_viz_figma' in layout:
                layout['layout_viz_figma'] = _encode_image(layout['layout_viz_figma'])
            if 'layout_viz_html' in layout:
                layout['layout_viz_html'] = _encode_image(layout['layout_viz_html'])
        
        # Encode ảnh trong color comparison
        if 'colors' in result:
            colors = result['colors']
            if 'color_diff_viz' in colors:
                colors['color_diff_viz'] = _encode_image(colors['color_diff_viz'])
        
        # Encode ảnh trong structure comparison
        if 'structure' in result:
            structure = result['structure']
            if 'structure_viz' in structure:
                structure['structure_viz'] = _encode_image(structure['structure_viz'])
        
        return {
            "success": True,
            "data": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Lỗi khi xử lý: {str(e)}")


@router.post("/compare-urls")
async def compare_from_urls(
    request_data: Dict[str, Any]
):
    """
    So sánh từ URL với advanced metrics
    
    JSON Body:
    {
        "figma_url": "https://...",
        "html_url": "https://...",
        "figma_tokens": {...},  // optional
        "html_css": {...}        // optional
    }
    """
    try:
        import httpx
        
        figma_url = request_data.get('figma_url')
        html_url = request_data.get('html_url')
        
        if not figma_url or not html_url:
            raise HTTPException(400, "Thiếu figma_url hoặc html_url")
        
        # Download ảnh
        async with httpx.AsyncClient() as client:
            figma_response = await client.get(figma_url, timeout=10)
            html_response = await client.get(html_url, timeout=10)
        
        if figma_response.status_code != 200 or html_response.status_code != 200:
            raise HTTPException(400, "Không thể tải ảnh từ URL")
        
        # Decode ảnh
        figma_array = np.frombuffer(figma_response.content, np.uint8)
        html_array = np.frombuffer(html_response.content, np.uint8)
        
        figma_img = cv2.imdecode(figma_array, cv2.IMREAD_COLOR)
        html_img = cv2.imdecode(html_array, cv2.IMREAD_COLOR)
        
        if figma_img is None or html_img is None:
            raise HTTPException(400, "Không thể đọc ảnh từ URL")
        
        # Lấy tokens nếu có
        figma_tokens = request_data.get('figma_tokens')
        html_css = request_data.get('html_css')
        
        # So sánh
        result = advanced_comparison.compare_complete(
            figma_img,
            html_img,
            figma_tokens,
            html_css
        )
        
        # Encode ảnh
        if 'visual' in result:
            visual = result['visual']
            visual['diff_image'] = _encode_image(visual['diff_image'])
            visual['diff_colored'] = _encode_image(visual['diff_colored'])
            visual['html_original'] = _encode_image(visual['html_original'])
            visual['highlighted_diff'] = _encode_image(visual['highlighted_diff'])
        
        # Encode layout visualizations
        if 'layout' in result:
            layout = result['layout']
            if 'layout_viz_figma' in layout:
                layout['layout_viz_figma'] = _encode_image(layout['layout_viz_figma'])
            if 'layout_viz_html' in layout:
                layout['layout_viz_html'] = _encode_image(layout['layout_viz_html'])
        
        # Encode color visualization
        if 'colors' in result:
            colors = result['colors']
            if 'color_diff_viz' in colors:
                colors['color_diff_viz'] = _encode_image(colors['color_diff_viz'])
        
        # Encode structure visualization
        if 'structure' in result:
            structure = result['structure']
            if 'structure_viz' in structure:
                structure['structure_viz'] = _encode_image(structure['structure_viz'])
        
        return {
            "success": True,
            "data": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Lỗi khi xử lý: {str(e)}")


@router.post("/quick-score")
async def quick_score(
    figma_image: UploadFile = File(...),
    html_image: UploadFile = File(...)
):
    """
    Lấy điểm số nhanh (không trả về ảnh)
    
    Form-data:
    - figma_image: File
    - html_image: File
    
    Response:
    {
        "success": true,
        "data": {
            "overall_score": {...},
            "summary": {
                "ssim": 0.95,
                "layout": 0.88,
                "color": 0.93,
                "structure": 0.91
            }
        }
    }
    """
    try:
        # Đọc ảnh
        figma_bytes = await figma_image.read()
        html_bytes = await html_image.read()
        
        figma_array = np.frombuffer(figma_bytes, np.uint8)
        html_array = np.frombuffer(html_bytes, np.uint8)
        
        figma_img = cv2.imdecode(figma_array, cv2.IMREAD_COLOR)
        html_img = cv2.imdecode(html_array, cv2.IMREAD_COLOR)
        
        if figma_img is None or html_img is None:
            raise HTTPException(400, "Không thể đọc ảnh")
        
        # So sánh (không cần tokens cho quick score)
        result = advanced_comparison.compare_complete(figma_img, html_img)
        
        # Chỉ trả overall score
        return {
            "success": True,
            "data": {
                "overall_score": result['overall_score'],
                "summary": {
                    "ssim": result['visual']['ssim_score'],
                    "layout": result['layout']['layout_score'],
                    "color": result['colors']['color_correlation'],
                    "structure": result['structure']['edge_similarity']
                }
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Lỗi: {str(e)}")


def _encode_image(image: np.ndarray) -> str:
    """Encode numpy array thành base64 string"""
    import base64
    success, encoded = cv2.imencode('.png', image)
    if not success:
        raise ValueError("Không thể encode ảnh")
    return base64.b64encode(encoded.tobytes()).decode('utf-8')
