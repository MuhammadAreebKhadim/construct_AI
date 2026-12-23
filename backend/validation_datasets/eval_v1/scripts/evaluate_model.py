"""
Model Evaluation Script for eval_v1 Dataset

Evaluates the construction-site-safety-hazards model on eval_v1 ground truth.

Metrics:
- mAP@50 (Mean Average Precision at IoU=0.50)
- mAP@50-95 (Mean Average Precision at IoU=0.50-0.95)
- Precision, Recall, F1 per class
- Confusion matrix
- Per-class performance analysis

Part of Milestone 3.4: Ground Truth Dataset Creation & Validation
"""
import os
import sys
from pathlib import Path
from typing import Dict, List, Any
import json
from datetime import datetime
import argparse

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

try:
    from ultralytics import YOLO
    ULTRALYTICS_AVAILABLE = True
except ImportError:
    ULTRALYTICS_AVAILABLE = False
    print("⚠️  Ultralytics not available. Install with: pip install ultralytics")


class ModelEvaluator:
    """Evaluate model on eval_v1 dataset."""
    
    MODEL_CLASSES = {
        0: "person",
        1: "hardhat",
        2: "no-hardhat",
        3: "safety vest",
        4: "no-safety vest",
        5: "no-mask",
        6: "gloves",
        7: "safety shoes",
        8: "excavator",
        9: "wheel loader",
        10: "dump truck",
        11: "goggles",
        12: "no-goggles",
        13: "no-gloves"
    }
    
    # Safety-critical classes (missing PPE)
    CRITICAL_CLASSES = {2, 4, 5, 12, 13}  # no-hardhat, no-safety vest, no-mask, no-goggles, no-gloves
    
    def __init__(self, model_path: Path, dataset_root: Path):
        """Initialize evaluator."""
        self.model_path = Path(model_path)
        self.dataset_root = Path(dataset_root)
        self.data_yaml = self.dataset_root / "data.yaml"
        
        self.model = None
        self.results = None
    
    def load_model(self) -> bool:
        """Load YOLO model."""
        if not ULTRALYTICS_AVAILABLE:
            print("❌ Ultralytics not installed")
            return False
        
        if not self.model_path.exists():
            print(f"❌ Model not found: {self.model_path}")
            return False
        
        try:
            print(f"Loading model: {self.model_path}")
            self.model = YOLO(str(self.model_path))
            print(f"✅ Model loaded successfully")
            print(f"   Architecture: {self.model.model.__class__.__name__}")
            print(f"   Task: {self.model.task}")
            return True
        except Exception as e:
            print(f"❌ Error loading model: {e}")
            return False
    
    def run_evaluation(self, 
                      split: str = "val", 
                      imgsz: int = 640,
                      conf_threshold: float = 0.001,  # Low threshold for recall
                      iou_threshold: float = 0.6,
                      save_json: bool = True,
                      save_hybrid: bool = True,
                      plots: bool = True) -> bool:
        """
        Run model evaluation using Ultralytics val command.
        
        Args:
            split: Dataset split to evaluate ('val' or 'test')
            imgsz: Image size for inference
            conf_threshold: Confidence threshold (low for recall measurement)
            iou_threshold: IoU threshold for NMS
            save_json: Save results in COCO JSON format
            save_hybrid: Save hybrid (labels + predictions) results
            plots: Generate evaluation plots
            
        Returns:
            True if evaluation succeeded
        """
        if not self.model:
            print("❌ Model not loaded")
            return False
        
        if not self.data_yaml.exists():
            print(f"❌ Dataset config not found: {self.data_yaml}")
            return False
        
        print("="*70)
        print("MODEL EVALUATION")
        print("="*70)
        print(f"Model: {self.model_path.name}")
        print(f"Dataset: {self.dataset_root.name}")
        print(f"Split: {split}")
        print(f"Image size: {imgsz}")
        print(f"Confidence threshold: {conf_threshold}")
        print(f"IoU threshold (NMS): {iou_threshold}")
        print()
        
        try:
            # Run evaluation
            print("Running evaluation (this may take a few minutes)...")
            print()
            
            self.results = self.model.val(
                data=str(self.data_yaml),
                split=split,
                imgsz=imgsz,
                conf=conf_threshold,
                iou=iou_threshold,
                save_json=save_json,
                save_hybrid=save_hybrid,
                plots=plots,
                verbose=True
            )
            
            print()
            print("✅ Evaluation complete")
            return True
        
        except Exception as e:
            print(f"❌ Error during evaluation: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def print_summary(self):
        """Print evaluation summary."""
        if not self.results:
            print("❌ No evaluation results available")
            return
        
        print("\n" + "="*70)
        print("EVALUATION SUMMARY")
        print("="*70)
        
        # Overall metrics
        metrics = self.results.box
        
        print("\n📊 Overall Metrics:")
        print(f"  mAP@50:     {metrics.map50:.4f}")
        print(f"  mAP@50-95:  {metrics.map:.4f}")
        print(f"  Precision:  {metrics.mp:.4f}")
        print(f"  Recall:     {metrics.mr:.4f}")
        
        # Per-class metrics
        print("\n📋 Per-Class Metrics:")
        print(f"  {'Class':<20s} {'Precision':>10s} {'Recall':>10s} {'mAP@50':>10s} {'mAP@50-95':>10s}")
        print("  " + "-"*66)
        
        # Get per-class metrics
        class_names = self.results.names
        precisions = metrics.p if hasattr(metrics, 'p') else []
        recalls = metrics.r if hasattr(metrics, 'r') else []
        map50s = metrics.ap50 if hasattr(metrics, 'ap50') else []
        maps = metrics.ap if hasattr(metrics, 'ap') else []
        
        for i in range(len(class_names)):
            class_name = class_names[i] if i in class_names else f"class_{i}"
            
            # Get metrics (may be NaN if class not present)
            prec = precisions[i] if i < len(precisions) else 0
            rec = recalls[i] if i < len(recalls) else 0
            map50 = map50s[i] if i < len(map50s) else 0
            map_val = maps[i] if i < len(maps) else 0
            
            # Mark critical classes
            marker = "⚠️ " if i in self.CRITICAL_CLASSES else "   "
            
            print(f"{marker}[{i:2d}] {class_name:<17s} {prec:10.4f} {rec:10.4f} {map50:10.4f} {map_val:10.4f}")
        
        print("\n⚠️  = Safety-critical classes (missing PPE)")
        
        # Warnings
        print("\n" + "="*70)
        print("LIMITATIONS & NOTES")
        print("="*70)
        print("1. Dataset contains only 38 validation images (small sample)")
        print("2. Missing classes: equipment, safety shoes, goggles")
        print("3. Simuletic dataset is fully synthetic (may differ from real-world)")
        print("4. Low confidence threshold (0.001) used for recall measurement")
        print("5. Results may not generalize to production deployment")
        print()
        print("⚠️  This evaluation is for prototype validation only.")
        print("    Production deployment requires larger, real-world evaluation dataset.")
    
    def save_report(self, output_dir: Path):
        """Save evaluation report."""
        if not self.results:
            print("❌ No evaluation results to save")
            return
        
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Extract metrics
        metrics = self.results.box
        class_names = self.results.names
        
        # Build report
        report = {
            "evaluation_timestamp": datetime.utcnow().isoformat(),
            "model": {
                "name": "construction-site-safety-hazards",
                "version": "v0.3",
                "architecture": "YOLOv8s",
                "path": str(self.model_path),
                "parameters": "11.1M"
            },
            "dataset": {
                "name": "eval_v1",
                "root": str(self.dataset_root),
                "split": "val",
                "total_images": 38,
                "total_annotations": 360
            },
            "evaluation_config": {
                "image_size": 640,
                "confidence_threshold": 0.001,
                "iou_threshold": 0.6
            },
            "overall_metrics": {
                "mAP@50": float(metrics.map50),
                "mAP@50-95": float(metrics.map),
                "precision": float(metrics.mp),
                "recall": float(metrics.mr)
            },
            "per_class_metrics": {},
            "safety_critical_analysis": {},
            "limitations": [
                "Small dataset (38 validation images)",
                "Synthetic data only (Simuletic CCTV)",
                "Missing 7 of 14 model classes",
                "No equipment classes in evaluation",
                "May not represent real-world performance"
            ],
            "recommendations": [
                "Expand dataset to 200+ real construction site images",
                "Add equipment detection evaluation (excavator, loader, truck)",
                "Validate on diverse lighting conditions",
                "Test on different camera angles and distances",
                "Consider full Simuletic dataset ($590) for comprehensive evaluation"
            ]
        }
        
        # Per-class metrics
        precisions = metrics.p if hasattr(metrics, 'p') else []
        recalls = metrics.r if hasattr(metrics, 'r') else []
        map50s = metrics.ap50 if hasattr(metrics, 'ap50') else []
        maps = metrics.ap if hasattr(metrics, 'ap') else []
        
        for i in range(len(class_names)):
            class_name = class_names[i] if i in class_names else f"class_{i}"
            
            report["per_class_metrics"][class_name] = {
                "class_id": i,
                "precision": float(precisions[i]) if i < len(precisions) else 0.0,
                "recall": float(recalls[i]) if i < len(recalls) else 0.0,
                "mAP@50": float(map50s[i]) if i < len(map50s) else 0.0,
                "mAP@50-95": float(maps[i]) if i < len(maps) else 0.0,
                "is_critical": i in self.CRITICAL_CLASSES
            }
        
        # Safety-critical analysis
        critical_metrics = {
            class_names[i]: report["per_class_metrics"][class_names[i]]
            for i in self.CRITICAL_CLASSES
            if i in class_names
        }
        
        report["safety_critical_analysis"] = {
            "classes": list(critical_metrics.keys()),
            "metrics": critical_metrics,
            "avg_precision": sum(m["precision"] for m in critical_metrics.values()) / len(critical_metrics) if critical_metrics else 0,
            "avg_recall": sum(m["recall"] for m in critical_metrics.values()) / len(critical_metrics) if critical_metrics else 0,
            "note": "Safety-critical classes detect MISSING PPE. High recall is essential to avoid missing violations."
        }
        
        # Save report
        report_path = output_dir / f"evaluation_report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\n✅ Evaluation report saved: {report_path}")
        
        # Save summary text
        summary_path = output_dir / f"evaluation_summary_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(summary_path, 'w') as f:
            f.write("="*70 + "\n")
            f.write("EVAL_V1 EVALUATION SUMMARY\n")
            f.write("="*70 + "\n")
            f.write(f"Model: {report['model']['name']} {report['model']['version']}\n")
            f.write(f"Dataset: {report['dataset']['name']}\n")
            f.write(f"Evaluation Date: {report['evaluation_timestamp']}\n")
            f.write("\n")
            f.write("Overall Metrics:\n")
            f.write(f"  mAP@50:     {report['overall_metrics']['mAP@50']:.4f}\n")
            f.write(f"  mAP@50-95:  {report['overall_metrics']['mAP@50-95']:.4f}\n")
            f.write(f"  Precision:  {report['overall_metrics']['precision']:.4f}\n")
            f.write(f"  Recall:     {report['overall_metrics']['recall']:.4f}\n")
            f.write("\n")
            f.write("Safety-Critical Classes (Missing PPE):\n")
            f.write(f"  Avg Precision: {report['safety_critical_analysis']['avg_precision']:.4f}\n")
            f.write(f"  Avg Recall:    {report['safety_critical_analysis']['avg_recall']:.4f}\n")
            f.write("\n")
            f.write("Limitations:\n")
            for limitation in report['limitations']:
                f.write(f"  - {limitation}\n")
        
        print(f"✅ Evaluation summary saved: {summary_path}")


