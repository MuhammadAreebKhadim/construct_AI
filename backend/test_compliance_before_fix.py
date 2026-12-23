"""
Test current compliance logic BEFORE fixes
Tests spatial matching and compliance determination
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.services.ppe_compliance_service import PPEComplianceService
from app.models.detection import ComplianceStatus


def test_spatial_matching():
    """Test spatial matching with current thresholds"""
    service = PPEComplianceService(db=None)
    
    print("=" * 80)
    print("BEFORE FIX: Spatial Matching Tests")
    print("=" * 80)
    print(f"IoU Threshold: {service.IOU_THRESHOLD}")
    print(f"Proximity Threshold: {service.PROXIMITY_THRESHOLD}")
    print(f"Small PPE Proximity Threshold: {service.SMALL_PPE_PROXIMITY_THRESHOLD}")
    print()
    
    # Test cases
    test_cases = [
        {
            "name": "Worker with helmet (correctly positioned)",
            "worker": {"x1": 100, "y1": 100, "x2": 200, "y2": 400},
            "ppe": {"x1": 110, "y1": 100, "x2": 190, "y2": 150},
            "ppe_type": "hardhat",
            "expected": "MATCH"
        },
        {
            "name": "Helmet FAR from worker (350px away)",
            "worker": {"x1": 100, "y1": 100, "x2": 200, "y2": 400},
            "ppe": {"x1": 400, "y1": 100, "x2": 480, "y2": 150},
            "ppe_type": "hardhat",
            "expected": "NO MATCH"
        },
        {
            "name": "Helmet VERY FAR from worker (500px away)",
            "worker": {"x1": 100, "y1": 100, "x2": 200, "y2": 400},
            "ppe": {"x1": 550, "y1": 100, "x2": 630, "y2": 150},
            "ppe_type": "hardhat",
            "expected": "NO MATCH"
        },
        {
            "name": "Two workers close - helmet between",
            "worker": {"x1": 100, "y1": 100, "x2": 200, "y2": 400},
            "ppe": {"x1": 190, "y1": 100, "x2": 270, "y2": 150},
            "ppe_type": "hardhat",
            "expected": "MATCH (but ambiguous)"
        },
        {
            "name": "Small gloves near worker hands",
            "worker": {"x1": 100, "y1": 100, "x2": 200, "y2": 400},
            "ppe": {"x1": 180, "y1": 300, "x2": 210, "y2": 320},
            "ppe_type": "gloves",
            "expected": "MATCH"
        }
    ]
    
    results = []
    for test in test_cases:
        iou = service.calculate_iou(test["worker"], test["ppe"])
        proximity = service.calculate_proximity(test["worker"], test["ppe"])
        
        # Calculate in pixels (assuming 640x640 normalized)
        image_diagonal = (640**2 + 640**2)**0.5
        proximity_pixels = proximity * image_diagonal
        
        # Determine if matched
        if test["ppe_type"] in ["gloves", "goggles"]:
            is_matched = iou > service.IOU_THRESHOLD or proximity < service.SMALL_PPE_PROXIMITY_THRESHOLD
            threshold = service.SMALL_PPE_PROXIMITY_THRESHOLD
        else:
            is_matched = iou > service.IOU_THRESHOLD or proximity < service.PROXIMITY_THRESHOLD
            threshold = service.PROXIMITY_THRESHOLD
        
        status = "✅ MATCH" if is_matched else "❌ NO MATCH"
        
        print(f"{test['name']}")
        print(f"  IoU: {iou:.4f}")
        print(f"  Proximity: {proximity:.4f} (normalized)")
        print(f"  Proximity: {proximity_pixels:.1f} pixels")
        print(f"  Threshold: {threshold:.4f} ({threshold * image_diagonal:.1f} pixels)")
        print(f"  Result: {status}")
        print(f"  Expected: {test['expected']}")
        
        passed = (is_matched and "MATCH" in test["expected"]) or (not is_matched and "NO MATCH" in test["expected"])
        print(f"  Test: {'✅ PASS' if passed else '❌ FAIL'}")
        print()
        
        results.append({
            "test": test["name"],
            "passed": passed,
            "is_matched": is_matched,
            "iou": iou,
            "proximity": proximity,
            "proximity_pixels": proximity_pixels
        })
    
    # Summary
    print("=" * 80)
    print("SUMMARY")
    print("=" * 80)
    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    print(f"Tests passed: {passed}/{total}")
    print()
    
    # Identify issues
    print("ISSUES IDENTIFIED:")
    for r in results:
        if not r["passed"]:
            print(f"  ❌ {r['test']}")
            print(f"     Proximity: {r['proximity_pixels']:.1f} pixels")
            if r["is_matched"] and "NO MATCH" in r["test"]:
                print(f"     Problem: Threshold too lenient - matching PPE too far away")
    print()
    
    return results


def test_compliance_logic():
    """Test compliance status determination"""
    print("=" * 80)
    print("BEFORE FIX: Compliance Logic Tests")
    print("=" * 80)
    print()
    
    # Test cases
    test_cases = [
        {
            "name": "Worker with helmet + vest",
            "has_hardhat": True,
            "has_vest": True,
            "expected": ComplianceStatus.COMPLIANT
        },
        {
            "name": "Worker missing helmet (model failed to detect)",
            "has_hardhat": False,
            "has_vest": True,
            "expected": "NEEDS_REVIEW (model has 60% recall)",
            "actual_expected": ComplianceStatus.NON_COMPLIANT  # Current wrong behavior
        },
        {
            "name": "Worker missing vest (model failed to detect)",
            "has_hardhat": True,
            "has_vest": False,
            "expected": "NEEDS_REVIEW (model has 51% recall)",
            "actual_expected": ComplianceStatus.NON_COMPLIANT  # Current wrong behavior
        },
        {
            "name": "Worker missing both",
            "has_hardhat": False,
            "has_vest": False,
            "expected": "NEEDS_REVIEW (insufficient evidence)",
            "actual_expected": ComplianceStatus.NON_COMPLIANT  # Current wrong behavior
        }
    ]
    
    # Simulate current logic
    for test in test_cases:
        has_hardhat = test["has_hardhat"]
        has_vest = test["has_vest"]
        
        # Current logic
        if has_hardhat and has_vest:
            status = ComplianceStatus.COMPLIANT
        elif not has_hardhat or not has_vest:
            status = ComplianceStatus.NON_COMPLIANT
        else:
            status = ComplianceStatus.UNCERTAIN
        
        actual_expected = test.get("actual_expected", test["expected"])
        if isinstance(test["expected"], str):
            # Test expects NEEDS_REVIEW but gets NON_COMPLIANT
            passed = False
        else:
            passed = status == test["expected"]
        
        status_symbol = "✅" if passed else "❌"
        print(f"{status_symbol} {test['name']}")
        print(f"   Helmet: {has_hardhat}, Vest: {has_vest}")
        print(f"   Current Result: {status.value}")
        print(f"   Expected: {test['expected']}")
        
        if not passed:
            print(f"   ⚠️  PROBLEM: Assumes no detection = missing PPE (incorrect with 43% recall)")
        print()
    
    print("=" * 80)
    print("CRITICAL ISSUE:")
    print("Current logic marks workers NON_COMPLIANT when model fails to detect")
    print("their PPE, not because they're actually non-compliant.")
    print("With 60% hardhat recall, 40% of compliant workers falsely flagged!")
    print("=" * 80)
    print()


def main():
    """Run all tests"""
    print("\n" + "=" * 80)
    print("COMPLIANCE LOGIC - BEFORE FIX TEST SUITE")
    print("=" * 80)
    print()
    
    # Test spatial matching
    spatial_results = test_spatial_matching()
    
    # Test compliance logic
    test_compliance_logic()
    
    print("\n" + "=" * 80)
    print("TEST COMPLETE - ISSUES DOCUMENTED")
    print("=" * 80)
    print()
    print("Next step: Implement fixes and re-run tests")
    print()


if __name__ == "__main__":
    main()
