import os
from typing import Optional
from datetime import datetime


def ensure_directory_exists(directory: str) -> None:
    """Create directory if it doesn't exist."""
    os.makedirs(directory, exist_ok=True)


def get_file_extension(filename: str) -> str:
    """Extract file extension from filename."""
    return os.path.splitext(filename)[1].lower()


def is_image_file(filename: str) -> bool:
    """Check if file is a valid image."""
    valid_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}
    return get_file_extension(filename) in valid_extensions


def is_video_file(filename: str) -> bool:
    """Check if file is a valid video."""
    valid_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.webm'}
    return get_file_extension(filename) in valid_extensions


def generate_unique_filename(original_filename: str, prefix: Optional[str] = None) -> str:
    """Generate a unique filename with timestamp."""
    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S_%f')
    extension = get_file_extension(original_filename)
    
    if prefix:
        return f"{prefix}_{timestamp}{extension}"
    
    name = os.path.splitext(original_filename)[0]
    return f"{name}_{timestamp}{extension}"
