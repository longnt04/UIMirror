"""
Routes for layout comparison
"""
from fastapi import APIRouter, Body
from src.controllers.layout_comparison_controller import LayoutComparisonController
from typing import Dict, Any

router = APIRouter(prefix="/api/layout-comparison", tags=["layout-comparison"])

@router.post("/compare")
async def compare_layout(data: Dict[str, Any] = Body(...)):
    """
    So sánh layout giữa Figma và HTML/CSS
    
    Body:
        {
            "figma_node_data": {...},  # Data từ Figma API
            "html": "...",
            "css": "...",
            "figma_screenshot_url": "..."  # Optional: URL to Figma screenshot
        }
    """
    figma_node_data = data.get("figma_node_data", {})
    html = data.get("html", "")
    css = data.get("css", "")
    figma_screenshot_url = data.get("figma_screenshot_url", None)
    
    return await LayoutComparisonController.compare_layout(figma_node_data, html, css, figma_screenshot_url)


@router.post("/redraw-screenshot")
async def redraw_screenshot(data: Dict[str, Any] = Body(...)):
    """
    Vẽ lại screenshot với filter options
    
    Body:
        {
            "screenshot": "base64...",
            "matches": [...],
            "show_matched": true,
            "show_missing": true,
            "show_extra": true
        }
    """
    screenshot = data.get("screenshot", "")
    matches = data.get("matches", [])
    show_matched = data.get("show_matched", True)
    show_missing = data.get("show_missing", True)
    show_extra = data.get("show_extra", True)
    
    return await LayoutComparisonController.redraw_screenshot(
        screenshot, matches, show_matched, show_missing, show_extra
    )
