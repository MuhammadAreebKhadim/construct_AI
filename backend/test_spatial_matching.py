"""
AI Accuracy Audit Script - Phase 3: Spatial Matching Investigation

Tests whether detected PPE is correctly associated with workers.
"""
import sys
import json
from pathlib import Path
from typing import Dict, List, Any
from collections import defaultdict

import numpy as np
import cv2

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.ai_detection_service import AIDetectionService
from app.services.ppe_compliance_service import PPEComplianceService


class SpatialMatchingTester:
    """Test spatial matching logic."""
    
    def __init__(self):
        """Initialize tester."""
        self.ppe_service = PPEComplianceService(db=None)  # No DB needed for testing
    
    def test_matching_scenarios(self) -> Dict[str, Any]:
        """
        Test various spatial matching scenarios.
        
        Returns:
            Test results
        """
        test_cases = []
        
        # Test case 1: Worker with correctly positioned helmet
        test_cases.append({
            'name': 'Worker with helmet (correct position)',
            'worker_box': {'x1': 100, 'y1': 100, 'x2': 200, 'y2': 400},
            'ppe_box': {'x1': 110, 'y1': 100, 'x2': 190, 'y2': 150},
            'ppe_type': 'hardhat',
            'expected_match': True
        })
        
        # Test case 2: Helmet far from worker
        test_cases.append({
            'name': 'Helmet far from worker',
            'worker_box': {'x1': 100, 'y1': 100, 'x2': 200, 'y2': 400},
            'ppe_box': {'x1': 400, 'y1': 100, 'x2': 480, 'y2': 150},
            'ppe_type': 'hardhat',
            'expected_match': False
        })
        
        # Test case 3: Vest on worker torso
        test_cases.append({
            'name': 'Vest on worker torso',
            'worker_box': {'x1': 100, 'y1': 100, 'x2': 200, 'y2': 400},
            'ppe_box': {'x1': 110, 'y1': 200, 'x2': 190, 'y2': 350},
            'ppe_type': 'safety vest',
            'expected_match': True
        })
        
        # Test case 4: Small gloves near worker hands
        test_cases.append({
            'name': 'Small gloves near worker hands',
            'worker_box': {'x1': 100, 'y1': 100, 'x2': 200, 'y2': 400},
            'ppe_box': {'x1': 180, 'y1': 300, 'x2': 210, 'y2': 320},
            'ppe_type': 'gloves',
            'expected_match': True
        })
        
        # Test case 5: Two workers close together (overlapping scenario)
        test_cases.append({
            'name': 'Two workers close (helmet between them)',
            'worker_box': {'x1': 100, 'y1': 100, 'x2': 200, 'y2': 400},
            'ppe_box': {'x1': 190, 'y1': 100, 'x2': 270, 'y2': 150},  # Between workers
            'ppe_type': 'hardhat',
            'expected_match': True,  # Will match to closer worker
            'notes': 'Ambiguous - could belong to either worker'
        })
        
        # Test case 6: Partially visible worker with helmet
        test_cases.append({
            'name': 'Partially visible worker at image edge',
            'worker_box': {'x1': 0, 'y1': 100, 'x2': 50, 'y2': 400},  # Clipped at edge
            'ppe_box': {'x1': 10, 'y1': 100, 'x2': 45, 'y2': 140},
            'ppe_type': 'hardhat',
            'expected_match': True
        })
        
        # Test case 7: Distant worker (small detection)
        test_cases.append({
            'name': 'Distant worker (small)',
            'worker_box': {'x1': 300, 'y1': 50, 'x2': 330, 'y2': 120},  # Small worker
            'ppe_box': {'x1': 305, 'y1': 50, 'x2': 325, 'y2': 65},  # Small helmet
            'ppe_type': 'hardhat',
            'expected_match': True
        })
        
        results = []
        
        for test in test_cases:
            worker_box = test['worker_box']
            ppe_box = test['ppe_box']
            
            # Calculate IoU
            iou = self.ppe_service.calculate_iou(worker_box, ppe_box)
            
            # Calculate proximity
            proximity = self.ppe_service.calculate_proximity(worker_box, ppe_box)
            
            # Determine if matched
            if test['ppe_type'] in ['gloves', 'goggles']:
                is_matched = iou > self.ppe_service.IOU_THRESHOLD or proximity < self.ppe_service.SMALL_PPE_PROXIMITY_THRESHOLD
            else:
                is_matched = iou > self.ppe_service.IOU_THRESHOLD or proximity < self.ppe_service.PROXIMITY_THRESHOLD
            
            # Check result
            passed = is_matched == test['expected_match']
            
            results.append({
                'name': test['name'],
                'ppe_type': test['ppe_type'],
                'iou': iou,
                'proximity': proximity,
                'is_matched': is_matched,
                'expected_match': test['expected_match'],
                'passed': passed,
                'notes': test.get('notes', '')
            })
        
        return {
            'test_cases': results,
            'thresholds': {
                'iou_threshold': self.ppe_service.IOU_THRESHOLD,
                'proximity_threshold': self.ppe_service.PROXIMITY_THRESHOLD,
                'small_ppe_proximity_threshold': self.ppe_service.SMALL_PPE_PROXIMITY_THRESHOLD
            }
        }


