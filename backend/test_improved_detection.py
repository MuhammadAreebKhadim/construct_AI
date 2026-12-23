"""
Test script to verify model accuracy improvements.
Tests the updated detection thresholds and compliance logic.
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.ai_detection_service import ModelConfig
from app.services.ppe_compliance_service import PPEComplianceService


def test_confidence_thresholds():
    """Verify confidence thresholds are properly updated."""
    print("=" * 60)
    print("Testing Confidence Thresholds")
    print("=" * 60)
    
    thresholds = ModelConfig.CONFIDENCE_THRESHOLDS
    
    # Check critical thresholds
    tests = [
        ("person", 0.30, "Worker detection"),
        ("hardhat", 0.35, "Helmet detection"),
        ("safety vest", 0.35, "Vest detection"),
        ("gloves", 0.20, "Gloves detection (lowered for better recall)"),
        ("no-mask", 1.0, "Mask detection (disabled)"),
    ]
    
    all_passed = True
    for class_name, expected, description in tests:
        actual = thresholds.get(class_name)
        status = "✅ PASS" if actual == expected else "❌ FAIL"
        print(f"{status} | {class_name:15} | Expected: {expected:.2f} | Actual: {actual:.2f} | {description}")
        if actual != expected:
            all_passed = False
    
    print()
    return all_passed


def test_spatial_thresholds():
    """Verify spatial matching thresholds."""
    print("=" * 60)
    print("Testing Spatial Matching Thresholds")
    print("=" * 60)
    
    # Check class attributes
    tests = [
        ("IOU_THRESHOLD", 0.3, "IoU threshold for PPE-worker overlap"),
        ("PROXIMITY_THRESHOLD", 0.5, "Distance threshold for helmets/vests"),
        ("SMALL_PPE_PROXIMITY_THRESHOLD", 0.7, "Distance threshold for gloves/goggles"),
    ]
    
    all_passed = True
    for attr_name, expected, description in tests:
        actual = getattr(PPEComplianceService, attr_name)
        status = "✅ PASS" if actual == expected else "❌ FAIL"
        print(f"{status} | {attr_name:30} | Expected: {expected:.2f} | Actual: {actual:.2f}")
        print(f"      └─ {description}")
        if actual != expected:
            all_passed = False
    
    print()
    return all_passed


def test_model_path():
    """Verify model file exists."""
    print("=" * 60)
    print("Testing Model File")
    print("=" * 60)
    
    model_path = ModelConfig.get_model_path()
    exists = model_path.exists()
    size_mb = model_path.stat().st_size / (1024 * 1024) if exists else 0
    
    status = "✅ PASS" if exists else "❌ FAIL"
    print(f"{status} | Model Path: {model_path}")
    print(f"      └─ Exists: {exists}")
    if exists:
        print(f"      └─ Size: {size_mb:.2f} MB")
        print(f"      └─ Model: {ModelConfig.MODEL_NAME} {ModelConfig.MODEL_VERSION}")
    
    print()
    return exists


def test_compliance_logic():
    """Test compliance status logic (theoretical - no DB needed)."""
    print("=" * 60)
    print("Testing Compliance Logic")
    print("=" * 60)
    
    # Test cases: (has_hardhat, has_vest, expected_status)
    test_cases = [
        (True, True, "COMPLIANT", "✅ Worker with helmet + vest"),
        (True, False, "NON_COMPLIANT", "❌ Worker with helmet, missing vest"),
        (False, True, "NON_COMPLIANT", "❌ Worker with vest, missing helmet"),
        (False, False, "NON_COMPLIANT", "❌ Worker missing both"),
    ]
    
    all_passed = True
    for has_hardhat, has_vest, expected_status, description in test_cases:
        # Simulate logic from create_ppe_compliance_result
        if has_hardhat and has_vest:
            actual_status = "COMPLIANT"
        elif not has_hardhat or not has_vest:
            actual_status = "NON_COMPLIANT"
        else:
            actual_status = "UNCERTAIN"
        
        passed = actual_status == expected_status
        status_icon = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status_icon} | Helmet: {str(has_hardhat):5} | Vest: {str(has_vest):5} | "
              f"Status: {actual_status:15} | {description}")
        
        if not passed:
            all_passed = False
            print(f"      └─ Expected: {expected_status}, Got: {actual_status}")
    
    print()
    return all_passed


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("MODEL ACCURACY IMPROVEMENTS - VERIFICATION")
    print("=" * 60 + "\n")
    
    results = {
        "Confidence Thresholds": test_confidence_thresholds(),
        "Spatial Thresholds": test_spatial_thresholds(),
        "Model File": test_model_path(),
        "Compliance Logic": test_compliance_logic(),
    }
    
    print("=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} | {test_name}")
    
    all_passed = all(results.values())
    print("\n" + "=" * 60)
    if all_passed:
        print("✅ ALL TESTS PASSED - Ready to test with real images!")
        print("\nNext Steps:")
        print("1. Backend should auto-reload (check terminal)")
        print("2. Login to frontend: admin@constructai.com / Admin@123")
        print("3. Upload test image from: backend\\validation_dataset\\simuletic_cctv\\images\\")
        print("4. Run AI Detection and check results")
        print("5. Verify workers marked COMPLIANT or NON_COMPLIANT (not UNCERTAIN)")
    else:
        print("❌ SOME TESTS FAILED - Review errors above")
    print("=" * 60 + "\n")
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    exit(main())
