"""
Utility functions để convert numpy types sang Python native types
Giải quyết vấn đề FastAPI JSON serialization
"""
import numpy as np
from typing import Any, Dict, List, Union


def convert_numpy_types(obj: Any, preserve_arrays: bool = False) -> Any:
    """
    Recursively convert numpy types to Python native types
    
    Args:
        obj: Object có thể chứa numpy types
        preserve_arrays: Nếu True, giữ nguyên numpy arrays (để encode ảnh sau)
        
    Returns:
        Object với tất cả numpy types đã convert
    """
    if isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        # Nếu preserve_arrays=True, giữ nguyên array (cho ảnh)
        if preserve_arrays:
            return obj
        return obj.tolist()
    elif isinstance(obj, np.bool_):
        return bool(obj)
    elif isinstance(obj, dict):
        return {key: convert_numpy_types(value, preserve_arrays) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy_types(item, preserve_arrays) for item in obj]
    elif isinstance(obj, tuple):
        return tuple(convert_numpy_types(item, preserve_arrays) for item in obj)
    else:
        return obj


def ensure_json_serializable(data: Dict, preserve_image_keys: List[str] = None) -> Dict:
    """
    Đảm bảo dict có thể serialize thành JSON
    
    Args:
        data: Dictionary cần serialize
        preserve_image_keys: List các key chứa ảnh (numpy array) cần giữ nguyên
        
    Returns:
        Dictionary đã clean với Python native types
    """
    if preserve_image_keys is None:
        preserve_image_keys = [
            'diff_image', 'diff_colored', 'html_original', 'highlighted_diff',
            'layout_viz_figma', 'layout_viz_html',  # Layout visualizations
            'color_diff_viz',  # Color difference visualization
            'structure_viz'  # Structure visualization
        ]
    
    result = {}
    for key, value in data.items():
        if isinstance(value, dict):
            # Nếu dict này có thể chứa ảnh, check từng key
            if key in ['visual', 'layout', 'colors', 'structure']:
                # Với các dict này, giữ nguyên các numpy arrays
                result[key] = {}
                for vkey, vvalue in value.items():
                    if vkey in preserve_image_keys and isinstance(vvalue, np.ndarray):
                        result[key][vkey] = vvalue  # Giữ nguyên numpy array
                    else:
                        result[key][vkey] = convert_numpy_types(vvalue, preserve_arrays=False)
            else:
                result[key] = ensure_json_serializable(value, preserve_image_keys)
        else:
            result[key] = convert_numpy_types(value, preserve_arrays=False)
    
    return result
