"""
AI Detection Service for ConstructAI
Handles PPE and safety hazard detection using YOLOv8 models.

PROTOTYPE VALIDATION ONLY - NOT FOR PRODUCTION USE
Model: constructelligence/construction-site-safety-hazards v0.3
License: AGPL-3.0 (requires source publication for network services)
"""
import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import json

import cv2
import numpy as np
from PIL import Image
from sqlalchemy.orm import Session

from app.models.detection import Detection, DetectionType
from app.models.media_file import MediaFile, ProcessingStatus
from app.config import settings


class ModelConfig:
    """Model configuration and metadata."""
    
    # Model information
    MODEL_NAME = "constructelligence/construction-site-safety-hazards"
    MODEL_VERSION = "v0.3"
    MODEL_ARCHITECTURE = "YOLOv8s"
    MODEL_LICENSE = "AGPL-3.0"
    MODEL_FILE = "buildvision-hazards-v0.3.pt"
    
    # Model classes (14 total)
    CLASS_NAMES = [
        "person",           # 0
        "hardhat",          # 1
        "no-hardhat",       # 2
        "safety vest",      # 3
        "no-safety vest",   # 4
        "no-mask",          # 5 - UNSUPPORTED (ignore)
        "gloves",           # 6
        "safety shoes",     # 7
        "excavator",        # 8
        "wheel loader",     # 9
        "dump truck",       # 10
        "goggles",          # 11
        "no-goggles",       # 12
        "no-gloves"         # 13
    ]
    
    # Detection type mapping
    CLASS_TO_DETECTION_TYPE = {
        "person": DetectionType.WORKER,
        "hardhat": DetectionType.PPE,
        "no-hardhat": DetectionType.PPE,
        "safety vest": DetectionType.PPE,
        "no-safety vest": DetectionType.PPE,
        "gloves": DetectionType.PPE,
        "no-gloves": DetectionType.PPE,
        "goggles": DetectionType.PPE,
        "no-goggles": DetectionType.PPE,
        "safety shoes": DetectionType.PPE,
        "excavator": DetectionType.EQUIPMENT,
        "wheel loader": DetectionType.EQUIPMENT,
        "dump truck": DetectionType.EQUIPMENT,
        "no-mask": None  # Unsupported - ignore
    }
    
    # Confidence thresholds (from evaluation report)
    # Lower thresholds = more detections but more false positives
    # Higher thresholds = fewer detections but higher accuracy
    CONFIDENCE_THRESHOLDS = {
        "person": 0.30,          # Lowered from 0.35 - detect more workers
        "hardhat": 0.35,         # Lowered from 0.40 - detect more helmets
        "safety vest": 0.35,     # Lowered from 0.40 - detect more vests
        "gloves": 0.20,          # Lowered from 0.30 - gloves are small/difficult
        "goggles": 0.35,         # Lowered from 0.40
        "safety shoes": 0.35,    # Lowered from 0.40
        "excavator": 0.30,       # Lowered from 0.35
        "wheel loader": 0.30,    # Lowered from 0.35
        "dump truck": 0.30,      # Lowered from 0.35
        # Higher thresholds for missing PPE (reduce false positives)
        "no-hardhat": 0.55,      # Increased from 0.50
        "no-safety vest": 0.55,  # Increased from 0.50
        "no-goggles": 0.65,      # Increased from 0.60
        "no-gloves": 0.65,       # Increased from 0.60
        "no-mask": 1.0           # Effectively disabled - unreliable
    }
    
    # Inference settings
    INPUT_SIZE = 640
    NMS_IOU_THRESHOLD = 0.7
    
    @classmethod
    def get_model_path(cls) -> Path:
        """Get full path to model weights."""
        # Model is in models/construction-site-safety-hazards/ directory
        return Path(settings.AI_MODEL_PATH) / "construction-site-safety-hazards" / cls.MODEL_FILE
    
    @classmethod
    def get_confidence_threshold(cls, class_name: str) -> float:
        """Get confidence threshold for a class."""
        return cls.CONFIDENCE_THRESHOLDS.get(class_name, 0.40)