def print_spatial_results(results: Dict[str, Any]):
    """Print spatial matching test results."""
    print("\n" + "=" * 80)
    print("SPATIAL MATCHING TEST RESULTS")
    print("=" * 80)
    print()
    
    # Print thresholds
    thresholds = results['thresholds']
    print("Thresholds:")
    print(f"  IoU threshold:                  {thresholds['iou_threshold']:.2f}")
    print(f"  Proximity threshold (normal):   {thresholds['proximity_threshold']:.2f}")
    print(f"  Proximity threshold (small PPE): {thresholds['small_ppe_proximity_threshold']:.2f}")
    print()
    
    # Print test cases
    print("Test Cases:")
    print("-" * 80)
    
    passed_count = 0
    total_count = len(results['test_cases'])
    
    for test in results['test_cases']:
        status = "✅ PASS" if test['passed'] else "❌ FAIL"
        print(f"\n{status} | {test['name']}")
        print(f"  PPE Type: {test['ppe_type']}")
        print(f"  IoU: {test['iou']:.4f}")
        print(f"  Proximity: {test['proximity']:.4f}")
        print(f"  Matched: {test['is_matched']} (expected: {test['expected_match']})")
        if test['notes']:
            print(f"  Notes: {test['notes']}")
        
        if test['passed']:
            passed_count += 1
    
    print()
    print("-" * 80)
    print(f"Results: {passed_count}/{total_count} tests passed")
    print("=" * 80)


