import cv2
import numpy as np
from typing import Dict, Tuple


class PixelComparison:
    """Service so sánh pixel với pixel giữa hai ảnh."""

    def __init__(self, tolerance: int = 0):
        """
        Args:
            tolerance: ngưỡng sai khác của pixel (0 = exact match). Giá trị trên 0 cho phép sai số do nén/antialias.
        """
        self.tolerance = int(tolerance)

    def _resize_to_match(self, img1: np.ndarray, img2: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        h1, w1 = img1.shape[:2]
        h2, w2 = img2.shape[:2]
        max_h = max(h1, h2)
        max_w = max(w1, w2)
        img1_resized = cv2.resize(img1, (max_w, max_h), interpolation=cv2.INTER_AREA)
        img2_resized = cv2.resize(img2, (max_w, max_h), interpolation=cv2.INTER_AREA)
        return img1_resized, img2_resized

    def compare_images(self, img1: np.ndarray, img2: np.ndarray) -> Dict:
        """
        So sánh pixel với pixel.

        Trả về dict gồm:
          - pixel_similarity: float (0..1)
          - num_different_pixels: int
          - total_pixels: int
          - diff_gray: ndarray (uint8) grayscale của abs diff
          - diff_colored: ndarray (BGR) heatmap của diff
          - highlighted_diff: ndarray (BGR) ảnh html với bounding boxes vùng khác
        """
        img1_r, img2_r = self._resize_to_match(img1, img2)

        # Tính abs difference per-channel
        abs_diff = cv2.absdiff(img1_r, img2_r)

        # Chuyển sang grayscale để dễ tính mask
        diff_gray = cv2.cvtColor(abs_diff, cv2.COLOR_BGR2GRAY)

        # Tạo mask các pixel khác nhau theo tolerance
        if self.tolerance > 0:
            mask = diff_gray > self.tolerance
        else:
            mask = diff_gray > 0

        num_diff_pixels = int(np.count_nonzero(mask))
        total_pixels = int(mask.size)
        pixel_similarity = 1.0 - (num_diff_pixels / total_pixels) if total_pixels > 0 else 0.0

        # Normalize diff_gray để show as heatmap
        diff_norm = cv2.normalize(diff_gray, None, 0, 255, cv2.NORM_MINMAX).astype('uint8')
        diff_colored = cv2.applyColorMap(diff_norm, cv2.COLORMAP_JET)

        # Tạo highlighted image: vẽ bounding rect quanh các vùng khác
        # Morphological close để gom các pixel rời rạc
        mask_uint8 = (mask.astype('uint8') * 255)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        closed = cv2.morphologyEx(mask_uint8, cv2.MORPH_CLOSE, kernel, iterations=2)

        contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        highlighted = img2_r.copy()
        min_area = 5
        for c in contours:
            if cv2.contourArea(c) > min_area:
                x, y, w, h = cv2.boundingRect(c)
                cv2.rectangle(highlighted, (x, y), (x + w, y + h), (0, 0, 255), 2)
                cv2.putText(highlighted, "Pixel Diff", (x, y - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)

        return {
            'pixel_similarity': float(pixel_similarity),
            'num_different_pixels': int(num_diff_pixels),
            'total_pixels': int(total_pixels),
            'diff_gray': diff_gray,
            'diff_colored': diff_colored,
            'highlighted_diff': highlighted,
            'image_size': (int(img1_r.shape[0]), int(img1_r.shape[1])),
            'tolerance': int(self.tolerance)
        }

    def compare_from_bytes(self, img1_bytes: bytes, img2_bytes: bytes) -> Dict:
        img1_array = np.frombuffer(img1_bytes, np.uint8)
        img2_array = np.frombuffer(img2_bytes, np.uint8)
        img1 = cv2.imdecode(img1_array, cv2.IMREAD_COLOR)
        img2 = cv2.imdecode(img2_array, cv2.IMREAD_COLOR)
        if img1 is None or img2 is None:
            raise ValueError("Không thể đọc ảnh. Vui lòng kiểm tra định dạng file.")
        return self.compare_images(img1, img2)

    def encode_image_to_bytes(self, image: np.ndarray, format: str = '.png') -> bytes:
        success, encoded = cv2.imencode(format, image)
        if not success:
            raise ValueError(f"Không thể encode ảnh sang định dạng {format}")
        return encoded.tobytes()
