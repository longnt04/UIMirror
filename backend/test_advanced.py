"""
Script test nhanh cho advanced comparison
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.services.advanced_comparison import AdvancedComparison
import cv2
import numpy as np


def test_advanced_comparison():
    """Test advanced comparison với 2 ảnh giống nhau"""
    print("🧪 Testing Advanced Comparison...")
    
    # Tạo 2 ảnh test đơn giản
    img1 = np.ones((200, 200, 3), dtype=np.uint8) * 255  # White image
    img2 = np.ones((200, 200, 3), dtype=np.uint8) * 255  # White image
    
    # Add some shapes
    cv2.rectangle(img1, (50, 50), (150, 150), (255, 0, 0), -1)  # Blue rect
    cv2.rectangle(img2, (50, 50), (150, 150), (255, 0, 0), -1)  # Blue rect
    
    # Test comparison
    comparison = AdvancedComparison()
    result = comparison.compare_complete(img1, img2)
    
    print("\n✅ Test Results:")
    print(f"Overall Score: {result['overall_score']['overall_score']:.4f}")
    print(f"Grade: {result['overall_score']['grade']}")
    print(f"Visual Score: {result['overall_score']['visual_score']:.4f}")
    print(f"Layout Score: {result['overall_score']['layout_score']:.4f}")
    print(f"Color Score: {result['overall_score']['color_score']:.4f}")
    print(f"Structure Score: {result['overall_score']['structure_score']:.4f}")
    print(f"\nRecommendation: {result['overall_score']['recommendation']}")
    
    # Check data types
    print("\n🔍 Checking data types...")
    import json
    try:
        json_str = json.dumps(result)
        print("✅ All data types are JSON serializable!")
        print(f"JSON size: {len(json_str)} bytes")
    except Exception as e:
        print(f"❌ JSON serialization failed: {e}")
        return False
    
    return True


if __name__ == "__main__":
    success = test_advanced_comparison()
    sys.exit(0 if success else 1)
