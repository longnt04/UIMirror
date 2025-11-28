"""
Test script đơn giản để test numpy type conversion
"""
import numpy as np
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.services.utils import ensure_json_serializable


def test_conversion():
    print("🧪 Testing numpy type conversion...")
    
    # Test data với các numpy types
    test_data = {
        'visual': {
            'ssim_score': np.float64(0.95),
            'is_similar': np.bool_(True),
            'num_differences': np.int64(12),
            'diff_image': np.ones((10, 10, 3), dtype=np.uint8),  # Numpy array - should preserve
            'diff_colored': np.ones((10, 10, 3), dtype=np.uint8),
            'html_original': np.ones((10, 10, 3), dtype=np.uint8),
            'highlighted_diff': np.ones((10, 10, 3), dtype=np.uint8),
        },
        'layout': {
            'layout_score': np.float64(0.88),
            'figma_elements_count': np.int64(25),
            'html_elements_count': np.int64(24),
        },
        'colors': {
            'color_correlation': np.float64(0.93),
            'figma_dominant_colors': [[255, 0, 0], [0, 255, 0]],
        }
    }
    
    print("\n📝 Original data types:")
    print(f"  ssim_score: {type(test_data['visual']['ssim_score'])}")
    print(f"  is_similar: {type(test_data['visual']['is_similar'])}")
    print(f"  num_differences: {type(test_data['visual']['num_differences'])}")
    print(f"  diff_image: {type(test_data['visual']['diff_image'])} shape={test_data['visual']['diff_image'].shape}")
    
    # Convert
    result = ensure_json_serializable(test_data)
    
    print("\n✅ Converted data types:")
    print(f"  ssim_score: {type(result['visual']['ssim_score'])} = {result['visual']['ssim_score']}")
    print(f"  is_similar: {type(result['visual']['is_similar'])} = {result['visual']['is_similar']}")
    print(f"  num_differences: {type(result['visual']['num_differences'])} = {result['visual']['num_differences']}")
    print(f"  diff_image: {type(result['visual']['diff_image'])} shape={result['visual']['diff_image'].shape}")
    
    # Check if images are still numpy arrays
    if isinstance(result['visual']['diff_image'], np.ndarray):
        print("\n✅ Images preserved as numpy arrays!")
    else:
        print("\n❌ Images were converted to lists!")
        return False
    
    # Check if other values are Python natives
    if isinstance(result['visual']['ssim_score'], float):
        print("✅ Floats converted to Python float!")
    else:
        print(f"❌ Float is still: {type(result['visual']['ssim_score'])}")
        return False
    
    if isinstance(result['visual']['is_similar'], bool):
        print("✅ Bool converted to Python bool!")
    else:
        print(f"❌ Bool is still: {type(result['visual']['is_similar'])}")
        return False
    
    if isinstance(result['visual']['num_differences'], int):
        print("✅ Int converted to Python int!")
    else:
        print(f"❌ Int is still: {type(result['visual']['num_differences'])}")
        return False
    
    print("\n🎉 All tests passed!")
    return True


if __name__ == "__main__":
    success = test_conversion()
    sys.exit(0 if success else 1)
