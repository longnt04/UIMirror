"""
Controller xử lý so sánh nâng cao giữa Figma và HTML
Hỗ trợ: Visual + Layout + Color + Structure + Design Tokens
"""
from flask import jsonify, request
from services.image_comparison import ImageComparison, create_comparison_result_dict
from services.advanced_comparison import AdvancedComparison
import cv2
import numpy as np
import base64


class AdvancedComparisonController:
    """Controller xử lý so sánh toàn diện Figma vs HTML"""
    
    def __init__(self):
        self.advanced_comparison = AdvancedComparison(ssim_threshold=0.95)
        self.allowed_extensions = {'png', 'jpg', 'jpeg', 'webp'}
    
    def allowed_file(self, filename: str) -> bool:
        """Kiểm tra file có phải là ảnh hợp lệ không"""
        return '.' in filename and \
               filename.rsplit('.', 1)[1].lower() in self.allowed_extensions
    
    def compare_complete(self):
        """
        API endpoint để so sánh toàn diện Figma vs HTML
        
        Request:
        - figma_image: File ảnh từ Figma
        - html_image: File ảnh render từ HTML
        - figma_tokens (optional): JSON design tokens từ Figma API
        - html_css (optional): JSON CSS properties
        
        Response:
        - Visual similarity (SSIM)
        - Layout similarity (IoU)
        - Color distribution
        - Structural features
        - Design tokens matching (nếu có)
        - Overall score & recommendation
        """
        try:
            # 1. Kiểm tra files
            if 'figma_image' not in request.files or 'html_image' not in request.files:
                return jsonify({
                    'error': 'Thiếu file ảnh. Cần có figma_image và html_image'
                }), 400
            
            figma_file = request.files['figma_image']
            html_file = request.files['html_image']
            
            # Validate files
            if figma_file.filename == '' or html_file.filename == '':
                return jsonify({'error': 'File ảnh không có tên'}), 400
            
            if not (self.allowed_file(figma_file.filename) and 
                    self.allowed_file(html_file.filename)):
                return jsonify({
                    'error': 'Định dạng file không hợp lệ. Chỉ chấp nhận: png, jpg, jpeg, webp'
                }), 400
            
            # 2. Đọc ảnh
            figma_bytes = figma_file.read()
            html_bytes = html_file.read()
            
            figma_array = np.frombuffer(figma_bytes, np.uint8)
            html_array = np.frombuffer(html_bytes, np.uint8)
            
            figma_img = cv2.imdecode(figma_array, cv2.IMREAD_COLOR)
            html_img = cv2.imdecode(html_array, cv2.IMREAD_COLOR)
            
            if figma_img is None or html_img is None:
                return jsonify({
                    'error': 'Không thể đọc ảnh. Vui lòng kiểm tra định dạng file.'
                }), 400
            
            # 3. Lấy design tokens (nếu có)
            figma_tokens = None
            html_css = None
            
            if 'figma_tokens' in request.form:
                import json
                try:
                    figma_tokens = json.loads(request.form['figma_tokens'])
                except json.JSONDecodeError:
                    pass
            
            if 'html_css' in request.form:
                import json
                try:
                    html_css = json.loads(request.form['html_css'])
                except json.JSONDecodeError:
                    pass
            
            # 4. So sánh toàn diện
            result = self.advanced_comparison.compare_complete(
                figma_img, 
                html_img,
                figma_tokens,
                html_css
            )
            
            # 5. Encode các ảnh trong visual comparison
            if 'visual' in result:
                visual = result['visual']
                visual['diff_image'] = self._encode_image(visual['diff_image'])
                visual['diff_colored'] = self._encode_image(visual['diff_colored'])
                visual['html_original'] = self._encode_image(visual['html_original'])
                visual['highlighted_diff'] = self._encode_image(visual['highlighted_diff'])
            
            return jsonify({
                'success': True,
                'data': result
            }), 200
            
        except ValueError as e:
            return jsonify({'error': str(e)}), 400
        except Exception as e:
            return jsonify({'error': f'Lỗi khi xử lý: {str(e)}'}), 500
    
    def compare_from_urls_advanced(self):
        """
        API endpoint để so sánh từ URL với advanced metrics
        
        Request JSON:
        {
            "figma_url": "https://...",
            "html_url": "https://...",
            "figma_tokens": {...},  // optional
            "html_css": {...}        // optional
        }
        """
        try:
            import requests
            
            data = request.get_json()
            
            if not data or 'figma_url' not in data or 'html_url' not in data:
                return jsonify({
                    'error': 'Thiếu figma_url hoặc html_url'
                }), 400
            
            # Download ảnh
            figma_response = requests.get(data['figma_url'], timeout=10)
            html_response = requests.get(data['html_url'], timeout=10)
            
            if figma_response.status_code != 200 or html_response.status_code != 200:
                return jsonify({'error': 'Không thể tải ảnh từ URL'}), 400
            
            # Decode ảnh
            figma_array = np.frombuffer(figma_response.content, np.uint8)
            html_array = np.frombuffer(html_response.content, np.uint8)
            
            figma_img = cv2.imdecode(figma_array, cv2.IMREAD_COLOR)
            html_img = cv2.imdecode(html_array, cv2.IMREAD_COLOR)
            
            if figma_img is None or html_img is None:
                return jsonify({'error': 'Không thể đọc ảnh từ URL'}), 400
            
            # Lấy tokens nếu có
            figma_tokens = data.get('figma_tokens')
            html_css = data.get('html_css')
            
            # So sánh
            result = self.advanced_comparison.compare_complete(
                figma_img, 
                html_img,
                figma_tokens,
                html_css
            )
            
            # Encode ảnh
            if 'visual' in result:
                visual = result['visual']
                visual['diff_image'] = self._encode_image(visual['diff_image'])
                visual['diff_colored'] = self._encode_image(visual['diff_colored'])
                visual['html_original'] = self._encode_image(visual['html_original'])
                visual['highlighted_diff'] = self._encode_image(visual['highlighted_diff'])
            
            return jsonify({
                'success': True,
                'data': result
            }), 200
            
        except requests.RequestException as e:
            return jsonify({'error': f'Lỗi khi tải ảnh: {str(e)}'}), 400
        except Exception as e:
            return jsonify({'error': f'Lỗi khi xử lý: {str(e)}'}), 500
    
    def get_quick_score(self):
        """
        API endpoint để lấy quick score (chỉ overall score, không trả ảnh)
        Dùng cho testing nhanh
        
        Request: 2 file ảnh
        Response: Overall score + grade + recommendation
        """
        try:
            if 'figma_image' not in request.files or 'html_image' not in request.files:
                return jsonify({
                    'error': 'Thiếu file ảnh'
                }), 400
            
            # Đọc ảnh
            figma_bytes = request.files['figma_image'].read()
            html_bytes = request.files['html_image'].read()
            
            figma_array = np.frombuffer(figma_bytes, np.uint8)
            html_array = np.frombuffer(html_bytes, np.uint8)
            
            figma_img = cv2.imdecode(figma_array, cv2.IMREAD_COLOR)
            html_img = cv2.imdecode(html_array, cv2.IMREAD_COLOR)
            
            if figma_img is None or html_img is None:
                return jsonify({'error': 'Không thể đọc ảnh'}), 400
            
            # So sánh (không cần tokens cho quick score)
            result = self.advanced_comparison.compare_complete(figma_img, html_img)
            
            # Chỉ trả overall score
            return jsonify({
                'success': True,
                'data': {
                    'overall_score': result['overall_score'],
                    'summary': {
                        'ssim': result['visual']['ssim_score'],
                        'layout': result['layout']['layout_score'],
                        'color': result['colors']['color_correlation'],
                        'structure': result['structure']['edge_similarity']
                    }
                }
            }), 200
            
        except Exception as e:
            return jsonify({'error': f'Lỗi: {str(e)}'}), 500
    
    def _encode_image(self, image: np.ndarray) -> str:
        """
        Encode numpy array thành base64 string
        """
        success, encoded = cv2.imencode('.png', image)
        if not success:
            raise ValueError("Không thể encode ảnh")
        return base64.b64encode(encoded.tobytes()).decode('utf-8')
