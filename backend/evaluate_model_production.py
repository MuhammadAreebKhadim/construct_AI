"""
Model Performance Evaluation - Production Data Analysis
Milestone 3.3: Since no labeled evaluation dataset is available,
analyze actual production usage and measure inference performance.
"""
import time
import sys
from pathlib import Path
from sqlalchemy import func
import numpy as np

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from app.database import SessionLocal
from app.models.detection import Detection
from app.models.media_file import MediaFile, ProcessingStatus

def analyze_production_data():
    """Analyze production detection data"""
    print("\n" + "=" * 80)
    print("PRODUCTION DATA ANALYSIS")
    print("=" * 80)
    
    db = SessionLocal()
    
    # Overall statistics
    total_detections = db.query(func.count(Detection.id)).scalar()
    total_images = db.query(func.count(func.distinct(Detection.media_file_id))).scalar()
    total_processed = db.query(MediaFile).filter(MediaFile.processing_status == ProcessingStatus.COMPLETED).count()
    
    print(f"\n📊 Overall Statistics:")
    print(f"   Total images processed: {total_images}")
    print(f"   Total detections made: {total_detections}")
    print(f"   Average detections per image: {total_detections/total_images if total_images > 0 else 0:.1f}")
    print(f"   Media files completed: {total_processed}")
    
    # Detection counts by class
    print(f"\n📈 Detections by Class:")
    print(f"{'Class Name':<25} {'Count':>8} {'Avg Conf':>10} {'Min':>8} {'Max':>8}")
    print("-" * 70)
    
    results = db.query(
        Detection.class_name,
        func.count(Detection.id).label('count'),
        func.avg(Detection.confidence).label('avg_conf'),
        func.min(Detection.confidence).label('min_conf'),
        func.max(Detection.confidence).label('max_conf')
    ).group_by(Detection.class_name).order_by(func.count(Detection.id).desc()).all()
    
    class_stats = {}
    for r in results:
        print(f"{r.class_name:<25} {r.count:>8d} {r.avg_conf:>10.3f} {r.min_conf:>8.3f} {r.max_conf:>8.3f}")
        class_stats[r.class_name] = {
            'count': r.count,
            'avg_conf': float(r.avg_conf),
            'min_conf': float(r.min_conf),
            'max_conf': float(r.max_conf)
        }
    
    # Confidence distribution analysis
    print(f"\n📉 Confidence Distribution:")
    
    # Get all detections for histogram
    all_detections = db.query(Detection.class_name, Detection.confidence).all()
    
    # Group by class
    class_confidences = {}
    for det in all_detections:
        if det.class_name not in class_confidences:
            class_confidences[det.class_name] = []
        class_confidences[det.class_name].append(det.confidence)
    
    # Calculate percentiles
    for class_name, confidences in class_confidences.items():
        confs = np.array(confidences)
        p25 = np.percentile(confs, 25)
        p50 = np.percentile(confs, 50)
        p75 = np.percentile(confs, 75)
        print(f"   {class_name:<20} P25={p25:.3f}, Median={p50:.3f}, P75={p75:.3f}")
    
    # Image dimension distribution
    print(f"\n📐 Image Dimensions:")
    
    dim_query = db.query(
        Detection.metadata
    ).filter(Detection.metadata.isnot(None)).all()
    
    image_dims = {}
    for det in dim_query:
        if det.metadata and 'image_width' in det.metadata:
            w = det.metadata['image_width']
            h = det.metadata['image_height']
            dim_key = f"{w}x{h}"
            image_dims[dim_key] = image_dims.get(dim_key, 0) + 1
    
    for dim, count in sorted(image_dims.items(), key=lambda x: x[1], reverse=True):
        print(f"   {dim:<15} {count:>5} detections")
    
    # Detection density analysis
    print(f"\n🔢 Detection Density per Image:")
    
    detections_per_image = db.query(
        Detection.media_file_id,
        func.count(Detection.id).label('det_count')
    ).group_by(Detection.media_file_id).all()
    
    if detections_per_image:
        det_counts = [d.det_count for d in detections_per_image]
        print(f"   Min: {min(det_counts)} detections")
        print(f"   Max: {max(det_counts)} detections")
        print(f"   Mean: {np.mean(det_counts):.1f} detections")
        print(f"   Median: {np.median(det_counts):.1f} detections")
    
    # Worker detection analysis
    print(f"\n👷 Worker Detection Analysis:")
    
    workers_per_image = db.query(
        Detection.media_file_id,
        func.count(Detection.id).label('worker_count')
    ).filter(Detection.class_name == 'person').group_by(Detection.media_file_id).all()
    
    if workers_per_image:
        worker_counts = [w.worker_count for w in workers_per_image]
        print(f"   Images with workers: {len(worker_counts)}/{total_images}")
        print(f"   Min workers per image: {min(worker_counts)}")
        print(f"   Max workers per image: {max(worker_counts)}")
        print(f"   Mean workers per image: {np.mean(worker_counts):.1f}")
    
    # PPE compliance analysis
    print(f"\n🦺 PPE Detection Analysis:")
    
    ppe_classes = ['hardhat', 'safety vest', 'gloves', 'goggles', 'safety shoes']
    missing_ppe_classes = ['no-hardhat', 'no-safety vest', 'no-gloves', 'no-goggles']
    
    for ppe_class in ppe_classes:
        count = class_stats.get(ppe_class, {}).get('count', 0)
        avg_conf = class_stats.get(ppe_class, {}).get('avg_conf', 0)
        print(f"   {ppe_class:<20} {count:>5} detections, avg conf: {avg_conf:.3f}")
    
    print(f"\n⚠️  Missing PPE Detection Analysis:")
    for missing_class in missing_ppe_classes:
        count = class_stats.get(missing_class, {}).get('count', 0)
        avg_conf = class_stats.get(missing_class, {}).get('avg_conf', 0)
        print(f"   {missing_class:<20} {count:>5} detections, avg conf: {avg_conf:.3f}")
    
    db.close()
    
    return class_stats

