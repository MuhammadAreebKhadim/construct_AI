"""
Standalone Preview Script for YOLOv8 PPE Detection
Run this to test the model integration and see visual results
"""

import sys
import os
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
import matplotlib.pyplot as plt
import matplotlib.patches as patches

# Add app directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.ai_detection_service import AIDetectionService
from app.services.ppe_compliance_service import PPEComplianceService


class DetectionPreview:
    def __init__(self):
        """Initialize detection services"""
        print("🔧 Initializing AI Detection Service...")
        self.detection_service = AIDetectionService()
        self.compliance_service = PPEComplianceService()
        
        # Color mapping for visualization
        self.colors = {
            'person': (0, 123, 255),  # Blue
            'hardhat': (40, 200, 40),  # Green
            'no-hardhat': (255, 50, 50),  # Red
            'safety vest': (40, 200, 40),  # Green
            'safety-vest': (40, 200, 40),  # Green
            'no-safety vest': (255, 50, 50),  # Red
            'no-safety-vest': (255, 50, 50),  # Red
            'gloves': (40, 200, 40),  # Green
            'no-gloves': (255, 50, 50),  # Red
            'mask': (40, 200, 40),  # Green
            'no-mask': (255, 50, 50),  # Red
            'goggles': (40, 200, 40),  # Green
            'no-goggles': (255, 50, 50),  # Red
            'safety shoes': (40, 200, 40),  # Green
            'excavator': (255, 165, 0),  # Orange
            'wheel loader': (255, 165, 0),  # Orange
            'dump truck': (255, 165, 0),  # Orange
        }
        
        print("✅ Services initialized successfully!")
    
    def load_image(self, image_path: str) -> np.ndarray:
        """Load image from file"""
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found: {image_path}")
        
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Failed to load image: {image_path}")
        
        # Convert BGR to RGB
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        return image
    
    def draw_detections(self, image: np.ndarray, detections: list) -> np.ndarray:
        """Draw bounding boxes and labels on image"""
        image_copy = image.copy()
        
        for det in detections:
            x1, y1, x2, y2 = det['bbox']
            class_name = det['class_name']
            confidence = det['confidence']
            
            # Get color
            color = self.colors.get(class_name.lower(), (128, 128, 128))
            
            # Draw bounding box
            cv2.rectangle(image_copy, (x1, y1), (x2, y2), color, 2)
            
            # Draw label background
            label = f"{class_name} {confidence:.2f}"
            (label_width, label_height), baseline = cv2.getTextSize(
                label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2
            )
            
            cv2.rectangle(
                image_copy,
                (x1, y1 - label_height - 10),
                (x1 + label_width + 10, y1),
                color,
                -1
            )
            
            # Draw label text
            cv2.putText(
                image_copy,
                label,
                (x1 + 5, y1 - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                2
            )
        
        return image_copy
    
    def print_detection_summary(self, detections: list, compliance_results: list):
        """Print detection statistics to console"""
        print("\n" + "="*70)
        print("📊 DETECTION RESULTS SUMMARY")
        print("="*70)
        
        # Count by class
        class_counts = {}
        for det in detections:
            class_name = det['class_name']
            class_counts[class_name] = class_counts.get(class_name, 0) + 1
        
        print("\n🔍 Detected Objects:")
        for class_name, count in sorted(class_counts.items()):
            print(f"   • {class_name}: {count}")
        
        print(f"\n📦 Total Detections: {len(detections)}")
        
        # PPE Compliance Summary
        if compliance_results:
            print("\n👷 PPE Compliance:")
            compliant = sum(1 for c in compliance_results if c['compliance_status'] == 'compliant')
            non_compliant = sum(1 for c in compliance_results if c['compliance_status'] == 'non_compliant')
            partial = sum(1 for c in compliance_results if c['compliance_status'] == 'partial')
            
            print(f"   ✅ Compliant Workers: {compliant}")
            print(f"   ⚠️  Partial Compliance: {partial}")
            print(f"   ❌ Non-Compliant Workers: {non_compliant}")
            
            print("\n👤 Worker Details:")
            for idx, result in enumerate(compliance_results, 1):
                status_icon = "✅" if result['compliance_status'] == 'compliant' else "❌"
                print(f"\n   {status_icon} Worker #{idx}:")
                print(f"      Helmet: {'✓' if result['helmet_detected'] else '✗'}")
                print(f"      Vest: {'✓' if result['vest_detected'] else '✗'}")
                print(f"      Gloves: {'✓' if result['gloves_detected'] else '✗'}")
                print(f"      Mask: {'✓' if result['mask_detected'] else '✗'}")
                print(f"      Status: {result['compliance_status'].upper()}")
        
        print("\n" + "="*70 + "\n")
    
    def visualize_results(self, original_image: np.ndarray, annotated_image: np.ndarray):
        """Display original and annotated images side by side"""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))
        
        # Original image
        ax1.imshow(original_image)
        ax1.set_title('Original Image', fontsize=14, fontweight='bold')
        ax1.axis('off')
        
        # Annotated image
        ax2.imshow(annotated_image)
        ax2.set_title('AI Detection Results', fontsize=14, fontweight='bold')
        ax2.axis('off')
        
        plt.tight_layout()
        plt.show()
    
    def run_detection(self, image_path: str, show_visualization: bool = True):
        """Run detection on image and display results"""
        print(f"\n🖼️  Loading image: {image_path}")
        
        # Load image
        image = self.load_image(image_path)
        print(f"   Image size: {image.shape[1]}x{image.shape[0]}")
        
        # Run detection
        print("\n🤖 Running AI detection...")
        detections = self.detection_service.detect_objects(image)
        print(f"   ✅ Detection complete! Found {len(detections)} objects")
        
        # Analyze PPE compliance
        print("\n🛡️  Analyzing PPE compliance...")
        compliance_results = self.compliance_service.analyze_compliance(detections)
        print(f"   ✅ Analyzed {len(compliance_results)} workers")
        
        # Print summary
        self.print_detection_summary(detections, compliance_results)
        
        # Visualize if requested
        if show_visualization:
            print("📊 Generating visualization...")
            annotated_image = self.draw_detections(image, detections)
            self.visualize_results(image, annotated_image)
        
        return detections, compliance_results


