"""
Service for visualizing layout comparison results on screenshots
"""
from typing import Dict, Any, List
from PIL import Image, ImageDraw, ImageFont
import base64
import io


def draw_bounding_boxes(
    screenshot_base64: str, 
    matches: List[Dict[str, Any]], 
    threshold_good: float = 0.7, 
    threshold_ok: float = 0.4,
    show_matched: bool = True,
    show_missing: bool = True,
    show_extra: bool = True
) -> str:
    """
    Vẽ bounding boxes lên screenshot để hiển thị kết quả matching
    
    Args:
        screenshot_base64: Base64 encoded screenshot
        matches: List of match results từ match_elements()
        threshold_good: IoU threshold cho match tốt (màu xanh lá)
        threshold_ok: IoU threshold cho match ok (màu vàng)
        show_matched: Hiển thị matched elements
        show_missing: Hiển thị missing elements  
        show_extra: Hiển thị extra elements
    
    Returns:
        Base64 encoded screenshot có bounding boxes
    """
    # Decode screenshot
    img_data = base64.b64decode(screenshot_base64)
    img = Image.open(io.BytesIO(img_data))
    draw = ImageDraw.Draw(img)
    
    # Load font (fallback to default if not found)
    try:
        font = ImageFont.truetype("arial.ttf", 14)
        font_small = ImageFont.truetype("arial.ttf", 10)
    except:
        font = ImageFont.load_default()
        font_small = ImageFont.load_default()
    
    # Categorize matches
    matched_pairs = [m for m in matches if m['status'] == 'matched']
    missing_in_html = [m for m in matches if m['status'] == 'figma_missing_in_html']
    extra_in_html = [m for m in matches if m['status'] == 'html_extra']
    
    # 1. Vẽ matched pairs (HTML elements) - nếu được bật
    if show_matched:
        for match in matched_pairs:
            html_elem = match['html_element']
            bounds = html_elem['bounds']
            iou = match['scores']['iou']
            overall = match['scores']['overall_score']
            
            # Chọn màu dựa trên IoU score
            if iou >= threshold_good:
                color = (0, 255, 0, 180)  # Xanh lá đậm - match tốt
                label_bg = (0, 200, 0)
            elif iou >= threshold_ok:
                color = (255, 255, 0, 180)  # Vàng - match ok
                label_bg = (200, 200, 0)
            else:
                color = (255, 165, 0, 180)  # Cam - match yếu
                label_bg = (200, 130, 0)
            
            # Vẽ rectangle
            x1, y1 = bounds['x'], bounds['y']
            x2, y2 = x1 + bounds['width'], y1 + bounds['height']
            draw.rectangle([x1, y1, x2, y2], outline=color[:3], width=2)
            
            # Label với IoU score
            label = f"IoU: {iou:.2f} | Score: {overall:.2f}"
            
            # Background cho text
            text_bbox = draw.textbbox((x1, y1 - 18), label, font=font_small)
            draw.rectangle([text_bbox[0]-2, text_bbox[1]-2, text_bbox[2]+2, text_bbox[3]+2], fill=label_bg)
            draw.text((x1, y1 - 18), label, fill=(255, 255, 255), font=font_small)
    
    # 2. Vẽ missing in HTML (Figma elements không có trong HTML) - nếu được bật
    if show_missing:
        for match in missing_in_html:
            figma_elem = match['figma_element']
            bounds = figma_elem['bounds']
            
            # Màu đỏ - missing
            color = (255, 0, 0, 150)
            label_bg = (200, 0, 0)
            
            x1, y1 = bounds['x'], bounds['y']
            x2, y2 = x1 + bounds['width'], y1 + bounds['height']
            
            # Vẽ rectangle với đường đứt (dashed) bằng cách vẽ nhiều đoạn nhỏ
            draw_dashed_rectangle(draw, [x1, y1, x2, y2], outline=color[:3], width=2, dash_length=5)
            
            # Label
            label = f"Missing: {figma_elem['type']}"
            text_bbox = draw.textbbox((x1, y1 - 18), label, font=font_small)
            draw.rectangle([text_bbox[0]-2, text_bbox[1]-2, text_bbox[2]+2, text_bbox[3]+2], fill=label_bg)
            draw.text((x1, y1 - 18), label, fill=(255, 255, 255), font=font_small)
    
    # 3. Vẽ extra in HTML (HTML elements không match với Figma) - nếu được bật
    if show_extra:
        for match in extra_in_html:
            html_elem = match['html_element']
            bounds = html_elem['bounds']
            
            # Màu xanh dương - extra
            color = (0, 0, 255, 150)
            label_bg = (0, 0, 200)
            
            x1, y1 = bounds['x'], bounds['y']
            x2, y2 = x1 + bounds['width'], y1 + bounds['height']
            
            draw.rectangle([x1, y1, x2, y2], outline=color[:3], width=2)
            
            # Label
            label = f"Extra: {html_elem['tagName']}"
            text_bbox = draw.textbbox((x1, y1 - 18), label, font=font_small)
            draw.rectangle([text_bbox[0]-2, text_bbox[1]-2, text_bbox[2]+2, text_bbox[3]+2], fill=label_bg)
            draw.text((x1, y1 - 18), label, fill=(255, 255, 255), font=font_small)
    
    # # Add legend ở góc trên phải
    # draw_legend(draw, img.width, font_small)
    
    # Encode lại thành base64
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    annotated_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    
    return annotated_base64


def draw_dashed_rectangle(draw: ImageDraw, coords: List[float], outline: tuple, width: int, dash_length: int = 10):
    """
    Vẽ rectangle với đường viền đứt (dashed)
    """
    x1, y1, x2, y2 = coords
    
    # Top line
    for x in range(int(x1), int(x2), dash_length * 2):
        draw.line([x, y1, min(x + dash_length, x2), y1], fill=outline, width=width)
    
    # Bottom line
    for x in range(int(x1), int(x2), dash_length * 2):
        draw.line([x, y2, min(x + dash_length, x2), y2], fill=outline, width=width)
    
    # Left line
    for y in range(int(y1), int(y2), dash_length * 2):
        draw.line([x1, y, x1, min(y + dash_length, y2)], fill=outline, width=width)
    
    # Right line
    for y in range(int(y1), int(y2), dash_length * 2):
        draw.line([x2, y, x2, min(y + dash_length, y2)], fill=outline, width=width)


def draw_legend(draw: ImageDraw, img_width: int, font):
    """
    Vẽ legend giải thích các màu
    """
    legend_x = img_width - 250
    legend_y = 10
    
    legends = [
        ("🟢 Matched (IoU ≥ 0.7)", (0, 255, 0)),
        ("🟡 Matched (IoU 0.4-0.7)", (255, 255, 0)),
        ("🟠 Matched (IoU < 0.4)", (255, 165, 0)),
        ("🔴 Missing in HTML", (255, 0, 0)),
        ("🔵 Extra in HTML", (0, 0, 255)),
    ]
    
    # Background
    draw.rectangle([legend_x - 10, legend_y - 5, img_width - 10, legend_y + len(legends) * 22 + 5], 
                   fill=(0, 0, 0, 200), outline=(255, 255, 255))
    
    for i, (text, color) in enumerate(legends):
        y = legend_y + i * 22
        # Color box
        draw.rectangle([legend_x, y + 2, legend_x + 15, y + 14], fill=color, outline=(255, 255, 255))
        # Text
        draw.text((legend_x + 20, y), text, fill=(255, 255, 255), font=font)
