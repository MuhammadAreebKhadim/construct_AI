// Media and Detection types for Milestone 3

export enum ProcessingStatus {
  PENDING = 'pending',
  PROCESSING = 'processing',
  COMPLETED = 'completed',
  FAILED = 'failed',
}

export interface MediaFile {
  id: number;
  inspection_id: number;
  file_name: string;
  file_path: string;
  file_size: number;
  mime_type: string;
  processing_status: ProcessingStatus;
  uploaded_by: number;
  created_at: string;
  updated_at: string;
}

export interface Detection {
  id: number;
  media_file_id: number;
  class_name: string;
  confidence: number;
  bbox_x1: number;
  bbox_y1: number;
  bbox_x2: number;
  bbox_y2: number;
  created_at: string;
}

export interface PPEComplianceResult {
  id: number;
  media_file_id: number;
  worker_detection_id: number;
  helmet_detected: boolean;
  vest_detected: boolean;
  gloves_detected: boolean;
  mask_detected: boolean;
  compliance_status: 'compliant' | 'non_compliant' | 'partial';
  created_at: string;
}

export interface DetectionResult {
  media_file: MediaFile;
  detections: Detection[];
  ppe_compliance_results?: PPEComplianceResult[];
  violations?: SafetyViolationSummary[];
  summary: {
    total_detections: number;
    workers_detected: number;
    ppe_items_detected: number;
    total_violations: number;
    pending_reviews: number;
    compliance_rate: number;
    processing_status: string;
  };
}

export interface DetectionTriggerResponse {
  success: boolean;
  message: string;
  media_file_id: number;
  processing_status: ProcessingStatus;
  detections_count: number;
  violations_count: number;
  annotated_image_path?: string;
}

export interface SafetyViolationSummary {
  id: number;
  violation_type: string;
  severity: string;
  description: string;
  confidence: number;
  review_status: string;
  reviewed_by?: number;
  reviewed_at?: string;
  reviewer_notes?: string;
}

export interface ViolationReviewRequest {
  review_status: 'confirmed' | 'rejected' | 'false_positive';
  reviewer_notes?: string;
}

export interface InspectionSummary {
  inspection_id: number;
  total_media_files: number;
  processed_files: number;
  pending_files: number;
  failed_files: number;
  total_detections: number;
  total_violations: number;
  pending_violations: number;
  confirmed_violations: number;
  rejected_violations: number;
  compliance_rate: number;
  critical_violations: number;
}
