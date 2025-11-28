from typing import Dict
from .image_comparison import ImageComparison, create_comparison_result_dict
from .pixel_comparison import PixelComparison
import base64


class CombinedImageComparison:
    """Wrapper service to run both SSIM-based and pixel-based comparisons and return combined results."""

    def __init__(
        self, 
        ssim_threshold: float = 0.95, 
        pixel_tolerance: int = 0
    ):
        """
        Args:
            ssim_threshold: Ngưỡng SSIM
            pixel_tolerance: Tolerance cho pixel comparison
        """
        self.image_comparer = ImageComparison(threshold=ssim_threshold)
        self.pixel_comparer = PixelComparison(tolerance=pixel_tolerance)

    def compare_images(self, img1, img2) -> Dict:
        """
        Chạy cả SSIM (visual) và pixel-by-pixel comparison.

        Trả về dict có 2 keys: 'ssim' và 'pixel', mỗi key chứa kết quả chi tiết.
        """
        ssim_result = self.image_comparer.compare_images(img1, img2)
        pixel_result = self.pixel_comparer.compare_images(img1, img2)

        return {
            'ssim': ssim_result,
            'pixel': pixel_result
        }

    def compare_from_bytes(self, img1_bytes: bytes, img2_bytes: bytes) -> Dict:
        ssim_result = self.image_comparer.compare_from_bytes(img1_bytes, img2_bytes)
        pixel_result = self.pixel_comparer.compare_from_bytes(img1_bytes, img2_bytes)
        return {'ssim': ssim_result, 'pixel': pixel_result}

    def create_combined_result_dict(self, result: Dict) -> Dict:
        """
        Encode images in both results to base64-ready strings for API responses.
        Reuse create_comparison_result_dict for SSIM part and encode pixel images similarly.
        """
        # For SSIM, reuse helper (requires ImageComparison instance)
        ssim_encoded = create_comparison_result_dict(result['ssim'], self.image_comparer)

        # For Pixel, encode images using image_comparer.encode_image_to_bytes (shared helper)
        pixel = result['pixel']
        enc = {}
        enc.update({
            'pixel_similarity': float(pixel.get('pixel_similarity', 0.0)),
            'num_different_pixels': int(pixel.get('num_different_pixels', 0)),
            'total_pixels': int(pixel.get('total_pixels', 0)),
            'image_size': [int(pixel.get('image_size')[0]), int(pixel.get('image_size')[1])]
        })

        # Encode diff images and highlighted
        enc['pixel_diff_gray'] = base64.b64encode(
            self.image_comparer.encode_image_to_bytes(pixel.get('diff_gray'))
        ).decode('utf-8')

        enc['pixel_diff_colored'] = base64.b64encode(
            self.image_comparer.encode_image_to_bytes(pixel.get('diff_colored'))
        ).decode('utf-8')

        enc['pixel_highlighted'] = base64.b64encode(
            self.image_comparer.encode_image_to_bytes(pixel.get('highlighted_diff'))
        ).decode('utf-8')

        return {
            'ssim': ssim_encoded,
            'pixel': enc
        }
