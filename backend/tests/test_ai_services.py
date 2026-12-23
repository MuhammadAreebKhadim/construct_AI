"""
Integration Tests for AI Detection Services

Tests AI detection, PPE compliance analysis, and file storage.
Requires model weights to be downloaded.
"""
import pytest
import os
from pathlib import Path
from PIL import Image
import io

from app.services.ai_detection_service import AIDetectionService, ModelConfig
from app.services.file_storage_service import FileStorageService


class TestAIDetectionService:
    """Test AI Detection Service."""
    
    @pytest.fixture(scope="class")
    def ai_service(self):
        """Create AI detection service instance."""
        return AIDetectionService()
    
    @pytest.fixture
    def sample_image_path(self, tmp_path):
        """Create a sample test image."""
        img = Image.new('RGB', (640, 480), color='blue')
        # Add some simple shapes to simulate objects
        from PIL import ImageDraw
        draw = ImageDraw.Draw(img)
        draw.rectangle([100, 100, 200, 300], fill='red', outline='black', width=2)
        draw.ellipse([250, 150, 350, 250], fill='yellow', outline='black', width=2)
        
        img_path = tmp_path / "test_image.jpg"
        img.save(img_path, format='JPEG')
        return str(img_path)
    
    def test_model_config(self):
        """Test model configuration."""
        assert ModelConfig.MODEL_NAME == "constructelligence/construction-site-safety-hazards"
        assert ModelConfig.MODEL_VERSION == "v0.3"
        assert ModelConfig.MODEL_ARCHITECTURE == "YOLOv8s"
        assert len(ModelConfig.CLASS_NAMES) == 14
        assert "person" in ModelConfig.CLASS_NAMES
        assert "hardhat" in ModelConfig.CLASS_NAMES
        assert "safety vest" in ModelConfig.CLASS_NAMES
    
    def test_model_path_exists(self):
        """Test that model path is configured correctly."""
        model_path = ModelConfig.get_model_path()
        assert model_path.parent.exists(), "Models directory should exist"
    
    def test_confidence_thresholds(self):
        """Test class-specific confidence thresholds."""
        assert ModelConfig.get_confidence_threshold("person") == 0.35
        assert ModelConfig.get_confidence_threshold("hardhat") == 0.40
        assert ModelConfig.get_confidence_threshold("no-hardhat") == 0.50
        assert ModelConfig.get_confidence_threshold("unknown_class") == 0.40  # Default
    
    @pytest.mark.skipif(
        not Path("models/buildvision-hazards-v0.3.pt").exists(),
        reason="Model weights not downloaded"
    )
    def test_load_model(self, ai_service):
        """Test loading YOLOv8 model."""
        success = ai_service.load_model()
        assert success is True
        assert ai_service.model_loaded is True
        assert ai_service.model is not None
    
    @pytest.mark.skipif(
        not Path("models/buildvision-hazards-v0.3.pt").exists(),
        reason="Model weights not downloaded"
    )
    def test_preprocess_image(self, ai_service, sample_image_path):
        """Test image preprocessing."""
        img = ai_service.preprocess_image(sample_image_path)
        assert img is not None
        assert img.shape[2] == 3  # RGB channels
        assert img.shape[0] == 480  # Height
        assert img.shape[1] == 640  # Width
    
    @pytest.mark.skipif(
        not Path("models/buildvision-hazards-v0.3.pt").exists(),
        reason="Model weights not downloaded"
    )
    def test_run_inference(self, ai_service, sample_image_path):
        """Test running inference on sample image."""
        detections = ai_service.run_inference(sample_image_path)
        assert isinstance(detections, list)
        # Sample image with simple shapes may not produce detections
        # Just verify the function runs without errors
    
    @pytest.mark.skipif(
        not Path("models/buildvision-hazards-v0.3.pt").exists(),
        reason="Model weights not downloaded"
    )
    def test_detect_objects(self, ai_service, sample_image_path):
        """Test detect_objects wrapper method."""
        detections = ai_service.detect_objects(sample_image_path)
        assert isinstance(detections, list)
        
        # Verify detection format if any objects detected
        for det in detections:
            assert "class_name" in det
            assert "confidence" in det
            assert "bbox" in det
            assert "detection_type" in det
            assert "image_width" in det
            assert "image_height" in det
            assert 0.0 <= det["confidence"] <= 1.0
    
    @pytest.mark.skipif(
        not Path("models/buildvision-hazards-v0.3.pt").exists(),
        reason="Model weights not downloaded"
    )
    def test_annotate_image(self, ai_service, sample_image_path):
        """Test annotating image with bounding boxes."""
        # Create mock detections
        mock_detections = [
            {
                "class_name": "person",
                "confidence": 0.95,
                "bbox": {"x1": 100, "y1": 100, "x2": 200, "y2": 300},
                "detection_type": "worker"
            },
            {
                "class_name": "hardhat",
                "confidence": 0.88,
                "bbox": {"x1": 110, "y1": 110, "x2": 160, "y2": 150},
                "detection_type": "ppe"
            }
        ]
        
        annotated_img = ai_service.annotate_image(sample_image_path, mock_detections)
        assert isinstance(annotated_img, Image.Image)
        assert annotated_img.size == (640, 480)
    
    def test_model_info(self, ai_service):
        """Test getting model information."""
        info = ai_service.get_model_info()
        assert info["model_name"] == "constructelligence/construction-site-safety-hazards"
        assert info["model_version"] == "v0.3"
        assert info["architecture"] == "YOLOv8s"
        assert info["license"] == "AGPL-3.0"
        assert len(info["classes"]) == 14
        assert "confidence_thresholds" in info


