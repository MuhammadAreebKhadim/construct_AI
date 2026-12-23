"""
Standalone Validation for ConstructAI PPE Detection Model
Validates without requiring database connection
"""
import os
import sys
from pathlib import Path
import json
from datetime import datetime
import numpy as np
import cv2
from ultralytics import YOLO
from typing import List, Dict, Any, Tuple
import argparse


# Class name mappings
MODEL_CLASSES = [
    "person", "hardhat", "no-hardhat", "safety vest", "no-safety vest",
    "no-mask", "gloves", "safety shoes", "excavator", "wheel loader",
    "dump truck", "goggles", "no-goggles", "no-gloves"
]

SIMULETIC_CLASSES = [
    "person", "hardhat", "hardhat_wrong", "no_hardhat", "vest",
    "vest_wrong", "no_vest", "gloves", "no_gloves"
]

# Class mapping from dataset to model
CLASS_MAPPING = {
    "simuletic": {
        "hardhat": "hardhat",
        "hardhat_wrong": "no-hardhat",
        "no_hardhat": "no-hardhat",
        "vest": "safety vest",
        "vest_wrong": "no-safety vest",
        "no_vest": "no-safety vest",
        "gloves": "gloves",
        "no_gloves": "no-gloves",
        "person": "person"
    }
}


class ValidationMetrics:
    """Calculate detection metrics."""
    
    @staticmethod
    def calculate_iou(box1: Dict[str, float], box2: Dict[str, float]) -> float:
        """Calculate IoU between two boxes."""
        x1_inter = max(box1["x1"], box2["x1"])
        y1_inter = max(box1["y1"], box2["y1"])
        x2_inter = min(box1["x2"], box2["x2"])
        y2_inter = min(box1["y2"], box2["y2"])
        
        if x2_inter < x1_inter or y2_inter < y1_inter:
            return 0.0
        
        inter_area = (x2_inter - x1_inter) * (y2_inter - y1_inter)
        
        box1_area = (box1["x2"] - box1["x1"]) * (box1["y2"] - box1["y1"])
        box2_area = (box2["x2"] - box2["x1"]) * (box2["y2"] - box2["y2"])
        union_area = box1_area + box2_area - inter_area
        
        return inter_area / union_area if union_area > 0 else 0.0
    
    @staticmethod
    def match_predictions_to_ground_truth(
        predictions: List[Dict],
        ground_truths: List[Dict],
        iou_threshold: float = 0.5
    ) -> Tuple[List[Tuple[Dict, Dict]], List[Dict], List[Dict]]:
        """Match predictions to ground truth boxes using IoU."""
        matched = []
        unmatched_preds = list(predictions)
        unmatched_gts = list(ground_truths)
        
        # Sort predictions by confidence (descending)
        sorted_preds = sorted(unmatched_preds, key=lambda x: x["confidence"], reverse=True)
        
        for pred in sorted_preds:
            best_match = None
            best_iou = iou_threshold
            
            for gt in unmatched_gts:
                if pred["class_name"] != gt["class_name"]:
                    continue
                
                iou = ValidationMetrics.calculate_iou(pred, gt)
                if iou > best_iou:
                    best_iou = iou
                    best_match = gt
            
            if best_match:
                matched.append((pred, best_match))
                unmatched_preds.remove(pred)
                unmatched_gts.remove(best_match)
        
        return matched, unmatched_preds, unmatched_gts
    
    @staticmethod
    def calculate_metrics(
        matched: List[Tuple[Dict, Dict]],
        false_positives: List[Dict],
        false_negatives: List[Dict]
    ) -> Dict[str, float]:
        """Calculate precision, recall, F1."""
        true_positives = len(matched)
        fp = len(false_positives)
        fn = len(false_negatives)
        
        precision = true_positives / (true_positives + fp) if (true_positives + fp) > 0 else 0.0
        recall = true_positives / (true_positives + fn) if (true_positives + fn) > 0 else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
        
        return {
            "true_positives": true_positives,
            "false_positives": fp,
            "false_negatives": fn,
            "precision": precision,
            "recall": recall,
            "f1_score": f1
        }


