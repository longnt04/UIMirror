"""
Module so sánh 2 ảnh giao diện bằng SSIM (Structural Similarity Index)
"""
import cv2
import numpy as np
from skimage.metrics import structural_similarity as ssim
from typing import Tuple, Dict
import io
from PIL import Image


class ImageComparison:
    """Class để so sánh 2 ảnh giao diện với SSIM"""
    
    def __init__(self, threshold: float = 0.95):
        """
        Args:
            threshold: Ngưỡng SSIM để coi là giống nhau (0-1)
        """
        self.threshold = threshold
    
    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """
        Tiền xử lý ảnh: resize và chuyển sang grayscale
        
        Args:
            image: Ảnh đầu vào (BGR hoặc RGB)
            
        Returns:
            Ảnh đã xử lý (grayscale)
        """
        # Chuyển sang grayscale nếu là ảnh màu
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        
        return gray
    
    def resize_to_match(self, img1: np.ndarray, img2: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Resize 2 ảnh về cùng kích thước
        
        Args:
            img1: Ảnh thứ nhất
            img2: Ảnh thứ hai
            
        Returns:
            Tuple of (img1_resized, img2_resized)
        """
        # Lấy kích thước lớn nhất
        h1, w1 = img1.shape[:2]
        h2, w2 = img2.shape[:2]
        
        max_h = max(h1, h2)
        max_w = max(w1, w2)
        
        # Resize cả 2 ảnh về kích thước giống nhau
        img1_resized = cv2.resize(img1, (max_w, max_h), interpolation=cv2.INTER_AREA)
        img2_resized = cv2.resize(img2, (max_w, max_h), interpolation=cv2.INTER_AREA)
        
        return img1_resized, img2_resized
    
    def compare_images(self, img1: np.ndarray, img2: np.ndarray) -> Dict:
        """
        So sánh 2 ảnh và trả về kết quả chi tiết
        
        Args:
            img1: Ảnh Figma (BGR)
            img2: Ảnh HTML (BGR)
            
        Returns:
            Dict chứa: ssim_score, is_similar, diff_image, highlighted_diff
        """
        # Resize về cùng kích thước
        img1_resized, img2_resized = self.resize_to_match(img1, img2)
        
        # Chuyển sang grayscale
        gray1 = self.preprocess_image(img1_resized)
        gray2 = self.preprocess_image(img2_resized)
        
        # Tính SSIM
        ssim_score, diff = ssim(
            gray1, 
            gray2, 
            full=True,
            data_range=gray2.max() - gray2.min() if gray2.max() != gray2.min() else 255
        )
        
        # Chuyển diff về dạng uint8 (0-255)
        diff = (diff * 255).astype("uint8")
        
        # Tạo ảnh diff với threshold
        # Vùng giống nhau: trắng, vùng khác: đen
        _, thresh = cv2.threshold(diff, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
        
        # Tìm contours của vùng khác biệt
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Tạo ảnh highlight (vẽ khung đỏ lên ảnh gốc)
        highlighted = img2_resized.copy()
        min_contour_area = 10  # Giảm từ 50 xuống 10 để detect nhỏ hơn
        for contour in contours:
            # Chỉ vẽ contour có diện tích đủ lớn
            if cv2.contourArea(contour) > min_contour_area:
                x, y, w, h = cv2.boundingRect(contour)
                cv2.rectangle(highlighted, (x, y), (x + w, y + h), (0, 0, 255), 3)  # Tăng độ dày từ 2 lên 3
        
        # Tạo heatmap màu cho diff
        diff_colored = cv2.applyColorMap(255 - diff, cv2.COLORMAP_JET)
        
        return {
            'ssim_score': float(ssim_score),
            'is_similar': bool(ssim_score >= self.threshold),
            'diff_image': diff,
            'diff_colored': diff_colored,
            'html_original': img2_resized, 
            'highlighted_diff': highlighted,
            'num_differences': int(len([c for c in contours if cv2.contourArea(c) > min_contour_area])),
            'image_size': (int(img1_resized.shape[0]), int(img1_resized.shape[1]))
        }
    
    def compare_from_bytes(self, img1_bytes: bytes, img2_bytes: bytes) -> Dict:
        """
        So sánh 2 ảnh từ bytes
        
        Args:
            img1_bytes: Bytes của ảnh Figma
            img2_bytes: Bytes của ảnh HTML
            
        Returns:
            Dict chứa kết quả so sánh
        """
        # Đọc ảnh từ bytes
        img1_array = np.frombuffer(img1_bytes, np.uint8)
        img2_array = np.frombuffer(img2_bytes, np.uint8)
        
        img1 = cv2.imdecode(img1_array, cv2.IMREAD_COLOR)
        img2 = cv2.imdecode(img2_array, cv2.IMREAD_COLOR)
        
        if img1 is None or img2 is None:
            raise ValueError("Không thể đọc ảnh. Vui lòng kiểm tra định dạng file.")
        
        return self.compare_images(img1, img2)
    
    def encode_image_to_bytes(self, image: np.ndarray, format: str = '.png') -> bytes:
        """
        Encode ảnh numpy array thành bytes
        
        Args:
            image: Ảnh numpy array
            format: Định dạng ảnh (.png, .jpg)
            
        Returns:
            Bytes của ảnh
        """
        success, encoded = cv2.imencode(format, image)
        if not success:
            raise ValueError(f"Không thể encode ảnh sang định dạng {format}")
        
        return encoded.tobytes()


def create_comparison_result_dict(result: Dict, comparison: ImageComparison) -> Dict:
    """
    Tạo dict kết quả để trả về API (với ảnh đã encode base64)
    
    Args:
        result: Kết quả từ compare_images
        comparison: Instance của ImageComparison
        
    Returns:
        Dict chứa kết quả với ảnh đã encode
    """
    import base64
    
    return {
        'ssim_score': float(result['ssim_score']),
        'is_similar': bool(result['is_similar']),
        'num_differences': int(result['num_differences']),
        'image_size': [int(result['image_size'][0]), int(result['image_size'][1])],
        'diff_image': base64.b64encode(
            comparison.encode_image_to_bytes(result['diff_image'])
        ).decode('utf-8'),
        'diff_colored': base64.b64encode(
            comparison.encode_image_to_bytes(result['diff_colored'])
        ).decode('utf-8'),
        'html_original': base64.b64encode(
            comparison.encode_image_to_bytes(result['html_original'])
        ).decode('utf-8'),
        'highlighted_diff': base64.b64encode(
            comparison.encode_image_to_bytes(result['highlighted_diff'])
        ).decode('utf-8')
    }