def analyze_real_image_matching(
    model_service: AIDetectionService,
    validation_dir: Path,
    num_images: int = 10
) -> Dict[str, Any]:
    """
    Analyze spatial matching on real validation images.
    
    Args:
        model_service: AI detection service
        validation_dir: Path to validation dataset
        num_images: Number of images to analyze
        
    Returns:
        Analysis results
    """
    print("\n" + "=" * 80)
    print("REAL IMAGE SPATIAL MATCHING ANALYSIS")
    print("=" * 80)
    print()
    
    # Find images
    images_dir = validation_dir / "images"
    image_files = []
    for split in ["train", "val"]:
        split_dir = images_dir / split
        if split_dir.exists():
            image_files.extend(list(split_dir.glob("*.jpg"))[:num_images])
    
    print(f"Analyzing {len(image_files)} images...")
    print()
    
    # Load model
    model_service.load_model()
    
    matching_stats = defaultdict(lambda: {'total': 0, 'matched': 0, 'avg_iou': [], 'avg_proximity': []})
    multi_worker_scenarios = []
    
    for img_path in image_files:
        # Read image
        img = cv2.imread(str(img_path))
        if img is None:
            continue
        
        # Run detection
        detections = model_service.run_inference(str(img_path))
        
        # Find workers
        workers = [d for d in detections if d['class_name'] == 'person']
        
        if len(workers) < 1:
            continue
        
        # Find PPE
        ppe_items = [d for d in detections if d['detection_type'] == 'PPE']
        
        if not ppe_items:
            continue
        
        # Analyze matching for each PPE item
        for ppe in ppe_items:
            ppe_box = {
                'x1': ppe['bbox']['x1'],
                'y1': ppe['bbox']['y1'],
                'x2': ppe['bbox']['x2'],
                'y2': ppe['bbox']['y2']
            }
            
            ppe_class = ppe['class_name']
            matching_stats[ppe_class]['total'] += 1
            
            # Find best matching worker
            best_iou = 0.0
            best_proximity = 1.0
            matched_to_worker = False
            
            for worker in workers:
                worker_box = {
                    'x1': worker['bbox']['x1'],
                    'y1': worker['bbox']['y1'],
                    'x2': worker['bbox']['x2'],
                    'y2': worker['bbox']['y2']
                }
                
                # Calculate metrics
                iou = PPEComplianceService(db=None).calculate_iou(worker_box, ppe_box)
                proximity = PPEComplianceService(db=None).calculate_proximity(worker_box, ppe_box)
                
                best_iou = max(best_iou, iou)
                best_proximity = min(best_proximity, proximity)
                
                # Check if matched
                if ppe_class in ['gloves', 'goggles']:
                    threshold = 0.7
                else:
                    threshold = 0.5
                
                if iou > 0.3 or proximity < threshold:
                    matched_to_worker = True
            
            if matched_to_worker:
                matching_stats[ppe_class]['matched'] += 1
            
            matching_stats[ppe_class]['avg_iou'].append(best_iou)
            matching_stats[ppe_class]['avg_proximity'].append(best_proximity)
        
        # Record multi-worker scenarios
        if len(workers) >= 2:
            multi_worker_scenarios.append({
                'image': img_path.name,
                'workers': len(workers),
                'ppe_items': len(ppe_items),
                'ppe_types': [p['class_name'] for p in ppe_items]
            })
    
    # Calculate statistics
    for ppe_class in matching_stats:
        stats = matching_stats[ppe_class]
        stats['match_rate'] = stats['matched'] / stats['total'] if stats['total'] > 0 else 0.0
        stats['avg_iou'] = np.mean(stats['avg_iou']) if stats['avg_iou'] else 0.0
        stats['avg_proximity'] = np.mean(stats['avg_proximity']) if stats['avg_proximity'] else 0.0
    
    return {
        'matching_stats': dict(matching_stats),
        'multi_worker_scenarios': multi_worker_scenarios,
        'total_images_analyzed': len(image_files)
    }


def print_real_image_analysis(results: Dict[str, Any]):
    """Print real image matching analysis."""
    print("\nMatching Statistics by PPE Class:")
    print("-" * 80)
    print(f"{'Class':<20} {'Total':>8} {'Matched':>8} {'Match Rate':>12} {'Avg IoU':>10} {'Avg Prox':>10}")
    print("-" * 80)
    
    for ppe_class, stats in sorted(results['matching_stats'].items()):
        print(f"{ppe_class:<20} {stats['total']:>8} {stats['matched']:>8} "
              f"{stats['match_rate']:>12.2%} {stats['avg_iou']:>10.4f} {stats['avg_proximity']:>10.4f}")
    
    print()
    print(f"Multi-worker scenarios found: {len(results['multi_worker_scenarios'])}")
    if results['multi_worker_scenarios']:
        print("\nExamples of multi-worker images:")
        for scenario in results['multi_worker_scenarios'][:5]:
            print(f"  {scenario['image']}: {scenario['workers']} workers, {scenario['ppe_items']} PPE items")
    
    print("\n" + "=" * 80)


def main():
    """Run spatial matching tests."""
    # Test theoretical scenarios
    tester = SpatialMatchingTester()
    test_results = tester.test_matching_scenarios()
    print_spatial_results(test_results)
    
    # Test on real images
    backend_dir = Path(__file__).parent
    validation_dir = backend_dir / "validation_datasets" / "simuletic_cctv"
    
    if validation_dir.exists():
        model_service = AIDetectionService()
        real_results = analyze_real_image_matching(model_service, validation_dir, num_images=20)
        print_real_image_analysis(real_results)
    else:
        print("\nSkipping real image analysis - validation dataset not found")
    
    return 0


if __name__ == "__main__":
    exit(main())
