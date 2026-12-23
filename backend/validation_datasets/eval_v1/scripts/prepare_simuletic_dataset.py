"""
Prepare Simuletic CCTV Dataset for eval_v1

Converts Simuletic 9-class annotations to our 14-class model format:

Simuletic Classes (9):
  0: person
  1: hardhat
  2: hardhat_wrong
  3: no_hardhat
  4: vest
  5: vest_wrong
  6: no_vest
  7: gloves
  8: no_gloves

Our Model Classes (14):
  0: person
  1: hardhat
  2: no-hardhat
  3: safety vest
  4: no-safety vest
  5: no-mask (disabled)
  6: gloves
  7: safety shoes
  8: excavator
  9: wheel loader
  10: dump truck
  11: goggles
  12: no-goggles
  13: no-gloves

Mapping Strategy:
  - Simuletic 0 (person) -> 0 (person)
  - Simuletic 1 (hardhat) -> 1 (hardhat)
  - Simuletic 2 (hardhat_wrong) -> 2 (no-hardhat) [treat wrong as missing]
  - Simuletic 3 (no_hardhat) -> 2 (no-hardhat)
  - Simuletic 4 (vest) -> 3 (safety vest)
  - Simuletic 5 (vest_wrong) -> 4 (no-safety vest) [treat wrong as missing]
  - Simuletic 6 (no_vest) -> 4 (no-safety vest)
  - Simuletic 7 (gloves) -> 6 (gloves)
  - Simuletic 8 (no_gloves) -> 13 (no-gloves)

Part of Milestone 3.4: Ground Truth Dataset Creation & Validation
"""
import os
import sys
import shutil
from pathlib import Path
from typing import Dict, Tuple
import json
from collections import Counter

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))


