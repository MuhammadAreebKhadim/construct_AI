"""
PPE Compliance Analysis Service for ConstructAI - FIXED VERSION

This version implements evidence-based compliance determination that accounts for
the model's 43% recall rate. It does NOT assume absence of detection means absence of PPE.

CRITICAL CHANGES:
1. Default to NEEDS_REVIEW when uncertain
2. Only mark NON_COMPLIANT with explicit negative evidence (detected "no-hardhat")
3. Consider detection confidence (require ≥60% for compliance decisions)
4. All violations remain PENDING until human review
"""
from typing import List, Dict, Any, Tuple, Optional
from sqlalchemy.orm import Session

from app.models.detection import Detection, DetectionType, PPEComplianceResult, ComplianceStatus
from app.models.safety_violation import SafetyViolation, ViolationType, Severity, ReviewStatus


class PPEComplianceService:
    """
    Service for analyzing PPE compliance from AI detections.
    
    IMPORTANT: Model has 43% recall (misses 57% of objects).
    Absence of detection does NOT mean absence of PPE.
    """
    
    # Spatial matching thresholds (FIXED - reduced from too lenient values)
    IOU_THRESHOLD = 0.3
    PROXIMITY_THRESHOLD = 0.35  # Was 0.5 (360px) - now 250px
    SMALL_PPE_PROXIMITY_THRESHOLD = 0.50  # Was 0.7 (500px) - now 360px
    
    # Confidence thresholds for compliance decisions
    MIN_CONFIDENCE_WORKER = 0.70  # High confidence worker required
    MIN_CONFIDENCE_PPE = 0.60  # Reasonable confidence for PPE
    MIN_CONFIDENCE_VIOLATION = 0.60  # Need high confidence to flag violation
    
    def __init__(self, db: Session):
        """Initialize compliance service."""
        self.db = db
    
    def calculate_iou(self, box1: Dict[str, float], box2: Dict[str, float]) -> float:
        """
        Calculate Intersection over Union (IoU) between two bounding boxes.
        
        Args:
            box1: {"x1": , "y1": , "x2": , "y2": }
            box2: {"x1": , "y1": , "x2": , "y2": }
            
        Returns:
            IoU value (0 to 1)
        """
        # Calculate intersection
        x1_inter = max(box1["x1"], box2["x1"])
        y1_inter = max(box1["y1"], box2["y1"])
        x2_inter = min(box1["x2"], box2["x2"])
        y2_inter = min(box1["y2"], box2["y2"])
        
        if x2_inter < x1_inter or y2_inter < y1_inter:
            return 0.0
        
        inter_area = (x2_inter - x1_inter) * (y2_inter - y1_inter)
        
        # Calculate union
        box1_area = (box1["x2"] - box1["x1"]) * (box1["y2"] - box1["y1"])
        box2_area = (box2["x2"] - box2["x1"]) * (box2["y2"] - box2["y1"])
        union_area = box1_area + box2_area - inter_area
        
        if union_area == 0:
            return 0.0
        
        return inter_area / union_area
    
    def calculate_proximity(self, worker_box: Dict[str, float], ppe_box: Dict[str, float]) -> float:
        """
        Calculate normalized distance between worker and PPE bounding box centers.
        
        Returns:
            Normalized distance (0 = same center, 1 = far apart)
        """
        # Calculate centers
        worker_cx = (worker_box["x1"] + worker_box["x2"]) / 2
        worker_cy = (worker_box["y1"] + worker_box["y2"]) / 2
        ppe_cx = (ppe_box["x1"] + ppe_box["x2"]) / 2
        ppe_cy = (ppe_box["y1"] + ppe_box["y2"]) / 2
        
        # Calculate distance
        distance = ((worker_cx - ppe_cx)**2 + (worker_cy - ppe_cy)**2)**0.5
        
        # Normalize by image diagonal (assume 640x640 from YOLO input)
        image_diagonal = (640**2 + 640**2)**0.5
        normalized_distance = distance / image_diagonal
        
        return normalized_distance
    
    def check_body_region_visibility(self, worker_box: Dict[str, float], image_width: int, image_height: int) -> Dict[str, bool]:
        """
        Estimate if worker's body regions are visible (not clipped by image edge).
        
        Args:
            worker_box: Worker bounding box
            image_width: Image width
            image_height: Image height
            
        Returns:
            Dict with visibility flags for head and torso
        """
        # Calculate worker box dimensions
        box_width = worker_box["x2"] - worker_box["x1"]
        box_height = worker_box["y2"] - worker_box["y1"]
        
        # Check if box is clipped at edges (within 10 pixels of edge)
        edge_margin = 10
        clipped_top = worker_box["y1"] < edge_margin
        clipped_bottom = worker_box["y2"] > (image_height - edge_margin)
        clipped_left = worker_box["x1"] < edge_margin
        clipped_right = worker_box["x2"] > (image_width - edge_margin)
        
        # Estimate head region (top 20% of worker box)
        head_region_top = worker_box["y1"]
        head_region_bottom = worker_box["y1"] + (box_height * 0.2)
        
        # Head visible if not clipped at top and worker not too small
        head_visible = not clipped_top and box_height > 50
        
        # Torso region (middle 60% of worker box)
        torso_visible = not (clipped_left or clipped_right) and box_height > 50
        
        return {
            "head_visible": head_visible,
            "torso_visible": torso_visible,
            "partially_clipped": any([clipped_top, clipped_bottom, clipped_left, clipped_right]),
            "worker_too_small": box_height < 50 or box_width < 30
        }
    
    def analyze_worker_ppe(
        self,
        worker_detection: Detection,
        all_detections: List[Detection],
        image_width: int,
        image_height: int
    ) -> Tuple[bool, bool, bool, Dict[str, Any]]:
        """
        Analyze if a worker has hardhat, safety vest, and gloves.
        
        EVIDENCE-BASED APPROACH:
        - Look for positive evidence (detected PPE with good confidence)
        - Look for negative evidence (detected missing PPE with good confidence)
        - Consider body region visibility
        - Don't assume absence of detection = absence of PPE (model has 43% recall)
        
        Args:
            worker_detection: Worker Detection record
            all_detections: All detections from the same image
            image_width: Image width
            image_height: Image height
            
        Returns:
            Tuple of (has_hardhat, has_vest, has_gloves, spatial_analysis)
        """
        worker_box = {
            "x1": worker_detection.bbox_x1,
            "y1": worker_detection.bbox_y1,
            "x2": worker_detection.bbox_x2,
            "y2": worker_detection.bbox_y2
        }
        
        # Check body region visibility
        visibility = self.check_body_region_visibility(worker_box, image_width, image_height)
        
        has_hardhat = False
        has_vest = False
        has_gloves = False
        no_hardhat_detected = False
        no_vest_detected = False
        
        hardhat_confidence = None
        vest_confidence = None
        gloves_confidence = None
        
        spatial_analysis = {
            "worker_id": worker_detection.id,
            "worker_confidence": worker_detection.confidence,
            "visibility": visibility,
            "ppe_items_found": [],
            "missing_ppe_detected": [],
            "analysis_notes": []
        }
        
        # Note model limitations
        if worker_detection.confidence < self.MIN_CONFIDENCE_WORKER:
            spatial_analysis["analysis_notes"].append(
                f"Low worker confidence ({worker_detection.confidence:.2f} < {self.MIN_CONFIDENCE_WORKER}) - uncertain detection"
            )
        
        if visibility["worker_too_small"]:
            spatial_analysis["analysis_notes"].append(
                "Worker appears too small/distant for reliable PPE detection"
            )
        
        if visibility["partially_clipped"]:
            spatial_analysis["analysis_notes"].append(
                "Worker partially outside image frame - body regions may not be visible"
            )
        
        for det in all_detections:
            if det.id == worker_detection.id:
                continue
            
            det_box = {
                "x1": det.bbox_x1,
                "y1": det.bbox_y1,
                "x2": det.bbox_x2,
                "y2": det.bbox_y2
            }
            
            # Calculate spatial relationship
            iou = self.calculate_iou(worker_box, det_box)
            proximity = self.calculate_proximity(worker_box, det_box)
            
            # Use different thresholds for small PPE items
            small_ppe_items = ["gloves", "no-gloves", "goggles", "no-goggles"]
            if det.class_name in small_ppe_items:
                is_associated = iou > self.IOU_THRESHOLD or proximity < self.SMALL_PPE_PROXIMITY_THRESHOLD
            else:
                is_associated = iou > self.IOU_THRESHOLD or proximity < self.PROXIMITY_THRESHOLD
            
            if not is_associated:
                continue
            
            # Check for positive evidence (PPE worn)
            if det.class_name == "hardhat" and det.confidence >= self.MIN_CONFIDENCE_PPE:
                has_hardhat = True
                hardhat_confidence = det.confidence
                spatial_analysis["ppe_items_found"].append({
                    "type": "hardhat",
                    "confidence": det.confidence,
                    "iou": iou,
                    "proximity": proximity,
                    "detection_quality": "good" if det.confidence >= 0.70 else "acceptable"
                })
            
            elif det.class_name == "safety vest" and det.confidence >= self.MIN_CONFIDENCE_PPE:
                has_vest = True
                vest_confidence = det.confidence
                spatial_analysis["ppe_items_found"].append({
                    "type": "safety vest",
                    "confidence": det.confidence,
                    "iou": iou,
                    "proximity": proximity,
                    "detection_quality": "good" if det.confidence >= 0.70 else "acceptable"
                })
            
            elif det.class_name == "gloves" and det.confidence >= self.MIN_CONFIDENCE_PPE:
                has_gloves = True
                gloves_confidence = det.confidence
                spatial_analysis["ppe_items_found"].append({
                    "type": "gloves",
                    "confidence": det.confidence,
                    "iou": iou,
                    "proximity": proximity,
                    "detection_quality": "good" if det.confidence >= 0.70 else "acceptable"
                })
            
            # Check for negative evidence (explicitly detected missing PPE)
            elif det.class_name == "no-hardhat" and det.confidence >= self.MIN_CONFIDENCE_VIOLATION:
                no_hardhat_detected = True
                spatial_analysis["missing_ppe_detected"].append({
                    "type": "no-hardhat",
                    "confidence": det.confidence,
                    "requires_review": True,
                    "note": "Model explicitly detected missing hardhat - requires human verification"
                })
            
            elif det.class_name == "no-safety vest" and det.confidence >= self.MIN_CONFIDENCE_VIOLATION:
                no_vest_detected = True
                spatial_analysis["missing_ppe_detected"].append({
                    "type": "no-safety vest",
                    "confidence": det.confidence,
                    "requires_review": True,
                    "note": "Model explicitly detected missing vest - requires human verification"
                })
            
            elif det.class_name == "no-gloves" and det.confidence >= self.MIN_CONFIDENCE_VIOLATION:
                spatial_analysis["missing_ppe_detected"].append({
                    "type": "no-gloves",
                    "confidence": det.confidence,
                    "requires_review": True,
                    "note": "Model explicitly detected missing gloves - requires human verification"
                })
        
        # Add notes about model recall limitations
        if not has_hardhat and not no_hardhat_detected:
            spatial_analysis["analysis_notes"].append(
                "No hardhat detected, but model has 60% hardhat recall - cannot conclude missing"
            )
        
        if not has_vest and not no_vest_detected:
            spatial_analysis["analysis_notes"].append(
                "No vest detected, but model has 51% vest recall - cannot conclude missing"
            )
        
        if not has_gloves:
            spatial_analysis["analysis_notes"].append(
                "No gloves detected, but model has 0% gloves recall - cannot assess gloves"
            )
        
        return has_hardhat, has_vest, has_gloves, spatial_analysis
    
    def create_ppe_compliance_result(
        self,
        media_file_id: int,
        worker_detection: Detection,
        has_hardhat: bool,
        has_vest: bool,
        has_gloves: bool,
        spatial_analysis: Dict[str, Any]
    ) -> PPEComplianceResult:
        """
        Create PPE compliance result record with EVIDENCE-BASED status.
        
        COMPLIANCE STATUS LOGIC:
        - COMPLIANT: Positive evidence of helmet AND vest with good confidence
        - NON_COMPLIANT: Never auto-assigned (requires human review)
        - NEEDS_REVIEW: Everything else (default to requiring human judgment)
        
        Args:
            media_file_id: ID of media file
            worker_detection: Worker detection
            has_hardhat: Whether hardhat detected (≥60% confidence)
            has_vest: Whether vest detected (≥60% confidence)
            has_gloves: Whether gloves detected (≥60% confidence)
            spatial_analysis: Spatial analysis data
            
        Returns:
            Created PPEComplianceResult record
        """
        visibility = spatial_analysis.get("visibility", {})
        
        # EVIDENCE-BASED COMPLIANCE DETERMINATION
        if has_hardhat and has_vest:
            # Positive evidence of both critical PPE items
            compliance_status = ComplianceStatus.COMPLIANT
            
        elif spatial_analysis.get("missing_ppe_detected"):
            # Explicit negative evidence (model detected "no-hardhat" or "no-vest")
            # Still needs human review before marking NON_COMPLIANT
            compliance_status = ComplianceStatus.NEEDS_REVIEW
            
        elif not visibility.get("head_visible") or not visibility.get("torso_visible"):
            # Cannot assess - body regions not visible
            compliance_status = ComplianceStatus.NEEDS_REVIEW
            
        elif visibility.get("worker_too_small"):
            # Worker too distant for reliable PPE detection
            compliance_status = ComplianceStatus.NEEDS_REVIEW
            
        elif worker_detection.confidence < self.MIN_CONFIDENCE_WORKER:
            # Low confidence worker detection
            compliance_status = ComplianceStatus.NEEDS_REVIEW
            
        else:
            # No positive evidence, but model has only 43% recall
            # Cannot conclude PPE is missing - needs human review
            compliance_status = ComplianceStatus.NEEDS_REVIEW
        
        # Extract confidences
        hardhat_confidence = None
        vest_confidence = None
        gloves_confidence = None
        
        for item in spatial_analysis.get("ppe_items_found", []):
            if item["type"] == "hardhat":
                hardhat_confidence = item["confidence"]
            elif item["type"] == "safety vest":
                vest_confidence = item["confidence"]
            elif item["type"] == "gloves":
                gloves_confidence = item["confidence"]
        
        # Create record
        compliance_result = PPEComplianceResult(
            media_file_id=media_file_id,
            worker_detection_id=worker_detection.id,
            helmet_detected=has_hardhat,
            vest_detected=has_vest,
            helmet_confidence=hardhat_confidence,
            vest_confidence=vest_confidence,
            compliance_status=compliance_status,
            spatial_analysis={
                **spatial_analysis,
                "gloves_detected": has_gloves,
                "gloves_confidence": gloves_confidence,
                "model_limitations": {
                    "overall_recall": 0.43,
                    "hardhat_recall": 0.60,
                    "vest_recall": 0.51,
                    "gloves_recall": 0.00,
                    "note": "Absence of detection does not prove absence of PPE"
                }
            }
        )
        
        self.db.add(compliance_result)
        self.db.commit()
        self.db.refresh(compliance_result)
        
        return compliance_result
    
    def create_potential_violation(
        self,
        media_file_id: int,
        inspection_id: int,
        worker_detection: Detection,
        missing_ppe: List[str],
        confidence: float,
        detection_data: Dict[str, Any]
    ) -> SafetyViolation:
        """
        Create a PENDING safety violation for human review.
        
        CRITICAL: ALL violations remain PENDING until human review.
        Never auto-approve violations - model has 43% recall.
        
        Args:
            media_file_id: ID of media file
            inspection_id: ID of inspection
            worker_detection: Worker detection
            missing_ppe: List of missing PPE items
            confidence: Detection confidence
            detection_data: Detection metadata
            
        Returns:
            Created SafetyViolation record (review_status=PENDING)
        """
        # Create description emphasizing uncertainty
        ppe_list = ", ".join(missing_ppe)
        description = (
            f"AI flagged potential missing PPE: {ppe_list}. "
            f"REQUIRES HUMAN REVIEW - Model has 43% recall, may have failed to detect present PPE."
        )
        
        # Determine severity based on missing items
        if "hardhat" in missing_ppe or len(missing_ppe) >= 2:
            severity = Severity.HIGH
        else:
            severity = Severity.MEDIUM
        
        # Create violation record with PENDING status
        violation = SafetyViolation(
            media_file_id=media_file_id,
            inspection_id=inspection_id,
            violation_type=ViolationType.MISSING_PPE,
            severity=severity,
            description=description,
            confidence=confidence,
            detection_data={
                **detection_data,
                "ai_limitations": {
                    "model_recall": 0.43,
                    "note": "This is a potential violation flagged by AI. Human review required.",
                    "false_negative_risk": "HIGH - Model may have failed to detect present PPE"
                }
            },
            review_status=ReviewStatus.PENDING  # NEVER auto-approve
        )
        
        self.db.add(violation)
        self.db.commit()
        self.db.refresh(violation)
        
        return violation
    
    def analyze_media_file_compliance(
        self,
        media_file_id: int,
        inspection_id: int
    ) -> Dict[str, Any]:
        """
        Analyze PPE compliance for all workers in a media file.
        
        EVIDENCE-BASED APPROACH:
        - Only create violations for explicit negative evidence
        - All violations marked PENDING for human review
        - Track model limitations in results
        
        Args:
            media_file_id: ID of media file to analyze
            inspection_id: ID of associated inspection
            
        Returns:
            Summary of compliance analysis
        """
        # Get media file for image dimensions
        from app.models.media_file import MediaFile
        media_file = self.db.query(MediaFile).filter(MediaFile.id == media_file_id).first()
        
        # Default dimensions if not available
        image_width = 640
        image_height = 640
        
        if media_file and media_file.metadata:
            image_width = media_file.metadata.get('width', 640)
            image_height = media_file.metadata.get('height', 640)
        
        # Get all detections for this media file
        detections = self.db.query(Detection).filter(
            Detection.media_file_id == media_file_id
        ).all()
        
        # Find worker detections
        worker_detections = [d for d in detections if d.class_name == "person"]
        
        compliance_results = []
        potential_violations = []
        
        for worker in worker_detections:
            # Analyze PPE for this worker
            has_hardhat, has_vest, has_gloves, spatial_analysis = self.analyze_worker_ppe(
                worker, detections, image_width, image_height
            )
            
            # Create compliance result
            compliance_result = self.create_ppe_compliance_result(
                media_file_id, worker, has_hardhat, has_vest, has_gloves, spatial_analysis
            )
            compliance_results.append(compliance_result)
            
            # Only create violations for explicit negative evidence
            # (model detected "no-hardhat" or "no-vest" with good confidence)
            missing_ppe = []
            explicit_negative_evidence = False
            
            for missing in spatial_analysis.get("missing_ppe_detected", []):
                if missing["type"] == "no-hardhat":
                    missing_ppe.append("hardhat")
                    explicit_negative_evidence = True
                elif missing["type"] == "no-safety vest":
                    missing_ppe.append("safety vest")
                    explicit_negative_evidence = True
            
            # Only create violation if we have explicit negative evidence
            if explicit_negative_evidence and missing_ppe:
                detection_data = {
                    "worker_detection_id": worker.id,
                    "missing_ppe": missing_ppe,
                    "spatial_analysis": spatial_analysis,
                    "ai_model": "constructelligence/construction-site-safety-hazards v0.3",
                    "evidence_type": "explicit_negative",  # Model detected "no-hardhat"
                    "confidence_requirement": f">= {self.MIN_CONFIDENCE_VIOLATION}"
                }
                
                violation = self.create_potential_violation(
                    media_file_id,
                    inspection_id,
                    worker,
                    missing_ppe,
                    worker.confidence,
                    detection_data
                )
                potential_violations.append(violation)
        
        return {
            "workers_analyzed": len(worker_detections),
            "compliance_results": len(compliance_results),
            "potential_violations": len(potential_violations),
            "requires_human_review": True,  # ALWAYS requires review
            "model_limitations": {
                "overall_recall": 0.43,
                "note": "Only 43% of objects detected - many workers and PPE items likely missed"
            },
            "violation_creation_policy": "Only created for explicit negative evidence (detected 'no-hardhat')",
            "all_violations_pending": True
        }
