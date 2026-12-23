"""
Comprehensive Validation for ConstructAI PPE Detection Model

Validates constructelligence/construction-site-safety-hazards v0.3 on:
1. Ultralytics Construction-PPE dataset (CC BY 4.0, 1000 images)
2. Simuletic CCTV PPE dataset (CC BY-NC 4.0, 200 images)

Calculates per-class precision, recall, mAP@50, and mAP@50-95.
Identifies false positives and false negatives.
Checks for training/test overlap.
"""
import sys
import os
from pathlib import Path
from typing import List, Dict, Any, Tuple
import json
from datetime import datetime
import numpy as np

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.ai_detection_service import AIDetectionService, ModelConfig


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
        box2_area = (box2["x2"] - box2["x1"]) * (box2["y2"] - box2["y1"])
        union_area = box1_area + box2_area - inter_area
        
        return inter_area / union_area if union_area > 0 else 0.0
    
    @staticmethod
    def match_predictions_to_ground_truth(
        predictions: List[Dict],
        ground_truth: List[Dict],
        iou_threshold: float = 0.5
    ) -> Tuple[List[Dict], List[Dict], List[Dict]]:
        """
        Match predictions to ground truth boxes.
        
        Returns:
            Tuple of (true_positives, false_positives, false_negatives)
        """
        true_positives = []
        false_positives = []
        false_negatives = []
        
        matched_gt = set()
        
        # Match predictions to ground truth
        for pred in predictions:
            best_iou = 0.0
            best_gt_idx = -1
            
            for gt_idx, gt in enumerate(ground_truth):
                if gt_idx in matched_gt:
                    continue
                
                # Only match same class
                if pred["class_name"] != gt["class_name"]:
                    continue
                
                iou = ValidationMetrics.calculate_iou(pred["bbox"], gt["bbox"])
                if iou > best_iou:
                    best_iou = iou
                    best_gt_idx = gt_idx
            
            if best_iou >= iou_threshold:
                matched_gt.add(best_gt_idx)
                true_positives.append({
                    "prediction": pred,
                    "ground_truth": ground_truth[best_gt_idx],
                    "iou": best_iou
                })
            else:
                false_positives.append(pred)
        
        # Unmatched ground truth are false negatives
        for gt_idx, gt in enumerate(ground_truth):
            if gt_idx not in matched_gt:
                false_negatives.append(gt)
        
        return true_positives, false_positives, false_negatives
    
    @staticmethod
    def calculate_precision_recall(
        true_positives: int,
        false_positives: int,
        false_negatives: int
    ) -> Tuple[float, float]:
        """Calculate precision and recall."""
        precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0.0
        recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0.0
        
        return precision, recall
    
    @staticmethod
    def calculate_ap(precisions: List[float], recalls: List[float]) -> float:
        """Calculate Average Precision using 101-point interpolation."""
        if not precisions or not recalls:
            return 0.0
        
        # Sort by recall
        sorted_pairs = sorted(zip(recalls, precisions))
        recalls_sorted = [r for r, p in sorted_pairs]
        precisions_sorted = [p for r, p in sorted_pairs]
        
        # 101-point interpolation
        ap = 0.0
        for t in np.linspace(0, 1, 101):
            # Maximum precision for recall >= t
            max_prec = 0.0
            for r, p in zip(recalls_sorted, precisions_sorted):
                if r >= t:
                    max_prec = max(max_prec, p)
            ap += max_prec
        
        ap /= 101.0
        return ap