def download_sample_image():
    """Download a sample construction site image for testing"""
    import urllib.request
    
    sample_url = "https://images.unsplash.com/photo-1504307651254-35680f356dfd?w=800"
    sample_path = "sample_construction.jpg"
    
    if not os.path.exists(sample_path):
        print(f"📥 Downloading sample image from Unsplash...")
        try:
            urllib.request.urlretrieve(sample_url, sample_path)
            print(f"   ✅ Saved to: {sample_path}")
            return sample_path
        except Exception as e:
            print(f"   ❌ Download failed: {e}")
            return None
    else:
        print(f"   ℹ️  Using existing sample: {sample_path}")
        return sample_path


def main():
    """Main entry point"""
    print("""
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║   🏗️  ConstructAI PPE Detection Preview                      ║
║                                                               ║
║   YOLOv8-based AI Model for Construction Safety              ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
    """)
    
    # Check if model weights exist
    model_path = Path("models/construction-site-safety-hazards")
    if not model_path.exists():
        print("⚠️  Model weights not found!")
        print("\n📥 Please download the model first:")
        print("   python download_model.py")
        print("\nOr press Enter to continue with auto-download attempt...")
        input()
        
        # Try to download
        try:
            from download_model import main as download_main
            download_main()
        except Exception as e:
            print(f"❌ Auto-download failed: {e}")
            print("Please run: python download_model.py")
            return
    
    # Initialize preview
    try:
        preview = DetectionPreview()
    except Exception as e:
        print(f"\n❌ Failed to initialize detection service: {e}")
        print("\nMake sure the model is downloaded:")
        print("   python download_model.py")
        return
    
    # Get image path
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
    else:
        print("\n📁 No image path provided.")
        print("\nOptions:")
        print("   1. Download sample image from Unsplash")
        print("   2. Enter your own image path")
        print("   3. Exit")
        
        choice = input("\nEnter choice (1-3): ").strip()
        
        if choice == '1':
            image_path = download_sample_image()
            if not image_path:
                print("Failed to download sample image.")
                return
        elif choice == '2':
            image_path = input("Enter image path: ").strip()
        else:
            print("Exiting...")
            return
    
    # Run detection
    try:
        detections, compliance = preview.run_detection(image_path, show_visualization=True)
        
        print("\n✅ Detection preview complete!")
        print("\n💡 Tips:")
        print("   • Upload this image to the ConstructAI app to see it in the UI")
        print("   • The 'Violations' tab will show any PPE non-compliance")
        print("   • Supervisors can review and confirm/reject violations")
        
    except FileNotFoundError as e:
        print(f"\n❌ Error: {e}")
    except Exception as e:
        print(f"\n❌ Detection failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