def test_model_loading():
    """Test model loading time"""
    print("\n" + "=" * 80)
    print("MODEL LOADING PERFORMANCE")
    print("=" * 80)
    
    try:
        from ultralytics import YOLO
        import torch
        
        model_path = Path("models/construction-site-safety-hazards/buildvision-hazards-v0.3.pt")
        
        if not model_path.exists():
            print(f"❌ Model not found at: {model_path}")
            return None
        
        print(f"\n📦 Model file: {model_path}")
        print(f"   Size: {model_path.stat().st_size / 1024 / 1024:.1f} MB")
        
        # Test model loading (cold start)
        print(f"\n⏱️  Loading model (cold start)...")
        start = time.time()
        model = YOLO(str(model_path))
        load_time = time.time() - start
        print(f"   Load time: {load_time:.3f} seconds")
        
        # Count parameters
        total_params = sum(p.numel() for p in model.model.parameters())
        trainable_params = sum(p.numel() for p in model.model.parameters() if p.requires_grad)
        print(f"\n📊 Model Architecture:")
        print(f"   Total parameters: {total_params:,}")
        print(f"   Trainable parameters: {trainable_params:,}")
        print(f"   Model size: {total_params * 4 / 1024 / 1024:.1f} MB (float32)")
        
        # Check CUDA availability
        cuda_available = torch.cuda.is_available()
        print(f"\n🖥️  Hardware:")
        print(f"   CUDA available: {cuda_available}")
        if cuda_available:
            print(f"   CUDA device: {torch.cuda.get_device_name(0)}")
            print(f"   CUDA version: {torch.version.cuda}")
        print(f"   PyTorch version: {torch.__version__}")
        
        return model
    
    except ImportError as e:
        print(f"❌ Error: {e}")
        print("   ultralytics or torch not installed")
        return None
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        return None

