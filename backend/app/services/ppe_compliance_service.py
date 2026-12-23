"""
PPE Compliance Analysis Service for ConstructAI

Analyzes worker detections and PPE detections to determine compliance status.
All missing-PPE findings require human review before being treated as violations.
"""
from typing import List, Dict, Any, Tuple, Optional
from sqlalchemy.orm import Session

from app.models.detection import Detection, DetectionType, PPEComplianceResult, ComplianceStatus
from app.models.safety_violation import SafetyViolation, ViolationType, Severity, ReviewStatus


class PPEComplianceService:
    """
    Service for analyzing PPE compliance from AI detections.
    
    IMPORTANT: All missing-PPE detections start with review_status=PENDING
    and require human confirmation before being treated as violations.
    """
    
    # IoU threshold for spatial analysis (worker-PPE proximity)
    IOU_THRESHOLD = 0.3
    
    # Proximity threshold (normalized distance on 640x640 image)
    # 0.35 = ~316 pixels, reasonable for helmet/vest association
    PROXIMITY_THRESHOLD = 0.35  # Reduced from 0.5 (452px) to avoid false matches
    
    # Lower proximity threshold for small PPE items (gloves, goggles)
    # 0.45 = ~407 pixels, more lenient for small hard-to-detect items
    SMALL_PPE_PROXIMITY_THRESHOLD = 0.45  # Reduced from 0.7 (634px) and 0.5 (452px)
    
    # Minimum confidence thresholds for compliance decisions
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
    
    def calculate_proximity(
        self,
        worker_box: Dict[str, float],
        ppe_box: Dict[str, float],
        image_width: Optional[int] = None,
        image_height: Optional[int] = None
    ) -> float:
        """
        Calculate normalized distance between worker and PPE bounding box centers.
        
        PHASE 3 ENHANCEMENT: Use actual image dimensions from metadata
        
        Args:
            worker_box: Worker bounding box {x1, y1, x2, y2}
            ppe_box: PPE bounding box {x1, y1, x2, y2}
            image_width: Actual image width (from detection metadata)
            image_height: Actual image height (from detection metadata)
        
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
        
        # PHASE 3: Use actual image dimensions if available
        if image_width is not None and image_height is not None and image_width > 0 and image_height > 0:
            # Calculate diagonal from actual dimensions
            image_diagonal = (image_width**2 + image_height**2)**0.5
        else:
            # PHASE 3 SAFETY: This fallback should NOT be reached in production
            # If dimensions are missing, analyze_worker_ppe should skip spatial matching
            # This fallback exists only for legacy compatibility and test mocks
            image_diagonal = (640**2 + 640**2)**0.5
        
        normalized_distance = distance / image_diagonal
        
        return normalized_distance
    
    def get_image_dimensions(self, detection: Detection) -> Tuple[Optional[int], Optional[int]]:
        """
        Extract image dimensions from detection metadata.
        
        PHASE 3 HELPER: Get actual image dimensions for proximity calculations
        
        Args:
            detection: Detection record with metadata
            
        Returns:
            Tuple of (width, height) or (None, None) if not available
        """
        if detection.metadata and isinstance(detection.metadata, dict):
            width = detection.metadata.get("image_width")
            height = detection.metadata.get("image_height")
            return width, height
        return None, None
    
    def detect_ppe_ambiguity(
        self,
        all_workers: List[Detection],
        all_detections: List[Detection],
        ambiguity_threshold: float = 0.20
    ) -> Dict[int, List[Dict[str, Any]]]:
        """
        Detect PPE items that could ambiguously belong to multiple workers.
        
        PHASE 2 ENHANCEMENT: Global Ambiguity Detection
        - Calculate association scores for ALL workers for EACH PPE item
        - Identify when multiple workers have similarly strong claims
        - Return ambiguous PPE IDs and their competing workers
        
        Args:
            all_workers: All worker detections in the image
            all_detections: All detections (workers + PPE)
            ambiguity_threshold: Score difference threshold (default 0.20)
                If two workers' scores differ by less than this, it's ambiguous
                Higher = less sensitive (fewer ambiguities)
                Lower = more sensitive (more ambiguities)
        
        Returns:
            Dict mapping PPE detection_id to list of competing worker associations
            Example: {ppe_id_123: [
                {"worker_id": 1, "score": 0.75, "proximity": 0.25},
                {"worker_id": 2, "score": 0.73, "proximity": 0.27}
            ]}
        """
        ambiguous_ppe = {}
        ppe_classes = ["hardhat", "safety vest", "gloves"]
        
        # PHASE 3: Extract image dimensions once from first worker detection
        image_width, image_height = None, None
        if all_workers:
            image_width, image_height = self.get_image_dimensions(all_workers[0])
        
        # PHASE 3 SAFETY: If dimensions invalid, return empty (no ambiguity detection possible)
        # This will cause analyze_worker_ppe to also fail dimension check and route to review
        dimensions_valid = (
            image_width is not None and 
            image_height is not None and 
            image_width > 0 and 
            image_height > 0
        )
        
        if not dimensions_valid:
            # Cannot perform reliable ambiguity detection without dimensions
            # analyze_worker_ppe will also catch this and route to review
            return ambiguous_ppe
        
        # For each PPE item, calculate scores for ALL workers
        for ppe_det in all_detections:
            if ppe_det.class_name not in ppe_classes:
                continue
            
            if ppe_det.confidence < self.MIN_CONFIDENCE_PPE:
                continue
            
            ppe_box = {
                "x1": ppe_det.bbox_x1,
                "y1": ppe_det.bbox_y1,
                "x2": ppe_det.bbox_x2,
                "y2": ppe_det.bbox_y2
            }
            
            # Calculate association score with each worker
            worker_scores = []
            for worker in all_workers:
                worker_box = {
                    "x1": worker.bbox_x1,
                    "y1": worker.bbox_y1,
                    "x2": worker.bbox_x2,
                    "y2": worker.bbox_y2
                }
                
                iou = self.calculate_iou(worker_box, ppe_box)
                # PHASE 3: Pass actual image dimensions to proximity calculation
                proximity = self.calculate_proximity(worker_box, ppe_box, image_width, image_height)
                
                # Check if associated using existing thresholds
                small_ppe_items = ["gloves"]
                if ppe_det.class_name in small_ppe_items:
                    is_associated = iou > self.IOU_THRESHOLD or proximity < self.SMALL_PPE_PROXIMITY_THRESHOLD
                else:
                    is_associated = iou > self.IOU_THRESHOLD or proximity < self.PROXIMITY_THRESHOLD
                
                if is_associated:
                    association_score = max(iou, 1.0 - proximity)
                    worker_scores.append({
                        "worker_id": worker.id,
                        "score": association_score,
                        "iou": iou,
                        "proximity": proximity
                    })
            
            # Check for ambiguity: 2+ workers with similar scores
            if len(worker_scores) >= 2:
                # Sort by score descending
                worker_scores.sort(key=lambda x: x["score"], reverse=True)
                
                # Check if top 2 scores are within threshold
                best_score = worker_scores[0]["score"]
                second_score = worker_scores[1]["score"]
                
                if abs(best_score - second_score) < ambiguity_threshold:
                    # Ambiguous! Multiple workers have similar claims
                    ambiguous_ppe[ppe_det.id] = {
                        "ppe_type": ppe_det.class_name,
                        "ppe_confidence": ppe_det.confidence,
                        "competing_workers": worker_scores[:2],  # Top 2 candidates
                        "score_difference": best_score - second_score,
                        "note": f"PPE {ppe_det.class_name} matches {len(worker_scores)} workers with similar confidence"
                    }
        
        return ambiguous_ppe
    
    def analyze_worker_ppe(
        self,
        worker_detection: Detection,
        all_detections: List[Detection]
    ) -> Tuple[bool, bool, bool, Dict[str, Any]]:
        """
        Analyze if a worker has hardhat, safety vest, and gloves.
        
        Args:
            worker_detection: Worker Detection record
            all_detections: All detections from the same image
            
        Returns:
            Tuple of (has_hardhat, has_vest, has_gloves, spatial_analysis)
        """
        worker_box = {
            "x1": worker_detection.bbox_x1,
            "y1": worker_detection.bbox_y1,
            "x2": worker_detection.bbox_x2,
            "y2": worker_detection.bbox_y2
        }
        
        # PHASE 3: Extract image dimensions once for all proximity calculations
        image_width, image_height = self.get_image_dimensions(worker_detection)
        
        # PHASE 3 SAFETY: If dimensions are missing or invalid, mark as uncertain
        # Do NOT silently fall back to 640x640 - spatial matching is unreliable without actual dimensions
        dimensions_valid = (
            image_width is not None and 
            image_height is not None and 
            image_width > 0 and 
            image_height > 0
        )
        
        has_hardhat = False
        has_vest = False
        has_gloves = False
        hardhat_confidence = None
        vest_confidence = None
        gloves_confidence = None
        
        spatial_analysis = {
            "worker_id": worker_detection.id,
            "ppe_items_found": [],
            "missing_ppe_detected": [],
            "ambiguous_ppe": [],  # NEW: Track ambiguous associations
            "image_dimensions": {  # PHASE 3: Track actual dimensions used
                "width": image_width,
                "height": image_height,
                "valid": dimensions_valid,
                "note": "Spatial matching requires valid image dimensions" if not dimensions_valid else None
            }
        }
        
        # PHASE 3 SAFETY: If dimensions invalid, skip spatial analysis
        # Return no PPE detected - will trigger UNCERTAIN in compliance logic
        if not dimensions_valid:
            spatial_analysis["dimension_error"] = {
                "message": "Missing or invalid image dimensions - spatial matching skipped",
                "width": image_width,
                "height": image_height,
                "action": "Routed for human review"
            }
            return has_hardhat, has_vest, has_gloves, spatial_analysis
        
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
            # PHASE 3: Pass actual image dimensions to proximity calculation
            proximity = self.calculate_proximity(worker_box, det_box, image_width, image_height)
            
            # NEW: Calculate association score (higher = stronger association)
            # Combine IoU and inverse proximity for unified scoring
            association_score = max(iou, 1.0 - proximity)
            
            # Use different thresholds for small PPE items
            small_ppe_items = ["gloves", "no-gloves", "goggles", "no-goggles"]
            if det.class_name in small_ppe_items:
                is_associated = iou > self.IOU_THRESHOLD or proximity < self.SMALL_PPE_PROXIMITY_THRESHOLD
            else:
                is_associated = iou > self.IOU_THRESHOLD or proximity < self.PROXIMITY_THRESHOLD
            
            if not is_associated:
                continue
            
            # Check for hardhat
            if det.class_name == "hardhat":
                # Only count as detected if confidence meets threshold
                if det.confidence >= self.MIN_CONFIDENCE_PPE:
                    has_hardhat = True
                    hardhat_confidence = det.confidence
                spatial_analysis["ppe_items_found"].append({
                    "type": "hardhat",
                    "confidence": det.confidence,
                    "iou": iou,
                    "proximity": proximity,
                    "association_score": association_score,  # NEW: Track score
                    "detection_id": det.id,  # NEW: Track which detection
                    "meets_confidence_threshold": det.confidence >= self.MIN_CONFIDENCE_PPE
                })
            
            # Check for safety vest
            elif det.class_name == "safety vest":
                # Only count as detected if confidence meets threshold
                if det.confidence >= self.MIN_CONFIDENCE_PPE:
                    has_vest = True
                    vest_confidence = det.confidence
                spatial_analysis["ppe_items_found"].append({
                    "type": "safety vest",
                    "confidence": det.confidence,
                    "iou": iou,
                    "proximity": proximity,
                    "association_score": association_score,  # NEW: Track score
                    "detection_id": det.id,  # NEW: Track which detection
                    "meets_confidence_threshold": det.confidence >= self.MIN_CONFIDENCE_PPE
                })
            
            # Check for gloves
            elif det.class_name == "gloves":
                # Only count as detected if confidence meets threshold
                if det.confidence >= self.MIN_CONFIDENCE_PPE:
                    has_gloves = True
                    gloves_confidence = det.confidence
                spatial_analysis["ppe_items_found"].append({
                    "type": "gloves",
                    "confidence": det.confidence,
                    "iou": iou,
                    "proximity": proximity,
                    "association_score": association_score,  # NEW: Track score
                    "detection_id": det.id,  # NEW: Track which detection
                    "meets_confidence_threshold": det.confidence >= self.MIN_CONFIDENCE_PPE
                })
            
            # Check for no-hardhat (explicit negative evidence)
            elif det.class_name == "no-hardhat":
                # Only record if confidence meets threshold
                if det.confidence >= self.MIN_CONFIDENCE_VIOLATION:
                    spatial_analysis["missing_ppe_detected"].append({
                        "type": "no-hardhat",
                        "confidence": det.confidence,
                        "requires_review": True,
                        "note": "Model explicitly detected missing hardhat - requires human verification"
                    })
            
            # Check for no-safety vest (explicit negative evidence)
            elif det.class_name == "no-safety vest":
                # Only record if confidence meets threshold
                if det.confidence >= self.MIN_CONFIDENCE_VIOLATION:
                    spatial_analysis["missing_ppe_detected"].append({
                        "type": "no-safety vest",
                        "confidence": det.confidence,
                        "requires_review": True,
                        "note": "Model explicitly detected missing vest - requires human verification"
                    })
            
            # Check for no-gloves (explicit negative evidence)
            elif det.class_name == "no-gloves":
                # Only record if confidence meets threshold
                if det.confidence >= self.MIN_CONFIDENCE_VIOLATION:
                    spatial_analysis["missing_ppe_detected"].append({
                        "type": "no-gloves",
                        "confidence": det.confidence,
                        "requires_review": True,
                        "note": "Model explicitly detected missing gloves - requires human verification"
                    })
        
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
        Create PPE compliance result record.
        
        EVIDENCE-BASED COMPLIANCE LOGIC:
        - COMPLIANT: Positive evidence of helmet AND vest with good confidence
        - NON_COMPLIANT: Only with explicit negative evidence (detected "no-hardhat")
                        AND body region visible AND human review pending
        - UNCERTAIN: Default when insufficient evidence (acts as NEEDS_REVIEW)
        
        CRITICAL: Model has 43% recall - absence of detection does NOT prove absence of PPE.
        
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
        # Extract detection metadata
        worker_confidence = worker_detection.confidence
        missing_ppe_detected = spatial_analysis.get("missing_ppe_detected", [])
        
        # EVIDENCE-BASED COMPLIANCE DETERMINATION
        if worker_confidence < self.MIN_CONFIDENCE_WORKER:
            # Low confidence worker detection - cannot reliably assess PPE
            # Check this FIRST before other logic
            compliance_status = ComplianceStatus.UNCERTAIN
            
        elif has_hardhat and has_vest:
            # Positive evidence of both critical PPE items
            compliance_status = ComplianceStatus.COMPLIANT
            
        elif missing_ppe_detected:
            # Explicit negative evidence (model detected "no-hardhat" or "no-vest")
            # Still mark as UNCERTAIN - requires human review to confirm NON_COMPLIANT
            # This is safer than auto-flagging as NON_COMPLIANT
            compliance_status = ComplianceStatus.UNCERTAIN
            
        else:
            # No positive evidence, but model has only 43% recall
            # Cannot conclude PPE is missing - defaults to UNCERTAIN (needs review)
            compliance_status = ComplianceStatus.UNCERTAIN
        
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
        
        # Create record (gloves info stored in spatial_analysis)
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
                "worker_confidence": worker_confidence,
                "confidence_thresholds": {
                    "worker": self.MIN_CONFIDENCE_WORKER,
                    "ppe": self.MIN_CONFIDENCE_PPE,
                    "violation": self.MIN_CONFIDENCE_VIOLATION
                },
                "model_limitations": {
                    "overall_recall": 0.43,
                    "hardhat_recall": 0.60,
                    "vest_recall": 0.51,
                    "gloves_recall": 0.00,
                    "note": "Absence of detection does NOT prove absence of PPE. All uncertain cases require human review."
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
        
        IMPORTANT: All missing-PPE detections start as PENDING
        and require human review before being treated as violations.
        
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
        # Create description
        ppe_list = ", ".join(missing_ppe)
        description = (
            f"AI flagged potential missing PPE: {ppe_list}. "
            f"⚠️ REQUIRES HUMAN REVIEW - Model has 43% overall recall. "
            f"May be false positive if model failed to detect present PPE."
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
            detection_data=detection_data,
            review_status=ReviewStatus.PENDING  # IMPORTANT: Requires human review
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
        
        Args:
            media_file_id: ID of media file to analyze
            inspection_id: ID of associated inspection
            
        Returns:
            Summary of compliance analysis
        """
        # Get all detections for this media file
        detections = self.db.query(Detection).filter(
            Detection.media_file_id == media_file_id
        ).all()
        
        # Find worker detections
        worker_detections = [d for d in detections if d.class_name == "person"]
        
        # PHASE 2 ENHANCEMENT: Detect ambiguous PPE globally before per-worker analysis
        ambiguous_ppe = self.detect_ppe_ambiguity(worker_detections, detections)
        
        compliance_results = []
        potential_violations = []
        
        for worker in worker_detections:
            # Analyze PPE for this worker
            has_hardhat, has_vest, has_gloves, spatial_analysis = self.analyze_worker_ppe(
                worker, detections
            )
            
            # PHASE 2 ENHANCEMENT: Check if any PPE for this worker is ambiguous
            # If a PPE item is ambiguous, don't count it as confirmed
            for ppe_item in spatial_analysis.get("ppe_items_found", []):
                ppe_det_id = ppe_item.get("detection_id")
                if ppe_det_id in ambiguous_ppe:
                    # Mark this PPE as ambiguous
                    ambig_info = ambiguous_ppe[ppe_det_id]
                    spatial_analysis["ambiguous_ppe"].append({
                        "ppe_type": ppe_item["type"],
                        "detection_id": ppe_det_id,
                        "ambiguity_info": ambig_info,
                        "note": "This PPE item matches multiple workers - requires human review"
                    })
                    
                    # Revoke the PPE detection for this worker
                    if ppe_item["type"] == "hardhat":
                        has_hardhat = False
                    elif ppe_item["type"] == "safety vest":
                        has_vest = False
                    elif ppe_item["type"] == "gloves":
                        has_gloves = False
            
            # Create compliance result
            compliance_result = self.create_ppe_compliance_result(
                media_file_id, worker, has_hardhat, has_vest, has_gloves, spatial_analysis
            )
            compliance_results.append(compliance_result)
            
            # Check for missing PPE
            missing_ppe = []
            if not has_hardhat:
                missing_ppe.append("hardhat")
            if not has_vest:
                missing_ppe.append("safety vest")
            # Note: gloves tracked but not required for compliance
            
            # Create potential violation if missing PPE
            if missing_ppe:
                detection_data = {
                    "worker_detection_id": worker.id,
                    "missing_ppe": missing_ppe,
                    "spatial_analysis": spatial_analysis,
                    "ai_model": "constructelligence/construction-site-safety-hazards v0.3"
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
            "requires_human_review": len(potential_violations) > 0
        }
