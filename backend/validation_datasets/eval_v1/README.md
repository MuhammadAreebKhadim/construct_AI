# ConstructAI Evaluation Dataset v1 (eval_v1)

## Overview
Dedicated evaluation dataset for independent performance testing of the ConstructAI construction site safety model (buildvision-hazards-v0.3.pt).

**Purpose**: Ground truth evaluation to measure real-world model performance without training data contamination.

**Status**: 🚧 In Development - Milestone 3.4

## Dataset Information

| Property | Value |
|----------|-------|
| Dataset ID | eval_v1 |
| Total Images | TBD |
| Train Split | N/A (evaluation only) |
| Val Split | TBD |
| Test Split | TBD |
| Annotation Format | YOLO v8 (.txt) |
| Image Format | JPEG, PNG |
| Resolution | Variable (640x640 inference) |

## Model Class Mapping (14 classes)

The model expects these 14 classes in this exact order:

| Class ID | Class Name | Confidence Threshold | Description |
|----------|------------|---------------------|-------------|
| 0 | person | 0.30 | Worker detected on site |
| 1 | hardhat | 0.35 | Hard hat worn correctly |
| 2 | no-hardhat | 0.55 | Missing or incorrect hard hat |
| 3 | safety vest | 0.35 | Safety vest worn correctly |
| 4 | no-safety vest | 0.55 | Missing or incorrect safety vest |
| 5 | no-mask | 1.00 | (Disabled) Missing mask |
| 6 | gloves | 0.20 | Gloves worn |
| 7 | safety shoes | 0.20 | Safety shoes worn |
| 8 | excavator | 0.25 | Excavator equipment |
| 9 | wheel loader | 0.25 | Wheel loader equipment |
| 10 | dump truck | 0.25 | Dump truck equipment |
| 11 | goggles | 0.25 | Goggles worn |
| 12 | no-goggles | 0.65 | Missing goggles |
| 13 | no-gloves | 0.65 | Missing gloves |

## Directory Structure

```
eval_v1/
├── README.md                 # This file
├── images/                   # Evaluation images
│   ├── val/                 # Validation split
│   └── test/                # Test split (future)
├── labels/                   # YOLO format annotations
│   ├── val/                 # Validation annotations (.txt)
│   └── test/                # Test annotations (future)
├── annotations/              # Additional annotation formats
│   └── metadata.json        # Image metadata and provenance
├── metadata/                 # Dataset metadata
│   ├── class_distribution.json
│   ├── image_statistics.json
│   └── validation_report.json
├── splits/                   # Dataset split definitions
│   ├── val.txt              # List of validation images
│   └── test.txt             # List of test images (future)
└── reports/                  # Evaluation reports
    └── .gitkeep
```

## Data Sources

### 1. Simuletic CCTV PPE Compliance Dataset (Primary)
- **Source**: https://huggingface.co/datasets/Simuletic/cctv-ppe-compliance-detection-dataset
- **License**: CC BY-NC 4.0 (Non-Commercial)
- **Images**: 200 (162 train, 38 val)
- **Classes**: 9 (person, hardhat, hardhat_wrong, no_hardhat, vest, vest_wrong, no_vest, gloves, no_gloves)
- **Characteristics**: Synthetic CCTV footage, day/night, construction sites, warehouses
- **Status**: ✅ Available locally
- **Training Overlap**: LOW - Independent synthetic dataset

**Class Mapping Required**:
```
Simuletic ID -> Our Model ID
0 (person) -> 0 (person)
1 (hardhat) -> 1 (hardhat)
2 (hardhat_wrong) -> 2 (no-hardhat)  # Treat wrong as missing
3 (no_hardhat) -> 2 (no-hardhat)
4 (vest) -> 3 (safety vest)
5 (vest_wrong) -> 4 (no-safety vest)  # Treat wrong as missing
6 (no_vest) -> 4 (no-safety vest)
7 (gloves) -> 6 (gloves)
8 (no_gloves) -> 13 (no-gloves)
```

### 2. Production Dataset (Secondary - Verification Only)
- **Source**: ConstructAI production database
- **Images**: 5 images
- **Detections**: 30 total (15 person, 7 hardhat, 5 vest, 2 excavator, 1 no-vest)
- **Status**: ⚠️ No ground truth annotations
- **Use Case**: Inference benchmarking only, NOT for accuracy evaluation

