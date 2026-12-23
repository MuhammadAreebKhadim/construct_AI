"""
AI Accuracy Audit Script - Phase 2: Baseline Evaluation

Evaluates the construction-site-safety-hazards v0.3 model on the Simuletic 
CCTV PPE Compliance Detection Dataset (200 images, independent validation set).

This script produces measurable, reproducible metrics to establish the actual
detection accuracy before any optimization.
"""
import sys
import json
from pathlib import Path
from typing import Dict, List, Any, Tuple
from collections import defaultdict
import time

import numpy as np
import cv2
from tqdm import tqdm

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.ai_detection_service import AIDetectionService, ModelConfig


class ValidationMetrics:
    """Calculate precision, recall, mAP@50 for object detection."""
    
    def __init__(self, iou_threshold: float = 0.5):
        """
        Initialize metrics calculator.
        
        Args:
            iou_threshold: IoU threshold for matching predictions to ground truth
        """
        self.iou_threshold = iou_threshold
        self.reset()
    
    def reset(self):
        """Reset all metrics."""
        self.per_class_metrics = defaultdict(lambda: {
            'tp': 0,
            'fp': 0,
            'fn': 0,
            'confidences': [],
            'ious': [],
            'total_gt': 0,
            'total_pred': 0
        })
        self.predictions_by_image = []
        self.ground_truth_by_image = []
    
    def calculate_iou(self, box1: List[float], box2: List[float]) -> float:
        """
        Calculate IoU between two boxes.
        
        Args:
            box1: [x1, y1, x2, y2] in pixel coordinates
            box2: [x1, y1, x2, y2] in pixel coordinates
            
        Returns:
            IoU value (0 to 1)
        """
        x1_inter = max(box1[0], box2[0])
        y1_inter = max(box1[1], box2[1])
        x2_inter = min(box1[2], box2[2])
        y2_inter = min(box1[3], box2[3])
        
        if x2_inter < x1_inter or y2_inter < y1_inter:
            return 0.0
        
        inter_area = (x2_inter - x1_inter) * (y2_inter - y1_inter)
        
        box1_area = (box1[2] - box1[0]) * (box1[3] - box1[1])
        box2_area = (box2[2] - box2[0]) * (box2[3] - box2[1])
        union_area = box1_area + box2_area - inter_area
        
        if union_area == 0:
            return 0.0
        
        return inter_area / union_area
    
    def add_image_results(
        self,
        predictions: List[Dict[str, Any]],
        ground_truth: List[Dict[str, Any]],
        class_name_mapping: Dict[str, str]
    ):
        """
        Add predictions and ground truth for one image.
        
        Args:
            predictions: List of predictions from model
            ground_truth: List of ground truth annotations
            class_name_mapping: Map ground truth class names to model class names
        """
        # Group by class
        pred_by_class = defaultdict(list)
        gt_by_class = defaultdict(list)
        
        for pred in predictions:
            cls = pred['class_name']
            pred_by_class[cls].append({
                'bbox': [pred['bbox']['x1'], pred['bbox']['y1'], 
                        pred['bbox']['x2'], pred['bbox']['y2']],
                'confidence': pred['confidence']
            })
        
        for gt in ground_truth:
            # Map ground truth class to model class
            gt_class = gt['class_name']
            model_class = class_name_mapping.get(gt_class, gt_class)
            
            gt_by_class[model_class].append({
                'bbox': gt['bbox'],
                'matched': False
            })
        
        # Calculate metrics for each class
        all_classes = set(pred_by_class.keys()) | set(gt_by_class.keys())
        
        for cls in all_classes:
            preds = pred_by_class[cls]
            gts = gt_by_class[cls]
            
            # Sort predictions by confidence (highest first)
            preds.sort(key=lambda x: x['confidence'], reverse=True)
            
            # Match predictions to ground truth
            matched_gts = set()
            
            for pred in preds:
                self.per_class_metrics[cls]['total_pred'] += 1
                
                # Find best matching ground truth
                best_iou = 0.0
                best_gt_idx = -1
                
                for gt_idx, gt in enumerate(gts):
                    if gt_idx in matched_gts:
                        continue
                    
                    iou = self.calculate_iou(pred['bbox'], gt['bbox'])
                    if iou > best_iou:
                        best_iou = iou
                        best_gt_idx = gt_idx
                
                # True positive if IoU >= threshold
                if best_iou >= self.iou_threshold:
                    self.per_class_metrics[cls]['tp'] += 1
                    self.per_class_metrics[cls]['confidences'].append(pred['confidence'])
                    self.per_class_metrics[cls]['ious'].append(best_iou)
                    matched_gts.add(best_gt_idx)
                    gts[best_gt_idx]['matched'] = True
                else:
                    # False positive
                    self.per_class_metrics[cls]['fp'] += 1
            
            # Count false negatives (unmatched ground truth)
            for gt in gts:
                self.per_class_metrics[cls]['total_gt'] += 1
                if not gt['matched']:
                    self.per_class_metrics[cls]['fn'] += 1
    
    def calculate_metrics(self) -> Dict[str, Any]:
        """
        Calculate final metrics.
        
        Returns:
            Dictionary with per-class and overall metrics
        """
        results = {
            'per_class': {},
            'overall': {}
        }
        
        total_tp = 0
        total_fp = 0
        total_fn = 0
        total_gt = 0
        all_map50_values = []
        
        for cls, metrics in self.per_class_metrics.items():
            tp = metrics['tp']
            fp = metrics['fp']
            fn = metrics['fn']
            total_gt_cls = metrics['total_gt']
            
            # Calculate precision, recall, F1
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
            
            # Calculate average confidence and IoU
            avg_confidence = np.mean(metrics['confidences']) if metrics['confidences'] else 0.0
            avg_iou = np.mean(metrics['ious']) if metrics['ious'] else 0.0
            
            # mAP@50 approximation (without varying threshold)
            # This is simplified - true mAP requires precision-recall curve
            map50 = recall * precision if total_gt_cls > 0 else 0.0
            
            results['per_class'][cls] = {
                'precision': precision,
                'recall': recall,
                'f1': f1,
                'map50_approx': map50,
                'avg_confidence': avg_confidence,
                'avg_iou': avg_iou,
                'tp': tp,
                'fp': fp,
                'fn': fn,
                'total_gt': total_gt_cls,
                'total_pred': metrics['total_pred']
            }
            
            # Accumulate for overall metrics
            total_tp += tp
            total_fp += fp
            total_fn += fn
            total_gt += total_gt_cls
            if total_gt_cls > 0:
                all_map50_values.append(map50)
        
        # Overall metrics
        overall_precision = total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 0.0
        overall_recall = total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 0.0
        overall_f1 = 2 * (overall_precision * overall_recall) / (overall_precision + overall_recall) if (overall_precision + overall_recall) > 0 else 0.0
        mean_map50 = np.mean(all_map50_values) if all_map50_values else 0.0
        
        results['overall'] = {
            'precision': overall_precision,
            'recall': overall_recall,
            'f1': overall_f1,
            'mean_map50_approx': mean_map50,
            'total_tp': total_tp,
            'total_fp': total_fp,
            'total_fn': total_fn,
            'total_gt': total_gt
        }
        
        return results