class AIDetectionService:
    """
    AI-powered detection service for construction site safety.
    
    PROTOTYPE STATUS:
    - For validation and testing only
    - Not approved for production safety decisions
    - AGPL-3.0 licensed model (source publication required for network use)
    - Replaceable architecture for future model substitution
    """
    
    def __init__(self):
        """Initialize the detection service."""
        self.model = None
        self.model_loaded = False
        self.model_config = ModelConfig()
        
    def load_model(self) -> bool:
        """
        Load the YOLOv8 model weights.
        
        Returns:
            bool: True if model loaded successfully, False otherwise
        """
        if self.model_loaded:
            return True
        
        try:
            from ultralytics import YOLO
            
            model_path = self.model_config.get_model_path()
            
            if not model_path.exists():
                raise FileNotFoundError(
                    f"Model weights not found at {model_path}. "
                    f"Download from {self.model_config.MODEL_NAME}"
                )
            
            # Load model
            self.model = YOLO(str(model_path))
            self.model_loaded = True
            
            # Verify class names match expected
            model_names = self.model.names
            expected_names = self.model_config.CLASS_NAMES
            
            if list(model_names.values()) != expected_names:
                print("WARNING: Model class names do not match expected configuration")
                print(f"Expected: {expected_names}")
                print(f"Got: {list(model_names.values())}")
            
            return True
            
        except ImportError:
            raise ImportError(
                "Ultralytics YOLO not installed. "
                "Install with: pip install ultralytics"
            )
        except Exception as e:
            print(f"Error loading model: {e}")
            return False
    
    def preprocess_image(self, image_path: str) -> np.ndarray:
        """
        Preprocess image for YOLO inference.
        
        Args:
            image_path: Path to input image
            
        Returns:
            Preprocessed image as numpy array (RGB)
        """
        # Read image with OpenCV
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Failed to read image: {image_path}")
        
        # Convert BGR to RGB (OpenCV loads as BGR)
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        return img_rgb
    
    def run_inference(
        self,
        image_path: str,
        confidence_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """
        Run YOLOv8 inference on an image.
        
        Args:
            image_path: Path to input image
            confidence_threshold: Override default confidence threshold
            
        Returns:
            List of detections with bounding boxes, class, confidence
        """
        if not self.model_loaded:
            if not self.load_model():
                raise RuntimeError("Failed to load model")
        
        # Preprocess image
        img = self.preprocess_image(image_path)
        
        # Run inference
        results = self.model(
            img,
            imgsz=self.model_config.INPUT_SIZE,
            conf=confidence_threshold or 0.001,  # Low threshold, filter later
            iou=self.model_config.NMS_IOU_THRESHOLD,
            verbose=False
        )
        
        # Parse results
        detections = []
        result = results[0]  # Single image
        
        for box in result.boxes:
            class_id = int(box.cls[0])
            class_name = self.model.names[class_id]
            confidence = float(box.conf[0])
            
            # Get bounding box coordinates (xyxy format)
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            
            # Apply class-specific confidence threshold
            threshold = self.model_config.get_confidence_threshold(class_name)
            if confidence < threshold:
                continue
            
            # Skip unsupported classes
            if class_name == "no-mask":
                continue
            
            detection = {
                "class_id": class_id,
                "class_name": class_name,
                "confidence": confidence,
                "bbox": {
                    "x1": x1,
                    "y1": y1,
                    "x2": x2,
                    "y2": y2
                },
                "detection_type": self.model_config.CLASS_TO_DETECTION_TYPE.get(class_name)
            }
            
            detections.append(detection)
        
        return detections
    
    def detect_objects(self, image_path: str, confidence_threshold: Optional[float] = None) -> List[Dict[str, Any]]:
        """
        Detect objects in an image (wrapper for run_inference with additional metadata).
        
        Args:
            image_path: Path to input image
            confidence_threshold: Override default confidence threshold
            
        Returns:
            List of detections with additional metadata (image dimensions)
        """
        # Get image dimensions
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Failed to read image: {image_path}")
        
        height, width = img.shape[:2]
        
        # Run inference
        detections = self.run_inference(image_path, confidence_threshold)
        
        # Add image dimensions to each detection
        for det in detections:
            det["image_width"] = width
            det["image_height"] = height
        
        return detections

    def annotate_image(
        self,
        image_path: str,
        detections: List[Dict[str, Any]]
    ) -> Image.Image:
        """
        Annotate image with detection bounding boxes.
        
        Args:
            image_path: Path to original image
            detections: List of detections from run_inference
            
        Returns:
            PIL Image with annotations
        """
        # Read original image
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Failed to read image: {image_path}")
        
        # Color mapping for different detection types
        color_map = {
            "person": (0, 255, 0),        # Green - worker
            "hardhat": (0, 255, 0),       # Green - PPE worn
            "safety vest": (0, 255, 0),   # Green - PPE worn
            "gloves": (0, 255, 0),        # Green - PPE worn
            "goggles": (0, 255, 0),       # Green - PPE worn
            "safety shoes": (0, 255, 0),  # Green - PPE worn
            "no-hardhat": (0, 0, 255),    # Red - PPE missing
            "no-safety vest": (0, 0, 255), # Red - PPE missing
            "no-goggles": (0, 0, 255),    # Red - PPE missing
            "no-gloves": (0, 0, 255),     # Red - PPE missing
            "excavator": (0, 165, 255),   # Orange - equipment
            "wheel loader": (0, 165, 255), # Orange - equipment
            "dump truck": (0, 165, 255)   # Orange - equipment
        }
        
        # Draw bounding boxes
        for det in detections:
            bbox = det["bbox"]
            x1, y1, x2, y2 = int(bbox["x1"]), int(bbox["y1"]), int(bbox["x2"]), int(bbox["y2"])
            class_name = det["class_name"]
            confidence = det["confidence"]
            
            # Get color
            color = color_map.get(class_name, (255, 255, 255))
            
            # Draw rectangle
            cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
            
            # Draw label
            label = f"{class_name}: {confidence:.2f}"
            (text_width, text_height), baseline = cv2.getTextSize(
                label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
            )
            
            # Draw label background
            cv2.rectangle(
                img,
                (x1, y1 - text_height - baseline - 5),
                (x1 + text_width, y1),
                color,
                -1
            )
            
            # Draw label text
            cv2.putText(
                img,
                label,
                (x1, y1 - baseline - 2),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1
            )
        
        # Convert OpenCV BGR to RGB for PIL
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # Convert to PIL Image
        return Image.fromarray(img_rgb)
    
    def save_detections_to_db(
        self,
        db: Session,
        media_file_id: int,
        detections: List[Dict[str, Any]]
    ) -> List[Detection]:
        """
        Save detections to PostgreSQL database.
        
        Args:
            db: Database session
            media_file_id: ID of the media file
            detections: List of detections from run_inference
            
        Returns:
            List of created Detection records
        """
        # Check for existing detections to avoid duplicates
        existing = db.query(Detection).filter(
            Detection.media_file_id == media_file_id
        ).first()
        
        if existing:
            print(f"WARNING: Detections already exist for media_file_id {media_file_id}")
            # Could delete and recreate, or skip - for now, skip
            return []
        
        detection_records = []
        
        for det in detections:
            # Create metadata
            metadata = {
                "model_name": self.model_config.MODEL_NAME,
                "model_version": self.model_config.MODEL_VERSION,
                "model_architecture": self.model_config.MODEL_ARCHITECTURE,
                "inference_timestamp": datetime.utcnow().isoformat(),
                "confidence_threshold": self.model_config.get_confidence_threshold(det["class_name"])
            }
            
            # Create Detection record
            detection_record = Detection(
                media_file_id=media_file_id,
                class_name=det["class_name"],
                confidence=det["confidence"],
                bbox_x1=det["bbox"]["x1"],
                bbox_y1=det["bbox"]["y1"],
                bbox_x2=det["bbox"]["x2"],
                bbox_y2=det["bbox"]["y2"],
                detection_type=det["detection_type"],
                metadata=metadata
            )
            
            db.add(detection_record)
            detection_records.append(detection_record)
        
        db.commit()
        
        return detection_records
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        Get model information and configuration.
        
        Returns:
            Dictionary with model metadata
        """
        return {
            "model_name": self.model_config.MODEL_NAME,
            "model_version": self.model_config.MODEL_VERSION,
            "architecture": self.model_config.MODEL_ARCHITECTURE,
            "license": self.model_config.MODEL_LICENSE,
            "status": "PROTOTYPE - Validation Only",
            "classes": self.model_config.CLASS_NAMES,
            "confidence_thresholds": self.model_config.CONFIDENCE_THRESHOLDS,
            "model_loaded": self.model_loaded,
            "replaceable": True,
            "warning": "AGPL-3.0 license requires source publication for network services"
        }
