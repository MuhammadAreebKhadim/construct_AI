"""
Model Download Script for ConstructAI
Downloads the YOLOv8 construction PPE detection model.

IMPORTANT: Review licensing before use
Model License: AGPL-3.0 (requires source publication for network services)
"""
import sys
from pathlib import Path

def download_model():
    """Download model weights from Hugging Face."""
    print("="*70)
    print("CONSTRUCTAI PPE DETECTION MODEL DOWNLOAD")
    print("="*70)
    print("\nModel: constructelligence/construction-site-safety-hazards")
    print("Version: v0.3")
    print("Architecture: YOLOv8s")
    print("Size: ~45 MB")
    print("\n⚠️  LICENSE: AGPL-3.0")
    print("   - Open source license (GNU Affero General Public License v3.0)")
    print("   - If you offer this model via network API, you must publish your source code")
    print("   - For commercial closed-source use, consider alternative models or Ultralytics Enterprise license")
    print("="*70)
    
    # Confirm download
    response = input("\nI understand the AGPL-3.0 licensing implications. Download model? (yes/no): ")
    
    if response.lower() != 'yes':
        print("\n✗ Download cancelled")
        return False
    
    try:
        from huggingface_hub import hf_hub_download
    except ImportError:
        print("\n✗ huggingface_hub not installed")
        print("\nInstall with:")
        print("  pip install huggingface_hub")
        return False
    
    # Create models directory
    models_dir = Path("models")
    models_dir.mkdir(exist_ok=True)
    
    print("\n📥 Downloading model weights...")
    print("   This may take a few minutes depending on your connection")
    
    try:
        # Download PyTorch weights
        model_file = hf_hub_download(
            repo_id="constructelligence/construction-site-safety-hazards",
            filename="buildvision-hazards-v0.3.pt",
            local_dir="models",
            local_dir_use_symlinks=False
        )
        
        print(f"\n✓ Model downloaded successfully")
        print(f"  Location: {model_file}")
        
        model_path = Path(model_file)
        size_mb = model_path.stat().st_size / (1024 * 1024)
        print(f"  Size: {size_mb:.1f} MB")
        
        # Download config (optional)
        try:
            config_file = hf_hub_download(
                repo_id="constructelligence/construction-site-safety-hazards",
                filename="config.json",
                local_dir="models",
                local_dir_use_symlinks=False
            )
            print(f"✓ Config downloaded: {config_file}")
        except:
            pass
        
        print("\n✓ Download complete")
        print("\nNext steps:")
        print("  1. Add test images to test_images/ directory")
        print("  2. Run validation: python validate_model.py")
        print("  3. Review validation results before integration")
        
        return True
        
    except Exception as e:
        print(f"\n✗ Download failed: {e}")
        return False


if __name__ == "__main__":
    download_model()