class TestFileStorageService:
    """Test File Storage Service."""
    
    @pytest.fixture
    def storage_service(self, tmp_path):
        """Create file storage service with temp directory."""
        service = FileStorageService()
        # Override base dirs to use temp directory
        service.base_upload_dir = tmp_path / "uploads"
        service.base_processed_dir = tmp_path / "processed"
        service.base_upload_dir.mkdir(parents=True, exist_ok=True)
        service.base_processed_dir.mkdir(parents=True, exist_ok=True)
        return service
    
    @pytest.fixture
    def sample_image_file(self):
        """Create sample image file object."""
        img = Image.new('RGB', (640, 480), color='green')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG')
        img_bytes.seek(0)
        return img_bytes
    
    def test_generate_unique_filename(self, storage_service):
        """Test unique filename generation."""
        import time
        filename1 = storage_service._generate_unique_filename("test.jpg", 1)
        time.sleep(0.1)  # Ensure different timestamps
        filename2 = storage_service._generate_unique_filename("test.jpg", 2)  # Different inspection ID
        
        # They should be different due to either different timestamps or inspection IDs
        assert filename1.endswith("_test.jpg")
        assert filename2.endswith("_test.jpg")
        assert "_" in filename1  # Contains timestamp and hash
        assert "_" in filename2
    
    def test_save_uploaded_file(self, storage_service, sample_image_file):
        """Test saving uploaded file."""
        file_path, file_size = storage_service.save_uploaded_file(
            sample_image_file,
            "test_upload.jpg",
            inspection_id=1
        )
        
        assert file_path is not None
        assert file_size > 0
        # Use os.path.normpath to handle Windows/Linux paths
        import os
        normalized_path = os.path.normpath(file_path)
        assert "inspections" in normalized_path
        assert "originals" in normalized_path
        
        # Verify file exists
        full_path = storage_service.get_file_path(file_path)
        assert full_path.exists()
    
    def test_save_annotated_image(self, storage_service, tmp_path):
        """Test saving annotated image."""
        # Create original image
        original_img = Image.new('RGB', (640, 480), color='blue')
        original_path = tmp_path / "original.jpg"
        original_img.save(original_path)
        
        # Create annotated image
        annotated_img = Image.new('RGB', (640, 480), color='red')
        
        # Save annotated image
        relative_path = storage_service.save_annotated_image(
            str(original_path),
            annotated_img,
            inspection_id=1
        )
        
        import os
        normalized_path = os.path.normpath(relative_path)
        assert "inspections" in normalized_path
        assert "processed" in normalized_path
        assert "annotated_" in normalized_path
        
        # Verify file exists
        full_path = storage_service.get_file_path(relative_path)
        assert full_path.exists()
    
    def test_file_exists(self, storage_service, sample_image_file):
        """Test checking if file exists."""
        file_path, _ = storage_service.save_uploaded_file(
            sample_image_file,
            "exists_test.jpg",
            inspection_id=1
        )
        
        assert storage_service.file_exists(file_path) is True
        assert storage_service.file_exists("nonexistent/path.jpg") is False
    
    def test_delete_file(self, storage_service, sample_image_file):
        """Test deleting a file."""
        file_path, _ = storage_service.save_uploaded_file(
            sample_image_file,
            "delete_test.jpg",
            inspection_id=1
        )
        
        assert storage_service.file_exists(file_path) is True
        
        deleted = storage_service.delete_file(file_path)
        assert deleted is True
        assert storage_service.file_exists(file_path) is False
        
        # Try deleting again (should return False)
        deleted_again = storage_service.delete_file(file_path)
        assert deleted_again is False
    
    def test_get_file_info(self, storage_service, sample_image_file):
        """Test getting file information."""
        file_path, _ = storage_service.save_uploaded_file(
            sample_image_file,
            "info_test.jpg",
            inspection_id=1
        )
        
        info = storage_service.get_file_info(file_path)
        assert info is not None
        assert info["path"] == file_path
        assert info["size"] > 0
        assert "created" in info
        assert "modified" in info
        
        # Non-existent file
        info_none = storage_service.get_file_info("nonexistent.jpg")
        assert info_none is None
    
    def test_validate_image_valid(self, storage_service, tmp_path):
        """Test validating a valid image."""
        img = Image.new('RGB', (640, 480), color='yellow')
        img_path = tmp_path / "valid.jpg"
        img.save(img_path)
        
        is_valid, error = storage_service.validate_image(str(img_path))
        assert is_valid is True
        assert error is None
    
    def test_validate_image_too_small(self, storage_service, tmp_path):
        """Test validating image that's too small."""
        img = Image.new('RGB', (50, 50), color='red')
        img_path = tmp_path / "too_small.jpg"
        img.save(img_path)
        
        is_valid, error = storage_service.validate_image(str(img_path))
        assert is_valid is False
        assert "too small" in error.lower()
    
    def test_validate_image_corrupted(self, storage_service, tmp_path):
        """Test validating corrupted image file."""
        corrupted_path = tmp_path / "corrupted.jpg"
        corrupted_path.write_text("This is not an image")
        
        is_valid, error = storage_service.validate_image(str(corrupted_path))
        assert is_valid is False
        assert "invalid" in error.lower() or "failed" in error.lower()
    
    def test_delete_inspection_files(self, storage_service, sample_image_file):
        """Test deleting all files for an inspection."""
        # Save multiple files
        storage_service.save_uploaded_file(sample_image_file, "file1.jpg", inspection_id=5)
        sample_image_file.seek(0)
        storage_service.save_uploaded_file(sample_image_file, "file2.jpg", inspection_id=5)
        sample_image_file.seek(0)
        storage_service.save_uploaded_file(sample_image_file, "file3.jpg", inspection_id=5)
        
        # Delete all files for inspection 5
        count = storage_service.delete_inspection_files(5)
        assert count == 3
        
        # Try deleting again (should return 0)
        count_again = storage_service.delete_inspection_files(5)
        assert count_again == 0


