"""
Controller xử lý so sánh ảnh
"""
from flask import jsonify, request
from services.image_comparison import ImageComparison, create_comparison_result_dict
from werkzeug.utils import secure_filename
import os


class ComparisonController:
    """Controller xử lý logic so sánh ảnh"""
    
    def __init__(self):
        self.comparison = ImageComparison(threshold=0.95)
        self.allowed_extensions = {'png', 'jpg', 'jpeg', 'webp'}
    
    def allowed_file(self, filename: str) -> bool:
        """Kiểm tra file có phải là ảnh hợp lệ không"""
        return '.' in filename and \
               filename.rsplit('.', 1)[1].lower() in self.allowed_extensions
    
    def compare_images(self):
        """
        API endpoint để so sánh 2 ảnh
        Nhận: 2 file ảnh (figma_image, html_image)
        Trả về: JSON chứa SSIM score và ảnh diff
        """
        try:
            # Kiểm tra xem có file được upload không
            if 'figma_image' not in request.files or 'html_image' not in request.files:
                return jsonify({
                    'error': 'Thiếu file ảnh. Cần có figma_image và html_image'
                }), 400
            
            figma_file = request.files['figma_image']
            html_file = request.files['html_image']
            
            # Kiểm tra file có tên không
            if figma_file.filename == '' or html_file.filename == '':
                return jsonify({
                    'error': 'File ảnh không có tên'
                }), 400
            
            # Kiểm tra định dạng file
            if not (self.allowed_file(figma_file.filename) and 
                    self.allowed_file(html_file.filename)):
                return jsonify({
                    'error': 'Định dạng file không hợp lệ. Chỉ chấp nhận: png, jpg, jpeg, webp'
                }), 400
            
            # Đọc bytes từ file
            figma_bytes = figma_file.read()
            html_bytes = html_file.read()
            
            # So sánh ảnh
            result = self.comparison.compare_from_bytes(figma_bytes, html_bytes)
            
            # Tạo response với ảnh đã encode base64
            response_data = create_comparison_result_dict(result, self.comparison)
            
            return jsonify({
                'success': True,
                'data': response_data
            }), 200
            
        except ValueError as e:
            return jsonify({
                'error': str(e)
            }), 400
            
        except Exception as e:
            return jsonify({
                'error': f'Lỗi khi xử lý ảnh: {str(e)}'
            }), 500
    
    def compare_from_urls(self):
        """
        API endpoint để so sánh 2 ảnh từ URL
        Nhận: JSON {figma_url, html_url}
        Trả về: JSON chứa SSIM score và ảnh diff
        """
        try:
            import requests
            
            data = request.get_json()
            
            if not data or 'figma_url' not in data or 'html_url' not in data:
                return jsonify({
                    'error': 'Thiếu figma_url hoặc html_url'
                }), 400
            
            figma_url = data['figma_url']
            html_url = data['html_url']
            
            # Download ảnh từ URL
            figma_response = requests.get(figma_url, timeout=10)
            html_response = requests.get(html_url, timeout=10)
            
            if figma_response.status_code != 200 or html_response.status_code != 200:
                return jsonify({
                    'error': 'Không thể tải ảnh từ URL'
                }), 400
            
            figma_bytes = figma_response.content
            html_bytes = html_response.content
            
            # So sánh ảnh
            result = self.comparison.compare_from_bytes(figma_bytes, html_bytes)
            
            # Tạo response với ảnh đã encode base64
            response_data = create_comparison_result_dict(result, self.comparison)
            
            return jsonify({
                'success': True,
                'data': response_data
            }), 200
            
        except requests.RequestException as e:
            return jsonify({
                'error': f'Lỗi khi tải ảnh: {str(e)}'
            }), 400
            
        except ValueError as e:
            return jsonify({
                'error': str(e)
            }), 400
            
        except Exception as e:
            return jsonify({
                'error': f'Lỗi khi xử lý ảnh: {str(e)}'
            }), 500
