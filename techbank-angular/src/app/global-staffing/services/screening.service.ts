
import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';

import {
  ScreeningCase,
  Interview,
  AssessmentResult,
  AuditEvent,
  VerifiedTalent
} from '../models/screening.models';

export type AssessmentKind = 'technical' | 'english';

export type ScreeningDecision =
  | 'VERIFIED'
  | 'REJECTED'
  | 'REASSESSMENT_REQUIRED'
  | 'SUSPENDED';

export interface ScreeningReadinessResponse {
  passed: boolean;
}

export interface ScreeningPage<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}

export type CandidateScreeningStatus = Pick<
  ScreeningCase,
  'id' | 'status' | 'created_at' | 'updated_at'
>;

@Injectable({
  providedIn: 'root'
})
export class ScreeningService {

  private readonly http = inject(HttpClient);
  private readonly base = '/api/screening';

  /**
   * Get screening cases.
   */
  cases(
    limit = 50,
    offset = 0
  ): Observable<ScreeningCase[]> {

    const params = new HttpParams()
      .set('limit', Math.max(1, Math.min(limit, 100)))
      .set('offset', Math.max(0, offset));

    return this.http.get<ScreeningCase[]>(
      `${this.base}/cases`,
      { params }
    );
  }

  /**
   * Get a single screening case.
   */
  case(id: string): Observable<ScreeningCase> {
    return this.http.get<ScreeningCase>(
      `${this.base}/cases/${encodeURIComponent(id)}`
    );
  }

  /**
   * Create a screening case.
   */
  create(
    candidate_id: string,
    consent_to_share = false
  ): Observable<ScreeningCase> {

    return this.http.post<ScreeningCase>(
      `${this.base}/cases`,
      {
        candidate_id: candidate_id.trim(),
        consent_to_share
      }
    );
  }

  /**
   * Schedule a technical or English interview.
   */
  schedule(
    id: string,
    kind: AssessmentKind,
    assessor_id: string,
    scheduled_at: string
  ): Observable<Interview> {

    return this.http.post<Interview>(
      `${this.base}/cases/${encodeURIComponent(id)}/interviews`,
      {
        kind,
        assessor_id: assessor_id.trim(),
        scheduled_at
      }
    );
  }

  /**
   * Submit assessment scores.
   */
  assess(
    id: string,
    kind: AssessmentKind,
    interview_id: string,
    scores: Record<string, number>,
    feedback: string
  ): Observable<AssessmentResult> {

    return this.http.post<AssessmentResult>(
      `${this.base}/cases/${encodeURIComponent(id)}/assessments/${kind}`,
      {
        interview_id: interview_id.trim(),
        scores,
        feedback: feedback.trim()
      }
    );
  }

  /**
   * Save remote-work readiness assessment.
   */
  readiness(
    id: string,
    passed: boolean,
    notes: string
  ): Observable<ScreeningReadinessResponse> {

    return this.http.post<ScreeningReadinessResponse>(
      `${this.base}/cases/${encodeURIComponent(id)}/readiness`,
      {
        passed,
        notes: notes.trim()
      }
    );
  }

  /**
   * Submit final screening decision.
   */
  decision(
    id: string,
    decision: ScreeningDecision,
    reason: string
  ): Observable<ScreeningCase> {

    return this.http.post<ScreeningCase>(
      `${this.base}/cases/${encodeURIComponent(id)}/decision`,
      {
        decision,
        reason: reason.trim()
      }
    );
  }

  /**
   * Update employer-sharing consent.
   */
  consent(
    id: string,
    consent_to_share: boolean
  ): Observable<ScreeningCase> {

    return this.http.patch<ScreeningCase>(
      `${this.base}/cases/${encodeURIComponent(id)}/consent`,
      {
        consent_to_share
      }
    );
  }

  /**
   * Get case activity history.
   */
  history(id: string): Observable<AuditEvent[]> {

    return this.http.get<AuditEvent[]>(
      `${this.base}/cases/${encodeURIComponent(id)}/history`
    );
  }

  /**
   * Get current candidate's screening statuses.
   */
  myStatus(): Observable<CandidateScreeningStatus[]> {

    return this.http.get<CandidateScreeningStatus[]>(
      `${this.base}/my-status`
    );
  }

  /**
   * Get employer-visible verified talent.
   */
  verified(): Observable<VerifiedTalent[]> {

    return this.http.get<VerifiedTalent[]>(
      `${this.base}/verified`
    );
  }
}
