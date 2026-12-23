"""
File Storage Service

Handles uploading, saving, and retrieving media files.
Manages both original and processed (annotated) images.
"""
import os
import shutil
from pathlib import Path
from typing import Optional, BinaryIO
from datetime import datetime
import hashlib
from PIL import Image

from app.config import settings


class FileStorageService:
    """
    Service for managing file storage operations.
    
    Directory structure:
    - uploads/inspections/{inspection_id}/originals/
    - uploads/inspections/{inspection_id}/processed/
    """
    
    def __init__(self):
        self.base_upload_dir = Path(getattr(settings, 'UPLOAD_DIR', 'uploads'))
        self.base_processed_dir = Path(getattr(settings, 'PROCESSED_DIR', 'processed'))
        
        # Create base directories if they don't exist
        self.base_upload_dir.mkdir(parents=True, exist_ok=True)
        self.base_processed_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_inspection_dir(self, inspection_id: int, subdir: str = "originals") -> Path:
        """Get directory path for inspection media files."""
        inspection_dir = self.base_upload_dir / "inspections" / str(inspection_id) / subdir
        inspection_dir.mkdir(parents=True, exist_ok=True)
        return inspection_dir
    
    def _generate_unique_filename(self, original_filename: str, inspection_id: int) -> str:
        """
        Generate unique filename to avoid collisions.
        Format: {timestamp}_{hash}_{original_name}
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Generate short hash from original filename + timestamp
        hash_input = f"{original_filename}{timestamp}{inspection_id}".encode('utf-8')
        file_hash = hashlib.md5(hash_input).hexdigest()[:8]
        
        # Clean original filename
        name_parts = Path(original_filename).stem, Path(original_filename).suffix
        clean_name = "".join(c if c.isalnum() or c in ('_', '-') else '_' for c in name_parts[0])
        
        return f"{timestamp}_{file_hash}_{clean_name}{name_parts[1]}"
    
    def save_uploaded_file(
        self,
        file: BinaryIO,
        filename: str,
        inspection_id: int
    ) -> tuple[str, int]:
        """
        Save uploaded file to inspection directory.
        
        Args:
            file: File-like object (from FastAPI UploadFile)
            filename: Original filename
            inspection_id: Inspection ID
        
        Returns:
            Tuple of (file_path, file_size)
        """
        # Generate unique filename
        unique_filename = self._generate_unique_filename(filename, inspection_id)
        
        # Get inspection directory
        upload_dir = self._get_inspection_dir(inspection_id, "originals")
        file_path = upload_dir / unique_filename
        
        # Save file
        file_size = 0
        with open(file_path, "wb") as f:
            # Read in chunks to handle large files
            chunk_size = 8192
            while True:
                chunk = file.read(chunk_size)
                if not chunk:
                    break
                f.write(chunk)
                file_size += len(chunk)
        
        # Return relative path from base upload dir
        relative_path = file_path.relative_to(self.base_upload_dir)
        return str(relative_path), file_size
    
    def save_annotated_image(
        self,
        image_path: str,
        annotated_image: Image.Image,
        inspection_id: int
    ) -> str:
        """
        Save annotated (processed) image.
        
        Args:
            image_path: Original image path (relative)
            annotated_image: PIL Image with annotations
            inspection_id: Inspection ID
        
        Returns:
            Annotated image path (relative)
        """
        # Generate filename based on original
        original_path = Path(image_path)
        annotated_filename = f"annotated_{original_path.name}"
        
        # Get processed directory
        processed_dir = self._get_inspection_dir(inspection_id, "processed")
        annotated_path = processed_dir / annotated_filename
        
        # Save annotated image
        annotated_image.save(annotated_path, format='JPEG', quality=95)
        
        # Return relative path from base upload dir
        relative_path = annotated_path.relative_to(self.base_upload_dir)
        return str(relative_path)
    
    def get_file_path(self, relative_path: str) -> Path:
        """Get absolute file path from relative path."""
        return self.base_upload_dir / relative_path
    
    def file_exists(self, relative_path: str) -> bool:
        """Check if file exists."""
        file_path = self.get_file_path(relative_path)
        return file_path.exists() and file_path.is_file()
    
    def delete_file(self, relative_path: str) -> bool:
        """
        Delete file.
        
        Returns:
            True if file was deleted, False if file didn't exist
        """
        file_path = self.get_file_path(relative_path)
        if file_path.exists():
            file_path.unlink()
            return True
        return False
    
    def delete_inspection_files(self, inspection_id: int) -> int:
        """
        Delete all files for an inspection.
        
        Returns:
            Number of files deleted
        """
        inspection_base_dir = self.base_upload_dir / "inspections" / str(inspection_id)
        
        if not inspection_base_dir.exists():
            return 0
        
        # Count files
        file_count = sum(1 for _ in inspection_base_dir.rglob("*") if _.is_file())
        
        # Delete entire inspection directory
        shutil.rmtree(inspection_base_dir)
        
        return file_count
    
    def get_file_info(self, relative_path: str) -> Optional[dict]:
        """
        Get file information.
        
        Returns:
            Dict with file info or None if file doesn't exist
        """
        file_path = self.get_file_path(relative_path)
        
        if not file_path.exists():
            return None
        
        stat = file_path.stat()
        
        return {
            "path": str(relative_path),
            "absolute_path": str(file_path),
            "size": stat.st_size,
            "created": datetime.fromtimestamp(stat.st_ctime),
            "modified": datetime.fromtimestamp(stat.st_mtime)
        }
    
    def validate_image(self, file_path: str) -> tuple[bool, Optional[str]]:
        """
        Validate that file is a valid image.
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            with Image.open(file_path) as img:
                # Verify image
                img.verify()
                
                # Re-open to get size (verify() closes the file)
                with Image.open(file_path) as img2:
                    width, height = img2.size
                    
                    # Check dimensions
                    if width < 100 or height < 100:
                        return False, "Image too small (minimum 100x100)"
                    
                    if width > 8000 or height > 8000:
                        return False, "Image too large (maximum 8000x8000)"
                
                return True, None
        
        except Exception as e:
            return False, f"Invalid image file: {str(e)}"


# Global instance
file_storage_service = FileStorageService()
