"""
Automatic model download (no confirmation prompt)
For preview/testing purposes only
"""

import os
from pathlib import Path
from huggingface_hub import snapshot_download

def main():
    print("\n" + "="*70)
    print("DOWNLOADING YOLOV8 PPE DETECTION MODEL")
    print("="*70)
    print("Model: constructelligence/construction-site-safety-hazards")
    print("Version: v0.3")
    print("License: AGPL-3.0 (auto-accepted for testing)")
    print("="*70 + "\n")
    
    # Model configuration
    repo_id = "constructelligence/construction-site-safety-hazards"
    local_dir = Path(__file__).parent / "models" / "construction-site-safety-hazards"
    
    # Create directory
    local_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"📁 Download directory: {local_dir}")
    print(f"📦 Repository: {repo_id}")
    print("\n⏳ Downloading model weights...")
    print("   This may take 1-2 minutes (~45 MB)...\n")
    
    try:
        snapshot_download(
            repo_id=repo_id,
            local_dir=local_dir,
            local_dir_use_symlinks=False
        )
        
        print("\n" + "="*70)
        print("✅ MODEL DOWNLOADED SUCCESSFULLY!")
        print("="*70)
        
        # Verify weights file
        weights_path = local_dir / "weights" / "best.pt"
        if weights_path.exists():
            size_mb = weights_path.stat().st_size / (1024 * 1024)
            print(f"\n✓ Model weights: {weights_path}")
            print(f"✓ File size: {size_mb:.2f} MB")
            print("\n🎉 Ready to run detection!")
        else:
            print("\n⚠️  Warning: weights/best.pt not found")
            print("   Model may not work correctly")
        
        print("\n" + "="*70)
        print("NEXT STEPS:")
        print("1. Restart the preview server: python preview_web.py")
        print("2. Open browser: http://localhost:8001")
        print("3. Upload a construction site image")
        print("="*70 + "\n")
        
    except Exception as e:
        print(f"\n❌ ERROR: Download failed")
        print(f"   {str(e)}")
        print("\n💡 Troubleshooting:")
        print("   • Check internet connection")
        print("   • Try again in a few minutes")
        print("   • Check Hugging Face Hub status")
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
