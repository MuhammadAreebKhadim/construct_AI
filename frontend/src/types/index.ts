// User types
export enum UserRole {
  ADMIN = 'admin',
  SITE_MANAGER = 'site_manager',
  SAFETY_OFFICER = 'safety_officer',
}

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

// Auth types
export interface LoginRequest {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

// Construction Site types
export enum SiteStatus {
  PLANNING = 'planning',
  ACTIVE = 'active',
  ON_HOLD = 'on_hold',
  COMPLETED = 'completed',
  ARCHIVED = 'archived',
}

export interface ConstructionSite {
  id: number;
  name: string;
  location: string;
  city?: string;
  description?: string;
  site_manager_id?: number;
  start_date?: string;
  expected_completion_date?: string;
  status: SiteStatus;
  created_at: string;
  updated_at: string;
}

export interface ConstructionSiteCreate {
  name: string;
  location: string;
  city?: string;
  description?: string;
  site_manager_id?: number;
  start_date?: string;
  expected_completion_date?: string;
  status?: SiteStatus;
}

// Alias for convenience
export type Site = ConstructionSite;

// Inspection types
export enum InspectionStatus {
  DRAFT = 'draft',
  SCHEDULED = 'scheduled',
  IN_PROGRESS = 'in_progress',
  COMPLETED = 'completed',
  CANCELLED = 'cancelled',
}

export interface Inspection {
  id: number;
  site_id: number;
  inspector_id: number;
  title: string;
  description?: string;
  inspection_date: string;
  status: InspectionStatus;
  created_at: string;
  updated_at: string;
}

export interface InspectionCreate {
  site_id: number;
  title: string;
  description?: string;
  inspection_date: string;
  status?: InspectionStatus;
}

// Violation types
export enum ViolationType {
  MISSING_PPE = 'missing_ppe',
  HAZARD_DETECTED = 'hazard_detected',
  UNSAFE_CONDITION = 'unsafe_condition',
}

export enum Severity {
  LOW = 'low',
  MEDIUM = 'medium',
  HIGH = 'high',
  CRITICAL = 'critical',
}

export enum ReviewStatus {
  PENDING = 'pending',
  CONFIRMED = 'confirmed',
  REJECTED = 'rejected',
  FALSE_POSITIVE = 'false_positive',
}

export interface SafetyViolation {
  id: number;
  media_file_id: number;
  inspection_id: number;
  violation_type: ViolationType;
  severity: Severity;
  description: string;
  confidence: number;
  detection_data?: Record<string, any>;
  review_status: ReviewStatus;
  reviewed_by?: number;
  reviewed_at?: string;
  reviewer_notes?: string;
  created_at: string;
  updated_at: string;
}

// Dashboard types
export interface DashboardStats {
  total_sites: number;
  active_sites: number;
  total_inspections: number;
  pending_inspections: number;
  completed_inspections: number;
  total_violations: number;
  critical_violations: number;
  pending_review_violations: number;
  confirmed_violations: number;
  compliance_rate: number;
}

export interface RecentInspection {
  id: number;
  title: string;
  site_name: string;
  site_id: number;
  status: string;
  inspection_date: string;
  created_at: string;
}

export interface CriticalViolation {
  id: number;
  description: string;
  severity: string;
  site_name: string;
  inspection_id: number;
  created_at: string;
}

// Re-export media types
export * from './media';
