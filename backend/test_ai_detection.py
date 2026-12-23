"""Test AI detection service independently"""
import sys
from pathlib import Path

# Test if ultralytics can be imported
try:
    import ultralytics
    print(f"✅ Ultralytics installed: v{ultralytics.__version__}")
except ImportError as e:
    print(f"❌ Ultralytics not installed: {e}")
    sys.exit(1)

# Test if model file exists
from app.services.ai_detection_service import ModelConfig

model_path = ModelConfig.get_model_path()
print(f"\n📁 Model Path: {model_path}")
print(f"{'✅' if model_path.exists() else '❌'} Model file exists: {model_path.exists()}")

if model_path.exists():
    file_size = model_path.stat().st_size / (1024 * 1024)
    print(f"📊 Model size: {file_size:.2f} MB")

# Test model loading
print("\n🤖 Testing AI Detection Service...")
try:
    from app.services.ai_detection_service import AIDetectionService
    
    service = AIDetectionService()
    print("✅ Service initialized")
    
    success = service.load_model()
    if success:
        print("✅ Model loaded successfully!")
        print(f"   Model: {service.model}")
        print(f"   Classes: {len(service.model_config.CLASS_NAMES)}")
        
        # Test with a sample image
        test_images_dir = Path("validation_dataset/simuletic_cctv/images")
        if test_images_dir.exists():
            test_image = list(test_images_dir.glob("*.jpg"))[0]
            print(f"\n🖼️ Testing with: {test_image.name}")
            
            detections = service.detect_objects(str(test_image))
            print(f"✅ Detection ran successfully!")
            print(f"   Detected {len(detections)} objects")
            
            for det in detections[:5]:  # Show first 5
                print(f"   - {det['class_name']}: {det['confidence']:.2%}")
                
        else:
            print("⚠️ No test images found, but model loaded OK")
    else:
        print("❌ Model failed to load")
        
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
