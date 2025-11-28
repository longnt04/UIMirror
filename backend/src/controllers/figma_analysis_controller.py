"""
Controller for Figma node analysis
"""
from fastapi import HTTPException
from typing import Dict, Any
from src.services.figma_analysis import analyze_figma_node, count_html_elements, compare_element_counts

class FigmaAnalysisController:
    @staticmethod
    async def analyze_figma_node(node_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Phân tích node Figma
        """
        try:
            analysis = analyze_figma_node(node_data)
            return {
                "success": True,
                "data": analysis
            }
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))
    
    @staticmethod
    async def analyze_html(html: str) -> Dict[str, Any]:
        """
        Phân tích HTML
        """
        try:
            analysis = count_html_elements(html)
            return {
                "success": True,
                "data": analysis
            }
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))
    
    @staticmethod
    async def compare_elements(figma_node_data: Dict[str, Any], html: str) -> Dict[str, Any]:
        """
        So sánh phần tử giữa Figma và HTML
        """
        try:
            # Phân tích Figma
            figma_analysis = analyze_figma_node(figma_node_data)
            
            # Phân tích HTML
            html_analysis = count_html_elements(html)
            
            # So sánh
            comparison = compare_element_counts(figma_analysis, html_analysis)
            
            return {
                "success": True,
                "data": {
                    "figma": figma_analysis,
                    "html": html_analysis,
                    "comparison": comparison
                }
            }
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))