def parse_yolo_label(label_path: Path, img_width: int, img_height: int, dataset_type: str) -> List[Dict]:
    """Parse YOLO format label file."""
    detections = []
    
    if not label_path.exists():
        return detections
    
    class_list = SIMULETIC_CLASSES if dataset_type == "simuletic" else MODEL_CLASSES
    
    with open(label_path, 'r') as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) < 5:
                continue
            
            class_id = int(parts[0])
            if class_id >= len(class_list):
                continue
            
            class_name = class_list[class_id]
            
            # Convert from YOLO format (normalized center x, y, width, height)
            center_x = float(parts[1]) * img_width
            center_y = float(parts[2]) * img_height
            width = float(parts[3]) * img_width
            height = float(parts[4]) * img_height
            
            x1 = center_x - width / 2
            y1 = center_y - height / 2
            x2 = center_x + width / 2
            y2 = center_y + height / 2
            
            detections.append({
                "class_name": class_name,
                "x1": x1,
                "y1": y1,
                "x2": x2,
                "y2": y2,
                "confidence": 1.0  # Ground truth
            })
    
    return detections


def run_inference(model: YOLO, image_path: Path, conf_threshold: float = 0.35) -> List[Dict]:
    """Run model inference on single image."""
    results = model(str(image_path), conf=conf_threshold, verbose=False)
    
    detections = []
    for result in results:
        boxes = result.boxes
        for box in boxes:
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
            confidence = float(box.conf[0])
            class_id = int(box.cls[0])
            
            if class_id < len(MODEL_CLASSES):
                detections.append({
                    "class_name": MODEL_CLASSES[class_id],
                    "x1": float(x1),
                    "y1": float(y1),
                    "x2": float(x2),
                    "y2": float(y2),
                    "confidence": confidence
                })
    
    return detections


def map_ground_truth_classes(ground_truths: List[Dict], dataset_type: str) -> List[Dict]:
    """Map ground truth class names to model class names."""
    if dataset_type not in CLASS_MAPPING:
        return ground_truths
    
    mapping = CLASS_MAPPING[dataset_type]
    mapped = []
    
    for gt in ground_truths:
        class_name = gt["class_name"]
        if class_name in mapping:
            gt_copy = gt.copy()
            gt_copy["class_name"] = mapping[class_name]
            mapped.append(gt_copy)
    
    return mapped


