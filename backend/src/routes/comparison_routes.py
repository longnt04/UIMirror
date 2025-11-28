"""
Routes cho chức năng so sánh ảnh
"""
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.image_comparison import ImageComparison, create_comparison_result_dict
from services.combined_comparison import CombinedImageComparison

# Tạo router
router = APIRouter(prefix="/api/comparison", tags=["comparison"])

# Khởi tạo comparison service với threshold thấp hơn để sensitive hơn
comparison_service = ImageComparison(threshold=0.85)
# Combined service (SSIM + pixel)
combined_service = CombinedImageComparison(ssim_threshold=0.85, pixel_tolerance=0)


class CompareURLsRequest(BaseModel):
    """Model cho request so sánh từ URLs"""
    figma_url: str
    html_url: str


@router.post("/upload")
async def compare_images(
    figma_image: UploadFile = File(...),
    html_image: UploadFile = File(...)
):
    """
    So sánh 2 ảnh được upload
    
    Args:
        figma_image: File ảnh từ Figma
        html_image: File ảnh HTML được render
        
    Returns:
        JSON chứa SSIM score và ảnh diff
    """
    try:
        # Kiểm tra định dạng file
        allowed_extensions = {'png', 'jpg', 'jpeg', 'webp'}
        
        figma_ext = figma_image.filename.rsplit('.', 1)[1].lower() if '.' in figma_image.filename else ''
        html_ext = html_image.filename.rsplit('.', 1)[1].lower() if '.' in html_image.filename else ''
        
        if figma_ext not in allowed_extensions or html_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail='Định dạng file không hợp lệ. Chỉ chấp nhận: png, jpg, jpeg, webp'
            )
        
        # Đọc bytes từ file
        figma_bytes = await figma_image.read()
        html_bytes = await html_image.read()
        
        # So sánh ảnh
        result = comparison_service.compare_from_bytes(figma_bytes, html_bytes)
        
        # Tạo response với ảnh đã encode base64
        response_data = create_comparison_result_dict(result, comparison_service)
        
        return JSONResponse(content={
            'success': True,
            'data': response_data
        })
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Lỗi khi xử lý ảnh: {str(e)}')


@router.post("/urls")
async def compare_from_urls(request: CompareURLsRequest):
    """
    So sánh 2 ảnh từ URLs
    
    Args:
        request: Object chứa figma_url và html_url
        
    Returns:
        JSON chứa SSIM score và ảnh diff
    """
    try:
        import httpx
        
        # Download ảnh từ URL
        async with httpx.AsyncClient(timeout=30.0) as client:
            figma_response = await client.get(request.figma_url)
            html_response = await client.get(request.html_url)
        
        if figma_response.status_code != 200 or html_response.status_code != 200:
            raise HTTPException(status_code=400, detail='Không thể tải ảnh từ URL')
        
        figma_bytes = figma_response.content
        html_bytes = html_response.content
        
        # So sánh ảnh
        result = comparison_service.compare_from_bytes(figma_bytes, html_bytes)
        
        # Tạo response với ảnh đã encode base64
        response_data = create_comparison_result_dict(result, comparison_service)
        
        return JSONResponse(content={
            'success': True,
            'data': response_data
        })
        
    except httpx.RequestError as e:
        raise HTTPException(status_code=400, detail=f'Lỗi khi tải ảnh: {str(e)}')
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Lỗi khi xử lý ảnh: {str(e)}')


@router.post("/combined")
async def compare_images_combined(
    figma_image: UploadFile = File(...),
    html_image: UploadFile = File(...)
):
    """
    So sánh hai ảnh và trả về cả kết quả SSIM và pixel-by-pixel (encoded images + metrics)
    """
    try:
        allowed_extensions = {'png', 'jpg', 'jpeg', 'webp'}
        figma_ext = figma_image.filename.rsplit('.', 1)[1].lower() if '.' in figma_image.filename else ''
        html_ext = html_image.filename.rsplit('.', 1)[1].lower() if '.' in html_image.filename else ''

        if figma_ext not in allowed_extensions or html_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail='Định dạng file không hợp lệ. Chỉ chấp nhận: png, jpg, jpeg, webp'
            )

        figma_bytes = await figma_image.read()
        html_bytes = await html_image.read()

        # Chạy combined comparison
        result = combined_service.compare_from_bytes(figma_bytes, html_bytes)

        payload = combined_service.create_combined_result_dict(result)

        return JSONResponse(content={
            'success': True,
            'data': payload
        })

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'Lỗi khi xử lý ảnh: {str(e)}')


@router.get("/health")
async def health():
    """Health check endpoint"""
    return {'status': 'ok', 'service': 'image-comparison'}

