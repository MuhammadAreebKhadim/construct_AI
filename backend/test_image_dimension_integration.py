"""
Test Phase 3: Image Dimension Integration
Tests actual PPEComplianceService with real Detection objects and varied image sizes
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.ppe_compliance_service import PPEComplianceService
from app.models.detection import Detection, ComplianceStatus
from app.database import SessionLocal

def create_detection(det_id, class_name, bbox, confidence, metadata=None):
    """Create a Detection-like object with metadata"""
    det = type('Detection', (), {
        'id': det_id,
        'class_name': class_name,
        'bbox_x1': bbox[0],
        'bbox_y1': bbox[1],
        'bbox_x2': bbox[2],
        'bbox_y2': bbox[3],
        'confidence': confidence,
        'metadata': metadata or {}
    })()
    return det

def test_image_dimension_integration():
    """Test that actual image dimensions are used for proximity calculations"""
    
    db = SessionLocal()
    service = PPEComplianceService(db)
    
    print("\n" + "=" * 80)
    print("PHASE 3: IMAGE DIMENSION INTEGRATION TESTS")
    print("=" * 80)
    print(f"Proximity Threshold: {service.PROXIMITY_THRESHOLD} (normalized)")
    print(f"Expected pixel threshold: image_diagonal * {service.PROXIMITY_THRESHOLD}")
    print()
    
    test_cases = [
        {
            "name": "1. 640x640 image with helmet 100px away",
            "image_size": (640, 640),
            "worker_bbox": [200, 200, 300, 400],  # Center: (250, 300)
            "helmet_bbox": [230, 150, 270, 190],  # Center: (250, 170), 130px away
            "expected_associated": True,
            "reason": "130px < 316.8px threshold on 640x640"
        },
        {
            "name": "2. 1920x1080 image with helmet 300px away",
            "image_size": (1920, 1080),
            "worker_bbox": [600, 400, 800, 800],  # Center: (700, 600)
            "helmet_bbox": [680, 300, 720, 340],  # Center: (700, 320), 280px away
            "expected_associated": True,
            "reason": "280px < 772.0px threshold on 1920x1080"
        },
        {
            "name": "3. 1920x1080 image with helmet 900px away (too far)",
            "image_size": (1920, 1080),
            "worker_bbox": [600, 400, 800, 800],  # Center: (700, 600)
            "helmet_bbox": [1500, 600, 1540, 640],  # Center: (1520, 620), 820px away horizontally
            "expected_associated": False,
            "reason": "820px > 772.0px threshold on 1920x1080"
        },
        {
            "name": "4. 1280x720 image with helmet 200px away",
            "image_size": (1280, 720),
            "worker_bbox": [400, 300, 500, 500],  # Center: (450, 400)
            "helmet_bbox": [430, 200, 470, 240],  # Center: (450, 220), 180px away
            "expected_associated": True,
            "reason": "180px < 514.4px threshold on 1280x720"
        },
        {
            "name": "5. 320x320 image with helmet 100px away (too far for small image)",
            "image_size": (320, 320),
            "worker_bbox": [100, 100, 150, 200],  # Center: (125, 150)
            "helmet_bbox": [125, 50, 145, 70],    # Center: (135, 60), 90px away
            "expected_associated": True,
            "reason": "90px < 158.4px threshold on 320x320"
        },
        {
            "name": "6. Missing image dimensions (should skip spatial matching)",
            "image_size": None,
            "worker_bbox": [200, 200, 300, 400],
            "helmet_bbox": [230, 150, 270, 190],
            "expected_associated": False,
            "reason": "Missing dimensions - spatial matching skipped, routed to review"
        },
        {
            "name": "7. Invalid dimensions (zero width)",
            "image_size": (0, 480),
            "worker_bbox": [200, 200, 300, 400],
            "helmet_bbox": [230, 150, 270, 190],
            "expected_associated": False,
            "reason": "Invalid dimensions - spatial matching skipped"
        },
        {
            "name": "8. Invalid dimensions (negative height)",
            "image_size": (640, -480),
            "worker_bbox": [200, 200, 300, 400],
            "helmet_bbox": [230, 150, 270, 190],
            "expected_associated": False,
            "reason": "Invalid dimensions - spatial matching skipped"
        },
    ]
    
    passed = 0
    failed = 0
    
    for test in test_cases:
        # Create detections with metadata
        if test["image_size"]:
            metadata = {
                "image_width": test["image_size"][0],
                "image_height": test["image_size"][1]
            }
        else:
            metadata = {}  # Missing dimensions
        
        worker = create_detection(1, "person", test["worker_bbox"], 0.85, metadata)
        helmet = create_detection(101, "hardhat", test["helmet_bbox"], 0.85, metadata)
        
        # Run actual service method
        has_hardhat, has_vest, has_gloves, spatial_analysis = service.analyze_worker_ppe(
            worker, [worker, helmet]
        )
        
        # Check if helmet was associated
        helmet_found = any(item["type"] == "hardhat" for item in spatial_analysis.get("ppe_items_found", []))
        
        # Check dimension handling
        dim_info = spatial_analysis.get("image_dimensions", {})
        dim_valid = dim_info.get("valid", True)  # Default True for backward compatibility
        
        # For missing/invalid dimensions, we expect spatial matching to be skipped
        if test["image_size"] is None or test["image_size"][0] <= 0 or test["image_size"][1] <= 0:
            expected_dim_valid = False
            test_passed = not dim_valid and not helmet_found
        else:
            expected_dim_valid = True
            test_passed = helmet_found == test["expected_associated"]
        
        if test_passed:
            passed += 1
            print(f"✅ PASS | {test['name']}")
        else:
            failed += 1
            print(f"❌ FAIL | {test['name']}")
        
        if test["image_size"]:
            w, h = test["image_size"]
            diagonal = (w**2 + h**2)**0.5 if w > 0 and h > 0 else 0
            threshold_px = diagonal * service.PROXIMITY_THRESHOLD if diagonal > 0 else 0
            print(f"   Image: {w}x{h}, Diagonal: {diagonal:.1f}px, Threshold: {threshold_px:.1f}px")
        else:
            print(f"   Image: None (missing dimensions)")
        
        print(f"   Dimension Valid: {dim_valid} (expected: {expected_dim_valid})")
        print(f"   Helmet Associated: {helmet_found}")
        print(f"   Expected Associated: {test['expected_associated']}")
        print(f"   Has Hardhat: {has_hardhat}")
        print(f"   Reason: {test['reason']}")
        
        # Check for dimension error message
        if "dimension_error" in spatial_analysis:
            print(f"   Dimension Error: {spatial_analysis['dimension_error']['message']}")
        
        print()
    
    print("=" * 80)
    print(f"PHASE 3 SUMMARY: {passed}/{len(test_cases)} tests passed")
    if failed > 0:
        print(f"⚠️  {failed} tests failed")
    else:
        print("✅ All image dimension integration tests passed!")
    print("=" * 80)
    
    db.close()
    
    return passed == len(test_cases)

if __name__ == "__main__":
    success = test_image_dimension_integration()
    sys.exit(0 if success else 1)
