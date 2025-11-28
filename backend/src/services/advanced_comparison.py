"""
Module so sánh nâng cao giữa Figma design và HTML implementation
Kết hợp nhiều phương pháp: Visual, Layout, Color, Typography
"""
import cv2
import numpy as np
from typing import Dict, List, Tuple
from .image_comparison import ImageComparison
from .utils import ensure_json_serializable
import colorsys


class AdvancedComparison:
    """Class mở rộng để so sánh toàn diện Figma vs HTML"""
    
    def __init__(self, ssim_threshold: float = 0.95):
        """
        Args:
            ssim_threshold: Ngưỡng SSIM
        """
        self.visual_comparison = ImageComparison(threshold=ssim_threshold)
    
    def compare_complete(
        self, 
        figma_img: np.ndarray, 
        html_img: np.ndarray,
        figma_tokens: Dict = None,
        html_css: Dict = None
    ) -> Dict:
        """
        So sánh toàn diện giữa Figma và HTML
        
        Args:
            figma_img: Ảnh từ Figma
            html_img: Ảnh render từ HTML
            figma_tokens: Design tokens từ Figma API (colors, spacing, fonts)
            html_css: CSS properties từ HTML
            
        Returns:
            Dict chứa tất cả kết quả so sánh
        """
        results = {}
        
        # 1. Visual Similarity (SSIM - đã có)
        results['visual'] = self.visual_comparison.compare_images(figma_img, html_img)
        
        # 2. Layout Similarity (vị trí, kích thước các elements)
        results['layout'] = self.compare_layout_structure(figma_img, html_img)
        
        # 3. Color Similarity
        results['colors'] = self.compare_color_distribution(figma_img, html_img)
        
        # 4. Edge/Structure Similarity
        results['structure'] = self.compare_structural_features(figma_img, html_img)
        
        # 5. Design Tokens Matching (nếu có)
        if figma_tokens and html_css:
            results['design_tokens'] = self.compare_design_tokens(figma_tokens, html_css)
        
        # 6. Tính overall score
        results['overall_score'] = self.calculate_overall_score(results)
        
        # Convert tất cả numpy types sang Python native types
        return ensure_json_serializable(results)
    
    def compare_layout_structure(self, img1: np.ndarray, img2: np.ndarray) -> Dict:
        """
        So sánh cấu trúc layout bằng cách detect các bounding boxes
        
        Returns:
            Dict chứa layout similarity score và chi tiết + ảnh visualization
        """
        # Detect objects trong cả 2 ảnh
        boxes1 = self._detect_ui_elements(img1)
        boxes2 = self._detect_ui_elements(img2)
        
        # So sánh số lượng elements
        count_diff = abs(len(boxes1) - len(boxes2))
        
        # So sánh vị trí và kích thước (IoU - Intersection over Union)
        iou_scores, matched_pairs, unmatched1, unmatched2 = self._calculate_box_similarities_detailed(boxes1, boxes2)
        avg_iou = np.mean(iou_scores) if len(iou_scores) > 0 else 0.0
        
        # Tạo visualization ảnh với layout boxes
        layout_viz_figma = self._visualize_layout_boxes(img1, boxes1, matched_pairs, unmatched1, is_figma=True)
        layout_viz_html = self._visualize_layout_boxes(img2, boxes2, matched_pairs, unmatched2, is_figma=False)
        
        return {
            'layout_score': float(avg_iou),
            'figma_elements_count': int(len(boxes1)),
            'html_elements_count': int(len(boxes2)),
            'elements_difference': int(count_diff),
            'matched_elements': int(len(iou_scores)),
            'average_position_accuracy': float(avg_iou),
            'unmatched_figma_elements': int(len(unmatched1)),
            'unmatched_html_elements': int(len(unmatched2)),
            'layout_viz_figma': layout_viz_figma,  # Ảnh với boxes
            'layout_viz_html': layout_viz_html
        }
    
    def _detect_ui_elements(self, image: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        Detect các UI elements trong ảnh (buttons, cards, containers)
        
        Returns:
            List of bounding boxes (x, y, w, h)
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Adaptive threshold để detect edges
        thresh = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY_INV, 11, 2
        )
        
        # Morphological operations để clean up
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        morph = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel, iterations=2)
        
        # Find contours
        contours, _ = cv2.findContours(morph, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Filter và convert thành bounding boxes
        boxes = []
        min_area = 100  # Bỏ qua elements quá nhỏ
        
        for contour in contours:
            if cv2.contourArea(contour) > min_area:
                x, y, w, h = cv2.boundingRect(contour)
                boxes.append((x, y, w, h))
        
        return boxes
    
    def _calculate_box_similarities(
        self, 
        boxes1: List[Tuple[int, int, int, int]], 
        boxes2: List[Tuple[int, int, int, int]]
    ) -> List[float]:
        """
        Tính IoU (Intersection over Union) giữa 2 lists of boxes
        
        Returns:
            List of IoU scores
        """
        iou_scores = []
        
        for box1 in boxes1:
            best_iou = 0.0
            x1, y1, w1, h1 = box1
            
            for box2 in boxes2:
                x2, y2, w2, h2 = box2
                
                # Tính intersection
                x_left = max(x1, x2)
                y_top = max(y1, y2)
                x_right = min(x1 + w1, x2 + w2)
                y_bottom = min(y1 + h1, y2 + h2)
                
                if x_right < x_left or y_bottom < y_top:
                    continue
                
                intersection = (x_right - x_left) * (y_bottom - y_top)
                
                # Tính union
                area1 = w1 * h1
                area2 = w2 * h2
                union = area1 + area2 - intersection
                
                # IoU
                iou = intersection / union if union > 0 else 0
                best_iou = max(best_iou, iou)
            
            if best_iou > 0.3:  # Threshold để coi là matched
                iou_scores.append(best_iou)
        
        return iou_scores
    
    def _calculate_box_similarities_detailed(
        self, 
        boxes1: List[Tuple[int, int, int, int]], 
        boxes2: List[Tuple[int, int, int, int]]
    ) -> Tuple[List[float], List[Tuple[int, int]], List[int], List[int]]:
        """
        Tính IoU chi tiết với thông tin về matched/unmatched boxes
        
        Returns:
            (iou_scores, matched_pairs, unmatched_in_boxes1, unmatched_in_boxes2)
        """
        iou_scores = []
        matched_pairs = []  # List of (idx1, idx2)
        matched_boxes1 = set()
        matched_boxes2 = set()
        
        # Tìm best match cho mỗi box trong boxes1
        for idx1, box1 in enumerate(boxes1):
            best_iou = 0.0
            best_idx2 = -1
            x1, y1, w1, h1 = box1
            
            for idx2, box2 in enumerate(boxes2):
                if idx2 in matched_boxes2:
                    continue  # Đã matched rồi
                    
                x2, y2, w2, h2 = box2
                
                # Tính intersection
                x_left = max(x1, x2)
                y_top = max(y1, y2)
                x_right = min(x1 + w1, x2 + w2)
                y_bottom = min(y1 + h1, y2 + h2)
                
                if x_right < x_left or y_bottom < y_top:
                    continue
                
                intersection = (x_right - x_left) * (y_bottom - y_top)
                
                # Tính union
                area1 = w1 * h1
                area2 = w2 * h2
                union = area1 + area2 - intersection
                
                # IoU
                iou = intersection / union if union > 0 else 0
                if iou > best_iou:
                    best_iou = iou
                    best_idx2 = idx2
            
            # Nếu tìm được match tốt
            if best_iou > 0.3 and best_idx2 >= 0:
                iou_scores.append(best_iou)
                matched_pairs.append((idx1, best_idx2))
                matched_boxes1.add(idx1)
                matched_boxes2.add(best_idx2)
        
        # Tìm unmatched boxes
        unmatched1 = [i for i in range(len(boxes1)) if i not in matched_boxes1]
        unmatched2 = [i for i in range(len(boxes2)) if i not in matched_boxes2]
        
        return iou_scores, matched_pairs, unmatched1, unmatched2
    
    def _visualize_layout_boxes(
        self,
        image: np.ndarray,
        boxes: List[Tuple[int, int, int, int]],
        matched_pairs: List[Tuple[int, int]],
        unmatched_indices: List[int],
        is_figma: bool
    ) -> np.ndarray:
        """
        Vẽ bounding boxes lên ảnh
        - Xanh lá: matched boxes
        - Đỏ: unmatched boxes (thiếu hoặc thừa)
        
        Returns:
            Ảnh đã vẽ boxes
        """
        viz = image.copy()
        
        # Lấy set của matched indices
        if is_figma:
            matched_set = set(pair[0] for pair in matched_pairs)
        else:
            matched_set = set(pair[1] for pair in matched_pairs)
        
        # Vẽ matched boxes (màu xanh lá)
        for idx in matched_set:
            x, y, w, h = boxes[idx]
            cv2.rectangle(viz, (x, y), (x + w, y + h), (0, 255, 0), 2)  # Green
            cv2.putText(viz, f"OK", (x, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        
        # Vẽ unmatched boxes (màu đỏ)
        for idx in unmatched_indices:
            x, y, w, h = boxes[idx]
            cv2.rectangle(viz, (x, y), (x + w, y + h), (0, 0, 255), 3)  # Red, thicker
            label = "Missing" if is_figma else "Extra"
            cv2.putText(viz, label, (x, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
        
        return viz
    
    def compare_color_distribution(self, img1: np.ndarray, img2: np.ndarray) -> Dict:
        """
        So sánh phân bố màu sắc giữa 2 ảnh
        
        Returns:
            Dict chứa color similarity metrics
        """
        # Resize về cùng kích thước
        h, w = img1.shape[:2]
        img2_resized = cv2.resize(img2, (w, h))
        
        # Tính histogram cho từng channel (B, G, R)
        hist1_b = cv2.calcHist([img1], [0], None, [256], [0, 256])
        hist1_g = cv2.calcHist([img1], [1], None, [256], [0, 256])
        hist1_r = cv2.calcHist([img1], [2], None, [256], [0, 256])
        
        hist2_b = cv2.calcHist([img2_resized], [0], None, [256], [0, 256])
        hist2_g = cv2.calcHist([img2_resized], [1], None, [256], [0, 256])
        hist2_r = cv2.calcHist([img2_resized], [2], None, [256], [0, 256])
        
        # Normalize histograms
        hist1_b = cv2.normalize(hist1_b, hist1_b).flatten()
        hist1_g = cv2.normalize(hist1_g, hist1_g).flatten()
        hist1_r = cv2.normalize(hist1_r, hist1_r).flatten()
        
        hist2_b = cv2.normalize(hist2_b, hist2_b).flatten()
        hist2_g = cv2.normalize(hist2_g, hist2_g).flatten()
        hist2_r = cv2.normalize(hist2_r, hist2_r).flatten()
        
        # Tính correlation giữa histograms
        corr_b = cv2.compareHist(hist1_b, hist2_b, cv2.HISTCMP_CORREL)
        corr_g = cv2.compareHist(hist1_g, hist2_g, cv2.HISTCMP_CORREL)
        corr_r = cv2.compareHist(hist1_r, hist2_r, cv2.HISTCMP_CORREL)
        
        avg_correlation = (corr_b + corr_g + corr_r) / 3.0
        
        # Extract dominant colors
        dominant_colors1 = self._extract_dominant_colors(img1)
        dominant_colors2 = self._extract_dominant_colors(img2_resized)
        
        # Tạo color difference visualization
        color_diff_viz = self._visualize_color_differences(img1, img2_resized)
        
        return {
            'color_correlation': float(avg_correlation),
            'blue_channel_similarity': float(corr_b),
            'green_channel_similarity': float(corr_g),
            'red_channel_similarity': float(corr_r),
            'figma_dominant_colors': dominant_colors1,
            'html_dominant_colors': dominant_colors2,
            'color_diff_viz': color_diff_viz  # Ảnh hiển thị vùng màu khác nhau
        }
    
    def _extract_dominant_colors(self, image: np.ndarray, k: int = 5) -> List[List[int]]:
        """
        Extract K dominant colors từ ảnh sử dụng K-means
        
        Returns:
            List of RGB colors
        """
        # Reshape image to be a list of pixels
        pixels = image.reshape(-1, 3).astype(np.float32)
        
        # K-means clustering
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 0.2)
        _, labels, centers = cv2.kmeans(pixels, k, None, criteria, 10, cv2.KMEANS_PP_CENTERS)
        
        # Convert to int and BGR to RGB
        centers = centers.astype(int)
        dominant_colors = [[int(c[2]), int(c[1]), int(c[0])] for c in centers]
        
        return dominant_colors
    
    def _visualize_color_differences(self, img1: np.ndarray, img2: np.ndarray) -> np.ndarray:
        """
        Tạo visualization để highlight vùng có màu sắc khác nhau
        
        Returns:
            Ảnh với vùng khác biệt màu được highlight
        """
        # Convert về Lab color space (tốt hơn cho perceptual difference)
        lab1 = cv2.cvtColor(img1, cv2.COLOR_BGR2LAB)
        lab2 = cv2.cvtColor(img2, cv2.COLOR_BGR2LAB)
        
        # Tính color difference theo Delta E
        diff_l = np.abs(lab1[:, :, 0].astype(float) - lab2[:, :, 0].astype(float))
        diff_a = np.abs(lab1[:, :, 1].astype(float) - lab2[:, :, 1].astype(float))
        diff_b = np.abs(lab1[:, :, 2].astype(float) - lab2[:, :, 2].astype(float))
        
        # Delta E = sqrt(dL^2 + dA^2 + dB^2)
        delta_e = np.sqrt(diff_l**2 + diff_a**2 + diff_b**2)
        
        # Normalize về 0-255
        delta_e_normalized = cv2.normalize(delta_e, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
        
        # Tạo mask cho vùng khác biệt lớn (threshold)
        _, mask = cv2.threshold(delta_e_normalized, 30, 255, cv2.THRESH_BINARY)
        
        # Tạo heatmap màu
        heatmap = cv2.applyColorMap(delta_e_normalized, cv2.COLORMAP_JET)
        
        # Overlay heatmap lên ảnh HTML gốc
        overlay = img2.copy()
        overlay = cv2.addWeighted(overlay, 0.6, heatmap, 0.4, 0)
        
        # Vẽ contours quanh vùng khác biệt lớn
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            if cv2.contourArea(contour) > 50:  # Bỏ qua vùng quá nhỏ
                x, y, w, h = cv2.boundingRect(contour)
                cv2.rectangle(overlay, (x, y), (x + w, y + h), (255, 0, 255), 2)  # Magenta
                cv2.putText(overlay, "Color Diff", (x, y - 5), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 0, 255), 1)
        
        return overlay
    
    def compare_structural_features(self, img1: np.ndarray, img2: np.ndarray) -> Dict:
        """
        So sánh các đặc điểm cấu trúc (edges, corners, lines)
        
        Returns:
            Dict chứa structural similarity metrics
        """
        # Resize về cùng kích thước
        h, w = img1.shape[:2]
        img2_resized = cv2.resize(img2, (w, h))
        
        # Convert to grayscale
        gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(img2_resized, cv2.COLOR_BGR2GRAY)
        
        # Edge detection
        edges1 = cv2.Canny(gray1, 50, 150)
        edges2 = cv2.Canny(gray2, 50, 150)
        
        # So sánh edges
        edge_diff = cv2.absdiff(edges1, edges2)
        edge_similarity = 1.0 - (np.count_nonzero(edge_diff) / edge_diff.size)
        
        # Corner detection
        corners1 = cv2.goodFeaturesToTrack(gray1, maxCorners=100, qualityLevel=0.01, minDistance=10)
        corners2 = cv2.goodFeaturesToTrack(gray2, maxCorners=100, qualityLevel=0.01, minDistance=10)
        
        corners1_count = len(corners1) if corners1 is not None else 0
        corners2_count = len(corners2) if corners2 is not None else 0
        
        # Tạo structure visualization
        structure_viz = self._visualize_structure_differences(
            img2_resized, edges1, edges2, corners1, corners2
        )
        
        return {
            'edge_similarity': float(edge_similarity),
            'figma_corners_count': int(corners1_count),
            'html_corners_count': int(corners2_count),
            'corner_count_difference': int(abs(corners1_count - corners2_count)),
            'structure_viz': structure_viz  # Ảnh với edges/corners highlighted
        }
    
    def _visualize_structure_differences(
        self,
        html_img: np.ndarray,
        edges_figma: np.ndarray,
        edges_html: np.ndarray,
        corners_figma: np.ndarray,
        corners_html: np.ndarray
    ) -> np.ndarray:
        """
        Visualize sự khác biệt về structure (edges & corners)
        
        Returns:
            Ảnh với edges/corners được đánh dấu
        """
        viz = html_img.copy()
        
        # Tính edge differences
        edge_diff = cv2.absdiff(edges_figma, edges_html)
        
        # Tạo overlay cho edges
        # Edges giống nhau: không vẽ
        # Edges khác nhau: vẽ màu đỏ
        edge_overlay = np.zeros_like(viz)
        edge_overlay[edge_diff > 0] = [0, 0, 255]  # Red cho edges khác nhau
        
        # Blend với ảnh gốc
        viz = cv2.addWeighted(viz, 0.7, edge_overlay, 0.3, 0)
        
        # Vẽ corners của Figma (màu xanh dương)
        if corners_figma is not None:
            for corner in corners_figma:
                x, y = corner.ravel()
                cv2.circle(viz, (int(x), int(y)), 5, (255, 0, 0), 1)  # Blue circle
        
        # Vẽ corners của HTML (màu xanh lá)
        if corners_html is not None:
            for corner in corners_html:
                x, y = corner.ravel()
                cv2.circle(viz, (int(x), int(y)), 4, (0, 255, 0), -1)  # Green filled circle
        
        # Thêm legend
        legend_h = 80
        legend = np.ones((legend_h, viz.shape[1], 3), dtype=np.uint8) * 255
        cv2.putText(legend, "Blue circle = Figma corners", (10, 25), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
        cv2.putText(legend, "Green circle = HTML corners", (10, 50), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.putText(legend, "Red overlay = Edge differences", (10, 75), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        # Kết hợp viz với legend
        result = np.vstack([viz, legend])
        
        return result
    
    def compare_design_tokens(self, figma_tokens: Dict, html_css: Dict) -> Dict:
        """
        So sánh design tokens từ Figma API với CSS properties
        
        Args:
            figma_tokens: {
                'colors': ['#FF0000', '#00FF00'],
                'fontSizes': [16, 20, 24],
                'spacing': [8, 16, 24, 32],
                'borderRadius': [4, 8, 16]
            }
            html_css: {
                'colors': ['#FF0000', '#00FF00'],
                'fontSizes': [16, 20, 24],
                'spacing': [8, 16, 24],
                'borderRadius': [4, 8]
            }
            
        Returns:
            Dict với token matching scores
        """
        results = {}
        
        # So sánh colors
        if 'colors' in figma_tokens and 'colors' in html_css:
            results['color_match'] = self._compare_color_tokens(
                figma_tokens['colors'], 
                html_css['colors']
            )
        
        # So sánh font sizes
        if 'fontSizes' in figma_tokens and 'fontSizes' in html_css:
            results['font_size_match'] = self._compare_numeric_tokens(
                figma_tokens['fontSizes'], 
                html_css['fontSizes']
            )
        
        # So sánh spacing
        if 'spacing' in figma_tokens and 'spacing' in html_css:
            results['spacing_match'] = self._compare_numeric_tokens(
                figma_tokens['spacing'], 
                html_css['spacing']
            )
        
        # So sánh border radius
        if 'borderRadius' in figma_tokens and 'borderRadius' in html_css:
            results['border_radius_match'] = self._compare_numeric_tokens(
                figma_tokens['borderRadius'], 
                html_css['borderRadius']
            )
        
        # Tính overall token matching score
        scores = [v['match_percentage'] for v in results.values() if 'match_percentage' in v]
        results['overall_token_match'] = float(np.mean(scores)) if scores else 0.0
        
        return results
    
    def _compare_color_tokens(self, colors1: List[str], colors2: List[str]) -> Dict:
        """So sánh 2 lists màu sắc"""
        matched = 0
        total = len(colors1)
        
        for c1 in colors1:
            if c1.upper() in [c2.upper() for c2 in colors2]:
                matched += 1
        
        return {
            'figma_colors': colors1,
            'html_colors': colors2,
            'matched_count': int(matched),
            'total_figma_colors': int(total),
            'match_percentage': float((matched / total * 100) if total > 0 else 0.0)
        }
    
    def _compare_numeric_tokens(self, values1: List[float], values2: List[float]) -> Dict:
        """So sánh 2 lists giá trị numeric (font-size, spacing, etc.)"""
        matched = 0
        total = len(values1)
        tolerance = 2  # Cho phép sai số 2px
        
        for v1 in values1:
            for v2 in values2:
                if abs(v1 - v2) <= tolerance:
                    matched += 1
                    break
        
        return {
            'figma_values': values1,
            'html_values': values2,
            'matched_count': int(matched),
            'total_figma_values': int(total),
            'match_percentage': float((matched / total * 100) if total > 0 else 0.0)
        }
    
    def calculate_overall_score(self, results: Dict) -> Dict:
        """
        Tính tổng điểm đánh giá độ tương đồng
        
        Weights:
        - Visual (SSIM): 40%
        - Layout: 25%
        - Colors: 20%
        - Structure: 15%
        - Design Tokens (nếu có): bonus
        """
        weights = {
            'visual': 0.40,
            'layout': 0.25,
            'colors': 0.20,
            'structure': 0.15
        }
        
        scores = {}
        
        # Visual score (SSIM)
        if 'visual' in results:
            scores['visual'] = results['visual']['ssim_score']
        
        # Layout score
        if 'layout' in results:
            scores['layout'] = results['layout']['layout_score']
        
        # Color score
        if 'colors' in results:
            scores['colors'] = results['colors']['color_correlation']
        
        # Structure score
        if 'structure' in results:
            scores['structure'] = results['structure']['edge_similarity']
        
        # Tính weighted average
        total_score = 0.0
        total_weight = 0.0
        
        for key, weight in weights.items():
            if key in scores:
                total_score += scores[key] * weight
                total_weight += weight
        
        final_score = total_score / total_weight if total_weight > 0 else 0.0
        
        # Bonus từ design tokens (nếu có)
        token_bonus = 0.0
        if 'design_tokens' in results:
            token_match = results['design_tokens'].get('overall_token_match', 0.0)
            token_bonus = (token_match / 100) * 0.1  # Max 10% bonus
        
        final_score = min(1.0, final_score + token_bonus)
        
        return {
            'overall_score': float(final_score),
            'visual_score': float(scores.get('visual', 0.0)),
            'layout_score': float(scores.get('layout', 0.0)),
            'color_score': float(scores.get('colors', 0.0)),
            'structure_score': float(scores.get('structure', 0.0)),
            'token_bonus': float(token_bonus),
            'grade': self._get_grade(final_score),
            'recommendation': self._get_recommendation(final_score, results)
        }
    
    def _get_grade(self, score: float) -> str:
        """Chuyển score thành grade"""
        if score >= 0.95:
            return 'A+ (Excellent)'
        elif score >= 0.90:
            return 'A (Very Good)'
        elif score >= 0.85:
            return 'B+ (Good)'
        elif score >= 0.80:
            return 'B (Acceptable)'
        elif score >= 0.70:
            return 'C (Needs Improvement)'
        else:
            return 'D (Poor - Major Differences)'
    
    def _get_recommendation(self, score: float, results: Dict) -> str:
        """Đưa ra recommendation dựa trên kết quả"""
        recommendations = []
        
        # Visual
        if 'visual' in results and results['visual']['ssim_score'] < 0.90:
            recommendations.append("Visual appearance differs significantly from design")
        
        # Layout
        if 'layout' in results and results['layout']['layout_score'] < 0.80:
            recommendations.append("Layout structure needs adjustment")
            if results['layout']['elements_difference'] > 3:
                recommendations.append(f"Element count mismatch: {int(results['layout']['elements_difference'])} elements")
        
        # Colors
        if 'colors' in results and results['colors']['color_correlation'] < 0.85:
            recommendations.append("Color scheme doesn't match design")
        
        # Structure
        if 'structure' in results and results['structure']['edge_similarity'] < 0.80:
            recommendations.append("Structural elements (borders, edges) need review")
        
        if not recommendations:
            return "Implementation matches design well. Good job!"
        
        return " | ".join(recommendations)
