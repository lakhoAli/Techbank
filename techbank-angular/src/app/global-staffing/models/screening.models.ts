export type ScreeningStatus = 'REGISTERED' | 'TECHNICAL_PENDING' | 'TECHNICAL_COMPLETED' | 'ENGLISH_PENDING' | 'ENGLISH_COMPLETED' | 'INTERNAL_REVIEW' | 'VERIFIED' | 'REJECTED' | 'REASSESSMENT_REQUIRED' | 'SUSPENDED';
export interface ScreeningCase { id: string; candidate_id: string; status: ScreeningStatus; created_by: string; created_at: string; updated_at: string; version: number; consent_to_share: number; }
export interface Interview { id: string; case_id: string; kind: 'technical' | 'english'; assessor_id: string; }
export interface AssessmentResult { kind: 'technical' | 'english'; total: number; passed: boolean; }
export interface AuditEvent { id: string; case_id: string; actor_id: string; action: string; details: string; created_at: string; }
export interface VerifiedTalent { talent_id: string; candidate_reference: string; verification: string; }
export const TECH_CRITERIA: Readonly<Record<string, number>> = {core:25,coding:30,architecture:20,database_api:15,debugging:10};
export const ENGLISH_CRITERIA: Readonly<Record<string, number>> = {clarity:25,listening:25,technical_explanation:25,professional:15,client_simulation:10};
