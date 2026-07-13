import { KYCStep } from "@/store/sessionWorkflow";

// User Types
export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  full_name: string;
  role: UserRole;
  phone?: string;
  is_active: boolean;
  created_at: string;
}

export type UserRole = 'CUSTOMER' | 'BANK_OFFICER' | 'BANK_SUPERVISOR' | 'ADMIN';

export interface AuthState {
  user: User | null;
  accessToken: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
}

// Session Types
export type SessionStatus = 
  | 'SCHEDULED'
  | 'WAITING'
  | 'IN_PROGRESS'
  | 'VERIFICATION_PENDING'
  | 'APPROVED'
  | 'REJECTED'
  | 'CANCELLED'
  | 'EXPIRED';

export interface Session {
  id: string;
  reference_number: string;
  customer_ip_address: string;
  customer: User;
  bank_officer?: User;
  status: SessionStatus;
  scheduled_at?: string;
  started_at?: string;
  ended_at?: string;
  phrase_verified: boolean;
  movement_verified: boolean;
  id_verified: boolean;
  face_matched: boolean;
  face_match_score?: number;
  photo_captured: boolean;
  pan_captured: boolean;
  recording_captured: boolean;
  consent_given: boolean;
  consent_timestamp?: string;
  customer_ip?: string;
  customer_latitude?: number;
  customer_longitude?: number;
  customer_device_info?: Record<string, unknown>;
  rejection_reason?: string;
  created_at: string;
  updated_at: string;
  current_step: KYCStep;
}

// Session Action Log Types
export interface SessionActionLog {
  id: string;
  session: string;
  action: string;
  description: string;
  metadata?: Record<string, unknown>;
  created_at: string;
}

// Verification Types
export interface PhraseVerification {
  id: string;
  session: string;
  phrase: string;
  spoken_text?: string;
  is_verified: boolean;
  match_score?: number;
  created_at: string;
}

export type MovementType = 'BLINK' | 'HEAD_LEFT' | 'HEAD_RIGHT' | 'HEAD_UP' | 'HEAD_DOWN' | 'SMILE';

export interface MovementLog {
  id: string;
  session: string;
  movement_type: MovementType;
  detected: boolean;
  confidence_score?: number;
  created_at: string;
}

export interface IDVerification {
  id: string;
  session: string;
  id_type: 'PAN' | 'AADHAAR';
  extracted_name?: string;
  extracted_id_number?: string;
  is_verified: boolean;
  face_matched: boolean;
  face_match_score?: number;
  created_at: string;
}

// Recording Types
export type RecordingStatus = 'RECORDING' | 'PROCESSING' | 'COMPLETED' | 'FAILED' | 'ARCHIVED';

export interface Recording {
  id: string;
  session: string;
  status: RecordingStatus;
  file_size?: number;
  duration_seconds?: number;
  file_hash_sha256?: string;
  created_at: string;
}

// Risk Types
export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';

export interface RiskAssessment {
  id: string;
  session: string;
  overall_score: number;
  risk_level: RiskLevel;
  identity_risk_score: number;
  document_risk_score: number;
  behavior_risk_score: number;
  is_flagged: boolean;
  requires_manual_review: boolean;
  risk_factors: RiskFactor[];
  recommendations: string[];
  created_at: string;
}

export interface RiskFactor {
  category: string;
  type: string;
  description: string;
  severity: RiskLevel;
  impact: number;
}

// WebRTC Types
export interface WebRTCState {
  localStream: MediaStream | null;
  remoteStream: MediaStream | null;
  isConnected: boolean;
  isConnecting: boolean;
  error: string | null;
}

export interface SignalingMessage {
  type: 'offer' | 'answer' | 'ice_candidate' | 'join' | 'leave';
  payload: unknown;
  session_id: string;
  sender_id: string;
}

// API Response Types
export interface ApiResponse<T> {
  success: boolean;
  message?: string;
  data?: T;
  errors?: Record<string, string[]>;
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

// Notification Types
export interface Notification {
  id: string;
  type: 'success' | 'error' | 'warning' | 'info';
  message: string;
  duration?: number;
}

