"""
Service for creating cropped screenshots of text issues
"""
from typing import Dict, Any, List
from PIL import Image, ImageDraw, ImageFont
import base64
import io


def crop_element_screenshot(
    screenshot_base64: str,
    bounds: Dict[str, float],
    padding: int = 20
) -> str:
    """
    Crop một phần của screenshot theo bounds của element
    
    Args:
        screenshot_base64: Base64 encoded screenshot
        bounds: Dictionary với x, y, width, height
        padding: Padding xung quanh element (pixels)
    
    Returns:
        Base64 encoded cropped image
    """
    # Decode base64 image
    img_data = base64.b64decode(screenshot_base64)
    img = Image.open(io.BytesIO(img_data))
    
    # Get bounds with padding
    x1 = max(0, int(bounds['x']) - padding)
    y1 = max(0, int(bounds['y']) - padding)
    x2 = min(img.width, int(bounds['x'] + bounds['width']) + padding)
    y2 = min(img.height, int(bounds['y'] + bounds['height']) + padding)
    
    # Crop image
    cropped = img.crop((x1, y1, x2, y2))
    
    # Draw border around the actual element (not including padding)
    draw = ImageDraw.Draw(cropped)
    elem_x1 = padding
    elem_y1 = padding
    elem_x2 = elem_x1 + int(bounds['width'])
    elem_y2 = elem_y1 + int(bounds['height'])
    
    # Draw red border to highlight the element
    draw.rectangle([elem_x1, elem_y1, elem_x2, elem_y2], outline=(220, 38, 38), width=3)
    
    # Convert back to base64
    buffer = io.BytesIO()
    cropped.save(buffer, format='PNG')
    cropped_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    
    return cropped_base64


def create_text_issue_screenshots(
    html_screenshot_base64: str,
    text_issues: List[Dict[str, Any]],
    figma_screenshot_base64: str = None
) -> List[Dict[str, Any]]:
    """
    Tạo cropped screenshots cho tất cả text issues (cả HTML và Figma)
    
    Args:
        html_screenshot_base64: Base64 encoded HTML screenshot
        text_issues: List of text issues từ text_analysis
        figma_screenshot_base64: Base64 encoded Figma screenshot (optional)
    
    Returns:
        List of text issues với thêm field 'cropped_screenshot' và 'figma_cropped_screenshot'
    """
    results = []
    
    for issue in text_issues:
        try:
            # Get HTML element bounds (vì screenshot là của HTML)
            html_bounds = issue['html_element']['bounds']
            
            # Crop HTML screenshot
            html_cropped = crop_element_screenshot(
                html_screenshot_base64,
                html_bounds,
                padding=30  # More padding for better visibility
            )
            
            # Crop Figma screenshot nếu có
            figma_cropped = None
            if figma_screenshot_base64 and 'figma_element' in issue:
                figma_elem = issue['figma_element']
                if 'bounds' in figma_elem:
                    try:
                        figma_cropped = crop_element_screenshot(
                            figma_screenshot_base64,
                            figma_elem['bounds'],
                            padding=30
                        )
                    except Exception as e:
                        print(f"Error cropping Figma screenshot: {str(e)}")
            
            # Add cropped screenshots to issue data
            issue_with_screenshot = {
                **issue,
                'cropped_screenshot': html_cropped,
                'figma_cropped_screenshot': figma_cropped
            }
            
            results.append(issue_with_screenshot)
        except Exception as e:
            print(f"Error cropping screenshot for issue: {str(e)}")
            # Nếu crop thất bại, vẫn thêm issue nhưng không có screenshot
            results.append({
                **issue,
                'cropped_screenshot': None
            })
    
    return results
