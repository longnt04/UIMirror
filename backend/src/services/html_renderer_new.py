"""
Service for rendering HTML and extracting DOM element information using sync Playwright
"""
from typing import Dict, Any
from playwright.sync_api import sync_playwright
import base64
import tempfile
import os
import asyncio
from concurrent.futures import ThreadPoolExecutor


def _sync_render_html(html: str, css: str, viewport_width: int, viewport_height: int) -> Dict[str, Any]:
    """
    Internal sync function to render HTML (chạy trong thread riêng)
    """
    # Tạo file HTML tạm
    with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8') as f:
        full_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        {css}
    </style>
</head>
<body>
    {html}
</body>
</html>"""
        f.write(full_html)
        html_file = f.name
    
    try:
        with sync_playwright() as p:
            # Launch browser
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={'width': viewport_width, 'height': viewport_height})
            
            # Load HTML file
            page.goto(f'file://{html_file}')
            page.wait_for_load_state('networkidle')
            
            # Extract elements với bounding boxes và computed styles
            elements_data = page.evaluate("""
                () => {
                    const elements = [];
                    const allElements = document.querySelectorAll('body *');
                    
                    allElements.forEach((el, index) => {
                        const rect = el.getBoundingClientRect();
                        const styles = window.getComputedStyle(el);
                        
                        // Skip nếu element không hiển thị
                        if (rect.width === 0 || rect.height === 0) return;
                        if (styles.display === 'none') return;
                        if (styles.visibility === 'hidden') return;
                        
                        // Lấy computed styles
                        const computedStyles = {
                            backgroundColor: styles.backgroundColor,
                            color: styles.color,
                            fontFamily: styles.fontFamily,
                            fontSize: styles.fontSize,
                            fontWeight: styles.fontWeight,
                            lineHeight: styles.lineHeight,
                            letterSpacing: styles.letterSpacing,
                            textAlign: styles.textAlign,
                            display: styles.display,
                            position: styles.position,
                            borderColor: styles.borderColor,
                            borderWidth: styles.borderWidth,
                            borderRadius: styles.borderRadius,
                            boxShadow: styles.boxShadow,
                            margin: styles.margin,
                            padding: styles.padding,
                        };
                        
                        elements.push({
                            index: index,
                            tagName: el.tagName.toLowerCase(),
                            id: el.id || '',
                            className: el.className || '',
                            text: el.innerText ? el.innerText.trim().substring(0, 200) : '',
                            bounds: {
                                x: rect.x,
                                y: rect.y,
                                width: rect.width,
                                height: rect.height,
                                top: rect.top,
                                left: rect.left,
                                right: rect.right,
                                bottom: rect.bottom
                            },
                            styles: computedStyles,
                            backgroundColor: styles.backgroundColor,
                            color: styles.color
                        });
                    });
                    
                    return elements;
                }
            """)
            
            # Chụp screenshot
            screenshot_bytes = page.screenshot(full_page=True)
            screenshot_base64 = base64.b64encode(screenshot_bytes).decode('utf-8')
            
            browser.close()
            
            return {
                'elements': elements_data,
                'screenshot': screenshot_base64,
                'viewport': {
                    'width': viewport_width,
                    'height': viewport_height
                }
            }
    
    finally:
        # Xóa file tạm
        if os.path.exists(html_file):
            try:
                os.unlink(html_file)
            except:
                pass


# Thread pool executor để chạy sync code
_executor = ThreadPoolExecutor(max_workers=4)


async def render_html_and_extract_elements(html: str, css: str, viewport_width: int = 1920, viewport_height: int = 1080) -> Dict[str, Any]:
    """
    Render HTML với Playwright (chạy sync playwright trong thread riêng)
    
    Args:
        html: HTML code
        css: CSS code
        viewport_width: Width của viewport
        viewport_height: Height của viewport
    
    Returns:
        {
            'elements': List of elements with bounding boxes and styles,
            'screenshot': base64 encoded screenshot,
            'viewport': viewport dimensions
        }
    """
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(
        _executor,
        _sync_render_html,
        html,
        css,
        viewport_width,
        viewport_height
    )
    return result