def test_inference_performance(model):
    """Test inference performance on a sample image"""
    if model is None:
        print("\n⚠️  Skipping inference test - model not loaded")
        return
    
    print("\n" + "=" * 80)
    print("INFERENCE PERFORMANCE")
    print("=" * 80)
    
    # Find a sample image from production
    db = SessionLocal()
    sample_media = db.query(MediaFile).filter(
        MediaFile.processing_status == ProcessingStatus.COMPLETED
    ).first()
    
    if not sample_media:
        print("❌ No processed images found in database")
        db.close()
        return
    
    image_path = Path(sample_media.file_path)
    # Try multiple locations
    locations_to_try = [
        image_path,
        Path("uploads") / image_path,
        Path(sample_media.file_path)
    ]
    
    actual_path = None
    for loc in locations_to_try:
        if loc.exists():
            actual_path = loc
            break
    
    if actual_path is None:
        print(f"❌ Image not found in any expected location")
        for loc in locations_to_try:
            print(f"   Tried: {loc}")
        db.close()
        return
    
    print(f"\n📷 Test image: {actual_path.name}")
    
    import cv2
    img = cv2.imread(str(actual_path))
    if img is None:
        print(f"❌ Could not read image")
        db.close()
        return
    
    h, w = img.shape[:2]
    print(f"   Dimensions: {w}x{h}")
    print(f"   Size: {actual_path.stat().st_size / 1024:.1f} KB")
    
    # Warm-up run
    print(f"\n⏱️  Warm-up inference...")
    _ = model(img, imgsz=640, conf=0.001, verbose=False)
    
    # Timed inference runs
    print(f"\n⏱️  Running 10 inference tests...")
    times = []
    for i in range(10):
        start = time.time()
        results = model(img, imgsz=640, conf=0.001, verbose=False)
        inference_time = time.time() - start
        times.append(inference_time)
        print(f"   Run {i+1}/10: {inference_time*1000:.1f}ms")
    
    # Calculate statistics
    times = np.array(times)
    print(f"\n📈 Inference Time Statistics (over 10 runs):")
    print(f"   Mean: {np.mean(times)*1000:.1f}ms")
    print(f"   Median: {np.median(times)*1000:.1f}ms")
    print(f"   Std Dev: {np.std(times)*1000:.1f}ms")
    print(f"   Min: {np.min(times)*1000:.1f}ms")
    print(f"   Max: {np.max(times)*1000:.1f}ms")
    print(f"   P95: {np.percentile(times, 95)*1000:.1f}ms")
    print(f"   P99: {np.percentile(times, 99)*1000:.1f}ms")
    
    # Throughput
    print(f"\n🚀 Throughput:")
    print(f"   Images per second: {1/np.mean(times):.2f}")
    print(f"   Images per minute: {60/np.mean(times):.1f}")
    
    # Show detection results
    result = results[0]
    num_detections = len(result.boxes)
    print(f"\n🔍 Sample Detection Results:")
    print(f"   Total detections: {num_detections}")
    
    if num_detections > 0:
        for i, (box, conf, cls) in enumerate(zip(result.boxes.xyxy, result.boxes.conf, result.boxes.cls)):
            class_name = model.names[int(cls)]
            print(f"   {i+1}. {class_name:<20} conf={conf:.3f}")
    
    db.close()

def main():
    """Main evaluation function"""
    print("\n" + "=" * 80)
    print("MILESTONE 3.3: MODEL PERFORMANCE EVALUATION")
    print("Construction PPE Detection Model - Production Analysis")
    print("=" * 80)
    print(f"\n⚠️  NOTE: No labeled evaluation dataset available")
    print(f"   Analyzing production data and measuring inference performance only")
    
    # Phase 1: Production data analysis
    class_stats = analyze_production_data()
    
    # Phase 2: Model loading
    model = test_model_loading()
    
    # Phase 3: Inference performance
    test_inference_performance(model)
    
    print("\n" + "=" * 80)
    print("EVALUATION COMPLETE")
    print("=" * 80)
    print(f"\n✅ Production data analyzed: {sum(s['count'] for s in class_stats.values())} detections")
    print(f"⚠️  Ground truth evaluation: NOT POSSIBLE (no labeled dataset)")
    print(f"📊 See MILESTONE_3_3_MODEL_PERFORMANCE_REPORT.md for full analysis")

if __name__ == "__main__":
    main()