class YOLOLabelParser:
    """Parse YOLO format labels."""
    
    def __init__(self, class_names: List[str]):
        """
        Initialize parser.
        
        Args:
            class_names: List of class names in order
        """
        self.class_names = class_names
    
    def parse_label_file(self, label_path: Path, image_width: int, image_height: int) -> List[Dict[str, Any]]:
        """
        Parse YOLO format label file.
        
        Args:
            label_path: Path to label file
            image_width: Original image width
            image_height: Original image height
            
        Returns:
            List of ground truth annotations
        """
        annotations = []
        
        if not label_path.exists():
            return annotations
        
        with open(label_path, 'r') as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) < 5:
                    continue
                
                class_id = int(parts[0])
                if class_id >= len(self.class_names):
                    continue
                
                class_name = self.class_names[class_id]
                
                # YOLO format: class_id, x_center, y_center, width, height (normalized)
                x_center = float(parts[1])
                y_center = float(parts[2])
                width = float(parts[3])
                height = float(parts[4])
                
                # Convert to pixel coordinates
                x1 = (x_center - width / 2) * image_width
                y1 = (y_center - height / 2) * image_height
                x2 = (x_center + width / 2) * image_width
                y2 = (y_center + height / 2) * image_height
                
                annotations.append({
                    'class_name': class_name,
                    'bbox': [x1, y1, x2, y2]
                })
        
        return annotations


