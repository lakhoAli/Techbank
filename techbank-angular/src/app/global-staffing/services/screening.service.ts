import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { ScreeningCase, Interview, AssessmentResult, AuditEvent, VerifiedTalent } from '../models/screening.models';

@Injectable({ providedIn: 'root' })
export class ScreeningService {
  private readonly http = inject(HttpClient);
  private readonly base = '/api/screening';
  cases(limit = 50, offset = 0): Observable<ScreeningCase[]> { return this.http.get<ScreeningCase[]>(`${this.base}/cases`, {params:{limit,offset}}); }
  case(id: string): Observable<ScreeningCase> { return this.http.get<ScreeningCase>(`${this.base}/cases/${encodeURIComponent(id)}`); }
  create(candidate_id: string, consent_to_share = false): Observable<ScreeningCase> { return this.http.post<ScreeningCase>(`${this.base}/cases`,{candidate_id,consent_to_share}); }
  schedule(id: string, kind: 'technical'|'english', assessor_id: string, scheduled_at: string): Observable<Interview> { return this.http.post<Interview>(`${this.base}/cases/${encodeURIComponent(id)}/interviews`,{kind,assessor_id,scheduled_at}); }
  assess(id: string, kind: 'technical'|'english', interview_id: string, scores: Record<string,number>, feedback: string): Observable<AssessmentResult> { return this.http.post<AssessmentResult>(`${this.base}/cases/${encodeURIComponent(id)}/assessments/${kind}`,{interview_id,scores,feedback}); }
  readiness(id: string, passed: boolean, notes: string): Observable<{passed:boolean}> { return this.http.post<{passed:boolean}>(`${this.base}/cases/${encodeURIComponent(id)}/readiness`,{passed,notes}); }
  decision(id: string, decision: 'VERIFIED'|'REJECTED'|'REASSESSMENT_REQUIRED'|'SUSPENDED', reason: string): Observable<ScreeningCase> { return this.http.post<ScreeningCase>(`${this.base}/cases/${encodeURIComponent(id)}/decision`,{decision,reason}); }
  consent(id: string, consent_to_share: boolean): Observable<ScreeningCase> { return this.http.patch<ScreeningCase>(`${this.base}/cases/${encodeURIComponent(id)}/consent`,{consent_to_share}); }
  history(id: string): Observable<AuditEvent[]> { return this.http.get<AuditEvent[]>(`${this.base}/cases/${encodeURIComponent(id)}/history`); }
  myStatus(): Observable<Pick<ScreeningCase,'id'|'status'|'created_at'|'updated_at'>[]> { return this.http.get<Pick<ScreeningCase,'id'|'status'|'created_at'|'updated_at'>[]>(`${this.base}/my-status`); }
  verified(): Observable<VerifiedTalent[]> { return this.http.get<VerifiedTalent[]>(`${this.base}/verified`); }
}