class SimuleticDatasetConverter:
    """Convert Simuletic dataset to eval_v1 format."""
    
    # Class mapping: Simuletic ID -> Our Model ID
    CLASS_MAPPING = {
        0: 0,   # person -> person
        1: 1,   # hardhat -> hardhat
        2: 2,   # hardhat_wrong -> no-hardhat
        3: 2,   # no_hardhat -> no-hardhat
        4: 3,   # vest -> safety vest
        5: 4,   # vest_wrong -> no-safety vest
        6: 4,   # no_vest -> no-safety vest
        7: 6,   # gloves -> gloves
        8: 13   # no_gloves -> no-gloves
    }
    
    # Class name mapping for documentation
    SIMULETIC_CLASS_NAMES = {
        0: "person",
        1: "hardhat",
        2: "hardhat_wrong",
        3: "no_hardhat",
        4: "vest",
        5: "vest_wrong",
        6: "no_vest",
        7: "gloves",
        8: "no_gloves"
    }
    
    MODEL_CLASS_NAMES = {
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
    
    def __init__(self, source_dir: Path, target_dir: Path):
        """Initialize converter."""
        self.source_dir = Path(source_dir)
        self.target_dir = Path(target_dir)
        
        self.source_images_train = self.source_dir / "images" / "train"
        self.source_images_val = self.source_dir / "images" / "val"
        self.source_labels_train = self.source_dir / "labels" / "train"
        self.source_labels_val = self.source_dir / "labels" / "val"
        
        self.target_images_val = self.target_dir / "images" / "val"
        self.target_images_test = self.target_dir / "images" / "test"
        self.target_labels_val = self.target_dir / "labels" / "val"
        self.target_labels_test = self.target_dir / "labels" / "test"
        
        self.conversion_stats = {
            "source_classes": Counter(),
            "target_classes": Counter(),
            "images_converted": 0,
            "annotations_converted": 0
        }
    
    def validate_source(self) -> bool:
        """Validate source dataset exists."""
        required_dirs = [
            self.source_images_train,
            self.source_images_val,
            self.source_labels_train,
            self.source_labels_val
        ]
        
        missing = [d for d in required_dirs if not d.exists()]
        
        if missing:
            print("❌ Missing source directories:")
            for d in missing:
                print(f"  - {d}")
            return False
        
        # Count images
        train_images = len(list(self.source_images_train.glob("*.jpg")))
        val_images = len(list(self.source_images_val.glob("*.jpg")))
        
        print("✅ Source dataset found:")
        print(f"  Train images: {train_images}")
        print(f"  Val images: {val_images}")
        print(f"  Total: {train_images + val_images}")
        
        return True
    
    def convert_label_file(self, source_path: Path, target_path: Path) -> int:
        """
        Convert a single label file from Simuletic to our format.
        
        Returns:
            Number of annotations converted
        """
        annotations_converted = 0
        
        with open(source_path, 'r') as f_in, open(target_path, 'w') as f_out:
            for line in f_in:
                line = line.strip()
                if not line:
                    continue
                
                parts = line.split()
                if len(parts) < 5:
                    print(f"  ⚠️  Skipping invalid line in {source_path.name}: {line}")
                    continue
                
                try:
                    source_class_id = int(parts[0])
                    x_center = float(parts[1])
                    y_center = float(parts[2])
                    width = float(parts[3])
                    height = float(parts[4])
                    
                    # Validate source class ID
                    if source_class_id not in self.CLASS_MAPPING:
                        print(f"  ⚠️  Unknown class ID {source_class_id} in {source_path.name}, skipping")
                        continue
                    
                    # Map to target class
                    target_class_id = self.CLASS_MAPPING[source_class_id]
                    
                    # Write converted annotation
                    f_out.write(f"{target_class_id} {x_center} {y_center} {width} {height}\n")
                    
                    # Update stats
                    self.conversion_stats["source_classes"][source_class_id] += 1
                    self.conversion_stats["target_classes"][target_class_id] += 1
                    annotations_converted += 1
                
                except (ValueError, IndexError) as e:
                    print(f"  ⚠️  Error parsing line in {source_path.name}: {e}")
                    continue
        
        return annotations_converted
    
    def convert_split(self, 
                     source_images: Path, 
                     source_labels: Path, 
                     target_images: Path, 
                     target_labels: Path,
                     split_name: str) -> Tuple[int, int]:
        """
        Convert a dataset split (train or val).
        
        Returns:
            (images_converted, annotations_converted)
        """
        print(f"\nConverting {split_name} split...")
        
        # Create target directories
        target_images.mkdir(parents=True, exist_ok=True)
        target_labels.mkdir(parents=True, exist_ok=True)
        
        images_converted = 0
        annotations_converted = 0
        
        # Get all images
        image_files = list(source_images.glob("*.jpg")) + list(source_images.glob("*.png"))
        
        for image_file in image_files:
            # Find corresponding label
            label_file = source_labels / f"{image_file.stem}.txt"
            
            if not label_file.exists():
                print(f"  ⚠️  No label for {image_file.name}, skipping")
                continue
            
            # Copy image
            target_image = target_images / image_file.name
            shutil.copy2(image_file, target_image)
            
            # Convert and copy label
            target_label = target_labels / f"{image_file.stem}.txt"
            annotations = self.convert_label_file(label_file, target_label)
            
            if annotations > 0:
                images_converted += 1
                annotations_converted += annotations
            else:
                print(f"  ⚠️  No valid annotations for {image_file.name}")
                # Remove copied image if no valid annotations
                target_image.unlink()
        
        print(f"  ✅ Converted {images_converted} images, {annotations_converted} annotations")
        
        return images_converted, annotations_converted
    
    def convert_dataset(self, use_train_as_test: bool = False):
        """
        Convert full dataset.
        
        Args:
            use_train_as_test: If True, use Simuletic train split as our test split
        """
        print("="*70)
        print("SIMULETIC DATASET CONVERSION TO EVAL_V1")
        print("="*70)
        
        if not self.validate_source():
            print("\n❌ Source validation failed. Exiting.")
            return False
        
        print(f"\nSource: {self.source_dir}")
        print(f"Target: {self.target_dir}")
        print()
        
        print("Class Mapping:")
        for sim_id, model_id in sorted(self.CLASS_MAPPING.items()):
            sim_name = self.SIMULETIC_CLASS_NAMES[sim_id]
            model_name = self.MODEL_CLASS_NAMES[model_id]
            print(f"  [{sim_id}] {sim_name:20s} -> [{model_id:2d}] {model_name}")
        
        # Convert validation split (always)
        val_images, val_annotations = self.convert_split(
            self.source_images_val,
            self.source_labels_val,
            self.target_images_val,
            self.target_labels_val,
            "validation"
        )
        
        self.conversion_stats["images_converted"] += val_images
        self.conversion_stats["annotations_converted"] += val_annotations
        
        # Optionally convert train split as test split
        if use_train_as_test:
            test_images, test_annotations = self.convert_split(
                self.source_images_train,
                self.source_labels_train,
                self.target_images_test,
                self.target_labels_test,
                "train (as test)"
            )
            
            self.conversion_stats["images_converted"] += test_images
            self.conversion_stats["annotations_converted"] += test_annotations
        
        # Print summary
        self._print_summary()
        
        # Save metadata
        self._save_metadata()
        
        print("\n✅ Conversion complete!")
        return True
    
    def _print_summary(self):
        """Print conversion summary."""
        print("\n" + "="*70)
        print("CONVERSION SUMMARY")
        print("="*70)
        print(f"Images converted: {self.conversion_stats['images_converted']}")
        print(f"Annotations converted: {self.conversion_stats['annotations_converted']}")
        print()
        
        print("Source Class Distribution (Simuletic):")
        for class_id in sorted(self.conversion_stats['source_classes'].keys()):
            count = self.conversion_stats['source_classes'][class_id]
            name = self.SIMULETIC_CLASS_NAMES[class_id]
            print(f"  [{class_id}] {name:20s}: {count:4d} annotations")
        
        print()
        print("Target Class Distribution (Our Model):")
        for class_id in sorted(self.conversion_stats['target_classes'].keys()):
            count = self.conversion_stats['target_classes'][class_id]
            name = self.MODEL_CLASS_NAMES[class_id]
            print(f"  [{class_id:2d}] {name:20s}: {count:4d} annotations")
        
        # Identify missing classes
        present_classes = set(self.conversion_stats['target_classes'].keys())
        all_classes = set(range(14))
        missing_classes = all_classes - present_classes
        
        if missing_classes:
            print()
            print(f"⚠️  Missing {len(missing_classes)} classes in converted dataset:")
            for class_id in sorted(missing_classes):
                name = self.MODEL_CLASS_NAMES[class_id]
                print(f"  [{class_id:2d}] {name}")
            print()
            print("Note: These classes are not present in the Simuletic dataset.")
            print("Consider additional data sources for complete evaluation.")
    
    def _save_metadata(self):
        """Save conversion metadata."""
        metadata = {
            "conversion_timestamp": __import__('datetime').datetime.utcnow().isoformat(),
            "source_dataset": "Simuletic CCTV PPE Compliance Detection",
            "source_path": str(self.source_dir),
            "target_path": str(self.target_dir),
            "class_mapping": {
                str(sim_id): {
                    "simuletic_class": self.SIMULETIC_CLASS_NAMES[sim_id],
                    "model_class_id": model_id,
                    "model_class_name": self.MODEL_CLASS_NAMES[model_id]
                }
                for sim_id, model_id in self.CLASS_MAPPING.items()
            },
            "statistics": {
                "images_converted": self.conversion_stats["images_converted"],
                "annotations_converted": self.conversion_stats["annotations_converted"],
                "source_class_distribution": {
                    self.SIMULETIC_CLASS_NAMES[cid]: count
                    for cid, count in sorted(self.conversion_stats["source_classes"].items())
                },
                "target_class_distribution": {
                    self.MODEL_CLASS_NAMES[cid]: count
                    for cid, count in sorted(self.conversion_stats["target_classes"].items())
                }
            },
            "license": "CC BY-NC 4.0",
            "attribution": "Simuletic (https://simuletic.com)",
            "note": "Converted for independent model evaluation. Non-commercial use only."
        }
        
        metadata_path = self.target_dir / "annotations" / "metadata.json"
        metadata_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        print(f"\n✅ Metadata saved: {metadata_path}")


def main():
    """Main conversion script."""
    # Paths
    source_dir = Path(__file__).parent.parent.parent / "simuletic_cctv"
    target_dir = Path(__file__).parent.parent
    
    print("Simuletic to eval_v1 Conversion")
    print(f"Source: {source_dir}")
    print(f"Target: {target_dir}")
    print()
    
    # Confirm source exists
    if not source_dir.exists():
        print(f"❌ Source directory not found: {source_dir}")
        print("Please ensure the Simuletic dataset is downloaded to:")
        print(f"  {source_dir}")
        return
    
    # Initialize converter
    converter = SimuleticDatasetConverter(source_dir, target_dir)
    
    # Convert dataset
    # Only convert val split (38 images) to eval_v1/val
    # Keep train split (162 images) as potential test set for future
    converter.convert_dataset(use_train_as_test=False)


if __name__ == "__main__":
    main()