def main():
    """Main evaluation script."""
    parser = argparse.ArgumentParser(description="Evaluate model on eval_v1 dataset")
    parser.add_argument("--model", type=str, default=None, help="Path to model weights")
    parser.add_argument("--dataset", type=str, default=None, help="Path to dataset root")
    parser.add_argument("--split", type=str, default="val", choices=["val", "test"], help="Dataset split")
    parser.add_argument("--imgsz", type=int, default=640, help="Image size")
    parser.add_argument("--conf", type=float, default=0.001, help="Confidence threshold")
    parser.add_argument("--iou", type=float, default=0.6, help="IoU threshold for NMS")
    parser.add_argument("--output", type=str, default=None, help="Output directory for reports")
    
    args = parser.parse_args()
    
    # Default paths
    script_dir = Path(__file__).parent.parent
    dataset_root = Path(args.dataset) if args.dataset else script_dir
    model_path = Path(args.model) if args.model else script_dir.parent.parent / "models" / "construction-site-safety-hazards" / "buildvision-hazards-v0.3.pt"
    output_dir = Path(args.output) if args.output else dataset_root / "reports"
    
    print("="*70)
    print("EVAL_V1 MODEL EVALUATION")
    print("="*70)
    print(f"Model: {model_path}")
    print(f"Dataset: {dataset_root}")
    print(f"Output: {output_dir}")
    print()
    
    # Check YOLO availability
    if not ULTRALYTICS_AVAILABLE:
        print("❌ Ultralytics not installed.")
        print("Install with: pip install ultralytics")
        return
    
    # Initialize evaluator
    evaluator = ModelEvaluator(model_path, dataset_root)
    
    # Load model
    if not evaluator.load_model():
        print("❌ Failed to load model")
        return
    
    # Run evaluation
    if not evaluator.run_evaluation(
        split=args.split,
        imgsz=args.imgsz,
        conf_threshold=args.conf,
        iou_threshold=args.iou
    ):
        print("❌ Evaluation failed")
        return
    
    # Print summary
    evaluator.print_summary()
    
    # Save report
    evaluator.save_report(output_dir)
    
    print("\n✅ Evaluation complete!")


if __name__ == "__main__":
    main()
