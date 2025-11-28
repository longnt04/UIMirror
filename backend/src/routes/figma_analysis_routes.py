"""
Routes for Figma analysis
"""
from fastapi import APIRouter, Body
from src.controllers.figma_analysis_controller import FigmaAnalysisController
from typing import Dict, Any

router = APIRouter(prefix="/api/figma-analysis", tags=["figma-analysis"])

@router.post("/analyze-node")
async def analyze_node(node_data: Dict[str, Any] = Body(...)):
    """
    Phân tích node Figma
    """
    return await FigmaAnalysisController.analyze_figma_node(node_data)

@router.post("/analyze-html")
async def analyze_html(data: Dict[str, str] = Body(...)):
    """
    Phân tích HTML
    """
    html = data.get("html", "")
    return await FigmaAnalysisController.analyze_html(html)

@router.post("/compare")
async def compare_elements(data: Dict[str, Any] = Body(...)):
    """
    So sánh phần tử giữa Figma và HTML
    """
    figma_node_data = data.get("figma_node_data", {})
    html = data.get("html", "")
    return await FigmaAnalysisController.compare_elements(figma_node_data, html)