### 3. Future Datasets (Research Phase)
Candidates for expansion:
- Ultralytics Construction-PPE (AGPL-3.0, TEST SPLIT ONLY - training overlap risk)
- COCO Construction Safety Dataset
- Roboflow PPE Detection datasets (verify licensing)
- Manual annotation of production data (requires annotation tools)

## Evaluation Metrics

### Primary Metrics
- **mAP@50**: Mean Average Precision at IoU=0.50
- **mAP@50-95**: Mean Average Precision at IoU=0.50-0.95
- **Precision**: Per-class and overall
- **Recall**: Per-class and overall
- **F1 Score**: Harmonic mean of precision and recall

### Per-Class Metrics
Reported separately for:
- Safety-critical classes (person, no-hardhat, no-safety vest)
- PPE worn correctly (hardhat, safety vest, gloves)
- Equipment (excavator, wheel loader, dump truck)
- Low-confidence classes (no-gloves, no-goggles)

### Confusion Matrix
- Class-wise prediction errors
- False positive analysis
- False negative analysis (critical for safety)

## Validation Requirements

### Dataset Quality Checks
- ✅ All images have corresponding label files
- ✅ All label files have corresponding images
- ✅ All class IDs are valid (0-13)
- ✅ All bounding boxes are valid (normalized 0-1)
- ✅ No duplicate images (hash-based detection)
- ✅ Minimum 10 instances per class (where applicable)
- ✅ Balanced representation of conditions (day/night, distance, PPE states)

### Annotation Guidelines
- **Bounding boxes**: Tight fit around objects
- **Occlusions**: Annotate partially occluded objects if >30% visible
- **Small objects**: Annotate if identifiable by human reviewer
- **Ambiguous cases**: Document in metadata, exclude from evaluation
- **Compliance states**: 
  - `hardhat` = worn correctly and secured
  - `no-hardhat` = missing, held, or worn incorrectly
  - `safety vest` = worn correctly and visible
  - `no-safety vest` = missing, open, or not visible

## Usage

### Run Dataset Validation
```bash
cd backend
python validation_datasets/eval_v1/scripts/validate_dataset.py
```

### Run Model Evaluation
```bash
cd backend
python validation_datasets/eval_v1/scripts/evaluate_model.py --split val
```

### Generate Evaluation Report
```bash
cd backend
python validation_datasets/eval_v1/scripts/generate_report.py --output reports/
```

## Limitations and Known Issues

1. **Limited Dataset Size**: 200 images from Simuletic (free sample)
   - Minimum viable for initial evaluation
   - Recommendation: Expand to 500+ images for production validation

2. **Synthetic Data**: Simuletic dataset is fully synthetic
   - May not capture all real-world edge cases
   - Recommendation: Supplement with real construction site images

3. **Class Coverage**: Not all 14 model classes represented
   - Missing: safety shoes, excavator, wheel loader, dump truck, goggles, no-goggles, no-mask
   - Simuletic focuses on hardhat/vest/gloves only

4. **License Restrictions**: Simuletic CC BY-NC 4.0 is non-commercial
   - Acceptable for prototype validation
   - Full dataset ($590) required for commercial deployment

5. **Training Data Overlap**: Unknown overlap with model training sources
   - Model trained on Roboflow datasets (Construction Site Safety, PPE Detection)
   - Simuletic is independent source (LOW overlap risk)
   - Recommendation: Visual inspection for near-duplicates

## Citation

If using this evaluation dataset, cite:

```bibtex
@dataset{constructai_eval_v1,
  title     = {ConstructAI Evaluation Dataset v1},
  author    = {ConstructAI Team},
  year      = {2025},
  purpose   = {Independent evaluation of construction safety AI model},
  note      = {Derived from Simuletic CCTV PPE Compliance Dataset},
  url       = {https://github.com/constructai/evaluation}
}

@dataset{simuletic_cctv_ppe,
  title  = {CCTV PPE Compliance Detection Dataset},
  author = {Simuletic},
  year   = {2024},
  url    = {https://huggingface.co/datasets/Simuletic/cctv-ppe-compliance-detection-dataset},
  license = {CC BY-NC 4.0}
}
```

## Contact

For questions about this evaluation dataset:
- **Issue Tracker**: [GitHub Issues]
- **Dataset Questions**: Refer to Milestone 3.4 documentation
- **Model Questions**: See MODEL_EVALUATION_REPORT.md

---

**Last Updated**: January 2025  
**Milestone**: 3.4 - Ground Truth Dataset Creation & Validation  
**Status**: 🚧 In Development