def evaluate_model(
    model_service: AIDetectionService,
    validation_dir: Path,
    output_dir: Path,
    max_images: int = None
) -> Dict[str, Any]:
    """
    Evaluate model on validation dataset.
    
    Args:
        model_service: AI detection service
        validation_dir: Path to validation dataset
        output_dir: Path to save results
        max_images: Maximum number of images to evaluate (None = all)
        
    Returns:
        Evaluation results
    """
    print("=" * 80)
    print("AI ACCURACY AUDIT - Phase 2: Baseline Evaluation")
    print("=" * 80)
    print()
    
    # Setup paths
    images_dir = validation_dir / "images"
    labels_dir = validation_dir / "labels"
    
    # Find all images (check both train and val splits)
    image_files = []
    for split in ["train", "val"]:
        split_dir = images_dir / split
        if split_dir.exists():
            image_files.extend(list(split_dir.glob("*.jpg")))
            image_files.extend(list(split_dir.glob("*.png")))
    
    if not image_files:
        # Try flat structure
        image_files.extend(list(images_dir.glob("*.jpg")))
        image_files.extend(list(images_dir.glob("*.png")))
    
    if max_images:
        image_files = image_files[:max_images]
    
    print(f"Dataset: {validation_dir.name}")
    print(f"Images found: {len(image_files)}")
    print()
    
    # Load model
    print("Loading model...")
    model_service.load_model()
    print(f"Model loaded: {ModelConfig.MODEL_NAME} {ModelConfig.MODEL_VERSION}")
    print(f"Model architecture: {ModelConfig.MODEL_ARCHITECTURE}")
    print()
    
    # Class name mapping (Simuletic dataset to model classes)
    class_name_mapping = {
        'person': 'person',
        'hardhat': 'hardhat',
        'hardhat_wrong': 'hardhat',  # Map to hardhat (worn incorrectly still worn)
        'no_hardhat': 'no-hardhat',
        'vest': 'safety vest',
        'vest_wrong': 'safety vest',  # Map to vest (worn incorrectly still worn)
        'no_vest': 'no-safety vest',
        'gloves': 'gloves',
        'no_gloves': 'no-gloves'
    }
    
    # Simuletic dataset class names
    simuletic_classes = ['person', 'hardhat', 'hardhat_wrong', 'no_hardhat', 
                         'vest', 'vest_wrong', 'no_vest', 'gloves', 'no_gloves']
    
    label_parser = YOLOLabelParser(simuletic_classes)
    metrics = ValidationMetrics(iou_threshold=0.5)
    
    # Statistics
    inference_times = []
    images_with_detections = 0
    images_with_ground_truth = 0
    detection_examples = []
    
    print("Running evaluation...")
    print()
    
    # Process each image
    for img_path in tqdm(image_files, desc="Processing images"):
        # Find corresponding label file
        label_path = labels_dir / img_path.parent.name / f"{img_path.stem}.txt"
        if not label_path.exists():
            # Try flat structure
            label_path = labels_dir / f"{img_path.stem}.txt"
        
        # Read image to get dimensions
        img = cv2.imread(str(img_path))
        if img is None:
            continue
        
        height, width = img.shape[:2]
        
        # Parse ground truth
        ground_truth = label_parser.parse_label_file(label_path, width, height)
        if ground_truth:
            images_with_ground_truth += 1
        
        # Run inference
        try:
            start_time = time.time()
            detections = model_service.run_inference(str(img_path))
            inference_time = (time.time() - start_time) * 1000  # Convert to ms
            inference_times.append(inference_time)
            
            if detections:
                images_with_detections += 1
            
            # Add to metrics
            metrics.add_image_results(detections, ground_truth, class_name_mapping)
            
            # Save example (first 5 images with both detections and ground truth)
            if len(detection_examples) < 5 and detections and ground_truth:
                detection_examples.append({
                    'image': img_path.name,
                    'predictions': len(detections),
                    'ground_truth': len(ground_truth),
                    'pred_classes': [d['class_name'] for d in detections],
                    'gt_classes': [g['class_name'] for g in ground_truth]
                })
        
        except Exception as e:
            print(f"Error processing {img_path.name}: {e}")
            continue
    
    # Calculate metrics
    print("\nCalculating metrics...")
    results = metrics.calculate_metrics()
    
    # Add additional statistics
    results['statistics'] = {
        'total_images': len(image_files),
        'images_with_detections': images_with_detections,
        'images_with_ground_truth': images_with_ground_truth,
        'avg_inference_time_ms': np.mean(inference_times) if inference_times else 0.0,
        'median_inference_time_ms': np.median(inference_times) if inference_times else 0.0,
        'min_inference_time_ms': np.min(inference_times) if inference_times else 0.0,
        'max_inference_time_ms': np.max(inference_times) if inference_times else 0.0
    }
    
    results['detection_examples'] = detection_examples
    
    results['model_config'] = {
        'model_name': ModelConfig.MODEL_NAME,
        'model_version': ModelConfig.MODEL_VERSION,
        'architecture': ModelConfig.MODEL_ARCHITECTURE,
        'input_size': ModelConfig.INPUT_SIZE,
        'nms_iou_threshold': ModelConfig.NMS_IOU_THRESHOLD,
        'confidence_thresholds': ModelConfig.CONFIDENCE_THRESHOLDS
    }
    
    results['dataset_info'] = {
        'name': validation_dir.name,
        'path': str(validation_dir),
        'class_mapping': class_name_mapping
    }
    
    # Save results
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"evaluation_results_{int(time.time())}.json"
    
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\nResults saved to: {output_file}")
    
    return results