def validate_dataset(
    model_path: Path,
    images_dir: Path,
    labels_dir: Path,
    dataset_type: str,
    output_dir: Path,
    conf_threshold: float = 0.35,
    iou_threshold: float = 0.5,
    max_images: int = None
):
    """Run validation on dataset."""
    
    print(f"\n{'='*70}")
    print(f"VALIDATION: {dataset_type.upper()}")
    print(f"{'='*70}")
    print(f"Model: {model_path}")
    print(f"Images: {images_dir}")
    print(f"Labels: {labels_dir}")
    print(f"Confidence threshold: {conf_threshold}")
    print(f"IoU threshold: {iou_threshold}")
    print()
    
    # Load model
    print("Loading model...")
    model = YOLO(str(model_path))
    print(f"Model loaded: {model.model_name if hasattr(model, 'model_name') else 'YOLOv8'}")
    
    # Find all images
    image_files = []
    for ext in ['*.jpg', '*.jpeg', '*.png']:
        image_files.extend(list(images_dir.glob(ext)))
    
    if max_images:
        image_files = image_files[:max_images]
    
    print(f"Found {len(image_files)} images")
    
    # Statistics
    per_class_stats = {}
    all_matched = []
    all_fps = []
    all_fns = []
    
    # Process each image
    for idx, image_path in enumerate(image_files, 1):
        if idx % 10 == 0:
            print(f"Processing image {idx}/{len(image_files)}...")
        
        # Load image to get dimensions
        img = cv2.imread(str(image_path))
        if img is None:
            continue
        
        img_height, img_width = img.shape[:2]
        
        # Parse ground truth
        label_path = labels_dir / f"{image_path.stem}.txt"
        ground_truths = parse_yolo_label(label_path, img_width, img_height, dataset_type)
        ground_truths = map_ground_truth_classes(ground_truths, dataset_type)
        
        # Run inference
        predictions = run_inference(model, image_path, conf_threshold)
        
        # Match predictions to ground truth
        matched, fps, fns = ValidationMetrics.match_predictions_to_ground_truth(
            predictions, ground_truths, iou_threshold
        )
        
        all_matched.extend(matched)
        all_fps.extend(fps)
        all_fns.extend(fns)
        
        # Per-class stats
        for pred, gt in matched:
            class_name = pred["class_name"]
            if class_name not in per_class_stats:
                per_class_stats[class_name] = {"tp": 0, "fp": 0, "fn": 0}
            per_class_stats[class_name]["tp"] += 1
        
        for fp in fps:
            class_name = fp["class_name"]
            if class_name not in per_class_stats:
                per_class_stats[class_name] = {"tp": 0, "fp": 0, "fn": 0}
            per_class_stats[class_name]["fp"] += 1
        
        for fn in fns:
            class_name = fn["class_name"]
            if class_name not in per_class_stats:
                per_class_stats[class_name] = {"tp": 0, "fp": 0, "fn": 0}
            per_class_stats[class_name]["fn"] += 1
    
    print("\nCalculating metrics...")
    
    # Overall metrics
    overall_metrics = ValidationMetrics.calculate_metrics(all_matched, all_fps, all_fns)
    
    # Per-class metrics
    class_metrics = {}
    for class_name, stats in per_class_stats.items():
        matched_class = [(p, g) for p, g in all_matched if p["class_name"] == class_name]
        fps_class = [fp for fp in all_fps if fp["class_name"] == class_name]
        fns_class = [fn for fn in all_fns if fn["class_name"] == class_name]
        
        class_metrics[class_name] = ValidationMetrics.calculate_metrics(
            matched_class, fps_class, fns_class
        )
    
    # Print results
    print(f"\n{'='*70}")
    print("OVERALL METRICS")
    print(f"{'='*70}")
    print(f"True Positives:  {overall_metrics['true_positives']}")
    print(f"False Positives: {overall_metrics['false_positives']}")
    print(f"False Negatives: {overall_metrics['false_negatives']}")
    print(f"Precision:       {overall_metrics['precision']:.3f}")
    print(f"Recall:          {overall_metrics['recall']:.3f}")
    print(f"F1 Score:        {overall_metrics['f1_score']:.3f}")
    
    print(f"\n{'='*70}")
    print("PER-CLASS METRICS")
    print(f"{'='*70}")
    print(f"{'Class':<20} {'TP':>6} {'FP':>6} {'FN':>6} {'Prec':>6} {'Recall':>6} {'F1':>6}")
    print("-" * 70)
    
    for class_name in sorted(class_metrics.keys()):
        metrics = class_metrics[class_name]
        print(f"{class_name:<20} "
              f"{metrics['true_positives']:>6} "
              f"{metrics['false_positives']:>6} "
              f"{metrics['false_negatives']:>6} "
              f"{metrics['precision']:>6.3f} "
              f"{metrics['recall']:>6.3f} "
              f"{metrics['f1_score']:>6.3f}")
    
    # Save results
    output_dir.mkdir(parents=True, exist_ok=True)
    
    results = {
        "dataset": dataset_type,
        "model_path": str(model_path),
        "images_dir": str(images_dir),
        "labels_dir": str(labels_dir),
        "conf_threshold": conf_threshold,
        "iou_threshold": iou_threshold,
        "num_images": len(image_files),
        "timestamp": datetime.now().isoformat(),
        "overall_metrics": overall_metrics,
        "per_class_metrics": class_metrics
    }
    
    output_file = output_dir / f"validation_results_{dataset_type}.json"
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\nResults saved to: {output_file}")
    print(f"{'='*70}\n")


def main():
    parser = argparse.ArgumentParser(description="Validate PPE detection model")
    parser.add_argument("--dataset", required=True, choices=["simuletic", "ultralytics"],
                       help="Dataset type")
    parser.add_argument("--model", default="../models/buildvision-hazards-v0.3.pt",
                       help="Path to model weights")
    parser.add_argument("--images-dir", required=True,
                       help="Path to images directory")
    parser.add_argument("--labels-dir", required=True,
                       help="Path to labels directory")
    parser.add_argument("--output-dir", default="validation_results",
                       help="Output directory")
    parser.add_argument("--conf-threshold", type=float, default=0.35,
                       help="Confidence threshold")
    parser.add_argument("--iou-threshold", type=float, default=0.5,
                       help="IoU threshold for matching")
    parser.add_argument("--max-images", type=int, default=None,
                       help="Maximum number of images to process")
    
    args = parser.parse_args()
    
    model_path = Path(args.model)
    images_dir = Path(args.images_dir)
    labels_dir = Path(args.labels_dir)
    output_dir = Path(args.output_dir)
    
    if not model_path.exists():
        print(f"Error: Model not found at {model_path}")
        sys.exit(1)
    
    if not images_dir.exists():
        print(f"Error: Images directory not found at {images_dir}")
        sys.exit(1)
    
    if not labels_dir.exists():
        print(f"Error: Labels directory not found at {labels_dir}")
        sys.exit(1)
    
    validate_dataset(
        model_path=model_path,
        images_dir=images_dir,
        labels_dir=labels_dir,
        dataset_type=args.dataset,
        output_dir=output_dir,
        conf_threshold=args.conf_threshold,
        iou_threshold=args.iou_threshold,
        max_images=args.max_images
    )


if __name__ == "__main__":
    main()