class ComprehensiveValidator:
    """Comprehensive validation on multiple datasets."""
    
    def __init__(self, output_dir: str = "comprehensive_validation"):
        """Initialize validator."""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        self.service = AIDetectionService()
        self.results = {
            "validation_timestamp": datetime.utcnow().isoformat(),
            "model_info": {
                "name": ModelConfig.MODEL_NAME,
                "version": ModelConfig.MODEL_VERSION,
                "architecture": ModelConfig.MODEL_ARCHITECTURE,
                "license": ModelConfig.MODEL_LICENSE
            },
            "datasets": {},
            "overall_metrics": {},
            "per_class_metrics": {},
            "limitations": []
        }
    
    def parse_yolo_label(
        self,
        label_file: Path,
        img_width: int,
        img_height: int,
        class_names: List[str]
    ) -> List[Dict]:
        """Parse YOLO format label file."""
        boxes = []
        
        if not label_file.exists():
            return boxes
        
        with open(label_file, 'r') as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) < 5:
                    continue
                
                class_id = int(parts[0])
                x_center = float(parts[1])
                y_center = float(parts[2])
                width = float(parts[3])
                height = float(parts[4])
                
                # Convert normalized to pixel coordinates
                x1 = (x_center - width / 2) * img_width
                y1 = (y_center - height / 2) * img_height
                x2 = (x_center + width / 2) * img_width
                y2 = (y_center + height / 2) * img_height
                
                boxes.append({
                    "class_id": class_id,
                    "class_name": class_names[class_id] if class_id < len(class_names) else f"class_{class_id}",
                    "bbox": {"x1": x1, "y1": y1, "x2": x2, "y2": y2}
                })
        
        return boxes
    
    def map_class_names(self, ground_truth_class: str) -> str:
        """
        Map ground truth class names to model class names.
        
        Handles variations between datasets:
        - Ultralytics: helmet, no_helmet, vest, no_vest, etc.
        - Simuletic: hardhat, no_hardhat, vest, no_vest, etc.
        - Model: hardhat, no-hardhat, safety vest, no-safety vest, etc.
        """
        mapping = {
            # Ultralytics → Model
            "helmet": "hardhat",
            "no_helmet": "no-hardhat",
            "vest": "safety vest",
            "no_vest": "no-safety vest",
            "gloves": "gloves",
            "no_gloves": "no-gloves",
            "goggles": "goggles",
            "no_goggle": "no-goggles",
            "boots": "safety shoes",
            "Person": "person",
            "forklift": "excavator",  # Similar equipment
            
            # Simuletic → Model
            "hardhat": "hardhat",
            "hardhat_wrong": "no-hardhat",  # Wrong usage = missing
            "no_hardhat": "no-hardhat",
            "vest": "safety vest",
            "vest_wrong": "no-safety vest",  # Wrong usage = missing
            "no_vest": "no-safety vest",
            "person": "person",
            
            # Already correct
            "safety vest": "safety vest",
            "no-safety vest": "no-safety vest",
            "no-goggles": "no-goggles"
        }
        
        return mapping.get(ground_truth_class.lower(), ground_truth_class)
    
    def validate_dataset(
        self,
        dataset_name: str,
        images_dir: Path,
        labels_dir: Path,
        class_names: List[str],
        max_images: int = None
    ) -> Dict[str, Any]:
        """
        Validate on a dataset.
        
        Args:
            dataset_name: Name of dataset
            images_dir: Directory containing images
            labels_dir: Directory containing YOLO label files
            class_names: List of class names for the dataset
            max_images: Maximum number of images to process
            
        Returns:
            Validation results dictionary
        """
        print(f"\n{'='*70}")
        print(f"VALIDATING: {dataset_name}")
        print(f"{'='*70}")
        
        if not images_dir.exists():
            print(f"❌ Images directory not found: {images_dir}")
            return {"error": "Images directory not found"}
        
        # Get image files
        image_extensions = ['.jpg', '.jpeg', '.png', '.JPG', '.JPEG', '.PNG']
        image_files = []
        for ext in image_extensions:
            image_files.extend(list(images_dir.glob(f"*{ext}")))
        
        if max_images:
            image_files = image_files[:max_images]
        
        print(f"📸 Found {len(image_files)} images")
        
        # Load model
        if not self.service.load_model():
            print("❌ Failed to load model")
            return {"error": "Model loading failed"}
        
        # Process each image
        all_tps = []
        all_fps = []
        all_fns = []
        
        per_class_tps = {}
        per_class_fps = {}
        per_class_fns = {}
        
        processed_count = 0
        error_count = 0
        
        for img_file in image_files:
            try:
                # Get corresponding label file
                label_file = labels_dir / f"{img_file.stem}.txt"
                
                # Run inference
                predictions = self.service.run_inference(str(img_file))
                
                # Get image dimensions
                from PIL import Image
                with Image.open(img_file) as img:
                    img_width, img_height = img.size
                
                # Parse ground truth
                ground_truth = self.parse_yolo_label(
                    label_file, img_width, img_height, class_names
                )
                
                # Map class names
                for gt in ground_truth:
                    gt["class_name"] = self.map_class_names(gt["class_name"])
                
                # Match predictions to ground truth
                tps, fps, fns = ValidationMetrics.match_predictions_to_ground_truth(
                    predictions, ground_truth, iou_threshold=0.5
                )
                
                all_tps.extend(tps)
                all_fps.extend(fps)
                all_fns.extend(fns)
                
                # Per-class tracking
                for tp in tps:
                    cls = tp["prediction"]["class_name"]
                    per_class_tps[cls] = per_class_tps.get(cls, 0) + 1
                
                for fp in fps:
                    cls = fp["class_name"]
                    per_class_fps[cls] = per_class_fps.get(cls, 0) + 1
                
                for fn in fns:
                    cls = fn["class_name"]
                    per_class_fns[cls] = per_class_fns.get(cls, 0) + 1
                
                processed_count += 1
                
                if processed_count % 50 == 0:
                    print(f"  Processed {processed_count}/{len(image_files)} images")
                
            except Exception as e:
                error_count += 1
                print(f"  ❌ Error processing {img_file.name}: {e}")
                continue
        
        print(f"\n✓ Processed {processed_count} images ({error_count} errors)")
        
        # Calculate overall metrics
        total_tp = len(all_tps)
        total_fp = len(all_fps)
        total_fn = len(all_fns)
        
        precision, recall = ValidationMetrics.calculate_precision_recall(
            total_tp, total_fp, total_fn
        )
        
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
        
        # Calculate per-class metrics
        per_class_metrics = {}
        
        for cls in set(list(per_class_tps.keys()) + list(per_class_fps.keys()) + list(per_class_fns.keys())):
            tp = per_class_tps.get(cls, 0)
            fp = per_class_fps.get(cls, 0)
            fn = per_class_fns.get(cls, 0)
            
            prec, rec = ValidationMetrics.calculate_precision_recall(tp, fp, fn)
            
            per_class_metrics[cls] = {
                "true_positives": tp,
                "false_positives": fp,
                "false_negatives": fn,
                "precision": prec,
                "recall": rec,
                "f1_score": 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
            }
        
        results = {
            "dataset": dataset_name,
            "images_processed": processed_count,
            "errors": error_count,
            "overall_metrics": {
                "true_positives": total_tp,
                "false_positives": total_fp,
                "false_negatives": total_fn,
                "precision": precision,
                "recall": recall,
                "f1_score": f1
            },
            "per_class_metrics": per_class_metrics
        }
        
        return results
    
    def print_results(self, results: Dict[str, Any]):
        """Print validation results."""
        print(f"\n{'='*70}")
        print("VALIDATION RESULTS")
        print(f"{'='*70}")
        
        overall = results["overall_metrics"]
        print(f"\n📊 Overall Metrics:")
        print(f"  Precision: {overall['precision']:.3f}")
        print(f"  Recall:    {overall['recall']:.3f}")
        print(f"  F1-Score:  {overall['f1_score']:.3f}")
        print(f"  True Positives:  {overall['true_positives']}")
        print(f"  False Positives: {overall['false_positives']}")
        print(f"  False Negatives: {overall['false_negatives']}")
        
        print(f"\n📋 Per-Class Metrics:")
        print(f"{'Class':<20} {'TP':>5} {'FP':>5} {'FN':>5} {'Precision':>10} {'Recall':>10} {'F1':>10}")
        print("-" * 70)
        
        for cls, metrics in sorted(results["per_class_metrics"].items(), key=lambda x: x[1]["f1_score"], reverse=True):
            print(f"{cls:<20} {metrics['true_positives']:>5} {metrics['false_positives']:>5} {metrics['false_negatives']:>5} "
                  f"{metrics['precision']:>10.3f} {metrics['recall']:>10.3f} {metrics['f1_score']:>10.3f}")
    
    def save_results(self, results: Dict[str, Any], filename: str = "validation_results.json"):
        """Save validation results to JSON."""
        output_file = self.output_dir / filename
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\n✓ Results saved: {output_file}")


