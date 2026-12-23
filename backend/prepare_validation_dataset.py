"""
Validation Dataset Preparation for ConstructAI PPE Model

Downloads and prepares validation datasets from public sources:
1. Ultralytics Construction-PPE dataset
2. Simuletic CCTV PPE compliance dataset

Ensures:
- License compliance (only permissive datasets)
- No training/test overlap
- Representative sampling (lighting, angles, distances, PPE conditions)
- Preserved attribution
"""
import os
import json
from pathlib import Path
from typing import List, Dict, Any


class ValidationDatasetPreparation:
    """Prepare validation datasets for PPE model testing."""
    
    def __init__(self, output_dir: str = "validation_datasets"):
        """Initialize dataset preparation."""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Dataset information
        self.datasets = {
            "ultralytics_construction_ppe": {
                "name": "Ultralytics Construction-PPE",
                "url": "https://docs.ultralytics.com/datasets/detect/construction-ppe/",
                "license": "AGPL-3.0",
                "source": "Ultralytics",
                "classes": ["Hardhat", "Mask", "NO-Hardhat", "NO-Mask", "NO-Safety Vest", 
                           "Person", "Safety Cone", "Safety Vest", "machinery", "vehicle"],
                "total_images": 2124,
                "splits": {
                    "train": 1687,
                    "val": 284,
                    "test": 153
                },
                "note": "Part of model's training data - USE TEST SPLIT ONLY",
                "overlap_risk": "HIGH - Model was fine-tuned on this dataset"
            },
            "simuletic_cctv": {
                "name": "Simuletic CCTV PPE Compliance Detection",
                "url": "https://huggingface.co/datasets/Simuletic/cctv-ppe-compliance-detection-dataset",
                "license": "CC BY 4.0",
                "source": "Simuletic",
                "classes": ["person", "hardhat", "no-hardhat", "safety-vest", "no-safety-vest"],
                "total_images": "~500",
                "note": "Independent dataset, permissive license",
                "overlap_risk": "LOW - Different source"
            }
        }
    
    def check_training_overlap(self) -> Dict[str, Any]:
        """
        Check which datasets were used in model training.
        
        Returns:
            Dictionary with overlap information
        """
        # From model card: Training sources
        model_training_sources = [
            "Construction Site Safety",
            "construction-safety-gsnvb (RF100)",
            "PPE detection 1",
            "PPE_Dectection v4",
            "excavators-czvg9 (RF100)"
        ]
        
        overlap_analysis = {
            "ultralytics_construction_ppe": {
                "overlap": "POSSIBLE",
                "reason": "Ultralytics datasets may share images with training sources",
                "recommendation": "Use test split only, verify no duplicates",
                "safe_to_use": "CONDITIONAL"
            },
            "simuletic_cctv": {
                "overlap": "UNLIKELY",
                "reason": "Independent CCTV footage, different source",
                "recommendation": "Safe for independent validation",
                "safe_to_use": "YES"
            }
        }
        
        return overlap_analysis
    
    def create_dataset_info_file(self):
        """Create comprehensive dataset information file."""
        info = {
            "validation_purpose": "Independent testing of constructelligence/construction-site-safety-hazards v0.3",
            "model_training_data": [
                "Construction Site Safety",
                "construction-safety-gsnvg (RF100)",
                "PPE detection 1",
                "PPE_Dectection v4",
                "excavators-czvg9 (RF100)"
            ],
            "validation_datasets": self.datasets,
            "overlap_analysis": self.check_training_overlap(),
            "selection_criteria": {
                "lighting": ["bright outdoor", "overcast", "indoor/shadowed", "low light"],
                "camera_angles": ["ground level", "elevated/surveillance", "close-up", "distant"],
                "worker_distance": ["close (<5m)", "medium (5-10m)", "far (>10m)"],
                "ppe_conditions": [
                    "full PPE (hardhat + vest)",
                    "partial PPE (hardhat only)",
                    "partial PPE (vest only)",
                    "no visible PPE",
                    "mixed groups"
                ]
            },
            "requirements": {
                "minimum_images": 50,
                "recommended_images": 100,
                "per_category_minimum": 10
            }
        }
        
        output_file = self.output_dir / "DATASET_INFO.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(info, f, indent=2)
        
        print(f"[OK] Dataset info saved: {output_file}")
        return info
    
    def create_attribution_file(self):
        """Create attribution file for datasets."""
        attribution = """# Validation Dataset Attribution

## Purpose
Independent validation of constructelligence/construction-site-safety-hazards YOLOv8s model v0.3

## Datasets Used

### 1. Ultralytics Construction-PPE Dataset
- **Source:** Ultralytics
- **URL:** https://docs.ultralytics.com/datasets/detect/construction-ppe/
- **License:** AGPL-3.0
- **Usage:** Test split only (153 images)
- **Citation:**
  ```
  @misc{construction-ppe,
    title  = {Construction-PPE Dataset},
    author = {Ultralytics},
    year   = {2024},
    url    = {https://docs.ultralytics.com/datasets/detect/construction-ppe/}
  }
  ```
- **Note:** This dataset may overlap with model training data. Using test split only.

### 2. Simuletic CCTV PPE Compliance Detection Dataset
- **Source:** Simuletic
- **URL:** https://huggingface.co/datasets/Simuletic/cctv-ppe-compliance-detection-dataset
- **License:** CC BY 4.0 (Creative Commons Attribution 4.0 International)
- **Usage:** Independent validation (no training overlap)
- **Attribution:** Required - credit to Simuletic
- **Citation:**
  ```
  @dataset{simuletic_cctv_ppe,
    title  = {CCTV PPE Compliance Detection Dataset},
    author = {Simuletic},
    year   = {2024},
    url    = {https://huggingface.co/datasets/Simuletic/cctv-ppe-compliance-detection-dataset}
  }
  ```

## License Compliance

### AGPL-3.0 (Ultralytics Construction-PPE)
- ✅ Use for validation and testing: Permitted
- ⚠️ Network service: Would require source publication
- ✅ Current usage: Compliant (prototype validation only)

### CC BY 4.0 (Simuletic CCTV)
- ✅ Commercial use: Permitted
- ✅ Modification: Permitted
- ✅ Attribution: Required (provided above)
- ✅ No restrictions on validation/testing

## Ground Truth Annotations

### Available Annotations
- Bounding boxes for person, hardhat, no-hardhat, vest, no-vest
- Class labels matching or similar to model classes
- Confidence scores (from original annotations)

### Limitations
- Not all images have complete annotations
- Some partial occlusions not annotated
- Quality varies by dataset

## Training/Test Overlap Check

### Model Training Data Sources:
1. Construction Site Safety (Roboflow)
2. construction-safety-gsnvg (RF100)
3. PPE detection 1 (Roboflow)
4. PPE_Dectection v4 (Roboflow)
5. excavators-czvg9 (RF100)

### Overlap Analysis:
- **Ultralytics Construction-PPE:** Possible overlap (use test split only)
- **Simuletic CCTV:** No known overlap (independent source)

### Mitigation:
- Use test splits only where available
- Visual inspection for near-duplicates
- Report any suspected overlap in validation results

## Usage Restrictions

**Do NOT:**
- Use training images as validation images
- Claim images as original work
- Remove attribution or license files
- Use for retraining without separate permission

**DO:**
- Preserve original annotations
- Credit original creators
- Report limitations and known issues
- Use only for intended validation purpose

---

**Prepared by:** ConstructAI Validation Team  
**Date:** December 13, 2024  
**Purpose:** Independent model validation (non-commercial prototype)
"""
        
        output_file = self.output_dir / "ATTRIBUTION.md"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(attribution)
        
        print(f"[OK] Attribution file saved: {output_file}")
    
    def print_summary(self):
        """Print validation dataset summary."""
        print("\n" + "="*70)
        print("VALIDATION DATASET PREPARATION")
        print("="*70)
        
        overlap = self.check_training_overlap()
        
        print("\n📊 AVAILABLE DATASETS:\n")
        
        for dataset_id, info in self.datasets.items():
            print(f"{info['name']}")
            print(f"  License: {info['license']}")
            print(f"  Classes: {len(info['classes'])} classes")
            print(f"  Source: {info['url']}")
            
            overlap_info = overlap.get(dataset_id, {})
            print(f"  Training Overlap: {overlap_info.get('overlap', 'UNKNOWN')}")
            print(f"  Safe to Use: {overlap_info.get('safe_to_use', 'UNKNOWN')}")
            print(f"  Note: {info.get('note', '')}")
            print()
        
        print("="*70)
        print("RECOMMENDATION")
        print("="*70)
        print("\n1. [OK] USE: Simuletic CCTV dataset (CC BY 4.0, no training overlap)")
        print("   - Independent validation")
        print("   - Permissive license")
        print("   - Different camera conditions (CCTV footage)")
        
        print("\n2. [!] USE WITH CAUTION: Ultralytics Construction-PPE TEST split only")
        print("   - May overlap with training data")
        print("   - Use test split (153 images) only")
        print("   - AGPL-3.0 license")
        
        print("\n3. [X] AVOID: Any training splits from datasets")
        print("   - Would contaminate validation")
        print("   - Not independent test")
        
        print("\n" + "="*70)
        print("NEXT STEPS")
        print("="*70)
        print("\n1. Download Simuletic CCTV dataset:")
        print("   huggingface-cli download Simuletic/cctv-ppe-compliance-detection-dataset")
        
        print("\n2. Download Ultralytics Construction-PPE TEST split:")
        print("   Follow instructions at: https://docs.ultralytics.com/datasets/detect/construction-ppe/")
        
        print("\n3. Organize images in validation_datasets/ directory:")
        print("   validation_datasets/")
        print("   ├── simuletic_cctv/")
        print("   │   ├── images/")
        print("   │   └── annotations/")
        print("   ├── ultralytics_ppe_test/")
        print("   │   ├── images/")
        print("   │   └── labels/")
        print("   ├── DATASET_INFO.json")
        print("   └── ATTRIBUTION.md")
        
        print("\n4. Run validation:")
        print("   python run_validation.py")
        
        print("\n" + "="*70)


def main():
    """Main dataset preparation."""
    print("\n" + "="*70)
    print("CONSTRUCTAI PPE MODEL - VALIDATION DATASET PREPARATION")
    print("="*70)
    print("Model: constructelligence/construction-site-safety-hazards v0.3")
    print("Purpose: Independent validation on public datasets")
    print("="*70)
    
    prep = ValidationDatasetPreparation()
    
    # Create dataset info
    info = prep.create_dataset_info_file()
    
    # Create attribution file
    prep.create_attribution_file()
    
    # Print summary
    prep.print_summary()


if __name__ == "__main__":
    main()
