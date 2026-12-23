"""
Test Phase 2: Ambiguity Detection
Tests that PPE is not assigned when multiple workers have similar association scores
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.ppe_compliance_service import PPEComplianceService
from app.database import SessionLocal

def create_mock_detection(det_id, class_name, bbox, confidence):
    """Create mock detection object"""
    return type('MockDetection', (), {
        'id': det_id,
        'class_name': class_name,
        'bbox_x1': bbox[0],
        'bbox_y1': bbox[1],
        'bbox_x2': bbox[2],
        'bbox_y2': bbox[3],
        'confidence': confidence,
        'metadata': {'image_width': 640, 'image_height': 640}  # Add metadata for dimension checks
    })()

def test_ambiguity_detection():
    """Test ambiguity detection scenarios"""
    
    db = SessionLocal()
    service = PPEComplianceService(db)
    
    print("\n" + "=" * 80)
    print("PHASE 2: AMBIGUITY DETECTION TESTS")
    print("=" * 80)
    print(f"Ambiguity Threshold: 0.20 (score difference)")
    print(f"IoU Threshold: {service.IOU_THRESHOLD}")
    print(f"Proximity Threshold: {service.PROXIMITY_THRESHOLD}")
    print()
    
    test_cases = [
        {
            "name": "1. One worker, one clearly associated helmet",
            "workers": [
                (1, [100, 100, 200, 300], 0.85)  # Worker at (100,100) to (200,300)
            ],
            "helmets": [
                (101, [120, 80, 180, 120], 0.85)  # Helmet directly above worker
            ],
            "expected_ambiguous": 0,
            "expected_assigned": True,
            "reason": "Clear single association"
        },
        {
            "name": "2. Two workers with separate helmets",
            "workers": [
                (1, [100, 100, 200, 300], 0.85),
                (2, [400, 100, 500, 300], 0.85)  # Moved further apart (300 -> 400)
            ],
            "helmets": [
                (101, [120, 80, 180, 120], 0.85),  # Near worker 1
                (102, [420, 80, 480, 120], 0.85)   # Near worker 2 (also adjusted)
            ],
            "expected_ambiguous": 0,
            "expected_assigned": True,
            "reason": "Two clear associations"
        },
        {
            "name": "3. One helmet equidistant from two workers",
            "workers": [
                (1, [100, 150, 200, 350], 0.85),   # Worker 1 on left
                (2, [300, 150, 400, 350], 0.85)    # Worker 2 on right
            ],
            "helmets": [
                (101, [230, 120, 270, 160], 0.85)  # Helmet in the middle (250, 140)
            ],
            "expected_ambiguous": 1,
            "expected_assigned": False,
            "reason": "Helmet equidistant - ambiguous"
        },
        {
            "name": "4. One helmet clearly closer to one worker",
            "workers": [
                (1, [100, 150, 200, 350], 0.85),   # Worker 1 on left
                (2, [400, 150, 500, 350], 0.85)    # Worker 2 far right
            ],
            "helmets": [
                (101, [130, 120, 170, 160], 0.85)  # Helmet near worker 1
            ],
            "expected_ambiguous": 0,
            "expected_assigned": True,
            "reason": "Clear proximity to worker 1"
        },
        {
            "name": "5. Overlapping worker bounding boxes",
            "workers": [
                (1, [100, 100, 250, 300], 0.85),
                (2, [200, 100, 350, 300], 0.85)  # Overlaps worker 1
            ],
            "helmets": [
                (101, [210, 80, 250, 120], 0.85)  # In overlap region
            ],
            "expected_ambiguous": 1,
            "expected_assigned": False,
            "reason": "Overlapping workers - ambiguous"
        },
        {
            "name": "6. Two workers with similarly strong scores (but not identical)",
            "workers": [
                (1, [100, 150, 200, 350], 0.85),
                (2, [250, 150, 350, 350], 0.85)  # Close but not overlapping
            ],
            "helmets": [
                (101, [210, 130, 250, 170], 0.85)  # Between workers, slightly closer to worker 2
            ],
            "expected_ambiguous": 1,
            "expected_assigned": False,
            "reason": "Similar association scores - ambiguous"
        },
    ]
    
    passed = 0
    failed = 0
    
    for test in test_cases:
        # Create mock detections
        workers = [create_mock_detection(w[0], "person", w[1], w[2]) for w in test["workers"]]
        helmets = [create_mock_detection(h[0], "hardhat", h[1], h[2]) for h in test["helmets"]]
        all_detections = workers + helmets
        
        # Run ambiguity detection
        ambiguous = service.detect_ppe_ambiguity(workers, all_detections)
        
        # Check results
        num_ambiguous = len(ambiguous)
        ambiguous_correct = num_ambiguous == test["expected_ambiguous"]
        
        # For the first worker, check if helmet was assigned
        if workers:
            has_hardhat, _, _, spatial_analysis = service.analyze_worker_ppe(workers[0], all_detections)
            
            # SIMULATE THE ACTUAL INTEGRATION LOGIC
            # Check if any PPE for this worker is ambiguous
            ambiguous_ppe_ids = set(ambiguous.keys())
            for ppe_item in spatial_analysis.get("ppe_items_found", []):
                ppe_det_id = ppe_item.get("detection_id")
                if ppe_det_id in ambiguous_ppe_ids:
                    # Revoke the PPE detection (matching actual code)
                    if ppe_item["type"] == "hardhat":
                        has_hardhat = False
            
            assignment_correct = has_hardhat == test["expected_assigned"]
        else:
            assignment_correct = True
        
        test_passed = ambiguous_correct and assignment_correct
        
        if test_passed:
            passed += 1
            print(f"✅ PASS | {test['name']}")
        else:
            failed += 1
            print(f"❌ FAIL | {test['name']}")
        
        print(f"   Workers: {len(workers)}")
        print(f"   Helmets: {len(helmets)}")
        print(f"   Expected Ambiguous: {test['expected_ambiguous']}")
        print(f"   Actual Ambiguous: {num_ambiguous}")
        
        if num_ambiguous > 0:
            for ppe_id, ambig_info in ambiguous.items():
                competitors = ambig_info["competing_workers"]
                print(f"   Ambiguous PPE {ppe_id}: {len(competitors)} competing workers")
                for comp in competitors:
                    print(f"     Worker {comp['worker_id']}: score={comp['score']:.3f}, proximity={comp['proximity']:.3f}")
        
        if workers:
            print(f"   Worker 1 Has Helmet: {has_hardhat}")
            print(f"   Expected Assignment: {test['expected_assigned']}")
        
        print(f"   Reason: {test['reason']}")
        print()
    
    print("=" * 80)
    print(f"PHASE 2 SUMMARY: {passed}/{len(test_cases)} tests passed")
    if failed > 0:
        print(f"⚠️  {failed} tests failed - ambiguity detection needs adjustment")
    else:
        print("✅ All ambiguity detection tests passed!")
    print("=" * 80)
    
    db.close()
    
    return passed == len(test_cases)

if __name__ == "__main__":
    success = test_ambiguity_detection()
    sys.exit(0 if success else 1)
