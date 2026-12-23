"""
Tests for Media Upload and AI Detection Endpoints
"""
import os
import io
import json
from pathlib import Path
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.construction_site import ConstructionSite
from app.models.inspection import Inspection, InspectionStatus
from app.models.media_file import MediaFile, FileType, ProcessingStatus
from app.models.detection import Detection, DetectionType
from app.models.safety_violation import SafetyViolation, ReviewStatus
from datetime import date


class TestMediaUpload:
    """Test media file upload endpoint."""
    
    def create_test_inspection(self, db: Session, user: User) -> Inspection:
        """Helper to create a test inspection."""
        site = ConstructionSite(
            name="Test Site",
            location="Test Location",
            site_manager_id=user.id
        )
        db.add(site)
        db.flush()
        
        inspection = Inspection(
            site_id=site.id,
            inspector_id=user.id,
            title="Test Inspection",
            inspection_date=date.today(),
            status=InspectionStatus.IN_PROGRESS
        )
        db.add(inspection)
        db.commit()
        db.refresh(inspection)
        return inspection
    
    def create_test_image(self, width: int = 640, height: int = 480) -> io.BytesIO:
        """Create a test JPEG image in memory."""
        img = Image.new('RGB', (width, height), color='blue')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG')
        img_bytes.seek(0)
        return img_bytes
    
    def test_upload_valid_image(self, client: TestClient, db: Session, test_user: User, auth_headers: dict):
        """Test uploading a valid image."""
        inspection = self.create_test_inspection(db, test_user)
        img_bytes = self.create_test_image()
        
        response = client.post(
            f"/api/v1/media/upload?inspection_id={inspection.id}",
            headers=auth_headers,
            files={"file": ("test_image.jpg", img_bytes, "image/jpeg")}
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["inspection_id"] == inspection.id
        assert data["file_name"] == "test_image.jpg"
        assert data["file_type"] == "image"
        assert data["mime_type"] == "image/jpeg"
        assert data["processing_status"] == "pending"
        assert data["file_size"] > 0
        
        # Verify database record
        media_file = db.query(MediaFile).filter(MediaFile.id == data["id"]).first()
        assert media_file is not None
        assert media_file.processing_status == ProcessingStatus.PENDING
    
    def test_upload_png_image(self, client: TestClient, db: Session, test_user: User, auth_headers: dict):
        """Test uploading a PNG image."""
        inspection = self.create_test_inspection(db, test_user)
        
        # Create PNG image
        img = Image.new('RGB', (640, 480), color='red')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        response = client.post(
            f"/api/v1/media/upload?inspection_id={inspection.id}",
            headers=auth_headers,
            files={"file": ("test_image.png", img_bytes, "image/png")}
        )
        
        assert response.status_code == 201
        assert response.json()["mime_type"] == "image/png"
    
    def test_upload_invalid_file_type(self, client: TestClient, db: Session, test_user: User, auth_headers: dict):
        """Test uploading an invalid file type (PDF)."""
        inspection = self.create_test_inspection(db, test_user)
        
        pdf_content = io.BytesIO(b"%PDF-1.4 fake pdf content")
        
        response = client.post(
            f"/api/v1/media/upload?inspection_id={inspection.id}",
            headers=auth_headers,
            files={"file": ("document.pdf", pdf_content, "application/pdf")}
        )
        
        assert response.status_code == 400
        assert "Invalid file type" in response.json()["detail"]
    
    def test_upload_oversized_image(self, client: TestClient, db: Session, test_user: User, auth_headers: dict):
        """Test uploading an oversized image (> 50MB)."""
        inspection = self.create_test_inspection(db, test_user)
        
        # Create a large bytes object (51 MB)
        large_content = io.BytesIO(b"x" * (51 * 1024 * 1024))
        
        response = client.post(
            f"/api/v1/media/upload?inspection_id={inspection.id}",
            headers=auth_headers,
            files={"file": ("large.jpg", large_content, "image/jpeg")}
        )
        
        assert response.status_code == 413
        assert "File too large" in response.json()["detail"]
    
    def test_upload_empty_file(self, client: TestClient, db: Session, test_user: User, auth_headers: dict):
        """Test uploading an empty file."""
        inspection = self.create_test_inspection(db, test_user)
        
        empty_content = io.BytesIO(b"")
        
        response = client.post(
            f"/api/v1/media/upload?inspection_id={inspection.id}",
            headers=auth_headers,
            files={"file": ("empty.jpg", empty_content, "image/jpeg")}
        )
        
        assert response.status_code == 400
        assert "File is empty" in response.json()["detail"]
    
    def test_upload_to_nonexistent_inspection(self, client: TestClient, auth_headers: dict):
        """Test uploading to a non-existent inspection."""
        img_bytes = self.create_test_image()
        
        response = client.post(
            "/api/v1/media/upload?inspection_id=99999",
            headers=auth_headers,
            files={"file": ("test.jpg", img_bytes, "image/jpeg")}
        )
        
        assert response.status_code == 404
        assert "Inspection" in response.json()["detail"]
    
    def test_upload_without_permission(self, client: TestClient, db: Session, test_user: User, auth_headers: dict):
        """Test uploading to another user's inspection."""
        # Create another user
        other_user = User(
            email="other@example.com",
            password_hash="hash",
            full_name="Other User",
            role="safety_officer"
        )
        db.add(other_user)
        db.flush()
        
        # Create inspection owned by other user
        inspection = self.create_test_inspection(db, other_user)
        
        img_bytes = self.create_test_image()
        
        response = client.post(
            f"/api/v1/media/upload?inspection_id={inspection.id}",
            headers=auth_headers,
            files={"file": ("test.jpg", img_bytes, "image/jpeg")}
        )
        
        assert response.status_code == 403
        assert "permission" in response.json()["detail"].lower()
    
    def test_upload_without_authentication(self, client: TestClient, db: Session, test_user: User):
        """Test uploading without authentication."""
        inspection = self.create_test_inspection(db, test_user)
        img_bytes = self.create_test_image()
        
        response = client.post(
            f"/api/v1/media/upload?inspection_id={inspection.id}",
            files={"file": ("test.jpg", img_bytes, "image/jpeg")}
        )
        
        assert response.status_code == 401


class TestDetectionTrigger:
    """Test AI detection trigger endpoint."""
    
    def create_test_media_file(self, db: Session, inspection: Inspection) -> MediaFile:
        """Helper to create a test media file."""
        media_file = MediaFile(
            inspection_id=inspection.id,
            file_name="test_image.jpg",
            file_path="test/path/test_image.jpg",
            file_type=FileType.IMAGE,
            file_size=10000,
            mime_type="image/jpeg",
            processing_status=ProcessingStatus.PENDING
        )
        db.add(media_file)
        db.commit()
        db.refresh(media_file)
        return media_file
    
    @pytest.mark.skip(reason="Requires model weights and actual image file")
    def test_trigger_detection_success(self, client: TestClient, db: Session, test_user: User, auth_headers: dict):
        """Test triggering detection on a media file (requires model)."""
        # This test requires actual model weights and a real image file
        # Skipped for now - will be implemented with integration tests
        pass
    
    def test_trigger_detection_nonexistent_media(self, client: TestClient, auth_headers: dict):
        """Test triggering detection on non-existent media file."""
        response = client.post(
            "/api/v1/media/99999/detect",
            headers=auth_headers,
            json={"confidence_threshold": 0.35}
        )
        
        assert response.status_code == 404
        assert "Media file" in response.json()["detail"]
    
    def test_trigger_detection_without_authentication(self, client: TestClient):
        """Test triggering detection without authentication."""
        response = client.post(
            "/api/v1/media/1/detect",
            json={"confidence_threshold": 0.35}
        )
        
        assert response.status_code == 401


class TestDetectionResults:
    """Test detection results retrieval endpoints."""
    
    def create_test_data(self, db: Session, user: User):
        """Create test data: inspection, media, detections."""
        # Create site
        site = ConstructionSite(
            name="Test Site",
            location="Test Location",
            site_manager_id=user.id
        )
        db.add(site)
        db.flush()
        
        # Create inspection
        inspection = Inspection(
            site_id=site.id,
            inspector_id=user.id,
            title="Test Inspection",
            inspection_date=date.today(),
            status=InspectionStatus.IN_PROGRESS
        )
        db.add(inspection)
        db.flush()
        
        # Create media file
        media_file = MediaFile(
            inspection_id=inspection.id,
            file_name="test_image.jpg",
            file_path="test/path/test_image.jpg",
            file_type=FileType.IMAGE,
            file_size=10000,
            mime_type="image/jpeg",
            processing_status=ProcessingStatus.COMPLETED
        )
        db.add(media_file)
        db.flush()
        
        # Create detections
        person_detection = Detection(
            media_file_id=media_file.id,
            class_name="person",
            confidence=0.95,
            bbox_x1=100.0,
            bbox_y1=100.0,
            bbox_x2=200.0,
            bbox_y2=300.0,
            detection_type=DetectionType.WORKER
        )
        db.add(person_detection)
        
        hardhat_detection = Detection(
            media_file_id=media_file.id,
            class_name="hardhat",
            confidence=0.88,
            bbox_x1=105.0,
            bbox_y1=105.0,
            bbox_x2=150.0,
            bbox_y2=140.0,
            detection_type=DetectionType.PPE
        )
        db.add(hardhat_detection)
        
        db.commit()
        
        return inspection, media_file
    
    def test_get_detection_results(self, client: TestClient, db: Session, test_user: User, auth_headers: dict):
        """Test getting detection results for a media file."""
        inspection, media_file = self.create_test_data(db, test_user)
        
        response = client.get(
            f"/api/v1/media/{media_file.id}/results",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["media_file"]["id"] == media_file.id
        assert len(data["detections"]) == 2
        assert data["summary"]["workers_detected"] == 1
        assert data["summary"]["total_detections"] == 2
    
    def test_get_results_nonexistent_media(self, client: TestClient, auth_headers: dict):
        """Test getting results for non-existent media file."""
        response = client.get(
            "/api/v1/media/99999/results",
            headers=auth_headers
        )
        
        assert response.status_code == 404
    
    def test_get_inspection_summary(self, client: TestClient, db: Session, test_user: User, auth_headers: dict):
        """Test getting detection summary for an inspection."""
        inspection, media_file = self.create_test_data(db, test_user)
        
        response = client.get(
            f"/api/v1/media/inspections/{inspection.id}/summary",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["inspection_id"] == inspection.id
        assert data["total_media_files"] == 1
        assert data["total_detections"] == 2
        assert data["total_workers_detected"] == 1
    
    def test_get_summary_without_permission(self, client: TestClient, db: Session, test_user: User, auth_headers: dict):
        """Test getting summary for another user's inspection."""
        # Create another user
        other_user = User(
            email="other@example.com",
            password_hash="hash",
            full_name="Other User",
            role="safety_officer"
        )
        db.add(other_user)
        db.flush()
        
        # Create inspection for other user
        inspection, _ = self.create_test_data(db, other_user)
        
        response = client.get(
            f"/api/v1/media/inspections/{inspection.id}/summary",
            headers=auth_headers
        )
        
        assert response.status_code == 403


class TestViolationReview:
    """Test safety violation review endpoint."""
    
    def create_test_violation(self, db: Session, user: User):
        """Create test violation."""
        # Create site
        site = ConstructionSite(
            name="Test Site",
            location="Test Location",
            site_manager_id=user.id
        )
        db.add(site)
        db.flush()
        
        # Create inspection
        inspection = Inspection(
            site_id=site.id,
            inspector_id=user.id,
            title="Test Inspection",
            inspection_date=date.today(),
            status=InspectionStatus.IN_PROGRESS
        )
        db.add(inspection)
        db.flush()
        
        # Create media file
        media_file = MediaFile(
            inspection_id=inspection.id,
            file_name="test_image.jpg",
            file_path="test/path/test_image.jpg",
            file_type=FileType.IMAGE,
            file_size=10000,
            mime_type="image/jpeg",
            processing_status=ProcessingStatus.COMPLETED
        )
        db.add(media_file)
        db.flush()
        
        # Create violation
        violation = SafetyViolation(
            media_file_id=media_file.id,
            inspection_id=inspection.id,
            violation_type="missing_ppe",
            severity="high",
            description="Worker without hardhat",
            confidence=0.85,
            review_status=ReviewStatus.PENDING
        )
        db.add(violation)
        db.commit()
        db.refresh(violation)
        
        return violation
    
    def test_review_violation_confirm(self, client: TestClient, db: Session, test_user: User, auth_headers: dict):
        """Test confirming a violation."""
        violation = self.create_test_violation(db, test_user)
        
        response = client.patch(
            f"/api/v1/media/violations/{violation.id}/review",
            headers=auth_headers,
            json={
                "review_status": "confirmed",
                "reviewer_notes": "Violation confirmed by inspector"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["review_status"] == "confirmed"
        assert data["reviewed_by"] == test_user.id
        assert data["reviewer_notes"] == "Violation confirmed by inspector"
        assert data["reviewed_at"] is not None
        
        # Verify database update
        db.refresh(violation)
        assert violation.review_status == ReviewStatus.CONFIRMED
        assert violation.reviewed_by == test_user.id
    
    def test_review_violation_reject(self, client: TestClient, db: Session, test_user: User, auth_headers: dict):
        """Test rejecting a violation."""
        violation = self.create_test_violation(db, test_user)
        
        response = client.patch(
            f"/api/v1/media/violations/{violation.id}/review",
            headers=auth_headers,
            json={
                "review_status": "rejected",
                "reviewer_notes": "False positive - hardhat was present"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["review_status"] == "rejected"
        assert data["reviewer_notes"] == "False positive - hardhat was present"
    
    def test_review_nonexistent_violation(self, client: TestClient, auth_headers: dict):
        """Test reviewing non-existent violation."""
        response = client.patch(
            "/api/v1/media/violations/99999/review",
            headers=auth_headers,
            json={"review_status": "confirmed"}
        )
        
        assert response.status_code == 404
    
    def test_review_without_permission(self, client: TestClient, db: Session, test_user: User, auth_headers: dict):
        """Test reviewing another user's violation."""
        # Create another user
        other_user = User(
            email="other@example.com",
            password_hash="hash",
            full_name="Other User",
            role="safety_officer"
        )
        db.add(other_user)
        db.flush()
        
        # Create violation for other user
        violation = self.create_test_violation(db, other_user)
        
        response = client.patch(
            f"/api/v1/media/violations/{violation.id}/review",
            headers=auth_headers,
            json={"review_status": "confirmed"}
        )
        
        assert response.status_code == 403


class TestMediaDeletion:
    """Test media file deletion endpoint."""
    
    def test_delete_media_file(self, client: TestClient, db: Session, test_user: User, auth_headers: dict):
        """Test deleting a media file."""
        # Create site
        site = ConstructionSite(
            name="Test Site",
            location="Test Location",
            site_manager_id=test_user.id
        )
        db.add(site)
        db.flush()
        
        # Create inspection
        inspection = Inspection(
            site_id=site.id,
            inspector_id=test_user.id,
            title="Test Inspection",
            inspection_date=date.today(),
            status=InspectionStatus.IN_PROGRESS
        )
        db.add(inspection)
        db.flush()
        
        # Create media file
        media_file = MediaFile(
            inspection_id=inspection.id,
            file_name="test_image.jpg",
            file_path="test/path/test_image.jpg",
            file_type=FileType.IMAGE,
            file_size=10000,
            mime_type="image/jpeg",
            processing_status=ProcessingStatus.PENDING
        )
        db.add(media_file)
        db.commit()
        
        media_id = media_file.id
        
        # Delete media file
        response = client.delete(
            f"/api/v1/media/{media_id}",
            headers=auth_headers
        )
        
        assert response.status_code == 204
        
        # Verify deletion
        deleted = db.query(MediaFile).filter(MediaFile.id == media_id).first()
        assert deleted is None
    
    def test_delete_nonexistent_media(self, client: TestClient, auth_headers: dict):
        """Test deleting non-existent media file."""
        response = client.delete(
            "/api/v1/media/99999",
            headers=auth_headers
        )
        
        assert response.status_code == 404
    
    def test_delete_without_permission(self, client: TestClient, db: Session, test_user: User, auth_headers: dict):
        """Test deleting another user's media file."""
        # Create another user
        other_user = User(
            email="other@example.com",
            password_hash="hash",
            full_name="Other User",
            role="safety_officer"
        )
        db.add(other_user)
        db.flush()
        
        # Create site
        site = ConstructionSite(
            name="Test Site",
            location="Test Location",
            site_manager_id=other_user.id
        )
        db.add(site)
        db.flush()
        
        # Create inspection for other user
        inspection = Inspection(
            site_id=site.id,
            inspector_id=other_user.id,
            title="Test Inspection",
            inspection_date=date.today(),
            status=InspectionStatus.IN_PROGRESS
        )
        db.add(inspection)
        db.flush()
        
        # Create media file
        media_file = MediaFile(
            inspection_id=inspection.id,
            file_name="test_image.jpg",
            file_path="test/path/test_image.jpg",
            file_type=FileType.IMAGE,
            file_size=10000,
            mime_type="image/jpeg",
            processing_status=ProcessingStatus.PENDING
        )
        db.add(media_file)
        db.commit()
        
        response = client.delete(
            f"/api/v1/media/{media_file.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 403