def print_results(results: Dict[str, Any]):
    """Print evaluation results to console."""
    print("\n" + "=" * 80)
    print("EVALUATION RESULTS")
    print("=" * 80)
    print()
    
    # Overall metrics
    print("OVERALL METRICS")
    print("-" * 80)
    overall = results['overall']
    print(f"Precision:         {overall['precision']:.4f}")
    print(f"Recall:            {overall['recall']:.4f}")
    print(f"F1 Score:          {overall['f1']:.4f}")
    print(f"Mean mAP@50:       {overall['mean_map50_approx']:.4f} (approximate)")
    print(f"True Positives:    {overall['total_tp']}")
    print(f"False Positives:   {overall['total_fp']}")
    print(f"False Negatives:   {overall['total_fn']}")
    print(f"Total Ground Truth: {overall['total_gt']}")
    print()
    
    # Per-class metrics
    print("PER-CLASS METRICS")
    print("-" * 80)
    print(f"{'Class':<20} {'Precision':>10} {'Recall':>10} {'F1':>10} {'mAP@50':>10} {'GT':>8} {'Pred':>8}")
    print("-" * 80)
    
    for cls, metrics in sorted(results['per_class'].items()):
        print(f"{cls:<20} {metrics['precision']:>10.4f} {metrics['recall']:>10.4f} "
              f"{metrics['f1']:>10.4f} {metrics['map50_approx']:>10.4f} "
              f"{metrics['total_gt']:>8} {metrics['total_pred']:>8}")
    print()
    
    # Statistics
    print("PERFORMANCE STATISTICS")
    print("-" * 80)
    stats = results['statistics']
    print(f"Total Images:              {stats['total_images']}")
    print(f"Images with Detections:    {stats['images_with_detections']}")
    print(f"Images with Ground Truth:  {stats['images_with_ground_truth']}")
    print(f"Avg Inference Time:        {stats['avg_inference_time_ms']:.2f} ms")
    print(f"Median Inference Time:     {stats['median_inference_time_ms']:.2f} ms")
    print()
    
    # Key findings
    print("KEY FINDINGS")
    print("-" * 80)
    
    per_class = results['per_class']
    
    # Best performing classes
    best_classes = sorted(per_class.items(), key=lambda x: x[1]['f1'], reverse=True)[:3]
    print("✅ Best Performing Classes (by F1):")
    for cls, metrics in best_classes:
        print(f"   {cls}: F1={metrics['f1']:.4f}, Precision={metrics['precision']:.4f}, Recall={metrics['recall']:.4f}")
    print()
    
    # Worst performing classes
    # Filter classes with at least 10 ground truth instances
    significant_classes = {k: v for k, v in per_class.items() if v['total_gt'] >= 10}
    if significant_classes:
        worst_classes = sorted(significant_classes.items(), key=lambda x: x[1]['f1'])[:3]
        print("❌ Worst Performing Classes (by F1, min 10 GT instances):")
        for cls, metrics in worst_classes:
            print(f"   {cls}: F1={metrics['f1']:.4f}, Precision={metrics['precision']:.4f}, Recall={metrics['recall']:.4f}")
    print()
    
    # High false positive rate
    high_fp = [(cls, m) for cls, m in per_class.items() if m['total_pred'] > 0 and m['fp'] / m['total_pred'] > 0.3]
    if high_fp:
        print("⚠️  High False Positive Rate (>30%):")
        for cls, metrics in high_fp:
            fp_rate = metrics['fp'] / metrics['total_pred']
            print(f"   {cls}: {fp_rate:.2%} FP rate ({metrics['fp']} FP / {metrics['total_pred']} total predictions)")
    print()
    
    # High false negative rate
    high_fn = [(cls, m) for cls, m in per_class.items() if m['total_gt'] > 0 and m['fn'] / m['total_gt'] > 0.3]
    if high_fn:
        print("⚠️  High False Negative Rate (>30%):")
        for cls, metrics in high_fn:
            fn_rate = metrics['fn'] / metrics['total_gt']
            print(f"   {cls}: {fn_rate:.2%} FN rate ({metrics['fn']} FN / {metrics['total_gt']} total GT)")
    print()


def main():
    """Run evaluation."""
    # Paths
    backend_dir = Path(__file__).parent
    validation_dir = backend_dir / "validation_datasets" / "simuletic_cctv"
    output_dir = backend_dir / "validation_results"
    
    # Check validation dataset exists
    if not validation_dir.exists():
        print(f"ERROR: Validation dataset not found at {validation_dir}")
        print("Please download the Simuletic CCTV dataset first.")
        return 1
    
    # Initialize model service
    model_service = AIDetectionService()
    
    # Run evaluation
    try:
        results = evaluate_model(
            model_service,
            validation_dir,
            output_dir,
            max_images=None  # Evaluate all images
        )
        
        # Print results
        print_results(results)
        
        print("=" * 80)
        print("Evaluation complete!")
        print("=" * 80)
        
        return 0
    
    except Exception as e:
        print(f"ERROR: Evaluation failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())