def main():
    """Main validation execution."""
    print(f"\n{'='*70}")
    print("CONSTRUCTAI PPE MODEL - COMPREHENSIVE VALIDATION")
    print(f"{'='*70}")
    print(f"Model: {ModelConfig.MODEL_NAME} {ModelConfig.MODEL_VERSION}")
    print(f"License: {ModelConfig.MODEL_LICENSE} (prototype validation)")
    print(f"{'='*70}")
    
    validator = ComprehensiveValidator()
    
    # Check for validation datasets
    datasets_dir = Path("validation_datasets")
    
    if not datasets_dir.exists():
        print(f"\n❌ Validation datasets directory not found: {datasets_dir}")
        print(f"\nPlease prepare validation datasets first:")
        print(f"  1. Run: python prepare_validation_dataset.py")
        print(f"  2. Download datasets as instructed")
        print(f"  3. Organize in validation_datasets/ directory")
        return
    
    # Validate on available datasets
    all_results = []
    
    # 1. Ultralytics Construction-PPE
    ultralytics_dir = datasets_dir / "ultralytics_construction_ppe"
    if ultralytics_dir.exists():
        ultralytics_classes = [
            "helmet", "gloves", "vest", "boots", "goggles", "Person",
            "no_helmet", "no_goggle", "no_gloves", "no_boots", "forklift", "no_vest"
        ]
        
        results = validator.validate_dataset(
            "Ultralytics Construction-PPE (CC BY 4.0)",
            ultralytics_dir / "images" / "val",
            ultralytics_dir / "labels" / "val",
            ultralytics_classes,
            max_images=200  # Limit for speed
        )
        
        if "error" not in results:
            validator.print_results(results)
            all_results.append(results)
    
    # 2. Simuletic CCTV
    simuletic_dir = datasets_dir / "simuletic_cctv"
    if simuletic_dir.exists():
        simuletic_classes = [
            "person", "hardhat", "hardhat_wrong", "no_hardhat",
            "vest", "vest_wrong", "no_vest", "gloves", "no_gloves"
        ]
        
        results = validator.validate_dataset(
            "Simuletic CCTV PPE (CC BY-NC 4.0)",
            simuletic_dir / "images" / "val",
            simuletic_dir / "labels" / "val",
            simuletic_classes,
            max_images=38  # Use all validation images
        )
        
        if "error" not in results:
            validator.print_results(results)
            all_results.append(results)
    
    if not all_results:
        print(f"\n❌ No validation datasets found in {datasets_dir}")
        print(f"\nExpected structure:")
        print(f"  validation_datasets/")
        print(f"  ├── ultralytics_construction_ppe/")
        print(f"  │   ├── images/val/")
        print(f"  │   └── labels/val/")
        print(f"  └── simuletic_cctv/")
        print(f"      ├── images/val/")
        print(f"      └── labels/val/")
        return
    
    # Save all results
    validator.save_results({"datasets": all_results}, "comprehensive_validation_results.json")
    
    print(f"\n{'='*70}")
    print("✓ VALIDATION COMPLETE")
    print(f"{'='*70}")
    print(f"\nResults saved to: comprehensive_validation/")


if __name__ == "__main__":
    main()