@pytest.mark.integration
class TestFullDetectionWorkflow:
    """Integration test for full detection workflow."""
    
    @pytest.mark.skipif(
        not Path("models/buildvision-hazards-v0.3.pt").exists(),
        reason="Model weights not downloaded"
    )
    def test_full_workflow(self, tmp_path):
        """Test complete workflow: upload → detect → annotate → save."""
        # Initialize services
        ai_service = AIDetectionService()
        storage_service = FileStorageService()
        storage_service.base_upload_dir = tmp_path / "uploads"
        storage_service.base_processed_dir = tmp_path / "processed"
        storage_service.base_upload_dir.mkdir(parents=True)
        storage_service.base_processed_dir.mkdir(parents=True)
        
        # Create test image
        img = Image.new('RGB', (640, 480), color='blue')
        from PIL import ImageDraw
        draw = ImageDraw.Draw(img)
        draw.rectangle([100, 100, 200, 300], fill='red', outline='black')
        
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG')
        img_bytes.seek(0)
        
        # Step 1: Save uploaded file
        file_path, file_size = storage_service.save_uploaded_file(
            img_bytes,
            "workflow_test.jpg",
            inspection_id=1
        )
        
        assert storage_service.file_exists(file_path)
        
        # Step 2: Validate image
        full_path = storage_service.get_file_path(file_path)
        is_valid, error = storage_service.validate_image(str(full_path))
        assert is_valid is True
        
        # Step 3: Run detection
        detections = ai_service.detect_objects(str(full_path))
        assert isinstance(detections, list)
        
        # Step 4: Annotate image
        if detections:  # Only if objects detected
            annotated_img = ai_service.annotate_image(str(full_path), detections)
            assert isinstance(annotated_img, Image.Image)
            
            # Step 5: Save annotated image
            annotated_path = storage_service.save_annotated_image(
                file_path,
                annotated_img,
                inspection_id=1
            )
            assert storage_service.file_exists(annotated_path)
        
        # Cleanup
        storage_service.delete_inspection_files(1)
